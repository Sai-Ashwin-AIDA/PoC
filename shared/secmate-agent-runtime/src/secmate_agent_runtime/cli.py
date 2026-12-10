"""Operator-selected local configuration only. Never used by SecMate consumers."""
import argparse
import os
from pathlib import Path
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description="Run a locally configured connected LangChain text agent.")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--port", type=int, default=7313)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Invalid loopback port.")
    from .contracts import Metadata
    from .runtime import create_app, parse_json
    from .langchain import local_factory
    import uvicorn
    try:
        config = parse_json(args.config.read_bytes())
        metadata = Metadata.model_validate({**config["metadata"], "adapter_instance_id": str(uuid4())})
        token = os.environ[config.get("token_variable", "SECMATE_AGENT_ADAPTER_TOKEN")]
        app = create_app(token=token, metadata=metadata, runner_factory=local_factory(config, metadata))
        uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, reload=False,
                    access_log=False, log_config=None, log_level="critical", timeout_graceful_shutdown=10)
        return int(app.state.runs.shutdown_timed_out)
    except (ValueError, KeyError, OSError, ImportError):
        parser.exit(2, "Adapter startup failed; inspect local configuration and token variable privately.\n")
