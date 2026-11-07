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


def active_paths(settings=None):
    path, lock = paths()
    if settings and getattr(settings, "foundry_additional_budget", None):
        return path.with_name("foundry-additional-tp1-triage-v2.json"), lock.with_name(
            "foundry-additional-tp1-triage-v2.lock"
        )
    return path, lock


def call_limit(settings):
    if getattr(settings, "foundry_additional_budget", None):
        if not getattr(settings, "foundry_additional_consumption_approved", False):
            raise ProviderFailure("REAL_CALL_LIMIT")
        return 1
    return settings.foundry_real_call_limit


def reservations(settings=None):
    path, _ = active_paths(settings)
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
    try:
        limit = call_limit(settings)
        if limit is None:
            return None
        return "REAL_CALL_LIMIT" if len(reservations(settings)) >= limit else None
    except ProviderFailure as failure:
        return failure.code


def reserve(settings):
    limit = call_limit(settings)
    if limit is None:
        return None
    path, lock = active_paths(settings)
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        raise ProviderFailure("REAL_BUDGET_UNAVAILABLE") from None
    temporary = path.with_suffix(".pending")
    try:
        data = reservations(settings)
        if len(data) >= limit:
            raise ProviderFailure("REAL_CALL_LIMIT")
        entry = {
            "attempt_id": str(uuid4()),
            "reserved_at": datetime.now(UTC).isoformat(),
            "deployment": settings.foundry_deployment,
            "max_output_tokens": settings.foundry_max_output_tokens,
            "campaign": getattr(settings, "foundry_additional_budget", None) or "initial-hu12",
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
