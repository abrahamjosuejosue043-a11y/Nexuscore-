import unittest
from decimal import Decimal
from unittest.mock import patch

from dropshipping.pricing import PricingError, calculate_prices, convert_cost_to_brl
from dropshipping.nuvemshop import update_product_prices_stock


class DropshippingOS03Tests(unittest.TestCase):
    def setUp(self):
        self.store = {
            "margin_rate": 0.45,
            "pix_discount_rate": 0.05,
            "minimum_price": 19.90,
            "rounding": {"enabled": True, "mode": "ending_90"},
            "exchange_rates": {"BRL": 1, "R$": 1, "USD": 5},
            "supplier_shipping_brl": 0,
        }

    def test_cost_none_zero_and_negative_are_blocked(self):
        for cost in (None, 0, -1):
            with self.subTest(cost=cost), self.assertRaises(PricingError):
                convert_cost_to_brl(cost, "BRL", self.store)

    def test_unknown_currency_is_blocked(self):
        with self.assertRaises(PricingError):
            convert_cost_to_brl(10, "JPY", self.store)

    def test_pix_discount_and_ending_90_preserve_45_percent_markup(self):
        result = calculate_prices(Decimal("100"), self.store)
        self.assertEqual(Decimal(str(result["retail_price"])), Decimal("152.90"))
        self.assertGreaterEqual(Decimal(str(result["pix_price"])), Decimal("145.00"))
        self.assertGreaterEqual(Decimal(str(result["markup_preserved_after_pix"])), Decimal("0.45"))

    def test_update_payload_does_not_overwrite_title_or_description(self):
        class DummyClient:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        with patch("dropshipping.nuvemshop.get_product_variants",
                   return_value=[{"id": 321}]), \
             patch("dropshipping.nuvemshop._client", return_value=DummyClient()), \
             patch("dropshipping.nuvemshop._request", return_value={"ok": True}) as request:
            update_product_prices_stock({"nuvemshop_store_id": "123", "nuvemshop_token": "hidden"},
                                        "987", 29.90, 4)
        payload = request.call_args.kwargs["json"]
        self.assertEqual(payload, {"price": "29.90", "stock": 4})
        self.assertNotIn("name", payload)
        self.assertNotIn("description", payload)


if __name__ == "__main__":
    unittest.main()
