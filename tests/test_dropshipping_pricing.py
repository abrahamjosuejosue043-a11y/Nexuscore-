import unittest
from decimal import Decimal
from dropshipping.pricing import calculate_prices, convert_cost_to_brl, PricingError\nfrom dropshipping.nuvemshop import create_product, NuvemshopError

class PricingTests(unittest.TestCase):
    def setUp(self):
        self.store = {
            "margin_rate": 0.45,
            "pix_discount_rate": 0.05,
            "minimum_price": 19.90,
            "rounding": {"enabled": True, "mode": "ending_90"},
            "exchange_rates": {"BRL": 1, "R$": 1, "USD": 5.0},
            "supplier_shipping_brl": 0,
        }

    def test_pix_keeps_markup_above_cost(self):
        result = calculate_prices(Decimal("100"), self.store)
        self.assertGreaterEqual(Decimal(str(result["pix_price"])), Decimal("145.00"))
        self.assertEqual(result["retail_price"], 152.90)

    def test_zero_cost_is_rejected(self):
        with self.assertRaises(PricingError):
            calculate_prices(0, self.store)

    def test_unknown_currency_is_rejected(self):
        with self.assertRaises(PricingError):
            convert_cost_to_brl(10, "JPY", self.store)

    def test_nuvemshop_create_blocks_zero_cost_before_api_call(self):\n        with self.assertRaises(NuvemshopError):\n            create_product({}, {"cost_price": 0, "title": "Teste"}, 0, 0)\n\n    def test_usd_conversion_and_shipping(self):
        landed = convert_cost_to_brl(10, "USD", self.store, 2, "USD")
        self.assertEqual(landed, Decimal("60.0"))

if __name__ == "__main__":
    unittest.main()
