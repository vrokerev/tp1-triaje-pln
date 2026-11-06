"""Optional, fail-closed task budget. Reservations survive timeout, restart and date changes."""

import json
import os
from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import PROJECT_ROOT
from app.inference.provider import ProviderFailure


def paths():
    directory = PROJECT_ROOT / ".local"
    directory.mkdir(exist_ok=True)
    return directory / "foundry-real-budget.json", directory / "foundry-real-budget.lock"


def reservations():
    path, _ = paths()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
            raise ValueError
        return data
    except (ValueError, OSError):
        raise ProviderFailure("REAL_BUDGET_UNAVAILABLE") from None


def budget_error(settings):
    limit = settings.foundry_real_call_limit
    if limit is None:
        return None
    try:
        return "REAL_CALL_LIMIT" if len(reservations()) >= limit else None
    except ProviderFailure:
        return "REAL_BUDGET_UNAVAILABLE"


def reserve(settings):
    if settings.foundry_real_call_limit is None:
        return None
    path, lock = paths()
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        raise ProviderFailure("REAL_BUDGET_UNAVAILABLE") from None
    temporary = path.with_suffix(".pending")
    try:
        data = reservations()
        if len(data) >= settings.foundry_real_call_limit:
            raise ProviderFailure("REAL_CALL_LIMIT")
        entry = {
            "attempt_id": str(uuid4()),
            "reserved_at": datetime.now(UTC).isoformat(),
            "deployment": settings.foundry_deployment,
            "max_output_tokens": settings.foundry_max_output_tokens,
        }
        data.append(entry)
        with temporary.open("x", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        return entry["attempt_id"]
    except OSError:
        raise ProviderFailure("REAL_BUDGET_UNAVAILABLE") from None
    finally:
        os.close(descriptor)
        lock.unlink()
