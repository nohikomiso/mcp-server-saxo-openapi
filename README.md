# Saxo Bank OpenAPI MCP Server

A specialized [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server acting as a **reference manual and knowledge base** for the Saxo Bank OpenAPI.

**Version:** 0.3.7 · **Spec snapshot:** 2026-07-08

## Purpose

This server is **not an execution client**. It does NOT execute trades, place orders, or modify portfolios.

> **Read-Only token ≠ RT quotes:** A valid **Live Read-Only OAuth token** proves authentication and L1 app permissions only. Real-time `infoprices`, `Greeks`, and non-delayed `Quote` fields still require **L3** (OpenAPI market-data terms) and **L4** (session Primary / `TradeLevel: FullTradingAndChat` via capabilities PATCH — not an order). Before your first `infoprices` or `Greeks` integration, call **`get_saxo_workflow_guide(use_case="realtime_market_data")`** or read **`saxo://docs/realtime-market-data-gate.md`** and pitfalls **§9a**.

It helps AI agents generate Saxo Bank API code by combining:

1. **Rich endpoint specs** from crawled `spec/json` (nested parameters, request/response samples).
2. **Critical warnings** on dangerous endpoints (`/orders`, `/positions`).
3. **`saxo://docs/pitfalls.md`** — survival guide for Saxo-specific quirks.

## Tools

| Tool | Description |
|------|-------------|
| `search_saxo_endpoints(query)` | Discover endpoints by keyword. |
| `get_saxo_endpoint_spec(method, path, depth?)` | Parameters, samples, warnings. |
| `get_saxo_schema_spec(schema_name, depth?)` | Drill into nested schemas. |
| `get_saxo_workflow_guide(use_case)` | `realtime_market_data`, `close_position`, or `if_done_oco` workflows. |

## Resources

| URI | Description |
|-----|-------------|
| `saxo://docs/pitfalls.md` | Netting, ForceOpen close (§1b), StockOption (§1c), Stop/StopIfTraded, IsForceOpen, UIC, Precheck, ManualOrder (§6), OrderId shape (§7), Rate limits & ENS (§8), Read-Only vs RT MD (§9a), InfoPrices & MD gates (§9), WebSocket deltas (§10), Gateway/ChangeOrder (§11). |
| `saxo://docs/realtime-market-data-gate.md` | L1–L4 checklist, symptoms, FieldGroups, L4 session PATCH (no order). |

## Installation

### MCP (Cursor / Claude Desktop)

```json
{
  "mcpServers": {
    "saxo-openapi": {
      "command": "uvx",
      "args": ["mcp-server-saxo-openapi"]
    }
  }
}
```

### CLI fallback

```bash
uvx --from mcp-server-saxo-openapi saxo-doc-helper search-endpoints orders
uvx --from mcp-server-saxo-openapi saxo-doc-helper get-endpoint POST /trade/v2/orders --depth 1
```

## Recent changes (0.3.x)

- **0.3.7**: Added pitfalls **§9a** (Read-Only Live token vs real-time quotes), workflow **`realtime_market_data`**, resource `saxo://docs/realtime-market-data-gate.md`, and onboarding hints on infoprices / capabilities / `users/me` searches.
- **0.3.6**: Expanded `pitfalls.md` with HTTP 429 / ENS `$skip`-unsupported pagination & net-merge fill tracking (§8), `InfoPrices` payload variations & 4-layer Market Data gate (§9), WebSocket binary framing / delta `null` deletion / `_resetsubscriptions` (§10), Gateway 401 & `ChangeOrder` (§11), plus `PartiallyClosed` ghost `RelatedPositionId` (§1b), `ManualOrder` in `if_done_oco`, and `/ens/` / `/infoprices` / `/streaming` hints.
- **0.3.5**: Added `pitfalls.md` §6 (nested `Orders[]` require `ManualOrder`) and Python 3.11–3.13 exception syntax fix.
- **0.3.0**: Restored the rich `spec/json` index (82 endpoint/schema files) while keeping pitfalls and critical warnings.

See [CHANGELOG.md](https://github.com/nohikomiso/mcp-server-saxo-openapi/blob/main/CHANGELOG.md).

## Known limitations

- Warnings are advisory; agents may skip `pitfalls.md`.
- **OAuth token acquisition alone does not finish market-data setup** — L3 terms and L4 session upgrade may still be required for real-time `infoprices` and non-null `Greeks`.
- `response_parameters` trees are sparse in some crawled specs; `response_sample` JSON is more reliable.
- Pitfalls reflect practical experience; not a substitute for Saxo's official docs.

## License

MIT — see [LICENSE](https://github.com/nohikomiso/mcp-server-saxo-openapi/blob/main/LICENSE).
