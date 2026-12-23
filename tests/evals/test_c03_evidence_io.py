"""Evidence writer recovery tests."""
import os

import pytest

from evals import self_service_runner as runner


@pytest.mark.skipif(os.name != "nt", reason="Windows sharing retry")
def test_atomic_json_retries_sharing_violation(tmp_path, monkeypatch):
    original = runner.os.replace
    calls = []

    def replace(source, target):
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError("sharing violation")
        return original(source, target)

    monkeypatch.setattr(runner.os, "replace", replace)
    monkeypatch.setattr(runner.time, "sleep", lambda _: None)
    target = tmp_path / "manifest.json"
    runner._atomic_json(target, {"ok": True})
    assert len(calls) == 3
    assert target.read_text(encoding="utf-8") == '{\n  "ok": true\n}'


def test_atomic_json_propagates_nonpermission_error(tmp_path, monkeypatch):
    def replace(source, target):
        raise OSError("disk error")

    monkeypatch.setattr(runner.os, "replace", replace)
    with pytest.raises(OSError, match="disk error"):
        runner._atomic_json(tmp_path / "manifest.json", {})
