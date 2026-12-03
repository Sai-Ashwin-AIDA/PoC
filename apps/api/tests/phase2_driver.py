"""Run only through API Python; sandbox before application/test-module imports."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import pytest


class Sandbox:
    def __init__(self, root, repo):
        self.root, self.repo = root, repo
        self.catalog_diagnostics = None

    def pytest_addoption(self, parser):
        parser.addoption("--catalog-startup-diagnostics", help="New test-owned JSON output path.")

    @pytest.hookimpl(trylast=True)
    def pytest_configure(self, config):
        # Initial conftest has now selected its owned DATA_ROOT. Keep it aligned.
        from secmate_api import config as settings
        settings.DATA_ROOT = Path(os.environ["SECMATE_API_DATA_ROOT"])
        settings.API_ROOT = self.root / "workspace/apps/api"
        settings.API_ROOT.mkdir(parents=True)
        from secmate_api import deepteam_catalog as catalog
        worker = self.repo / "services/deepteam-worker"
        catalog.WORKER_ROOT = worker
        catalog.WORKER_PYTHON = worker / ".venv/Scripts/python.exe"
        catalog.get_deepteam_catalog.cache_clear()
        diagnostic_path = config.getoption("--catalog-startup-diagnostics")
        if diagnostic_path:
            from catalog_startup_diagnostics import CatalogueStartupDiagnostics
            self.catalog_diagnostics = CatalogueStartupDiagnostics(catalog, diagnostic_path)
            self.catalog_diagnostics.install()
        from secmate_api import deepteam_runs as runs
        runs.WORKER_ROOT = worker
        runs.WORKER_PYTHON = catalog.WORKER_PYTHON
        # Existing synthetic-only --mode mocked lifecycle regressions use their
        # own copied path constants. Keep these paths real, all run state sandboxed.
        from secmate_api import synthetic_chatmate_smoke as smoke
        smoke.WORKER_ROOT = worker
        smoke.WORKER_PYTHON = catalog.WORKER_PYTHON

    def pytest_unconfigure(self, config):
        if self.catalog_diagnostics is not None:
            self.catalog_diagnostics.close()


def main():
    repo = Path(__file__).resolve().parents[3]
    for name in tuple(os.environ):
        if any(marker in name.upper() for marker in ("API_KEY", "ADAPTER_TOKEN", "CONNECTION_TOKEN", "ACCESS_TOKEN")):
            os.environ.pop(name, None)
    os.environ["SECMATE_TARGET_ALLOWED_DESTINATIONS"] = "[]"
    with tempfile.TemporaryDirectory(prefix="secmate-phase2-") as temporary:
        root = Path(temporary)
        os.environ["SECMATE_API_DATA_ROOT"] = str(root / "data")
        with patch("dotenv.load_dotenv", return_value=False):
            return pytest.main(["-q", "--tb=short", "-p", "no:cacheprovider", *sys.argv[1:]],
                               plugins=[Sandbox(root, repo)])


if __name__ == "__main__":
    raise SystemExit(main())
