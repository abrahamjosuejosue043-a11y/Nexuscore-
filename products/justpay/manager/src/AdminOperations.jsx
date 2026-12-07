import React, { useCallback, useEffect, useState } from "react";
import { supabase } from "./lib/supabase.js";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const money = (value) => Number(value || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const number = (value) => Number(value || 0).toLocaleString("pt-BR");

export default function AdminOperations({ role }) {
  const [tab, setTab] = useState("overview");
  const [overview, setOverview] = useState(null);
  const [members, setMembers] = useState([]);
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteName, setInviteName] = useState("");
  const [busyId, setBusyId] = useState("");

  const request = useCallback(async (path, options = {}) => {
    const { data } = await supabase.auth.getSession();
    const token = data?.session?.access_token;
    if (!token) throw new Error("Sessão expirada. Entre novamente no Manager.");
    const response = await fetch(API_BASE + path, {
      ...options,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {}),
      },
      cache: "no-store",
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || "Não foi possível concluir a operação.");
    return payload;
  }, []);

  const loadOverview = useCallback(async () => {
    setLoading(true); setError("");
    try { setOverview(await request("/api/manager/overview")); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadMembers = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const result = await request("/api/manager/team");
      setMembers(Array.isArray(result.members) ? result.members : []);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadQueue = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const result = await request("/api/manager/purchases/review-queue?limit=50");
      setQueue(Array.isArray(result.events) ? result.events : []);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  useEffect(() => {
    if (role !== "owner") return;
    if (tab === "overview") loadOverview();
    if (tab === "team") loadMembers();
    if (tab === "review") loadQueue();
  }, [tab, role, loadOverview, loadMembers, loadQueue]);

  async function inviteMember(event) {
    event.preventDefault(); setBusyId("invite"); setError(""); setNotice("");
    try {
      const result = await request("/api/manager/team/invite", {
        method: "POST",
        body: JSON.stringify({ email: inviteEmail.trim(), name: inviteName.trim() }),
      });
      setNotice(`Convite enviado para ${result.email}.`);
      setInviteEmail(""); setInviteName("");
      await loadMembers();
    } catch (err) { setError(err.message); }
    finally { setBusyId(""); }
  }

  async function setMemberActive(member, active) {
    const label = member.email || member.auth_user_id;
    if (!window.confirm(`${active ? "Reativar" : "Desativar"} o acesso de ${label}?`)) return;
    setBusyId(member.auth_user_id); setError(""); setNotice("");
    try {
      await request(`/api/manager/team/${encodeURIComponent(member.auth_user_id)}`, {
        method: "PATCH", body: JSON.stringify({ active }),
      });
      setNotice(`Acesso de ${label} atualizado.`);
      await loadMembers();
    } catch (err) { setError(err.message); }
    finally { setBusyId(""); }
  }

  async function reviewPurchase(event, status) {
    const action = status === "validated" ? "validar" : "rejeitar";
    if (!window.confirm(`Confirma ${action} esta compra? A decisão será registrada na auditoria.`)) return;
    setBusyId(event.event_id); setError(""); setNotice("");
    try {
      await request(`/api/manager/purchases/${encodeURIComponent(event.event_id)}/review`, {
        method: "PATCH",
        body: JSON.stringify({
          validation_status: status,
          review_note: status === "validated" ? "Validado pelo JustPay Manager Web." : "Rejeitado pelo JustPay Manager Web.",
        }),
      });
      setNotice(status === "validated" ? "Compra validada." : "Compra rejeitada.");
      await loadQueue();
    } catch (err) { setError(err.message); }
    finally { setBusyId(""); }
  }

  if (role !== "owner") {
    return <section className="admin-operations"><h2>Operações administrativas</h2><p className="notice">Este conjunto de operações exige uma sessão de proprietário. Seu perfil atual não possui essa permissão.</p></section>;
  }

  const tabs = [["overview", "Visão geral"], ["review", "Revisão de compras"], ["team", "Equipe e acessos"]];
  const cards = overview ? [
    ["Contas consumidoras", overview.consumer_accounts],
    ["Com consentimento analítico", overview.consenting_consumers],
    ["Compras recebidas", overview.purchase_events_total],
    ["Compras pendentes", overview.purchase_events_pending],
    ["Compras validadas", overview.purchase_events_validated],
    ["Compras rejeitadas", overview.purchase_events_rejected],
    ["Lojas verificadas", overview.stores_verified],
    ["Produtos no catálogo", overview.catalog_products],
  ] : [];

  return (
    <section className="admin-operations">
      <div className="admin-operations-heading">
        <div><p className="eyebrow">GESTÃO OPERACIONAL</p><h2>Operações do Manager</h2><p className="muted">Dados reais do backend. Ações administrativas são autenticadas e auditadas.</p></div>
        <button className="secondary" onClick={() => tab === "overview" ? loadOverview() : tab === "team" ? loadMembers() : loadQueue()}>Atualizar</button>
      </div>
      <nav className="admin-tabs" aria-label="Módulos operacionais">
        {tabs.map(([id, label]) => <button key={id} className={tab === id ? "active" : ""} onClick={() => { setTab(id); setError(""); setNotice(""); }}>{label}</button>)}
      </nav>
      {error && <p className="admin-message admin-error" role="alert">{error}</p>}
      {notice && <p className="admin-message" role="status">{notice}</p>}
      {loading && <p className="muted">Carregando dados...</p>}

      {tab === "overview" && !loading && (
        <div>
          <div className="admin-kpi-grid">
            {cards.map(([label, value]) => <article className="admin-kpi" key={label}><span>{label}</span><strong>{number(value)}</strong></article>)}
          </div>
          {!overview && !error && <p className="notice">Ainda não há resumo disponível.</p>}
          <p className="admin-footnote">Atualizado pelo banco em {overview?.data_as_of ? new Date(overview.data_as_of).toLocaleString("pt-BR") : "—"}. Contagens operacionais não representam faturamento nem inteligência comercial.</p>
        </div>
      )}

      {tab === "review" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Fila de validação</h3><span>{queue.length} registros carregados · limite 50</span></div>
          {!queue.length && <p className="notice">Nenhuma compra aguardando revisão. Compras só entram nos indicadores após validação e demais regras de consentimento e privacidade.</p>}
          {queue.map((event) => (
            <article className="admin-record" key={event.event_id}>
              <div className="admin-record-main">
                <strong>{event.store?.name || "Loja não identificada"}</strong>
                <span>{[event.store?.city, event.store?.state].filter(Boolean).join(" / ")}</span>
                <small>{event.occurred_at ? new Date(event.occurred_at).toLocaleString("pt-BR") : "Data não informada"} · {event.source || "Origem não informada"}</small>
              </div>
              <strong className="admin-record-total">{money(event.total_amount)}</strong>
              <details className="admin-record-details"><summary>Ver itens ({event.items?.length || 0})</summary>
                {(event.items || []).map((item, index) => <div className="admin-item" key={index}><span>{item.product_name} · {item.quantity} {item.unit}</span><strong>{money(item.line_total)}</strong></div>)}
              </details>
              <div className="admin-actions">
                <button disabled={busyId === event.event_id} onClick={() => reviewPurchase(event, "validated")}>Validar</button>
                <button className="danger" disabled={busyId === event.event_id} onClick={() => reviewPurchase(event, "rejected")}>Rejeitar</button>
              </div>
            </article>
          ))}
        </div>
      )}

      {tab === "team" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Equipe e permissões</h3><span>{members.length} vínculos</span></div>
          <form className="admin-invite-form" onSubmit={inviteMember}>
            <label>Nome<input value={inviteName} onChange={(e) => setInviteName(e.target.value)} maxLength={100} placeholder="Nome do integrante" /></label>
            <label>E-mail<input type="email" required value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} placeholder="pessoa@empresa.com" /></label>
            <button type="submit" disabled={busyId === "invite"}>{busyId === "invite" ? "Enviando..." : "Convidar integrante"}</button>
          </form>
          {!members.length && <p className="notice">Nenhum vínculo de equipe retornado.</p>}
          {members.map((member) => (
            <article className="admin-record admin-member" key={member.auth_user_id}>
              <div className="admin-record-main"><strong>{member.email || "E-mail indisponível"}</strong><span>{member.role} · {member.active ? "Ativo" : "Inativo"}</span><small>Último acesso: {member.last_sign_in_at ? new Date(member.last_sign_in_at).toLocaleString("pt-BR") : "Sem registro"}</small></div>
              {member.role !== "owner" && <button className={member.active ? "danger" : ""} disabled={busyId === member.auth_user_id} onClick={() => setMemberActive(member, !member.active)}>{member.active ? "Desativar" : "Reativar"}</button>}
            </article>
          ))}
          <p className="admin-footnote">O proprietário não pode ser desativado por esta tela. Convites criam perfil de equipe; permissões elevadas exigem mudança administrativa controlada.</p>
        </div>
      )}
    </section>
  );
}
