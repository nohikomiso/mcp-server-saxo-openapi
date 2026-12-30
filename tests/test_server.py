import unittest

from mcp_server_saxo_openapi.commands import cmd_get_schema, cmd_get_workflow_guide
from mcp_server_saxo_openapi.index import SaxoDocIndex, resolve_spec_dir
from mcp_server_saxo_openapi.pitfalls import PITFALLS_MD
from mcp_server_saxo_openapi.server import (
    get_pitfalls,
    get_realtime_market_data_gate,
    get_saxo_endpoint_spec,
    get_saxo_schema_spec,
    get_saxo_workflow_guide,
    search_saxo_endpoints,
)


class TestIndex(unittest.TestCase):
    def test_bundled_spec_dir_resolves(self) -> None:
        spec_dir = resolve_spec_dir()
        self.assertTrue(spec_dir.endswith("data/json") or spec_dir.endswith("spec/json"))

    def test_index_loads_endpoints(self) -> None:
        index = SaxoDocIndex()
        self.assertGreater(len(index.endpoints), 0)
        self.assertGreater(len(index.schemas), 0)


class TestTools(unittest.TestCase):
    def test_search_orders(self) -> None:
        result = search_saxo_endpoints("orders")
        self.assertIn("POST /trade/v2/orders", result)

    def test_get_endpoint_spec_samples_and_warning(self) -> None:
        result = get_saxo_endpoint_spec("POST", "/trade/v2/orders")
        self.assertIn("CRITICAL WARNING", result)
        self.assertIn("pitfalls.md", result)
        self.assertIn("Request Sample", result)
        self.assertIn("Response Sample", result)

    def test_get_endpoint_spec_openapi_prefix(self) -> None:
        result = get_saxo_endpoint_spec("POST", "/openapi/trade/v2/orders")
        self.assertNotIn("Error:", result)

    def test_get_schema_spec(self) -> None:
        index = SaxoDocIndex()
        sample_key = next(iter(index.schemas))
        result = get_saxo_schema_spec(sample_key)
        self.assertIn("Schema:", result)

    def test_workflow_guide_close_position(self) -> None:
        result = get_saxo_workflow_guide("close_position")
        self.assertIn("FIFO", result)
        self.assertIn("ForceOpen", result)
        self.assertIn("Orders", result)
        self.assertIn("PositionId", result)
        self.assertNotIn('OrderRelation: Must be set to "ClosePosition"', result)

    def test_pitfalls_resource(self) -> None:
        pitfalls = get_pitfalls()
        self.assertEqual(pitfalls, PITFALLS_MD)
        self.assertIn("Precheck", pitfalls)
        self.assertIn("1b. ForceOpen close", pitfalls)
        self.assertIn("nested", pitfalls.lower())
        self.assertIn("PartiallyClosed", pitfalls)
        self.assertIn("8. Rate Limits", pitfalls)
        self.assertIn("$skip", pitfalls)
        self.assertIn("9a. Read-Only token vs real-time market data", pitfalls)
        self.assertIn("9. `InfoPrices`", pitfalls)
        self.assertIn("10. WebSocket Streaming Pitfalls", pitfalls)
        self.assertIn("_resetsubscriptions", pitfalls)
        self.assertIn("11. Gateway Mismatch", pitfalls)

    def test_workflow_guide_if_done_oco_mentions_manual_order(self) -> None:
        result = get_saxo_workflow_guide("if_done_oco")
        self.assertIn("ManualOrder", result)
        self.assertIn("IfDoneOco", result)

    def test_workflow_guide_realtime_market_data(self) -> None:
        result = get_saxo_workflow_guide("realtime_market_data")
        self.assertIn("L1", result)
        self.assertIn("FullTradingAndChat", result)
        self.assertIn("Greeks: null", result)
        self.assertIn("Read-Only", result)
        self.assertIn("PATCH", result)
        self.assertIn("not order placement", result.lower())

    def test_realtime_market_data_resource(self) -> None:
        body = get_realtime_market_data_gate()
        self.assertIn("Four-layer gate", body)
        self.assertIn("FullTradingAndChat", body)

    def test_ens_and_infoprices_pitfall_hints(self) -> None:
        ens_res = get_saxo_endpoint_spec("GET", "/ens/v1/activities")
        self.assertIn("PITFALL HINT", ens_res)
        self.assertIn("$skip", ens_res)
        ip_res = get_saxo_endpoint_spec("GET", "/trade/v1/infoprices")
        self.assertIn("PITFALL HINT", ip_res)
        self.assertIn("pitfalls.md", ip_res)
        self.assertIn("realtime_market_data", ip_res)
        ip_list = get_saxo_endpoint_spec("GET", "/trade/v1/infoprices/list")
        self.assertIn("realtime_market_data", ip_list)
        cap_res = get_saxo_endpoint_spec("GET", "/root/v1/sessions/capabilities")
        self.assertIn("realtime_market_data", cap_res)

    def test_search_infoprices_onboarding_footer(self) -> None:
        result = search_saxo_endpoints("infoprices")
        self.assertIn("ONBOARDING", result)
        self.assertIn("realtime_market_data", result)


if __name__ == "__main__":
    unittest.main()
