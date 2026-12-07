import React, { useEffect, useMemo, useState } from "react";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const formatBRL = (value) => Number.isFinite(Number(value))
  ? Number(value).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
  : "—";
const formatNumber = (value) => Number(value || 0).toLocaleString("pt-BR", { maximumFractionDigits: 3 });

export default function SpecificCommercialIndicators({
  periodDays, regionFilter, stateFilter, cityFilter, brandFilter, unitFilter, categoryFilter, stores = [],
}) {
  const [data, setData] = useState({ data_status: "loading", categories: [], products: [], count: 0 });
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const selectedStore = useMemo(
    () => unitFilter ? stores.find((store) => String(store.name || "").trim() === unitFilter) : null,
    [stores, unitFilter],
  );

  useEffect(() => {
    let cancelled = false;
    async function load() {
      if (unitFilter && !selectedStore) {
        setData({ data_status: "empty", categories: [], products: [], count: 0 });
        setStatus("ready");
        setError("");
        return;
      }
      setStatus("loading");
      setError("");
      try {
        const { data: sessionData } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
        const token = sessionData?.session?.access_token;
        if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
        const params = new URLSearchParams({ period_days: String(periodDays || 90) });
        if (regionFilter) params.set("region", regionFilter);
        if (stateFilter) params.set("state", stateFilter);
        if (cityFilter) params.set("city", cityFilter);
        if (brandFilter) params.set("brand", brandFilter);
        if (unitFilter && selectedStore?.id) params.set("store_id", selectedStore.id);
        if (categoryFilter) params.set("category", categoryFilter);
        const response = await fetch(`${API_BASE}/api/manager/indicators/specific?${params.toString()}`, {
          headers: { Authorization: `Bearer ${token}` },
          cache: "no-store",
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.detail || "Não foi possível carregar os indicadores específicos.");
        if (!cancelled) {
          setData(payload);
          setStatus("ready");
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Falha ao consultar indicadores.");
          setStatus("error");
        }
      }
    }
    load();
    return () => { cancelled = true; };
  }, [periodDays, regionFilter, stateFilter, cityFilter, brandFilter, unitFilter, categoryFilter, selectedStore]);

  const totalSales = (data.categories || []).reduce((sum, row) => sum + Number(row.sales_total_brl || 0), 0);

  return (
    <section className="comparison-panel specific-indicators-panel" aria-label="Indicadores específicos de preço, categoria e demanda">
      <div className="comparison-heading">
        <div>
          <p className="eyebrow">INTELIGÊNCIA DE CONSUMO</p>
          <h3>Preços, categorias e demanda</h3>
          <p>Indicadores agregados de compras validadas, com filtros geográficos e comerciais compartilhados e proteção mínima de 30 consumidores distintos por grupo.</p>
        </div>
        <span className="comparison-period-label">{periodDays === "365" ? "Últimos 12 meses" : `Últimos ${periodDays || 90} dias`}</span>
      </div>
      <div className="comparison-status-line">
        <span>Status: <strong>{status === "loading" ? "consultando" : data.data_status || status}</strong></span>
        <span>Amostra mínima: {data.minimum_distinct_users || 30}</span>
        <span>Grupos exibidos: {data.count || 0}</span>
      </div>
      {status === "loading" && <p className="map-message">Calculando indicadores por categoria e produto…</p>}
      {status === "error" && <p className="map-message map-error" role="alert">{error}</p>}
      {status === "ready" && data.data_status !== "available" && (
        <p className="map-message">{data.message || "Ainda não há amostra real suficiente para exibir estes indicadores. Nenhum dado fictício é utilizado."}</p>
      )}
      {status === "ready" && data.data_status === "available" && <>
        <div className="commercial-stats">
          <div><strong>{formatNumber(data.distinct_consumers)}</strong><span>Consumidores agregados</span></div>
          <div><strong>{formatNumber(data.purchase_events)}</strong><span>Compras validadas</span></div>
          <div><strong>{formatBRL(totalSales)}</strong><span>Vendas nas categorias exibidas</span></div>
          <div><strong>{(data.categories || []).length}</strong><span>Categorias com amostra segura</span></div>
        </div>
        {!!data.categories?.length && <div className="commercial-product-list">
          <h4>Desempenho por categoria</h4>
          {data.categories.map((item) => {
            const share = totalSales > 0 ? (Number(item.sales_total_brl || 0) / totalSales) * 100 : 0;
            return <div key={item.category}>
              <strong>{item.category}</strong>
              <span>{share.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% das vendas exibidas · {formatNumber(item.purchase_events)} compras</span>
              <small>{formatBRL(item.sales_total_brl)} · quantidade {formatNumber(item.quantity_total)} · preço médio {formatBRL(item.average_unit_price_brl)}</small>
            </div>;
          })}
        </div>}
        {!!data.products?.length && <div className="comparison-table-wrap">
          <h4>Preço e demanda por produto</h4>
          <table className="comparison-table">
            <thead><tr><th>Produto</th><th>Categoria</th><th>Preço médio</th><th>Faixa P25–P75</th><th>Quantidade</th><th>Vendas</th></tr></thead>
            <tbody>{data.products.slice(0, 30).map((item) => <tr key={item.category + "|" + item.product_name}>
              <td>{item.product_name}</td><td>{item.category}</td>
              <td>{formatBRL(item.average_unit_price_brl)}</td>
              <td>{formatBRL(item.price_p25_brl)} – {formatBRL(item.price_p75_brl)}</td>
              <td>{formatNumber(item.quantity_total)}</td><td>{formatBRL(item.sales_total_brl)}</td>
            </tr>)}</tbody>
          </table>
        </div>}
      </>}
    </section>
  );
}
