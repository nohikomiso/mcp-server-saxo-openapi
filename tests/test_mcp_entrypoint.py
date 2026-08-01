"""MCP server entrypoint smoke tests (import + stdio)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest


class TestMcpEntrypoint(unittest.TestCase):
    def test_server_module_imports(self) -> None:
        from mcp_server_saxo_openapi.server import main

        self.assertTrue(callable(main))

    def test_stdio_initialize_and_tools_list(self) -> None:
        payload = "\n".join(
            [
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "smoke", "version": "0"},
                        },
                    }
                ),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            ]
        )
        proc = subprocess.run(
            [sys.executable, "-m", "mcp_server_saxo_openapi.server"],
            input=payload,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}",
        )
        combined = proc.stdout + proc.stderr
        self.assertIn("search_saxo_endpoints", combined)
        self.assertIn("get_saxo_endpoint_spec", combined)
        self.assertIn("get_saxo_schema_spec", combined)
        self.assertIn("get_saxo_workflow_guide", combined)


if __name__ == "__main__":
    unittest.main()
