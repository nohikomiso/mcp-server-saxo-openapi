"""Real-time market data gate content (workflow + pitfalls §9a). Single source for MCP tools/resources."""

WORKFLOW_ONE_LINER = 'get_saxo_workflow_guide(use_case="realtime_market_data")'

PITFALL_SECTION_9A = """## 9a. Read-Only token vs real-time market data
Many agents obtain a **Live Read-Only OAuth token** (Developer App: ReadOnly — GET quotes OK, POST orders NOT allowed) and assume `GET /trade/v1/infoprices` returns **real-time** bids/asks and **Greeks**.

**Critical misconception:**

> A valid **Live Read-Only access token** satisfies authentication and **L1**, but **does not by itself enable real-time InfoPrices or Greeks**. You must still verify **L3** and **upgrade L4** before concluding the API “cannot” return Greeks.

`infoprices` may return HTTP 200 with bid/ask while the session is below L4:
- `Quote.DelayedByMinutes: 15`
- `Quote.PriceTypeBid/Ask: OldIndicative` (or similar)
- `Greeks: null` even when `FieldGroups` includes `Greeks`

| Layer | What | Typical check |
|-------|------|----------------|
| **L1** | Developer App permissions | ReadOnly app → **GET quotes OK**, **POST orders NOT allowed** (this is NOT “delayed-only”) |
| **L2** | Account exchange MD subscriptions | Saxo Trader contracts (US options, etc.) |
| **L3** | OpenAPI market data terms | `GET /port/v1/users/me` → `MarketDataViaOpenApiTermsAccepted` must be `true` (cannot PATCH via API; TraderGO UI) |
| **L4** | API session / Primary | `GET /root/v1/sessions/capabilities` → `TradeLevel: FullTradingAndChat`, `DataLevel: Premium` (Live); may require `PATCH` capabilities — **not an order** |

| Observation | Likely cause | Next step |
|-------------|--------------|-----------|
| `Greeks: null`, bids/asks present | L4 missing or TraderGO stole Primary | `GET sessions/capabilities`; upgrade TradeLevel; close TraderGO tab |
| `DelayedByMinutes: 15`, `OldIndicative` | Same as above | After L4: expect `0` on options (account-dependent) |
| `PriceTypeBid: NoAccess` | L2 and/or SIM limitation | See SIM vs Live matrices; do not confuse with L4-only issues |
| Terms `false` | L3 | TraderGO: Account → OpenAPI data access |
| Greeks OK on options, underlying spot still 15m | Product/exchange policy on underlying | Separate from option-leg RT |

**Before** changing `FieldGroups` or blaming the schema, run the full checklist: `get_saxo_workflow_guide(use_case="realtime_market_data")` or resource `saxo://docs/realtime-market-data-gate.md`. Details also in **§9** below.
"""

REALTIME_MARKET_DATA_WORKFLOW = """Saxo Bank API Workflow: Real-time market data (InfoPrices, Greeks, streams)
Reference-only — this MCP server does NOT call Saxo APIs. Run these steps in your client app.

## Why Read-Only token is not enough
A valid **Live Read-Only access token** satisfies authentication and **L1**, but **does not by itself enable real-time InfoPrices or Greeks**.

`GET /trade/v1/infoprices` can return HTTP 200 with bid/ask while:
- `Quote.DelayedByMinutes: 15`
- `Quote.PriceTypeBid/Ask: OldIndicative`
- `Greeks: null` (even when `FieldGroups` includes `Greeks`)

Do **not** treat “Greeks missing” as a FieldGroups bug until **L3** and **L4** are verified. On the same UIC, after L4 upgrade, the **same FieldGroups** can return Delta (consumer-app verified).

## Four-layer gate (do not conflate layers)

| Layer | What | Typical check |
|-------|------|----------------|
| **L1** | Developer App permissions | ReadOnly app → **GET quotes OK**, **POST orders NOT allowed** (this is NOT “delayed-only”) |
| **L2** | Account exchange MD subscriptions | Saxo Trader contracts (US options, etc.) |
| **L3** | OpenAPI market data terms | `GET /port/v1/users/me` → `MarketDataViaOpenApiTermsAccepted` must be `true` (cannot PATCH via API; TraderGO: Account → Other → OpenAPI data access) |
| **L4** | API session / Primary | `GET /root/v1/sessions/capabilities` → `TradeLevel: FullTradingAndChat`, `DataLevel: Premium` (Live); may require `PATCH` — **not an order** |

Even with paid L2 on Live, quotes stay delayed until L3 **and** L4 hold. See also `saxo://docs/pitfalls.md` §9a and §9.

## Symptoms → diagnosis

| Observation | Likely cause | Next step |
|-------------|--------------|-----------|
| `Greeks: null`, bids/asks present | L4 missing or TraderGO stole Primary | `GET /root/v1/sessions/capabilities`; PATCH TradeLevel; close TraderGO tab |
| `DelayedByMinutes: 15`, `OldIndicative` | Same as above | After L4: expect `0` on options (account-dependent) |
| `PriceTypeBid: NoAccess` | L2 and/or SIM limitation | SIM often has no REST quotes for non-FX; not the same as L4-only |
| Terms `false` | L3 | Accept terms in TraderGO UI |
| Greeks OK on options, SPY spot still 15m | Underlying product/exchange policy | Document separately from option-leg RT |

## Recommended FieldGroups (options delta)
Use on `GET /trade/v1/infoprices` or `/list`:

  Quote,Greeks,PriceInfoDetails,InstrumentPriceDetails,DisplayAndFormat

- Prefer `Greeks.Delta` or `Greeks.InstrumentDelta` when the `Greeks` object is non-null.
- If `Greeks` is `null`, check **L4** before changing FieldGroups.

## L4 upgrade (session PATCH — not order placement)
1. `GET /root/v1/sessions/capabilities` — record `TradeLevel`, `DataLevel`.
2. On **Live**, if `TradeLevel` ≠ `FullTradingAndChat`, `PATCH /root/v1/sessions/capabilities` with `TradeLevel: FullTradingAndChat` (see `saxo_api_client` / Saxo official samples; optional `DataLevel` per your app).
3. Re-probe `GET /trade/v1/infoprices` or `/list` on a liquid option UIC.
4. **TraderGO in a browser** can steal Primary and downgrade the API session → delayed quotes and `Greeks: null` again.

## What agents must NOT do
- Do **not** tell the user to use the **web options chain as the primary fix** when `Greeks: null` — run the **L4 checklist** first.
- Do **not** implement per-leg infoprices loops in chat; consumer apps should batch via `/list` per their own CLI rules.

## References
- Saxo FAQ: https://openapi.help.saxo/hc/en-us/articles/4416934340625-Why-are-quotes-still-delayed-after-I-subscribe-to-market-data
- Official samples (repo path examples): `openapi-samples-js/websockets/realtime-quotes`, `openapi-samples-js/websockets/primary-monitoring`
- Pitfalls: `saxo://docs/pitfalls.md` §9a, §9
"""