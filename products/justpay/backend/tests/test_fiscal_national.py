import unittest

from fiscal_national import identify_fiscal_qr, extract_items_from_html, is_valid_access_key, is_official_fiscal_host, extract_visible_text
from main import _receipt_match_score


class NationalFiscalParserTests(unittest.TestCase):
    def test_identifies_sp_nfce_from_qr_parameter(self):
        url = "https://www.nfce.fazenda.sp.gov.br/NFCeConsultaPublica/Paginas/ConsultaQRCode.aspx?p=35261205955701000440656680000111991000221638|2|1|1|3f0a1c1988f36eaeda514f3ca1e2838747411a7f"
        result = identify_fiscal_qr(url)
        self.assertEqual(result["access_key"], "35261205955701000440656680000111991000221638")
        self.assertEqual(result["uf"], "SP")
        self.assertEqual(result["model"], "65")
        self.assertEqual(result["document_type"], "NFC-e")

    def test_access_key_check_digit(self):
        valid = "35261205955701000440656680000111991000221638"
        self.assertTrue(is_valid_access_key(valid))
        self.assertFalse(is_valid_access_key(valid[:-1] + "9"))

    def test_accepts_official_state_portal_host_patterns(self):
        self.assertTrue(is_official_fiscal_host("www.nfce.fazenda.sp.gov.br"))
        self.assertTrue(is_official_fiscal_host("www.sefaz.rs.gov.br"))
        self.assertFalse(is_official_fiscal_host("example.com"))
        self.assertFalse(is_official_fiscal_host("localhost"))

    def test_identifies_sat_model_59(self):
        key = "35261205955701000440590000000000000000000000"
        result = identify_fiscal_qr("https://example.invalid/?chNFe=" + key)
        self.assertEqual(result["model"], "59")
        self.assertEqual(result["document_type"], "SAT/CF-e")

    def test_matching_prefers_exact_ean_and_rejects_conflicting_ean(self):
        receipt = {"descricao": "ARROZ TIPO 1", "codigo_ean": "7891234567890"}
        self.assertEqual(_receipt_match_score({"name": "Arroz", "ean": "7891234567890"}, receipt), 1.0)
        self.assertEqual(_receipt_match_score({"name": "Arroz", "ean": "7890000000000"}, receipt), 0.0)

    def test_matching_handles_short_ocr_typo_without_ean(self):
        self.assertGreaterEqual(_receipt_match_score({"name": "Amaoz"}, {"descricao": "Arroz", "codigo_ean": None}), 0.58)

    def test_visible_text_ignores_scripts_and_styles(self):
        text = extract_visible_text("<html><style>hidden style</style><script>hidden script</script><body>Produtos <b>Arroz</b></body></html>")
        self.assertIn("Produtos", text)
        self.assertIn("Arroz", text)
        self.assertNotIn("hidden script", text)
        self.assertNotIn("hidden style", text)

    def test_extracts_only_complete_consistent_rows(self):
        html = """
        <table>
          <tr><td>ARROZ TIPO 1 5KG</td><td>2,000</td><td>UN</td><td>25,00</td><td>50,00</td></tr>
          <tr><td>Subtotal</td><td>50,00</td></tr>
        </table>
        """
        items = extract_items_from_html(html)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["descricao"], "ARROZ TIPO 1 5KG")
        self.assertEqual(items[0]["quantidade"], 2.0)
        self.assertEqual(items[0]["valor_unitario"], 25.0)
        self.assertEqual(items[0]["valor_total"], 50.0)

    def test_returns_no_items_for_unstructured_page(self):
        self.assertEqual(extract_items_from_html("<html><body>Total R$ 254,27</body></html>"), [])


if __name__ == "__main__":
    unittest.main()
