from backend.prototype_fallback import build_quota_fallback_prototype
from backend.interactive_prototypes import normalize_interactive_prototype
import pytest


def test_finance_quota_fallback_is_a_valid_interactive_prototype():
    payload = build_quota_fallback_prototype(
        "Cria uma emulação interativa de um aplicativo de finanças com saldo, receitas e despesas"
    )
    normalized = normalize_interactive_prototype(payload)
    assert normalized["nome"] == "Nexuscore Finance Lab"
    assert "id=\"add\"" in normalized["html"]
    assert "Saldo insuficiente" in normalized["html"]
    assert normalized["sandbox"]["network"] is False


def test_fallback_does_not_claim_unvalidated_support_for_other_domains():
    with pytest.raises(ValueError, match="Sem modelo local validado"):
        build_quota_fallback_prototype("Cria um simulador de voo espacial")
