# Changelog

## 0.3.7 — 2026-12-31

### Added

- `pitfalls.md` **§9a**: Read-Only Live token vs real-time InfoPrices/Greeks (L1–L4 gate summary; links to full §9).
- `get_saxo_workflow_guide` use case **`realtime_market_data`** (four-layer checklist, symptoms, FieldGroups, L4 session PATCH — not order placement, agent anti-patterns).
- MCP resource `saxo://docs/realtime-market-data-gate.md` (same workflow content for `FetchMcpResource`).
- PITFALL HINTS on `/infoprices`, `/prices`, `/sessions/capabilities`, `/users/me`; search onboarding footer for infoprices/Greeks/capabilities queries.

### Changed

- README / README.ja: “Read-Only token ≠ RT quotes” onboarding box and Known limitations (OAuth alone does not complete MD setup).
- Tool docstrings: call `realtime_market_data` before first infoprices/Greeks/capabilities work.

## 0.3.6 — 2026-12-05

### Added

- `pitfalls.md` §8: HTTP 429 rate-limit buckets (`X-RateLimit-*`, `SessionOrders` ~1 req/s, `AppDay` long-reset cap), ENS `GET /ens/v1/activities` `$skip` unsupported (time-slice bisection required), and net-merge `SourceOrderId` fill tracking (`FinalFill` via ENS).
- `pitfalls.md` §9: `InfoPrices` / `InfoPrice` response shape variations (list vs `Data[]` vs single `Quote` object) and the 4-layer Market Data delay / `NoAccess` gate (`MarketDataViaOpenApiTermsAccepted`, `TradeLevel=FullTradingAndChat`, Primary session steal by TraderGO, SIM `NoAccess` for non-FX REST quotes).
- `pitfalls.md` §10: WebSocket streaming pitfalls (binary framing, JSON delta `null` key deletion, `__meta_deleted` / sparse row removal, `_resetsubscriptions` recovery, `PUT /streaming/ws/authorize`, HTTP 409 on connect).
- `pitfalls.md` §11: Gateway environment mismatch (SIM vs Live HTTP 401), `OrderValueTooLarge` / `OnWrongSideOfMarket`, and `PATCH /trade/v2/orders` (`ChangeOrder`) required fields.
- `commands.py`: Added `ManualOrder` requirement to `if_done_oco` workflow guide and `POST /trade/v2/orders` tips, plus `pitfalls.md` reminders on `/ens/`, `/infoprices`, and `/streaming` lookups.

### Changed

- `pitfalls.md` §1b: Clarified `PartiallyClosed` ghost `RelatedPositionId` behavior and `strict_lineage=True` / `close_force_open_with_recovery` guidance (`allow_clear_force_open=False`, `allow_fifo_fallback=False` defaults); `flatten_force_open` / `ClearForceOpen` flattens the **entire UIC net** (including non-FO FIFO).
- `pitfalls.md` §7: Nested ForceOpen Limit/Stop may show `PositionId=null` on OpenOrders while still Working; cancel by nested `OrderId`; use `saxo_api_client.exceptions.extract_order_id_from_response`.

## 0.3.5 — 2026-08-07

### Added

- `pitfalls.md` §6: nested orders (TP/SL, OCO, IfDone) require `ManualOrder` on **all**
  items in `Orders[]`.

### Fixed

- `index.py`: `except` 句を Python 3.11–3.13 互換のタプル形式に修正（`uvx` smoke での SyntaxError を解消）。

## 0.3.4 — 2026-08-01

### Fixed

- MCP Python SDK v2 対応: `mcp.server.fastmcp.FastMCP` が削除されたため
  `mcp.server.mcpserver.MCPServer` に移行。`uvx mcp-server-saxo-openapi` が
  `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` で落ちる問題を修正。

### Changed

- 依存: `mcp>=2.0.0,<3.0.0`（v1 系は互換 import で開発時のみ許容）

## 0.3.3 — 2026-07-20

### Fixed

- `__version__` / `saxo-doc-helper --version` now report `0.3.3` (0.3.2 wheel shipped with
  stale `0.3.1` in `__init__.py` while package metadata was already 0.3.2).

### Note

- Prefer **0.3.3** on PyPI. Workflow/pitfalls content matches 0.3.2; only the CLI version
  string differed.

## 0.3.2 — 2026-07-20

### Changed

- `get_saxo_workflow_guide(close_position)`: ForceOpen close is **PositionId + nested
  Orders[]** (not `OrderRelation=ClosePosition` alone). Aligns with SIM evidence and
  `saxo-api-client` `PositionClose`.
- `pitfalls.md` §1 Hedging line points to §1b; §1b documents fake-flatten risk.

### Note

- Publish to PyPI and restart Cursor MCP / clear `uvx` cache so agents pick up this text.
  Prefer **0.3.3** if available (fixes CLI `--version` string).

## 0.3.1 — 2026-07-10

### Fixed

- **PyPI README links:** `CHANGELOG.md` and `LICENSE` now use absolute GitHub URLs (PyPI does not host relative link targets).

### Added

- `Changelog` entry in `[project.urls]` on PyPI.

## 0.3.0 — 2026-07-10

### Fixed (regression from 0.2.0)

- **Restore `spec/json` lookup engine** (`SaxoDocIndex`) instead of single `saxo_openapi.json`.
- Nested parameters, schema drill-down, and request/response samples are back.

### Added

- `get_saxo_schema_spec` and `get_saxo_workflow_guide` tools restored.
- `depth` parameter on endpoint and schema lookups.
- `saxo-doc-helper` CLI entry point restored.
- CRITICAL WARNING moved to **top** of endpoint output for `/orders` and `/positions`.

### Maintained from 0.2.0

- `saxo://docs/pitfalls.md` resource.
- FastMCP-based MCP server.

### Removed

- `saxo_openapi.json` as primary lookup data (no longer bundled in wheel).

## 0.2.0 — 2026-07-10

- FastMCP server with pitfalls and warnings.
- **Regression:** used shallow single-file OpenAPI lookup instead of `spec/json`.

## 0.1.1 — 2026-07-09

- Initial PyPI release: stdlib MCP, `saxo-doc-helper` CLI, crawled spec JSON.
