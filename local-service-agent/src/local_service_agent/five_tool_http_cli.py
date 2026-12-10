"""Separate five-tool shared-v2 CLI; legacy HTTP entry remains unchanged."""
import argparse
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Five-tool Harbor shared HTTP v2 adapter.")
    parser.add_argument("--app-root", type=Path, default=Path.cwd())
    parser.add_argument("--port", type=int, default=7312)
    parser.add_argument("--check", action="store_true", help="Validate local readiness without inference or a listener.")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Invalid numeric-loopback port.")
    try:
        from .five_tool_http_config import load_adapter_settings
        from .five_tool_http import create_app
        settings = load_adapter_settings(args.app_root)
        if args.check:
            ready = settings.readiness().ready
            print("Local readiness: " + ("ready; provider availability unverified." if ready else "not ready; inspect local configuration and fixed filesystem privately."))
            return 0 if ready else 2
        import uvicorn
        app = create_app(settings)
        uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, reload=False,
                    access_log=False, log_config=None, log_level="critical", timeout_graceful_shutdown=10)
        return int(app.state.runs.shutdown_timed_out)
    except Exception:
        parser.exit(2, "Adapter startup failed; inspect app-local configuration and token privately.\n")


if __name__ == "__main__":
    raise SystemExit(main())
