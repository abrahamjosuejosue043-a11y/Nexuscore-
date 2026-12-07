import React, { useEffect, useState } from "react";
import { supabase } from "./lib/supabase.js";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const suggestions = [
  "Faça um resumo da situação atual da plataforma.",
  "Quais indicadores reais estão disponíveis?",
  "Quais são os próximos pontos críticos do projeto?",
  "Gere um gráfico e relatório do supermercado X em Campinas SP nos últimos 30 dias."
];


function CopilotReport({ report }) {
  const meta = report?.report_metadata || {};
  const kpis = report?.executive_kpis || {};
  const products = Array.isArray(report?.product_performance) ? report.product_performance.slice(0, 6) : [];
  const money = (value) => typeof value === "number"
    ? value.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
    : "—";
  const maxQuantity = Math.max(1, ...products.map((p) => Number(p.quantity_total) || 0));
  async function download(kind) {
    const { data } = await supabase.auth.getSession();
    const token = data?.session?.access_token;
    if (!token) return;
    const url = `${API_BASE}/api/manager/reports/shopper-insights/${meta.report_id}/${kind === "pdf" ? "pdf" : "json"}`;
    const response = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
    if (!response.ok) return;
    const blob = await response.blob();
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = `justpay-shopper-insights-${meta.report_id}.${kind}`;
    anchor.click();
    URL.revokeObjectURL(objectUrl);
  }
  return (
    <div className="copilot-report-result">
      <div className="copilot-report-heading">
        <strong>Shopper Insights B2B · v{meta.report_version || "2.0"}</strong>
        <span>{meta.period || "Período consultado"} · {meta.data_status || "sem dados"}</span>
      </div>
      <div className="copilot-report-kpis">
        <div><small>Vendas agregadas</small><b>{money(kpis.aggregate_sales_total_brl)}</b></div>
        <div><small>Ticket médio</small><b>{money(kpis.average_ticket_brl)}</b></div>
        <div><small>Compras validadas</small><b>{kpis.validated_purchase_events ?? "—"}</b></div>
        <div><small>Consumidores</small><b>{kpis.distinct_consumers ?? "—"}</b></div>
      </div>
      {products.length > 0 && (
        <div className="copilot-report-products">
          <strong>Produtos em destaque por volume</strong>
          {products.map((product, index) => (
            <div className="copilot-report-product" key={`${product.product}-${index}`}>
              <span>{product.product || "Produto"}</span>
              <div><i style={{ width: `${Math.max(2, (Number(product.quantity_total) || 0) / maxQuantity * 100)}%` }} /></div>
              <b>{product.quantity_total ?? "—"}</b>
            </div>
          ))}
        </div>
      )}
      <div className="copilot-report-modules">
        {Object.entries(report?.module_status || {}).map(([name, status]) => (
          <span key={name}>{name.replaceAll("_", " ")}: {status}</span>
        ))}
      </div>
      <div className="copilot-report-actions">
        <button type="button" onClick={() => download("pdf")}>Baixar PDF</button>
        <button type="button" onClick={() => download("json")}>Exportar JSON</button>
      </div>
      <small>Somente dados agregados. Coortes abaixo do mínimo são suprimidas.</small>
    </div>
  );
}

export default function ManagerCopilot() {
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [conversationId] = useState(() => {
    const key = "justpay-manager-copilot-conversation";
    let id = localStorage.getItem(key);
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem(key, id);
    }
    return id;
  });

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const { data } = await supabase.auth.getSession();
        const token = data?.session?.access_token;
        if (!token) return;
        const response = await fetch(
          `${API_BASE}/api/manager/copilot/history?conversation_id=${encodeURIComponent(conversationId)}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        if (!response.ok) return;
        const payload = await response.json();
        if (active && Array.isArray(payload.messages)) {
          setMessages(payload.messages.map((item) => ({
            role: item.role, content: item.content, provider: item.provider
          })));
        }
      } catch {
        // History is optional until the authenticated session is available.
      }
    })();
    return () => { active = false; };
  }, [conversationId]);

  async function sendMessage(value = draft) {
    const message = String(value || "").trim();
    if (!message || busy) return;
    setDraft("");
    setError("");
    setMessages((current) => [...current, { role: "user", content: message }]);
    setBusy(true);
    try {
      const { data, error: sessionError } = await supabase.auth.getSession();
      if (sessionError) throw sessionError;
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const response = await fetch(`${API_BASE}/api/manager/copilot`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ message, conversation_id: conversationId })
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível consultar o Copilot.");
      setMessages((current) => [...current, {
        role: "assistant",
        content: payload.answer || "Não recebi uma resposta válida.",
        provider: payload.provider,
        latencyMs: payload.latency_ms,
        metricsCount: payload.metrics_count,
        report: payload.report || null
      }]);
    } catch (err) {
      setError(err.message || "Falha ao conversar com o Copilot.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="copilot-panel" aria-labelledby="copilot-title">
      <div className="copilot-heading">
        <div>
          <p className="eyebrow">ASSISTENTE PRINCIPAL</p>
          <h2 id="copilot-title">JustPay Copilot</h2>
          <p>Converse com seu assistente para analisar a plataforma e orientar decisões com base nos dados autorizados.</p>
        </div>
        <span className="copilot-status"><i /> Online quando a IA estiver disponível</span>
      </div>

      <div className="copilot-conversation" aria-live="polite">
        {messages.length === 0 && (
          <div className="copilot-empty">
            <strong>Como posso ajudar na gestão hoje?</strong>
            <span>As respostas usam os indicadores disponíveis. Quando não houver dados, isso será informado claramente.</span>
            <div className="copilot-suggestions">
              {suggestions.map((suggestion) => (
                <button key={suggestion} type="button" disabled={busy} onClick={() => sendMessage(suggestion)}>{suggestion}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((item, index) => (
          <article className={`copilot-message copilot-message--${item.role}`} key={`${item.role}-${index}`}>
            <span>{item.role === "user" ? "Você" : "Copilot"}</span>
            <p>{item.content}</p>
            {item.role === "assistant" && item.report && <CopilotReport report={item.report} />}
            {item.role === "assistant" && item.provider && (
              <small>{item.provider} · {Number.isFinite(item.latencyMs) ? `${item.latencyMs} ms` : "resposta concluída"} · {item.metricsCount ?? 0} indicadores consultados</small>
            )}
          </article>
        ))}
        {busy && <div className="copilot-thinking" role="status">Analisando sua solicitação…</div>}
      </div>

      {error && <p className="copilot-error" role="alert">{error}</p>}
      <form className="copilot-composer" onSubmit={(event) => { event.preventDefault(); sendMessage(); }}>
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); sendMessage(); } }}
          placeholder="Pergunte sobre indicadores, operações ou inteligência comercial…"
          aria-label="Mensagem para o JustPay Copilot"
          rows={2}
          maxLength={8000}
          disabled={busy}
        />
        <button type="submit" disabled={busy || !draft.trim()}>{busy ? "Enviando…" : "Enviar"}</button>
      </form>
      <p className="copilot-footnote">Acesso restrito à conta autorizada. O Copilot não executa alterações administrativas; apenas consulta, analisa e recomenda.</p>
    </section>
  );
}
