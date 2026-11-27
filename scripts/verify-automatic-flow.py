"""One explicit browser workflow attempt within the authorized ten-call campaign."""

import argparse
import json
import os
import re
import subprocess

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.demo_credentials import FILENAME, read_private_accounts
from app.inference import real_budget
from app.models import Analysis
from sqlalchemy.orm import Session


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--execute-authorized-inference", action="store_true")
    args = parser.parse_args()
    if not args.execute_authorized_inference:
        print("No inference; explicit authorized execution required.")
        return
    assert re.fullmatch(r"automatic-analysis-flow(?:-\d+)?", args.name)
    root = PROJECT_ROOT
    assert not (root / f".local/{args.name}.json").exists()
    settings = load_settings()
    assert settings.foundry_additional_budget == "tp1-interactive-10"
    assert settings.foundry_additional_consumption_approved
    assert real_budget.budget_error(settings) is None
    previous = {
        p: p.read_bytes()
        for p in (root / ".local").glob("foundry-additional-tp1-triage-*.json")
    }
    before = len(real_budget.reservations(settings))
    accounts = read_private_accounts(root / "docs/local" / FILENAME)
    email, entry = next(
        (email, entry)
        for email, entry in accounts.items()
        if entry["codigo_rol"] == "VERIFIER"
    )
    env = {
        k: v
        for k, v in os.environ.items()
        if not any(
            word in k.upper()
            for word in ("FOUNDRY", "AZURE", "BLOB", "CONNECTION_STRING")
        )
    }
    env.update(
        PLAYWRIGHT_BROWSERS_PATH=str(root / ".local/playwright"),
        TP1_REAL_UI_AUTHORIZED="ONE_DELIBERATE_RUN",
        TP1_REAL_EMAIL=email,
        TP1_REAL_PASSWORD=entry["contraseña"],
        TP1_FLOW_NAME=args.name,
    )
    subprocess.run(
        [
            str(root / ".tools/node-v24.22.1-win-x64/node.exe"),
            "scripts/verify-automatic-flow.cjs",
        ],
        env=env,
        cwd=root,
        check=True,
        timeout=100,
    )
    state = json.loads((root / f".local/{args.name}.json").read_text())
    engine = build_engine(settings)
    try:
        with Session(engine) as db:
            row = db.get(Analysis, state["analysis_id"])
            report = {
                "browser": state,
                "response_format_requested": settings.foundry_response_format,
                "prompt_version": row.prompt_version,
                "transport": row.inference_status,
                "normalization": row.normalization_status,
                "priority": row.priority_level,
                "score": row.priority_score,
                "explanation": row.explanation,
                "metadata": row.provider_metadata,
                "attempt_count": row.attempt_count,
                "maximum_additional_attempts": 10,
                "remaining_attempts": 10 - len(real_budget.reservations(settings)),
            }
            assert row.attempt_count == 1
        assert len(real_budget.reservations(settings)) == before + 1
        assert all(p.read_bytes() == value for p, value in previous.items())
        report["previous_ledgers_unchanged"] = True
        (root / f"docs/evidencias/{args.name}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(report, ensure_ascii=True))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
