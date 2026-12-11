"""Test-only response-file transport; no worker, provider, HTTP or native operation."""

import ast
import asyncio
from pathlib import Path

import pytest


@pytest.mark.parametrize("error", [PermissionError, FileNotFoundError])
def test_local_response_retry_reads_same_file_without_reissuing_operation(error):
    path = Path(__file__).with_name("v2_managed_path_fixture.py")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    function = next(node for node in tree.body
                    if isinstance(node, ast.AsyncFunctionDef) and node.name == "read_fixture_response")
    namespace = {"asyncio": asyncio}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)

    class Response:
        reads = 0

        def read_bytes(self):
            self.reads += 1
            if self.reads < 3:
                raise error("Disposable sharing seam.")
            return b"original response"

    async def run():
        response = Response()
        result = await asyncio.wait_for(namespace["read_fixture_response"](response), 0.2)
        assert result == b"original response" and response.reads == 3

    asyncio.run(run())
