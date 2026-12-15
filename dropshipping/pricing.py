from decimal import Decimal, ROUND_CEILING

def calculate_prices(cost: float, store: dict) -> dict:
    if cost is None or cost < 0: raise ValueError("Preço de custo ausente ou inválido")
    margin = Decimal(str(store.get("margin_rate", 0)))
    discount = Decimal(str(store.get("pix_discount_rate", 0.05)))
    base = Decimal(str(cost)) * (Decimal("1") + margin)
    rounding = store.get("rounding", {})
    if rounding.get("enabled") and rounding.get("mode") == "ending_90":
        # Próximo preço terminado em ,90 sem reduzir o preço calculado.
        whole = int(base)
        candidate = Decimal(whole) + Decimal("0.90")
        if candidate < base: candidate += Decimal("1")
        base = candidate
    base = max(base, Decimal(str(store.get("minimum_price", 0))))
    pix = (base * (Decimal("1") - discount)).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return {"retail_price": float(base.quantize(Decimal("0.01"))), "pix_price": float(pix), "margin_rate": float(margin), "pix_discount_rate": float(discount)}
