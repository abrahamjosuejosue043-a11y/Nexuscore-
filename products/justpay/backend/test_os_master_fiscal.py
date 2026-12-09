from urllib.parse import quote

import pytest
from fastapi import HTTPException

from main import _nfce_host_and_key, _nfce_parse_items, _nfce_valid_access_key


SP_NFCE_KEY = "35261205955701000440656680000111991000221638"


def _make_key(model: str) -> str:
    base = list(SP_NFCE_KEY)
    base[20:22] = list(model)
    prefix = "".join(base[:43])
    weights = (2, 3, 4, 5, 6, 7, 8, 9)
    total = sum(int(digit) * weights[index % 8] for index, digit in enumerate(reversed(prefix)))
    remainder = total % 11
    digit = 0 if remainder < 2 else 11 - remainder
    return prefix + str(digit)


def test_valid_sp_nfce_qr_extracts_44_digit_key():
    qr = "https://www.nfce.fazenda.sp.gov.br/NFCeConsultaPublica/Paginas/ConsultaQRCode.aspx?p=" + SP_NFCE_KEY + "|2|1|1|3f0a1c"
    parsed, host, key = _nfce_host_and_key(qr)
    assert host == "www.nfce.fazenda.sp.gov.br"
    assert key == SP_NFCE_KEY
    assert _nfce_valid_access_key(key)


def test_rejects_invalid_access_key_check_digit():
    invalid = SP_NFCE_KEY[:-1] + ("0" if SP_NFCE_KEY[-1] != "0" else "1")
    with pytest.raises(HTTPException) as error:
        _nfce_host_and_key("https://www.nfce.fazenda.sp.gov.br/?chNFe=" + invalid)
    assert error.value.status_code == 422


def test_supports_sat_model_59_and_nfce_model_65():
    sat_key = _make_key("59")
    assert _nfce_valid_access_key(SP_NFCE_KEY)
    assert _nfce_valid_access_key(sat_key)
    _, _, extracted = _nfce_host_and_key("https://satsp.fazenda.sp.gov.br/consulta?p=" + sat_key + "|1")
    assert extracted == sat_key


def test_extracts_fiscal_items_from_structured_table():
    html = """
    <table>
      <tr><th>Descrição do Produto</th><th>Quantidade</th><th>Unidade</th><th>Valor Unitário</th><th>Valor Total</th></tr>
      <tr><td>ARROZ TIPO 1 5KG</td><td>2,000</td><td>UN</td><td>25,00</td><td>50,00</td></tr>
    </table>
    """
    items, text = _nfce_parse_items(html)
    assert len(items) == 1
    assert items[0]["name"] == "ARROZ TIPO 1 5KG"
    assert items[0]["quantity"] == 2
    assert items[0]["unit_price"] == 25
    assert items[0]["line_total"] == 50
