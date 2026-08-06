"""Pitfalls survival guide for AI agents (MCP resource content)."""

PITFALLS_MD = """# Saxo Bank OpenAPI Pitfalls & Workarounds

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
*   **Cleanup residue**: `ClearForceOpen=True` market (`PositionClose.clear_force_open_market` / `SaxoClient.flatten_force_open`).
*   **Partial FO close**: after reducing size, the original `PositionId` may become stale (`OrderRelatedPositionIsClosed` / `PartiallyClosed`). Re-query with `SaxoClient.resolve_force_open_close_target` (follows `RelatedPositionId` / remaining FO on UIC). Do **not** reuse the pre-partial id. Intraday netting can also hide remainder — prefer FO×2 full-leg close for composition tests.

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
"""

CRITICAL_WARNING_HEADER = """================================================================================
⚠️ [CRITICAL WARNING] ⚠️
Saxo API has complex netting rules, hedging constraints, and dynamic order restrictions.
You MUST read the pitfall resource `saxo://docs/pitfalls.md` BEFORE writing any execution code.
================================================================================"""
