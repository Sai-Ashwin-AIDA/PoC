# Native counter example (source-only B2)

Two ephemeral tools run in a real LangGraph with in-memory native checkpoints.
The model is explicitly injected; no provider, token, URL or service is configured.
Shared SecMate code does not import this package or recognize its tool names.

This is not an installed/deployed adapter. Offline composition uses the reviewed
producer source tree and existing isolated Python 3.12 dependencies. A future
reviewed v2 SDK artifact/installation is separately gated. No branch operations
are exposed merely because a graph has checkpoints; Tree remains blocked.
