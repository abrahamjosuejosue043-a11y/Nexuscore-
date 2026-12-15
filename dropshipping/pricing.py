from decimal import Decimal, ROUND_CEILING

class PricingError(ValueError):
    pass

def convert_cost_to_brl(cost, currency: str, store: dict, shipping_cost=None, shipping_currency=None) -> Decimal:
    """Convert supplier item + known shipping cost to BRL; never guess FX."""
    if cost is None or Decimal(str(cost)) <= 0:
        raise PricingError("Custo do fornecedor ausente, zero ou inválido; preço bloqueado")
    currency = (currency or "").upper()
    rates = {"BRL": Decimal("1"), "R$": Decimal("1")}
    configured = store.get("exchange_rates", {})
    for code, rate in configured.items():
        if Decimal(str(rate)) <= 0:
            raise PricingError(f"Taxa de câmbio inválida para {code}")
        rates[code.upper()] = Decimal(str(rate))
    if currency not in rates:
        raise PricingError(f"Sem taxa de câmbio configurada para {currency}; preço bloqueado")
    total = Decimal(str(cost)) * rates[currency]
    if shipping_cost is None and store.get("supplier_shipping_brl") is not None:
        shipping_cost = store.get("supplier_shipping_brl")
        shipping_currency = "BRL"
    if shipping_cost is not None:
        if Decimal(str(shipping_cost)) < 0:
            raise PricingError("Frete do fornecedor inválido")
        freight_currency = (shipping_currency or currency).upper()
        if freight_currency not in rates:
            raise PricingError(f"Sem taxa de câmbio configurada para frete em {freight_currency}")
        total += Decimal(str(shipping_cost)) * rates[freight_currency]
    return total

def calculate_prices(cost_brl, store: dict) -> dict:
    """margin_rate is markup over landed cost. PIX discount must not eat that markup."""
    if cost_brl is None or Decimal(str(cost_brl)) <= 0:
        raise PricingError("Custo total em BRL ausente, zero ou inválido")
    margin = Decimal(str(store.get("margin_rate", 0)))
    discount = Decimal(str(store.get("pix_discount_rate", 0.05)))
    if margin < 0 or not Decimal("0") <= discount < Decimal("1"):
        raise PricingError("Margem ou desconto PIX inválido")
    landed = Decimal(str(cost_brl))
    # After PIX discount, received price remains landed_cost * (1 + markup).
    protected_floor = landed * (Decimal("1") + margin)
    base = protected_floor / (Decimal("1") - discount)
    rounding = store.get("rounding", {})
    if rounding.get("enabled") and rounding.get("mode") == "ending_90":
        whole = int(base)
        candidate = Decimal(whole) + Decimal("0.90")
        if candidate < base:
            candidate += Decimal("1")
        base = candidate
    base = max(base, Decimal(str(store.get("minimum_price", 0))))
    pix = (base * (Decimal("1") - discount)).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return {
        "landed_cost_brl": float(landed.quantize(Decimal("0.01"))),
        "retail_price": float(base.quantize(Decimal("0.01"))),
        "pix_price": float(pix),
        "markup_rate": float(margin),
        "pix_discount_rate": float(discount),
        "markup_preserved_after_pix": float((pix / landed - 1).quantize(Decimal("0.0001")))
    }
