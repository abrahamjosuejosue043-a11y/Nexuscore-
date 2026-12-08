from decimal import Decimal

from receipt_nfc_router import (
    ExpectedItem,
    normalize_receipt,
    same_product,
    valid_access_key,
)

def test_nfc_e_access_key_check_digit():
    assert valid_access_key("35261205955701000440656680000111991000221638")
    assert not valid_access_key("35261205955701000440656680000111991000221639")

def test_normalization_preserves_fractional_quantity_and_discounts():
    receipt = normalize_receipt({
        "itens": [{
            "numero_item": 1,
            "codigo": "7890000000000",
            "descricao": "Queijo",
            "quantidade": "1,345",
            "unidade": "KG",
            "preco_unitario_caixa": "39,90",
            "desconto_item": "1,00",
            "preco_total_item": "52,67",
        }],
        "resumo_caixa": {
            "desconto_total": "1,00",
            "valor_final_passado_caixa": "52,67",
        },
    }, "sefaz_api", "35261205955701000440656680000111991000221638")
    item = receipt.itens[0]
    assert item.quantidade == Decimal("1.345")
    assert item.unidade == "KG"
    assert item.desconto_item == Decimal("1.00")
    assert receipt.resumo_caixa.quantidade_linhas_itens == 1
    assert receipt.resumo_caixa.quantidade_total_unidades == Decimal("1.345")
    assert receipt.resumo_caixa.valor_final_passado_caixa == Decimal("52.67")

def test_matching_ignores_accents_and_case():
    from receipt_nfc_router import ReceiptItem
    actual = ReceiptItem(
        numero_item=1, codigo=None, descricao="Cafe Torrado",
        quantidade=Decimal("1"), unidade="UN",
        preco_unitario_caixa=Decimal("15.00"),
        desconto_item=Decimal("0"), preco_total_item=Decimal("15.00"),
    )
    expected = ExpectedItem(
        codigo=None, descricao="café torrado", quantidade=Decimal("1"),
        unidade="UN", preco_unitario_esperado=Decimal("15.00"),
    )
    assert same_product(actual, expected)
