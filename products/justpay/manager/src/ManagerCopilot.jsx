import React, { useEffect, useState } from "react";
import { supabase } from "./lib/supabase.js";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const suggestions = [
  "Faça um resumo da situação atual da plataforma.",
  "Quais indicadores reais estão disponíveis?",
  "Quais são os próximos pontos críticos do projeto?"
];

export default function ManagerCopilot() {
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [conversationId] = useState(() => {
    const key = "justpay-manager-copilot-conversation";
    let id = sessionStorage.getItem(key);
    if (!id) {
      id = crypto.randomUUID();
      sessionStorage.setItem(key, id);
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
        metricsCount: payload.metrics_count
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
