from __future__ import annotations

try:
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:
    from mcp.server.fastmcp import FastMCP as _Server

from mcp_server_saxo_openapi.commands import (
    cmd_get_endpoint,
    cmd_get_schema,
    cmd_get_workflow_guide,
    cmd_search_endpoints,
)
from mcp_server_saxo_openapi.index import SaxoDocIndex, resolve_spec_dir
from mcp_server_saxo_openapi.pitfalls import PITFALLS_MD
from mcp_server_saxo_openapi.realtime_market_data import REALTIME_MARKET_DATA_WORKFLOW

mcp = _Server("SaxoOpenAPIReference")
_index = SaxoDocIndex(resolve_spec_dir())


@mcp.resource("saxo://docs/pitfalls.md")
def get_pitfalls() -> str:
    """Returns the Saxo Bank OpenAPI pitfalls and workarounds guide for AI agents."""
    return PITFALLS_MD


@mcp.resource("saxo://docs/realtime-market-data-gate.md")
def get_realtime_market_data_gate() -> str:
    """One-page guide: Read-Only token vs real-time InfoPrices/Greeks (L1–L4 gate)."""
    return REALTIME_MARKET_DATA_WORKFLOW.strip()


@mcp.tool()
def search_saxo_endpoints(query: str) -> str:
    """Search Saxo OpenAPI endpoints by keyword.

    For infoprices/Greeks/capabilities queries, also read workflow realtime_market_data
    (Read-Only Live token is not sufficient for RT quotes).
    """
    return cmd_search_endpoints(_index, query)


@mcp.tool()
def get_saxo_endpoint_spec(method: str, path: str, depth: int = 0) -> str:
    """Get parameter specs and JSON samples for a Saxo endpoint.

    On infoprices, sessions/capabilities, or users/me, follow PITFALL HINTs and call
    get_saxo_workflow_guide(realtime_market_data) before assuming delayed/Greeks-null is a schema bug.
    """
    return cmd_get_endpoint(_index, method, path, depth)


@mcp.tool()
def get_saxo_schema_spec(schema_name: str, depth: int = 0) -> str:
    """Get nested schema parameters referenced from endpoint specs."""
    return cmd_get_schema(_index, schema_name, depth)


@mcp.tool()
def get_saxo_workflow_guide(use_case: str) -> str:
    """Workflow guidance for Saxo operations.

    Call realtime_market_data before first use of infoprices, Greeks, or session capabilities
  (Live Read-Only token alone does not enable RT quotes). Also: close_position, if_done_oco.
    """
    return cmd_get_workflow_guide(use_case)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
