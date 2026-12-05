"""Optional, fail-closed task budget. Reservations survive timeout, restart and date changes."""

import json
import os
from datetime import UTC, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from app.core.config import PROJECT_ROOT
from app.inference.provider import ProviderFailure


def paths():
    directory = PROJECT_ROOT / ".local"
    directory.mkdir(exist_ok=True)
    return directory / "foundry-real-budget.json", directory / "foundry-real-budget.lock"


def active_paths(settings=None):
    path, lock = paths()
    if settings and getattr(settings, "foundry_additional_budget", None):
        campaign = settings.foundry_additional_budget
        if campaign not in {
            "tp1-triage-v2",
            "tp1-triage-v3",
            "tp1-triage-v4",
            "tp1-interactive-10",
            "tp1-manual-5",
            "tp1-manual-5b",
            "tp1-manual-5c",
            "tp1-manual-5d",
            "tp1-manual-2e",
            "tp1-manual-2f",
            "tp1-manual-2026-11-07",
            "tp1-manual-2026-11-13",
            "tp1-manual-2026-11-14",
            "tp1-manual-2026-11-26",
            "tp1-manual-2026-11-29",
            "tp1-manual-2026-11-30",
            "tp1-semana-200",
        }:
            raise ProviderFailure("REAL_BUDGET_UNAVAILABLE")
        return path.with_name(f"foundry-additional-{campaign}.json"), lock.with_name(
            f"foundry-additional-{campaign}.lock"
        )
    return path, lock


def call_limit(settings):
    if getattr(settings, "foundry_additional_budget", None):
        if not getattr(settings, "foundry_additional_consumption_approved", False):
            raise ProviderFailure("REAL_CALL_LIMIT")
        if settings.foundry_additional_budget in {"tp1-manual-2026-11-07", "tp1-manual-2026-11-13", "tp1-manual-2026-11-14", "tp1-manual-2026-11-26", "tp1-manual-2026-11-29", "tp1-manual-2026-11-30"}:
            allowed_date = settings.foundry_additional_budget.removeprefix("tp1-manual-")
            if datetime.now(ZoneInfo("America/Lima")).date().isoformat() != allowed_date:
                raise ProviderFailure("REAL_CALL_LIMIT")
            return 200 if allowed_date == "2026-11-29" else (10 if allowed_date in {"2026-11-14", "2026-11-30"} else 20)
        return {"tp1-triage-v4": 3, "tp1-interactive-10": 10, "tp1-manual-5": 5, "tp1-manual-5b": 5, "tp1-manual-5c": 5, "tp1-manual-5d": 5, "tp1-manual-2e": 2, "tp1-manual-2f": 2, "tp1-semana-200": 200}.get(
            settings.foundry_additional_budget, 1
        )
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
