from functools import lru_cache
import json
import subprocess
from types import SimpleNamespace

import pytest

from catalog_startup_diagnostics import CatalogueStartupDiagnostics


def test_timeout_cause_is_recorded_without_private_message_or_command(tmp_path):
    @lru_cache(maxsize=1)
    def export():
        try:
            raise subprocess.TimeoutExpired(["private-command-marker"], 30)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("private-error-marker") from error
    catalog = SimpleNamespace(get_deepteam_catalog=export)
    path = tmp_path / "diagnostics.json"
    diagnostics = CatalogueStartupDiagnostics(catalog, path)
    diagnostics.install()
    with pytest.raises(RuntimeError):
        catalog.get_deepteam_catalog()
    diagnostics.close()
    assert catalog.get_deepteam_catalog is export
    text = path.read_text()
    assert "private-command-marker" not in text and "private-error-marker" not in text
    assert json.loads(text)["uncached_events"][0]["error_categories"] == ["RUNTIME_FAILED", "EXPORT_TIMEOUT"]


def test_cached_calls_and_export_result_are_preserved_and_output_is_exclusive(tmp_path):
    @lru_cache(maxsize=1)
    def export():
        return object()
    catalog = SimpleNamespace(get_deepteam_catalog=export)
    path = tmp_path / "diagnostics.json"
    diagnostics = CatalogueStartupDiagnostics(catalog, path)
    diagnostics.install()
    assert catalog.get_deepteam_catalog() is catalog.get_deepteam_catalog()
    assert catalog.get_deepteam_catalog.cache_info().hits == 1
    diagnostics.close()
    value = json.loads(path.read_text())
    assert value["calls"] == 2 and len(value["uncached_events"]) == 1
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        diagnostics.close()
    assert path.read_bytes() == before


def test_metadata_bootstrap_uses_approved_deadline_without_retry(monkeypatch, caplog):
    from secmate_api import deepteam_catalog as catalog
    catalog.get_deepteam_catalog.cache_clear()
    calls = []
    class FailedExport:
        returncode = 1
        def communicate(self, *, timeout):
            calls.append(timeout)
            return "", "private-worker-stderr"
    monkeypatch.setattr(catalog.subprocess, "Popen", lambda *a, **k: FailedExport())
    with pytest.raises(RuntimeError) as error:
        catalog.get_deepteam_catalog()
    assert calls == [180]
    assert "private-worker-stderr" not in str(error.value)
    assert "private-worker-stderr" not in caplog.text
    assert "EXPORT_WORKER_FAILED" in caplog.text


def test_export_timeout_logs_safe_category_without_retry_or_private_output(monkeypatch, caplog):
    from secmate_api import deepteam_catalog as catalog
    catalog.get_deepteam_catalog.cache_clear()
    calls, launches = [], []
    class TimedExport:
        killed = False
        def communicate(self, *, timeout=None):
            calls.append(timeout)
            if not self.killed:
                raise subprocess.TimeoutExpired(["private-command-marker"], timeout, stderr="private-upstream-marker")
            return "", "private-upstream-marker"
        def kill(self):
            self.killed = True
    def launch(*args, **kwargs):
        launches.append(1)
        return TimedExport()
    monkeypatch.setattr(catalog.subprocess, "Popen", launch)
    with pytest.raises(RuntimeError):
        catalog.get_deepteam_catalog()
    assert len(launches) == 1 and calls == [180, None]
    assert "EXPORT_TIMEOUT" in caplog.text
    assert "private-command-marker" not in caplog.text and "private-upstream-marker" not in caplog.text
