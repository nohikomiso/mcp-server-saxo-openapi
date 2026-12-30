"""Command implementations for Saxo OpenAPI spec lookup."""

from __future__ import annotations

import json
from typing import Any

from mcp_server_saxo_openapi.index import (
    SaxoDocIndex,
    normalize_method,
    normalize_path,
    normalize_schema_name,
)
from mcp_server_saxo_openapi.pitfalls import CRITICAL_WARNING_HEADER
from mcp_server_saxo_openapi.realtime_market_data import REALTIME_MARKET_DATA_WORKFLOW

_REALTIME_MD_ONBOARDING = (
    "Before coding against InfoPrices/Greeks or delayed quotes: "
    "get_saxo_workflow_guide(use_case=\"realtime_market_data\") or "
    "saxo://docs/realtime-market-data-gate.md; pitfalls §9a."
)

_SEARCH_ONBOARDING_TRIGGERS = frozenset(
    {"infoprices", "greeks", "capabilities", "sessions", "users/me"}
)


def _format_params(params: list, depth: int = 0, max_depth: int = 0) -> list[str]:
    lines: list[str] = []
    for param in params:
        indent = "  " * depth
        origin = f" ({param['origin']})" if param.get("origin") else ""
        line = f"{indent}- **{param['name']}** (`{param['type']}`){origin}: {param.get('description', '')}"
        lines.append(line)

        children = param.get("children", [])
        if children:
            link = param.get("link") or ""
            schema_key = normalize_schema_name(link.split("/schema-")[-1]) if "/schema-" in link else ""
            if depth < max_depth:
                lines.extend(_format_params(children, depth + 1, max_depth))
            else:
                hint = f" [Refer to Schema: {schema_key}]" if schema_key else ""
                lines.append(f"{indent}  * (Nested parameters collapsed.{hint})")
    return lines


def _render_json_sample(sample: Any, label: str) -> str:
    if sample is None:
        return ""
    body = json.dumps(sample, indent=2, ensure_ascii=False) if isinstance(sample, (dict, list)) else str(sample)
    return f"\n{label}:\n{body}"


def _needs_critical_warning(path: str) -> bool:
    path_lower = path.lower()
    return "/orders" in path_lower or "/positions" in path_lower


def _pitfall_hint(path: str) -> str | None:
    path_lower = path.lower()
    if "/ens/" in path_lower or "clientactivities" in path_lower:
        return (
            "ℹ️ [PITFALL HINT] ENS GetActivities does NOT support `$skip` (use time-window bisection) "
            "and enforces tight per-minute limits (`EnsActivitiesMinute`). "
            "Read `saxo://docs/pitfalls.md` §8 before writing polling/pagination code."
        )
    if "/infoprices" in path_lower or "/prices" in path_lower:
        return (
            "ℹ️ [PITFALL HINT] InfoPrices responses vary in shape (list vs `Data[]` vs bare `{Quote}`) "
            "and non-FX quotes may return `DelayedByMinutes: 15`, `Greeks: null`, or `NoAccess` without "
            "the 4-layer MD gate (Read-Only token alone is not enough). "
            "Read `saxo://docs/pitfalls.md` §9a–§9; run get_saxo_workflow_guide(use_case=\"realtime_market_data\") "
            "or `saxo://docs/realtime-market-data-gate.md`."
        )
    if "/sessions/capabilities" in path_lower:
        return (
            "ℹ️ [PITFALL HINT] Session capabilities control L4 (TradeLevel / Primary). "
            "PATCH TradeLevel to FullTradingAndChat is session upgrade, not order placement. "
            "Read pitfalls §9a; get_saxo_workflow_guide(use_case=\"realtime_market_data\")."
        )
    if "/users/me" in path_lower:
        return (
            "ℹ️ [PITFALL HINT] Check `MarketDataViaOpenApiTermsAccepted` (L3) before blaming infoprices delays. "
            "get_saxo_workflow_guide(use_case=\"realtime_market_data\"); pitfalls §9a."
        )
    if "/streaming" in path_lower or "subscriptions" in path_lower:
        return (
            "ℹ️ [PITFALL HINT] Saxo WebSocket frames are binary-packed, `null` keys in JSON deltas mean DELETE, "
            "and `_resetsubscriptions` requires REST snapshot re-subscription. "
            "Read `saxo://docs/pitfalls.md` §10."
        )
    return None


def cmd_search_endpoints(index: SaxoDocIndex, query: str) -> str:
    q = query.lower()
    results = [ep for ep in index.endpoints if q in ep["path"].lower() or q in ep["name"].lower() or q in ep["service"].lower() or q in ep["category"].lower()]
    if not results:
        return f"No endpoints found matching '{query}'."
    lines = [f"Found {len(results)} endpoint(s) matching '{query}':\n"]
    for ep in results:
        lines.append(f"  [{ep['service']}/{ep['category']}] {ep['method']} {ep['path']} -> {ep['name']}")
    if any(trigger in q for trigger in _SEARCH_ONBOARDING_TRIGGERS):
        lines.extend(["", f"ℹ️ [ONBOARDING] {_REALTIME_MD_ONBOARDING}"])
    return "\n".join(lines)


def cmd_get_endpoint(index: SaxoDocIndex, method: str, path: str, depth: int = 0) -> str:
    method = normalize_method(method)
    path = normalize_path(path)

    match = next(
        (ep for ep in index.endpoints if ep["method"] == method and ep["path"] == path),
        None,
    )

    if match is None:
        candidates = [ep for ep in index.endpoints if path.rstrip("s") in ep["path"] or path in ep["path"]]
        lines: list[str] = []
        hint = _pitfall_hint(path)
        if hint:
            lines.extend([hint, ""])
        lines.append(f'Error: Endpoint "{method} {path}" not found.')
        if candidates:
            lines.append("\nDid you mean one of these?")
            for candidate in candidates[:5]:
                lines.append(f"  - {candidate['method']} {candidate['path']}  ({candidate['name']})")
        return "\n".join(lines)

    out: list[str] = []
    if _needs_critical_warning(path):
        out.extend([CRITICAL_WARNING_HEADER, ""])
    else:
        hint = _pitfall_hint(path)
        if hint:
            out.extend([hint, ""])

    out.extend(
        [
            f"Name: {match['name']}",
            f"Path: {match['method']} {match['path']}",
            f"URL:  {match['url']}",
            "",
            "Request Parameters:",
        ]
    )
    param_lines = _format_params(match["parameters"], max_depth=depth)
    out.extend(param_lines if param_lines else ["  (no parameters)"])
    out.append("")
    out.append("Response Parameters:")
    response_param_lines = _format_params(match.get("response_parameters", []), max_depth=depth)
    out.extend(response_param_lines if response_param_lines else ["  (no response parameters)"])

    if "/orders" in path.lower() and method == "POST":
        out.append("\n" + "=" * 40)
        out.append("Saxo API Tips (Order Placement)")
        out.append("Depending on the 'OrderType', the required parameters change significantly:")
        out.append("- Market Order: 'OrderType'='Market', 'OrderPrice' is NOT used.")
        out.append("- Limit Order:  'OrderType'='Limit', 'OrderPrice' (Limit Price) is REQUIRED.")
        out.append("- Stop Order:   'OrderType'='Stop', 'TriggerPrice' is REQUIRED.")
        out.append("- If-Done OCO:  Nest child orders in the 'Orders' list with 'OrderRelation'='IfDone' or 'IfDoneOco'.")
        out.append("- ManualOrder:  Must be set explicitly (true/false) on parent AND every nested child in 'Orders[]'.")
        out.append("- IsForceOpen:  Omit on Stock/StockOption; for options use 'ToOpenClose' ('ToOpen'/'ToClose').")
        out.append("=" * 40)

    out.append(_render_json_sample(match["request_sample"], "Request Sample"))
    out.append(_render_json_sample(match["response_sample"], "Response Sample"))
    return "\n".join(out).strip()


def cmd_get_schema(index: SaxoDocIndex, schema_name: str, depth: int = 0) -> str:
    key = normalize_schema_name(schema_name)
    schema = index.schemas.get(key)
    if schema is None:
        candidates = [candidate for candidate in index.schemas if key in candidate or candidate in key]
        if candidates:
            key = candidates[0]
            schema = index.schemas[key]
        else:
            available = sorted(index.schemas.keys())[:10]
            return f'Error: Schema "{schema_name}" not found.\nAvailable schemas (first 10): {available}'

    param_lines = _format_params(schema["parameters"], max_depth=depth)
    out = [
        f"Schema: {schema['type_name']} (key: {key})",
        f"Description: {schema['description']}",
        "",
        "Parameters:",
    ]
    out.extend(param_lines if param_lines else ["  (no parameters)"])
    return "\n".join(out)


def cmd_get_workflow_guide(use_case: str) -> str:
    use_case = use_case.lower().strip()

    if use_case == "close_position":
        return (
            "Saxo Bank API Workflow: Close Position\n"
            'Saxo does not have a dedicated "/positions/close" endpoint. '
            "You must send a POST request to `/trade/v2/orders`.\n"
            "Choose the path by intent (FIFO netting vs ForceOpen / explicit leg close).\n\n"
            "A. FIFO / netting close (position NOT opened with IsForceOpen=True)\n"
            "Place a standard offsetting order (opposite BuySell, same Uic/Amount).\n"
            '- OrderRelation: "StandAlone" (typical standalone order)\n'
            "- No PositionId required; oldest open legs net first.\n"
            "- Prefer library: PositionClose.fifo_market / fifo_limit / fifo_stop "
            "(or SaxoClient.close_fifo_*).\n\n"
            "B. ForceOpen / hedge residue / explicit position close (CRITICAL)\n"
            "A standalone opposite Market/Limit/Stop does NOT close an IsForceOpen leg — "
            "it opens a new opposite position (fake flatten).\n"
            "Correct body shape (SIM-verified):\n"
            "- Top-level PositionId (from PositionsQuery item, not only PositionBase)\n"
            "- Nested Orders: [ { Uic, AssetType, Amount, BuySell, OrderType, ... } ]\n"
            "- Prefer library: PositionClose.force_open_market / force_open_limit / "
            "force_open_stop (or SaxoClient.close_force_open_*).\n"
            "- Partial FO close: if PositionId becomes stale (PartiallyClosed / ghost RelatedPositionId), "
            "use SaxoClient.resolve_force_open_close_target(..., strict_lineage=True) or "
            "SaxoClient.close_force_open_with_recovery(..., strict_lineage=True).\n"
            "- Cleanup residue: ClearForceOpen=True market "
            "(PositionClose.clear_force_open_market / SaxoClient.flatten_force_open) — "
            "WARNING: flattens the ENTIRE UIC net including non-FO FIFO legs.\n\n"
            "Note on OrderRelation=ClosePosition:\n"
            "Some docs mention OrderRelation=ClosePosition with PositionId. "
            "Do not rely on that alone for ForceOpen — use the nested Orders[] shape. "
            "OrderRelation=ClosePosition without the nested body may error or no-op.\n\n"
            "CRITICAL PITFALL: EndOfDayNetting (EOD) vs Intraday\n"
            "Some demo accounts default to EndOfDay netting.\n"
            "- EndOfDay: Closed positions may STILL APPEAR during the day (zombie positions).\n"
            "- Intraday: Closed positions disappear in real-time.\n"
            "Also read saxo://docs/pitfalls.md section 1b (ForceOpen close)."
        )
    if use_case == "if_done_oco":
        return (
            "Saxo Bank API Workflow: If-Done / OCO (Take Profit & Stop Loss)\n"
            "Construct a single nested structure and POST to `/trade/v2/orders`.\n\n"
            "Structure:\n"
            '- Main Order: OrderType="Limit", OrderRelation="StandAlone", ManualOrder=true|false\n'
            "  - Orders (child orders):\n"
            '    - Take Profit: OrderType="Limit", OrderRelation="IfDone", OrderPrice=<TP>, ManualOrder=true|false\n'
            '    - Stop Loss: OrderType="Stop" (or "StopIfTraded"), OrderRelation="IfDone", TriggerPrice=<SL>, ManualOrder=true|false\n\n'
            "Notes:\n"
            '- Group TP and SL as OCO with OrderRelation="IfDoneOco".\n'
            '- CRITICAL (§6): Every nested child order inside Orders[] MUST explicitly set "ManualOrder": true (or false) matching the parent, or Saxo returns 400 Bad Request.\n'
            "- Omit IsForceOpen on Stock / StockOption; check SupportedOrderTypes for Stop vs StopIfTraded."
        )
    if use_case == "realtime_market_data":
        return REALTIME_MARKET_DATA_WORKFLOW.strip()
    return (
        f"Unknown use case '{use_case}'. Available: "
        "'close_position', 'if_done_oco', 'realtime_market_data'."
    )
