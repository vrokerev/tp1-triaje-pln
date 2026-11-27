"""No real cloud calls. Verify persistent reservations and offline regression defaults."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from app.core.config import load_settings
from app.inference import real_budget
from app.inference.provider import FoundryAdapter, ProviderFailure


@pytest.fixture
def budget(tmp_path, monkeypatch):
    monkeypatch.setattr(real_budget, "PROJECT_ROOT", tmp_path)
    return SimpleNamespace(
        foundry_real_call_limit=2,
        foundry_deployment="controlled-budget-test",
        foundry_max_output_tokens=128,
    )


def test_two_reservations_survive_new_reader_and_third_is_blocked(budget):
    ids = [real_budget.reserve(budget), real_budget.reserve(budget)]
    assert ids[0] != ids[1] and len(real_budget.reservations()) == 2
    assert real_budget.budget_error(budget) == "REAL_CALL_LIMIT"
    with pytest.raises(ProviderFailure, match="REAL_CALL_LIMIT"):
        real_budget.reserve(budget)
    assert len(real_budget.reservations()) == 2


def test_concurrent_reservations_cannot_exceed_authorized_maximum(budget):
    def attempt(_):
        try:
            return real_budget.reserve(budget)
        except ProviderFailure:
            return None

    with ThreadPoolExecutor(max_workers=8) as workers:
        results = list(workers.map(attempt, range(20)))
    assert 1 <= len([x for x in results if x]) <= 2
    assert len(real_budget.reservations()) <= 2


def test_corrupt_counter_fails_closed_without_reset(budget):
    path, _ = real_budget.paths()
    path.write_text("not json", encoding="utf-8")
    assert real_budget.budget_error(budget) == "REAL_BUDGET_UNAVAILABLE"
    with pytest.raises(ProviderFailure):
        real_budget.reserve(budget)
    assert path.read_text() == "not json"


def test_stale_lock_blocks_without_automatic_recovery_or_spending(budget):
    _, lock = real_budget.paths()
    lock.write_text("", encoding="utf-8")
    with pytest.raises(ProviderFailure, match="REAL_BUDGET_UNAVAILABLE"):
        real_budget.reserve(budget)
    assert lock.exists() and real_budget.reservations() == []


def test_unconfigured_optional_limit_does_not_create_a_counter(budget):
    budget.foundry_real_call_limit = None
    assert real_budget.reserve(budget) is None and real_budget.budget_error(budget) is None
    assert not real_budget.paths()[0].exists()


def test_plain_pytest_has_no_live_key_endpoint_or_consumption_permission():
    settings = load_settings()
    assert settings.foundry_api_key is None and settings.foundry_endpoint is None
    assert settings.foundry_consumption_approved is False
    assert settings.foundry_real_call_limit is None
    assert settings.foundry_additional_budget is None
    assert settings.foundry_additional_consumption_approved is False
    assert not FoundryAdapter(settings).ready


@pytest.mark.parametrize(
    "campaign", ["tp1-triage-v2", "tp1-triage-v3", "tp1-triage-v4", "tp1-interactive-10"]
)
def test_additional_campaign_requires_separate_approval_and_preserves_old_ledger(budget, campaign):
    real_budget.reserve(budget)
    real_budget.reserve(budget)
    old_path, _ = real_budget.paths()
    original = old_path.read_bytes()
    budget.foundry_additional_budget = campaign
    budget.foundry_additional_consumption_approved = False
    assert real_budget.budget_error(budget) == "REAL_CALL_LIMIT"
    with pytest.raises(ProviderFailure, match="REAL_CALL_LIMIT"):
        real_budget.reserve(budget)
    assert not real_budget.active_paths(budget)[0].exists()
    budget.foundry_additional_consumption_approved = True
    limit = {"tp1-triage-v4": 3, "tp1-interactive-10": 10}.get(campaign, 1)
    for _ in range(limit):
        real_budget.reserve(budget)
    with pytest.raises(ProviderFailure, match="REAL_CALL_LIMIT"):
        real_budget.reserve(budget)
    assert old_path.read_bytes() == original
    assert len(real_budget.reservations()) == 2 and len(real_budget.reservations(budget)) == limit


@pytest.mark.parametrize("day, allowed", [("2026-11-07", True), ("2026-11-08", False)])
def test_twenty_manual_attempts_only_on_authorized_lima_date(budget, monkeypatch, day, allowed):
    from datetime import datetime

    class Clock:
        @staticmethod
        def now(tz):
            return datetime.fromisoformat(day + "T12:00:00").replace(tzinfo=tz)

    monkeypatch.setattr(real_budget, "datetime", Clock)
    budget.foundry_additional_budget = "tp1-manual-2026-11-07"
    budget.foundry_additional_consumption_approved = True
    if allowed:
        for _ in range(20):
            real_budget.reserve(budget)
        assert len(real_budget.reservations(budget)) == 20
    with pytest.raises(ProviderFailure, match="REAL_CALL_LIMIT"):
        real_budget.reserve(budget)
