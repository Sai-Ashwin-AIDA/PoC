"""Immutable local HTTP settings. Readiness never creates a provider or output."""
from dataclasses import dataclass
from pathlib import Path

from secmate_agent_runtime.contracts import Readiness, SafeError

from .five_tool_config import Settings, load_settings
from .five_tool_data import Dataset, boundary
from .five_tool_tools import REPORTS, RECEIPTS


@dataclass(frozen=True)
class AdapterSettings:
    root: Path
    configuration: Settings

    def require_token(self):
        token = self.configuration.adapter_token.get_secret_value()
        if (not 1 <= len(token) <= 4096 or any(not 33 <= ord(c) <= 126 for c in token)
                or token == self.configuration.api_key.get_secret_value()):
            raise ValueError("Require a distinct printable ASCII adapter token without whitespace.")

    def readiness(self):
        reasons = []
        try:
            self.configuration.require_inference()
        except ValueError:
            reasons.append(SafeError(code="PROVIDER_CONFIGURATION", message="Check app-local provider key, fixed model, exact consent and disabled tracing privately."))
        try:
            Dataset(self.root, self.configuration.guard)
            boundary(self.root, REPORTS, directory=True)
            boundary(self.root, RECEIPTS, directory=True)
        except (ValueError, OSError, UnicodeError):
            reasons.append(SafeError(code="FILESYSTEM_NOT_READY", message="Require ordinary fixed input and dedicated output directories with valid bounded fictional data."))
        return Readiness(ready=not reasons, reasons=reasons)


def load_adapter_settings(root: Path, *, environment=None):
    # absolute() retains reparse components for boundary validation; resolve() hides them.
    root = root.absolute()
    settings = AdapterSettings(root, load_settings(root, environment=environment))
    settings.require_token()
    return settings
