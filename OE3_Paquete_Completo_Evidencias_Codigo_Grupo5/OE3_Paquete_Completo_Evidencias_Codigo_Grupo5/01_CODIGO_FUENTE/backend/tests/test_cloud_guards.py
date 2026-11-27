"""Verify safe command defaults without Azure calls or credentials."""

import importlib.util
import json

from app.core.config import PROJECT_ROOT


def test_blob_verifier_default_does_not_connect_or_provision(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "cloud_guard", PROJECT_ROOT / "scripts/verify-hu09-cloud.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(module.sys, "argv", ["verify-hu09-cloud.py"])
    (tmp_path / "docs/evidencias").mkdir(parents=True)

    def must_not_connect(*args, **kwargs):
        raise AssertionError("Unapproved cloud connection")

    monkeypatch.setattr(module, "ObjectStore", must_not_connect)
    module.main()
    report = json.loads((tmp_path / "docs/evidencias/integral-hu09-cloud.json").read_text())
    assert report["cloud_uploads"] == 0 and report["real_foundry_calls"] == 0


def test_blob_verifier_does_not_overwrite_genuine_previous_evidence(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "cloud_guard_existing", PROJECT_ROOT / "scripts/verify-hu09-cloud.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(module.sys, "argv", ["verify-hu09-cloud.py"])
    report = tmp_path / "docs/evidencias/integral-hu09-cloud.json"
    report.parent.mkdir(parents=True)
    original = b'{"status":"VERIFIED","proof":"test-double-of-existing-report"}'
    report.write_bytes(original)
    module.main()
    assert report.read_bytes() == original
