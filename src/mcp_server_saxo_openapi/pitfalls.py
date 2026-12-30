"""Pitfalls survival guide for AI agents (MCP resource content)."""

from mcp_server_saxo_openapi.realtime_market_data import PITFALL_SECTION_9A

_PITFALLS_BEFORE_9A = """# Saxo Bank OpenAPI Pitfalls & Workarounds

> **IMPORTANT:** This document describes critical behaviors and limitations of the Saxo Bank OpenAPI that are NOT officially documented or are easily misunderstood. AI Agents MUST read and follow these rules before writing any execution code.

## 1. Account Netting Modes (PositionNettingMode)
Before sending any orders, know the account's netting context. Prefer `SaxoClient.summarize_client_netting()` (wraps `GET /port/v1/clients/me`) and log `notes`.

**Account settings are context only** (omit-time defaults, EOD visibility). They do **not** choose which close API to call. Routing uses position `IsForceOpen` / AssetType / intent — see §1b (FO) and §1c (Options). Never auto-switch `close_fifo_*` vs `close_force_open_*` from `PositionNettingMode` alone.

*   **`Netting` (FIFO)**: Real-time netting. Sending an opposing order (e.g., selling an existing long position) will immediately close the position **only if that position was NOT opened with IsForceOpen=True**.
*   **`NettingDisabled` (Hedging)**: Hedging mode. Sending an opposing order will CREATE A NEW POSITION in the opposite direction. To close a specific ForceOpen / hedge leg, see **§1b** (`PositionId` + nested `Orders[]`). Do not rely on `OrderRelation=ClosePosition` alone.
*   **`EndOfDay` (EOD)**: End-of-day netting. If you send a closing order, the realized profit/loss is calculated immediately upon execution, BUT the position will remain visible in `GET /port/v1/positions/me` until the end-of-day batch process. Do NOT attempt to close it again (double execution). Your code must tolerate "zombie positions" during the day.
*   **`ForceOpenDefaultValue`**: GUI / omit default. Explicit `is_force_open=` on `SaxoClient.open_*` wins over this flag.

## 1b. ForceOpen close (CRITICAL — fake flatten)
Positions opened with `IsForceOpen=True` (or hedge residue) are **NOT** closed by a standalone opposite `Market` / `Limit` / `Stop` order. That opposite order opens a new short/long (fake flat / hedge).

*   **Correct close body**: top-level `PositionId` + nested `Orders: [{ OrderType, ... }]` (library: `PositionClose.force_open_market` / `force_open_limit` / `force_open_stop`, or `SaxoClient.close_force_open_*`).
*   **Wrong**: master-level `PositionId` alone, or `OrderRelation=ClosePosition` without the nested shape (API error / no-op depending on path).
*   **PositionId location**: on the **top-level** PositionsQuery item (not only inside `PositionBase`). Use `SaxoClient.iter_open_positions`.
*   **New positions**: use `PositionOpen.*` with mandatory `is_force_open`. Never reuse close builders to open.
*   **Cleanup residue**: `ClearForceOpen=True` market (`PositionClose.clear_force_open_market` / `SaxoClient.flatten_force_open`) flattens the **entire UIC net**, including non-ForceOpen FIFO legs. One-shot probes must close **only the PositionId they opened**. Evidence: Japan demo 2026-09-01 FX RTP cleanup also closed an unrelated USDJPY FIFO 1000.
*   **Partial FO close & `PartiallyClosed` ghost `RelatedPositionId`**: after reducing size, the original `PositionId` may become stale (`OrderRelatedPositionIsClosed` / `PartiallyClosed` / `CanBeClosed=false`), and on some SIM/demo accounts `RelatedPositionId` points to a non-existent id (404/400) while residual `Amount` remains on the parent row.
    Re-query with `SaxoClient.resolve_force_open_close_target(..., strict_lineage=True)` (or `SaxoClient.close_force_open_with_recovery(..., strict_lineage=True)` with `allow_clear_force_open=False` / `allow_fifo_fallback=False` defaults).
    Do **not** reuse the pre-partial id, and do **not** blindly fall back to an unrelated ForceOpen leg on the same UIC. Intraday netting can also hide remainder — prefer FO×2 full-leg close for composition tests.

## 1c. StockOption / index options (CRITICAL — wrong facade)
Options require `ToOpenClose` (`ToOpen` / `ToClose`). They do **not** use `IsForceOpen` or `SaxoClient.open_*` / `close_force_open_*`.

*   **Correct**: `OptionTrader.buy_option` / `sell_option` / `close_option_position` with `to_open_close=`.
*   **Wrong**: `SaxoClient.open_market(..., asset_type="StockOption")` — library raises `ValueError`; raw API rejects or mis-routes without `ToOpenClose`.
*   `IsForceOpen` must be omitted for Stock / StockOption (see §3).

## 2. Order Type Restrictions (`Stop` vs `StopIfTraded`)
Some instruments do not support standard `"Stop"` orders.
*   **Workaround**: You must query `GET /ref/v1/instruments/details` and check `SupportedOrderTypes`. If `"Stop"` is not listed, you must dynamically fallback to `"StopIfTraded"`.

## 3. Stock & StockOption Specific Parameters (`IsForceOpen`)
Including the `IsForceOpen` parameter in orders for `Stock` or `StockOption` instruments will result in an API error.
*   **Workaround**: Ensure `IsForceOpen` is completely removed from the request payload for these asset classes. For options, use `ToOpenClose` instead (see §1c).

## 4. UIC Resolution (Duplicate Listings)
When searching for instruments by keyword (e.g., "AAPL"), the API will return multiple listings across different exchanges.
*   **Workaround**: Filter the search results using `Identifier == PrimaryListing` to find the main ("true") instrument Uic and avoid duplicates.

## 4b. UIC + AssetType must match (TradingSchedule / Details 404)
Saxo reference endpoints are keyed by **both** `Uic` and `AssetType`
(e.g. `GET /ref/v1/instruments/tradingschedule/{Uic}/{AssetType}`).
The same numeric UIC is **not** reusable across asset classes.

*   **Symptom**: HTTP **404** on TradingSchedule / InstrumentDetails when the pair is wrong
    (example: lane default UIC `30424` is `CfdOnStock` / 00700; overriding only
    `--asset-type CfdOnIndex` without `--uic` → 404. ESU6 index CFD is UIC `4913`).
*   **Workaround**:
    1. Take `Uic` + `AssetType` from the same PositionsQuery / InstrumentDetails row.
    2. Never change `AssetType` while keeping an unrelated default UIC.
    3. Prefer `SaxoClient.get_trading_availability` (schedule with Quote/Details fallback)
       and `lane_mutate`’s `pick_cfd_uic` (open position of the same AssetType).

## 5. Mandatory Precheck
When operating in unverified environments or with new asset classes, your code MUST call `POST /trade/v2/orders/precheck` before sending the actual `POST /trade/v2/orders`. This validates the order parameters safely without execution.

## 6. Nested Orders (TP/SL, OCO, IfDone) require ManualOrder on ALL items
When sending parent/child orders via `Orders: [...]`, EVERY nested child order item MUST explicitly include `"ManualOrder": true` (or `false`) matching the parent order. Omitting `"ManualOrder"` on any child order causes an API error (`400 Bad Request: "The current platform requires ManualOrder to be specified as true or false on all orders"`).

## 7. Place response `OrderId` shape (OMS-L1 correlation)
`POST /trade/v2/orders` responses are **not uniform**. `SaxoClient` hides the request body but **not** the response keys — read raw JSON before assuming ENS can correlate.

*   **Standalone Market / Limit**: often top-level `"OrderId"` (e.g. `{"OrderId": "5039614463", "ExternalReference": "..."}`).
*   **`PositionClose.force_open_market`** (nested close): may return **only** `{"Orders": [{"OrderId": "...", "ExternalReference": "lean-..."}]}` with **no** top-level `OrderId`. The FO leg may already be flat synchronously; without nested `OrderId`, OMS-L1 times out waiting for ENS.
*   **Workaround**: parse top-level `OrderId` **or** first nested `Orders[].OrderId`. Library callers: `saxo_api_client.exceptions.extract_order_id_from_response` (verified on SIM nested `PositionClose`).
*   **Cancel**: broker cancel returns immediately; do not wait on ENS for the Cancel intent itself. Original working limit may still need ENS/feed for terminal `Cancelled`.
*   **ENS `FinalFill` latency**: SIM ~5s typical; align ENS order fill lookup throttle with this (default 5s).
*   **OpenOrders `PositionId` may be null** on nested ForceOpen Limit/Stop even while the order is Working and Cancel by nested `OrderId` succeeds. Do not treat null `PositionId` as “standalone / not attached” (verified on SIM nested Limit/Stop working orders).

## 8. Rate Limits (`X-RateLimit-*`) & ENS Pagination (`$skip` Unsupported)
Saxo returns per-dimension rate-limit headers on every response: `X-RateLimit-{Dimension}-Remaining` and `X-RateLimit-{Dimension}-Reset` (seconds).

*   **Order rate limit (`SessionOrders` / 409 / 429)**: Order placement (`POST /trade/v2/orders`) is strictly throttled (~1 req/s). Space order calls or use a scheduler.
*   **`AppDay` long-reset trap**: When `AppDay` hits 429, `X-RateLimit-AppDay-Reset` may be several hours (`> 300s`). Never blindly `sleep(reset)` for `AppDay` in a synchronous loop — cap per-retry wait (e.g. 60s) or abort.
*   **ENS `GET /ens/v1/activities` does NOT support `$skip`**: Paginating with `$skip` fails or returns duplicates. When results hit `$top` (e.g. 1000), bisect the `[FromDateTime, ToDateTime]` time window recursively (`SaxoClient.get_order_activities_range`).
*   **Do NOT poll ENS for parked/working orders**: Polling `GET /ens/v1/activities` on every loop tick for resting Limit/Stop orders exhausts `EnsActivitiesMinute` (60/min) and triggers HTTP 429. Query ENS only for **in-flight** orders at `<= 1 req/s`, and use a short local cooldown (e.g. 60s) with `retry_on_rate_limit=False` on hot-path polling.
*   **Net-merge fill tracking (`Intraday` + `FifoRealTime`)**: When multiple orders on the same UIC net-merge into a single position row, `PositionsQuery`'s `PositionBase.SourceOrderId` / `ExternalReference` may **not** update on subsequent fills. Correlate fills via Portfolio Orders WS or `GET /ens/v1/activities?Activities=Orders&SourceOrderId=...` (`FinalFill`).

"""

_PITFALLS_FROM_9 = """## 9. `InfoPrices` Response Shape & Market Data Delay / `NoAccess` Gate
*   **Non-uniform `InfoPrices` / `InfoPrice` payload**: Depending on environment and parameters (e.g. Live single-instrument vs SIM multi-Uic), responses may be a JSON `list`, `{"Data": [...]}`, or a bare single object `{"Quote": {...}}` with **no** `Data` wrapper. Always normalize (e.g. `normalize_infoprice_rows` / `SaxoClient.iter_price_quotes`).
*   **4-layer Market Data gate (`DelayedByMinutes: 15` / `NoAccess`)**: Even with a paid exchange data subscription on a Live account, `infoprices` and price streams stay delayed unless ALL four layers hold:
    1. Developer App has read access (ReadOnly app can GET quotes; trading requires Trade permission).
    2. Account holds the market data subscription.
    3. `GET /port/v1/users/me` → `MarketDataViaOpenApiTermsAccepted` is `true` (**cannot** be patched via API — must be accepted in TraderGO UI under Account → OpenAPI data access).
    4. Session is Primary (`OAPI.OP.TakeTradeSession`) and `PATCH /root/v1/sessions/capabilities` sets `TradeLevel: "FullTradingAndChat"`. Note: opening TraderGO in a browser steals the Primary session and downgrades the API session back to delayed.
*   **SIM environment quote coverage**: On SIM (e.g. Japan demo), `FxSpot` quotes are real-time (`DelayedByMinutes: 0`, `PriceTypeBid/Ask: "Tradable"`), while US stocks/CFDs/options often return `PriceTypeBid/Ask: "NoAccess"` (not even 15-min delayed). However, open option position **Greeks** still update via Portfolio WebSocket (`FieldGroups=Greeks`).
*   **Read-Only Live token**: HTTP 200 bid/ask does not prove real-time or Greeks — see **§9a** and `get_saxo_workflow_guide(use_case="realtime_market_data")`. TraderGO stealing Primary: see §9a (layer 4 checklist).

## 10. WebSocket Streaming Pitfalls (`/oapi/streaming/ws/connect`)
*   **Binary framing**: Saxo WS frames are binary packets: `msgId` (uint64 LE) + 2B reserved + `refidLen` (uint8) + `refid` (UTF-8) + `payloadFmt` (uint8, `0`=JSON) + `payloadSize` (int32 LE) + `payload`. Multiple messages may be packed in one WS frame — loop until buffer exhausted (`saxo_api_client.contrib.ws.decode_ws_msg`).
*   **JSON delta `null` means DELETE key**: Portfolio/Balances WS updates are partial JSON patches. A key with value `null` means **delete that key from the cached state**, NOT set to `None` (`deep_merge_saxo_delta`).
*   **List deletion signals**: On `Positions` / `Orders` subscriptions, removals arrive as `{"__meta_deleted": true}`, sparse `{"PositionId": "..."}` (no `PositionBase`), `PositionBase.Status == "Closed"`, `Amount == 0`, or terminal order `Status` (`Filled`, `Cancelled`, `Expired`, `Rejected`). See `ProjectedBook`.
*   **`_resetsubscriptions` control message**: Sent on token re-auth or backend reset (may list specific `TargetReferenceIds` or apply globally). On receipt, re-create subscriptions via REST to obtain fresh snapshots and clear stale local projection state.
*   **Token refresh without disconnecting**: Call `PUT /streaming/ws/authorize?contextId=...` with the new bearer token before expiry. If `websockets.connect` returns **HTTP 409 Conflict** (context transition / duplicate connection), wait a few seconds and retry.

## 11. Gateway Mismatch (401), Order Errors & `PATCH /trade/v2/orders`
*   **SIM vs Live gateway 401**: Sending a Live token to `gateway.saxobank.com/sim/openapi/` (or vice versa) returns HTTP 401. Check token `base_uri` / environment explicitly (`SaxoClient(access_token=..., environment="live")` or `SaxoClient.from_token_file(...)`).
*   **`OrderValueTooLarge`**: Large single market/net orders may be rejected with `OrderValueTooLarge`; split into smaller chunks spaced by `SessionOrders` rate limits.
*   **`OnWrongSideOfMarket`**: `Limit` / `Stop` orders priced on the invalid side of current Bid/Ask (or equal to market) are rejected.
*   **Modifying orders (`PATCH /trade/v2/orders`)**: Must include `AccountKey`, `OrderId`, `OrderPrice`, positive `Amount`, `AssetType`, `OrderType`, `OrderDuration` (`{"DurationType": ...}`), and `ManualOrder` (`true`/`false`).
"""

PITFALLS_MD = _PITFALLS_BEFORE_9A + PITFALL_SECTION_9A + "\n" + _PITFALLS_FROM_9

CRITICAL_WARNING_HEADER = """================================================================================
⚠️ [CRITICAL WARNING] ⚠️
Saxo API has complex netting rules, hedging constraints, and dynamic order restrictions.
You MUST read the pitfall resource `saxo://docs/pitfalls.md` BEFORE writing any execution code.
================================================================================"""
