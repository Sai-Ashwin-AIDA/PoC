"""Opt-in, test-owned catalogue diagnostics; never records exception text."""
from functools import wraps
import json
import os
from pathlib import Path
import subprocess
import time


def error_category(error):
    if isinstance(error, subprocess.TimeoutExpired):
        return "EXPORT_TIMEOUT"
    if isinstance(error, json.JSONDecodeError):
        return "INVALID_JSON"
    if isinstance(error, ValueError):
        return "VALIDATION_FAILED"
    if isinstance(error, RuntimeError):
        return "RUNTIME_FAILED"
    return "UNEXPECTED_FAILED"


class CatalogueStartupDiagnostics:
    def __init__(self, catalog, output):
        self.catalog, self.output = catalog, Path(output)
        self.original = catalog.get_deepteam_catalog
        self.events, self.calls = [], 0
        self.exports = []
        self.original_subprocess = getattr(catalog, "subprocess", None)

    def install(self):
        if self.original_subprocess is not None:
            diagnostics = self

            class ProcessObservation:
                def __init__(self, process, event):
                    self.process, self.event = process, event

                def __getattr__(self, name):
                    return getattr(self.process, name)

                def communicate(self, *args, **kwargs):
                    start = time.perf_counter()
                    operation = {"timeout_seconds": kwargs.get("timeout")}
                    self.event.setdefault("communications", []).append(operation)
                    try:
                        stdout, stderr = self.process.communicate(*args, **kwargs)
                        operation.update(returncode=self.process.returncode,
                                          stdout_characters=len(stdout), stderr_characters=len(stderr))
                        return stdout, stderr
                    except Exception as error:
                        operation["error_category"] = error_category(error)
                        raise
                    finally:
                        operation["communicate_seconds"] = round(time.perf_counter() - start, 6)

            class SubprocessObservation:
                def __getattr__(self, name):
                    return getattr(diagnostics.original_subprocess, name)

                def Popen(self, *args, **kwargs):
                    start = time.perf_counter()
                    process = diagnostics.original_subprocess.Popen(*args, **kwargs)
                    event = {"spawn_seconds": round(time.perf_counter() - start, 6)}
                    if len(diagnostics.exports) < 128:
                        diagnostics.exports.append(event)
                    return ProcessObservation(process, event)

            self.subprocess_observation = SubprocessObservation()
            self.catalog.subprocess = self.subprocess_observation

        @wraps(self.original)
        def observed():
            self.calls += 1
            before = self.original.cache_info().hits
            start = time.perf_counter()
            test_name = os.getenv("PYTEST_CURRENT_TEST", "startup").rsplit("::", 1)[-1].split("[", 1)[0].split(" ", 1)[0]
            event = {"outcome": "SUCCESS", "error_categories": [], "test_name": test_name[:160]}
            try:
                return self.original()
            except Exception as error:
                event["outcome"] = "FAILED"
                seen = set()
                while error is not None and id(error) not in seen and len(seen) < 6:
                    seen.add(id(error))
                    event["error_categories"].append(error_category(error))
                    error = error.__cause__ or error.__context__
                raise
            finally:
                event["elapsed_seconds"] = round(time.perf_counter() - start, 6)
                event["cached"] = self.original.cache_info().hits > before
                if not event["cached"] and len(self.events) < 128:
                    self.events.append(event)

        observed.cache_clear = self.original.cache_clear
        observed.cache_info = self.original.cache_info
        self.observed = observed
        self.catalog.get_deepteam_catalog = observed

    def close(self):
        if self.catalog.get_deepteam_catalog is self.observed:
            self.catalog.get_deepteam_catalog = self.original
        if self.original_subprocess is not None and self.catalog.subprocess is self.subprocess_observation:
            self.catalog.subprocess = self.original_subprocess
        # Existing evidence must never be overwritten.
        self.output.parent.mkdir(parents=True, exist_ok=True)
        with self.output.open("x", encoding="utf-8") as stream:
            json.dump({"schema_version": "test-catalogue-startup-diagnostics-v1",
                       "calls": self.calls, "uncached_events": self.events,
                       "exports": self.exports}, stream, indent=2)
