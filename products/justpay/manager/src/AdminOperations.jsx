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
  const [consumerCarts, setConsumerCarts] = useState({ accounts: [], summary: {} });
  const [consumerLocations, setConsumerLocations] = useState({ locations: [], count: 0, retention_minutes: 10 });
  const [consumerDataAudit, setConsumerDataAudit] = useState(null);
  const [consumerAccounts, setConsumerAccounts] = useState({ accounts: [], summary: {} });
  const [financeRows, setFinanceRows] = useState([]);
  const [auditRows, setAuditRows] = useState([]);
  const [receiptImageAudits, setReceiptImageAudits] = useState([]);
  const [partners, setPartners] = useState([]);
  const [catalogItems, setCatalogItems] = useState([]);
  const [partnerName, setPartnerName] = useState("");
  const [partnerContact, setPartnerContact] = useState("");
  const [partnerEmail, setPartnerEmail] = useState("");
  const [partnerCity, setPartnerCity] = useState("");
  const [partnerState, setPartnerState] = useState("");
  const [catalogName, setCatalogName] = useState("");
  const [catalogSku, setCatalogSku] = useState("");
  const [catalogCategory, setCatalogCategory] = useState("Geral");
  const [catalogUnit, setCatalogUnit] = useState("un");
  const [catalogPrice, setCatalogPrice] = useState("");
  const [report, setReport] = useState(null);
  const [reportHistory, setReportHistory] = useState([]);
  const [reportPeriod, setReportPeriod] = useState("90");
  const [reportState, setReportState] = useState("");
  const [reportRegion, setReportRegion] = useState("");
  const [reportCity, setReportCity] = useState("");
  const [reportBrand, setReportBrand] = useState("");
  const [reportCategory, setReportCategory] = useState("");
  const [financeType, setFinanceType] = useState("expense");
  const [financeCategory, setFinanceCategory] = useState("");
  const [financeDescription, setFinanceDescription] = useState("");
  const [financeAmount, setFinanceAmount] = useState("");
  const [financeDate, setFinanceDate] = useState(new Date().toISOString().slice(0, 10));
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

  const loadConsumerCarts = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const result = await request("/api/manager/consumer-carts");
      setConsumerCarts({ accounts: Array.isArray(result.accounts) ? result.accounts : [], summary: result.summary || {} });
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadConsumerLocations = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const result = await request("/api/manager/consumer-locations");
      setConsumerLocations({
        locations: Array.isArray(result.locations) ? result.locations : [],
        count: Number(result.count || 0),
        retention_minutes: Number(result.retention_minutes || 10),
      });
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadConsumerDataAudit = useCallback(async () => {
    setLoading(true); setError("");
    try { setConsumerDataAudit(await request("/api/manager/consumer-data-audit")); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadConsumerAccounts = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const result = await request("/api/manager/consumer-accounts");
      setConsumerAccounts({ accounts: Array.isArray(result.accounts) ? result.accounts : [], summary: result.summary || {} });
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }, [request]);

  const loadFinance = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const { data, error: queryError } = await supabase.from("manager_financial_entries")
        .select("id,entry_type,category,description,amount,currency,occurred_on,created_at")
        .order("occurred_on", { ascending: false }).limit(200);
      if (queryError) throw queryError;
      setFinanceRows(data || []);
    } catch (err) { setError(err.message || "Falha ao carregar lançamentos financeiros."); }
    finally { setLoading(false); }
  }, []);

  const loadAudit = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const { data, error: queryError } = await supabase.from("manager_audit_logs")
        .select("id,actor_id,action,module,record_id,summary,created_at")
        .order("created_at", { ascending: false }).limit(100);
      if (queryError) throw queryError;
      setAuditRows(data || []);
      const fiscal = await request("/api/manager/receipt-image-audits?limit=100");
      setReceiptImageAudits(Array.isArray(fiscal.audits) ? fiscal.audits : []);
    } catch (err) { setError(err.message || "Falha ao carregar auditoria."); }
    finally { setLoading(false); }
  }, []);

  const loadPartners = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const { data, error: queryError } = await supabase.from("manager_store_partners")
        .select("id,name,contact_name,email,phone,city,state,status,created_at")
        .order("created_at", { ascending: false }).limit(200);
      if (queryError) throw queryError;
      setPartners(data || []);
    } catch (err) { setError(err.message || "Falha ao carregar parceiros."); }
    finally { setLoading(false); }
  }, []);

  const loadCatalog = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const { data, error: queryError } = await supabase.from("manager_catalog_items")
        .select("id,name,sku,category,unit,reference_price,status,created_at")
        .order("created_at", { ascending: false }).limit(200);
      if (queryError) throw queryError;
      setCatalogItems(data || []);
    } catch (err) { setError(err.message || "Falha ao carregar catálogo."); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (role !== "owner") return;
    const refresh = () => {
      if (document.visibilityState === "hidden") return;
      if (tab === "carts") loadConsumerCarts();
      else if (tab === "locations") loadConsumerLocations();
      else if (tab === "data-audit") loadConsumerDataAudit();
      else if (tab === "accounts") loadConsumerAccounts();
    };
    const onVisibility = () => { if (document.visibilityState === "visible") refresh(); };
    const interval = window.setInterval(refresh, 60000);
    window.addEventListener("focus", refresh);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [role, tab, loadConsumerCarts, loadConsumerLocations, loadConsumerDataAudit, loadConsumerAccounts]);

  useEffect(() => {
    if (role !== "owner") return undefined;
    const refreshActiveTab = () => {
      if (document.visibilityState === "hidden") return;
      if (tab === "overview") loadOverview();
      else if (tab === "team") loadMembers();
      else if (tab === "review") loadQueue();
      else if (tab === "finance") loadFinance();
      else if (tab === "audit") loadAudit();
      else if (tab === "partners") loadPartners();
      else if (tab === "catalog") loadCatalog();
    };
    const onVisibility = () => { if (document.visibilityState === "visible") refreshActiveTab(); };
    const interval = window.setInterval(refreshActiveTab, 60000);
    window.addEventListener("focus", refreshActiveTab);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener("focus", refreshActiveTab);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [tab, role, loadOverview, loadMembers, loadQueue, loadFinance, loadAudit, loadPartners, loadCatalog]);

  useEffect(() => {
    if (role !== "owner") return;
    if (tab === "overview") loadOverview();
    if (tab === "team") loadMembers();
    if (tab === "review") loadQueue();
    if (tab === "carts") loadConsumerCarts();
    if (tab === "locations") loadConsumerLocations();
    if (tab === "data-audit") loadConsumerDataAudit();
    if (tab === "accounts") loadConsumerAccounts();
    if (tab === "finance") loadFinance();
    if (tab === "audit") loadAudit();
    if (tab === "partners") loadPartners();
    if (tab === "catalog") loadCatalog();
  }, [tab, role, loadOverview, loadMembers, loadQueue, loadConsumerCarts, loadConsumerLocations, loadConsumerDataAudit, loadConsumerAccounts, loadFinance, loadAudit, loadPartners, loadCatalog]);

  async function generateReport() {
    setBusyId("report"); setError(""); setNotice("");
    try {
      const params = new URLSearchParams({ period_days: reportPeriod });
      if (reportState.trim()) params.set("state", reportState.trim().toUpperCase());
      if (reportRegion.trim()) params.set("region", reportRegion.trim());
      if (reportCity.trim()) params.set("city", reportCity.trim());
      if (reportBrand.trim()) params.set("brand", reportBrand.trim());
      if (reportCategory.trim()) params.set("category", reportCategory.trim());
      const result = await request(`/api/manager/reports/shopper-insights?${params.toString()}`);
      setReport(result);
      setNotice(result.message || "Relatório gerado.");
    } catch (err) { setError(err.message || "Falha ao gerar relatório."); }
    finally { setBusyId(""); }
  }

  async function loadReportHistory() {
    setBusyId("report-history"); setError("");
    try {
      const result = await request("/api/manager/reports/shopper-insights/history?limit=30");
      setReportHistory(Array.isArray(result.reports) ? result.reports : []);
    } catch (err) { setError(err.message || "Falha ao carregar histórico de relatórios."); }
    finally { setBusyId(""); }
  }

  async function openSavedReport(reportId) {
    setBusyId(reportId); setError(""); setNotice("");
    try {
      const result = await request(`/api/manager/reports/shopper-insights/${encodeURIComponent(reportId)}`);
      setReport(result.report);
      setNotice("Relatório recuperado do histórico.");
    } catch (err) { setError(err.message || "Falha ao recuperar relatório."); }
    finally { setBusyId(""); }
  }

  async function downloadReportPdf() {
    const reportId = report?.report_metadata?.report_id;
    if (!reportId) return;
    setBusyId("report-pdf"); setError("");
    try {
      const { data } = await supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sessão expirada.");
      const response = await fetch(`${API_BASE}/api/manager/reports/shopper-insights/${encodeURIComponent(reportId)}/pdf`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || "Falha ao gerar PDF.");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `justpay-shopper-insights-${reportId}.pdf`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) { setError(err.message || "Falha ao exportar PDF."); }
    finally { setBusyId(""); }
  }

  async function downloadReportJson() {
    const reportId = report?.report_metadata?.report_id;
    if (!reportId) return;
    setBusyId("report-json"); setError("");
    try {
      const savedReport = await request(`/api/manager/reports/shopper-insights/${encodeURIComponent(reportId)}/json`);
      const blob = new Blob([JSON.stringify(savedReport, null, 2)], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `justpay-shopper-insights-${reportId}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) { setError(err.message || "Falha ao exportar JSON."); }
    finally { setBusyId(""); }
  }

  async function createPartner(event) {
    event.preventDefault(); setBusyId("partner"); setError(""); setNotice("");
    try {
      const { data: sessionData } = await supabase.auth.getSession();
      const userId = sessionData?.session?.user?.id;
      if (!userId) throw new Error("Sessão expirada.");
      const { error: insertError } = await supabase.from("manager_store_partners").insert({
        name: partnerName.trim(), contact_name: partnerContact.trim(), email: partnerEmail.trim(),
        city: partnerCity.trim(), state: partnerState.trim().toUpperCase(), status: "prospect", created_by: userId,
      });
      if (insertError) throw insertError;
      const { error: auditError } = await supabase.from("manager_audit_logs").insert({
        actor_id: userId, action: "create", module: "Parceiros", summary: `Parceiro cadastrado como prospect: ${partnerName.trim()}.`,
      });
      setNotice(auditError ? "Parceiro salvo; o registro de auditoria precisa ser verificado." : "Parceiro cadastrado e auditado.");
      setPartnerName(""); setPartnerContact(""); setPartnerEmail(""); setPartnerCity(""); setPartnerState("");
      await loadPartners();
    } catch (err) { setError(err.message || "Não foi possível cadastrar o parceiro."); }
    finally { setBusyId(""); }
  }

  async function createCatalogItem(event) {
    event.preventDefault(); setBusyId("catalog"); setError(""); setNotice("");
    try {
      const { data: sessionData } = await supabase.auth.getSession();
      const userId = sessionData?.session?.user?.id;
      if (!userId) throw new Error("Sessão expirada.");
      const price = catalogPrice.trim() ? Number(catalogPrice) : null;
      if (price !== null && (!Number.isFinite(price) || price < 0)) throw new Error("Preço de referência inválido.");
      const { error: insertError } = await supabase.from("manager_catalog_items").insert({
        name: catalogName.trim(), sku: catalogSku.trim() || null, category: catalogCategory.trim() || "Geral",
        unit: catalogUnit.trim() || "un", reference_price: price, created_by: userId, status: "active",
      });
      if (insertError) throw insertError;
      const { error: auditError } = await supabase.from("manager_audit_logs").insert({
        actor_id: userId, action: "create", module: "Catálogo", summary: `Item cadastrado: ${catalogName.trim()}.`,
      });
      setNotice(auditError ? "Item salvo; o registro de auditoria precisa ser verificado." : "Item cadastrado e auditado.");
      setCatalogName(""); setCatalogSku(""); setCatalogPrice("");
      await loadCatalog();
    } catch (err) { setError(err.message || "Não foi possível cadastrar o item."); }
    finally { setBusyId(""); }
  }

  async function createFinanceEntry(event) {
    event.preventDefault(); setBusyId("finance"); setError(""); setNotice("");
    const amount = Number(financeAmount);
    if (!Number.isFinite(amount) || amount <= 0) { setError("Informe um valor maior que zero."); setBusyId(""); return; }
    try {
      const { data: sessionData } = await supabase.auth.getSession();
      const userId = sessionData?.session?.user?.id;
      if (!userId) throw new Error("Sessão expirada.");
      const { error: insertError } = await supabase.from("manager_financial_entries").insert({
        entry_type: financeType, category: financeCategory.trim(), description: financeDescription.trim(),
        amount, currency: "BRL", occurred_on: financeDate, created_by: userId,
      });
      if (insertError) throw insertError;
      const { error: auditError } = await supabase.from("manager_audit_logs").insert({
        actor_id: userId, action: "create", module: "Financeiro", summary: `Lançamento ${financeType} cadastrado em ${financeCategory.trim()}.`,
      });
      setNotice(auditError ? "Lançamento salvo; o registro de auditoria precisa ser verificado." : "Lançamento financeiro registrado e auditado.");
      setFinanceCategory(""); setFinanceDescription(""); setFinanceAmount("");
      await loadFinance();
    } catch (err) { setError(err.message || "Não foi possível registrar o lançamento."); }
    finally { setBusyId(""); }
  }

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

  const tabs = [["overview", "Visão geral"], ["review", "Revisão de compras"], ["carts", "Carrinhos em andamento"], ["locations", "Localização em uso"], ["data-audit", "Diagnóstico de dados"], ["accounts", "Cadastros"], ["team", "Equipe"], ["catalog", "Catálogo"], ["partners", "Parceiros"], ["reports", "Relatórios B2B"], ["finance", "Financeiro"], ["audit", "Auditoria"]];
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
        <div><p className="eyebrow">GESTÃO OPERACIONAL</p><h2>Operações do Manager</h2><p className="muted">Dados reais do backend. Revisões e alterações administrativas críticas possuem autenticação e trilha de auditoria.</p></div>
        <button className="secondary" onClick={() => tab === "overview" ? loadOverview() : tab === "team" ? loadMembers() : tab === "review" ? loadQueue() : tab === "carts" ? loadConsumerCarts() : tab === "locations" ? loadConsumerLocations() : tab === "data-audit" ? loadConsumerDataAudit() : tab === "accounts" ? loadConsumerAccounts() : tab === "finance" ? loadFinance() : tab === "audit" ? loadAudit() : tab === "partners" ? loadPartners() : tab === "catalog" ? loadCatalog() : tab === "reports" ? generateReport() : loadAudit()}>Atualizar</button>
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
            <article className="admin-kpi"><span>Usuários cadastrados</span><strong>{overview ? number(overview.consumer_accounts) : "—"}</strong><small>Total de contas consumidoras</small></article>
            <article className="admin-kpi"><span>Online agora</span><strong>—</strong><small>Presença em tempo real ainda não instrumentada</small></article>
            <article className="admin-kpi"><span>Ativos hoje</span><strong>—</strong><small>Métrica diária ainda não instrumentada</small></article>
          </div>
          <h3 className="admin-section-title">Indicadores operacionais</h3>
          <div className="admin-kpi-grid">
            {cards.filter(([label]) => label !== "Contas consumidoras").map(([label, value]) => <article className="admin-kpi" key={label}><span>{label}</span><strong>{number(value)}</strong></article>)}
          </div>
          {!overview && !error && <p className="notice">Ainda não há resumo disponível.</p>}
          <p className="admin-footnote">Atualizado pelo banco em {overview?.data_as_of ? new Date(overview.data_as_of).toLocaleString("pt-BR") : "—"}. O total cadastrado vem do banco; usuários online e ativos só serão exibidos após a instrumentação de presença no aplicativo consumidor. Contagens operacionais não representam faturamento nem inteligência comercial.</p>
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

      {tab === "accounts" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Cadastros do JustPay.AI</h3><span>{number(consumerAccounts.summary?.registered_accounts)} contas registradas</span></div>
          <p className="notice">O Manager mostra os dados individuais da sua conta e de consumidores com consentimento detalhado. Contas com consentimento apenas agregado aparecem somente nos totais, sem identificação individual.</p>
          <div className="admin-kpi-grid">
            <article className="admin-kpi"><span>Cadastros</span><strong>{number(consumerAccounts.summary?.registered_accounts)}</strong></article>
            <article className="admin-kpi"><span>Visualização individual autorizada</span><strong>{number(consumerAccounts.summary?.individual_accounts_visible)}</strong></article>
            <article className="admin-kpi"><span>Consentimento agregado</span><strong>{number(consumerAccounts.summary?.aggregate_consent_accounts)}</strong></article>
            <article className="admin-kpi"><span>Contas agregadas com localização ativa</span><strong>{number(consumerAccounts.summary?.aggregate_accounts_with_location)}</strong></article>
          </div>
          {!consumerAccounts.accounts.length && <p className="notice">Nenhum cadastro individual disponível para esta conta.</p>}
          {consumerAccounts.accounts.map((account) => (
            <article className="admin-record" key={account.consumer_ref}>
              <div className="admin-record-main">
                <strong>{account.display_name || account.consumer_ref}</strong>
                <span>{account.scope === "conta_do_proprietario" ? (account.email || "Conta do proprietário") : "Conta com compartilhamento detalhado"}</span>
                <small>Cadastro em {account.created_at ? new Date(account.created_at).toLocaleDateString("pt-BR") : "—"} · Última atualização {account.updated_at ? new Date(account.updated_at).toLocaleString("pt-BR") : "—"}</small>
                <small>{number(account.cart_items)} itens no carrinho · {number(account.shopping_list_items)} itens na lista · {account.has_latest_proof ? "Possui prova recente" : "Sem prova recente"}</small>
                <small>Consentimento agregado: {account.aggregate_consent ? "ativo" : "não ativo"} · Localização: {account.location_active ? "posição ativa" : account.location_consent ? "autorizada, sem posição ativa" : "não autorizada"}</small>
              </div>
            </article>
          ))}
          <p className="admin-footnote">Contas somente agregadas: {number(consumerAccounts.summary?.aggregate_cart_items)} itens de carrinho e {number(consumerAccounts.summary?.aggregate_list_items)} itens de lista. Esses totais não identificam consumidores individualmente.</p>
        </div>
      )}

      {tab === "data-audit" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Diagnóstico de dados do JustPay.AI</h3><span>{consumerDataAudit?.data_as_of ? new Date(consumerDataAudit.data_as_of).toLocaleString("pt-BR") : "—"}</span></div>
          {!consumerDataAudit && <p className="notice">Não foi possível carregar o diagnóstico de cobertura.</p>}
          {consumerDataAudit && <>
            <p className="notice">Este painel verifica quais informações o aplicativo realmente entrega ao Manager. Os números são indicadores de cobertura, não vendas nem estimativas de comportamento.</p>
            <div className="admin-kpi-grid">
              <article className="admin-kpi"><span>Contas cadastradas</span><strong>{number(consumerDataAudit.accounts_total)}</strong></article>
              <article className="admin-kpi"><span>Contas elegíveis por consentimento</span><strong>{number(consumerDataAudit.accounts_included_by_consent_or_owner)}</strong></article>
              <article className="admin-kpi"><span>Itens no carrinho</span><strong>{number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Itens na lista</span><strong>{number(consumerDataAudit.shopping_list?.items)}</strong></article>
              <article className="admin-kpi"><span>Perfis com prova recente</span><strong>{number(consumerDataAudit.cart?.profiles_with_latest_proof)}</strong></article>
              <article className="admin-kpi"><span>Compras registradas</span><strong>{number(consumerDataAudit.purchases?.events)}</strong></article>
              <article className="admin-kpi"><span>Itens fiscais</span><strong>{number(consumerDataAudit.purchases?.fiscal_items)}</strong></article>
              <article className="admin-kpi"><span>Compras com loja associada</span><strong>{number(consumerDataAudit.purchases?.events_with_store)}</strong></article>
              <article className="admin-kpi"><span>Localizações ativas</span><strong>{number(consumerDataAudit.locations?.active_sessions)}</strong></article>
            </div>
            <h4>Qualidade dos dados do carrinho</h4>
            <div className="admin-kpi-grid">
              <article className="admin-kpi"><span>Com nome</span><strong>{number(consumerDataAudit.cart?.items_with_name)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com preço</span><strong>{number(consumerDataAudit.cart?.items_with_price)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com quantidade</span><strong>{number(consumerDataAudit.cart?.items_with_quantity)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com categoria</span><strong>{number(consumerDataAudit.cart?.items_with_category)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com origem identificada</span><strong>{number(consumerDataAudit.cart?.items_with_source)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com horário de captura</span><strong>{number(consumerDataAudit.cart?.items_with_capture_time)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com EAN/GTIN</span><strong>{number(consumerDataAudit.cart?.items_with_ean)} / {number(consumerDataAudit.cart?.items)}</strong></article>
              <article className="admin-kpi"><span>Com evidência de etiqueta</span><strong>{number(consumerDataAudit.cart?.items_with_label_evidence)} / {number(consumerDataAudit.cart?.items)}</strong></article>
            </div>
            <h4>Prontidão para inteligência B2B</h4>
            <p className="notice">{consumerDataAudit.commercial_readiness?.ready_for_b2b_cohort ? "A amostra atende ao critério mínimo e já possui itens fiscais." : "Ainda não há amostra suficiente para relatórios B2B. O mínimo definido é de 30 consumidores distintos e compras com itens fiscais."}</p>
            <p className="admin-footnote">Consentimento agregado ativo: {number(consumerDataAudit.aggregate_consent_active)} · Consentimento de localização ativo: {number(consumerDataAudit.location_consent_active)} · Amostra disponível: {number(consumerDataAudit.commercial_readiness?.distinct_consumers_available)} / {number(consumerDataAudit.commercial_readiness?.minimum_distinct_consumers)} consumidores.</p>
            {consumerDataAudit.truncated && <p className="admin-footnote">A consulta atingiu o limite de leitura; os totais podem estar incompletos e exigem paginação antes de serem usados em relatórios.</p>}
          </>}
        </div>
      )}

      {tab === "locations" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Localização compartilhada durante o uso</h3><span>{number(consumerLocations.count)} sessões ativas</span></div>
          <p className="notice">As coordenadas recebidas e a precisão reportada pelo Android são visíveis somente ao proprietário do Manager, quando o consumidor concedeu a permissão de localização durante o uso. Cada posição expira após {consumerLocations.retention_minutes} minutos sem atualização; a revogação remove o registro imediatamente. O Manager cruza cada posição com mercados ativos e verificados cadastrados em até {consumerLocations.matching_radius_km || 10} km. Proximidade indica oportunidade comercial, não comprova visita ou compra.</p>
          <div className="admin-kpi-grid">
            <article className="admin-kpi"><span>Mercados verificados no cadastro</span><strong>{number(consumerLocations.verified_stores_in_registry)}</strong></article>
            <article className="admin-kpi"><span>Consumidores com mercados próximos</span><strong>{number(consumerLocations.consumers_with_nearby_verified_markets)}</strong></article>
            <article className="admin-kpi"><span>Referências de mercados próximos</span><strong>{number(consumerLocations.matched_nearby_market_references)}</strong></article>
          </div>
          {!consumerLocations.locations.length && <p className="notice">Nenhuma localização ativa foi compartilhada. O aplicativo precisa estar aberto, com a permissão nativa concedida e o compartilhamento de localização ativado.</p>}
          {consumerLocations.locations.map((location) => (
            <article className="admin-record" key={location.consumer_ref}>
              <div className="admin-record-main">
                <strong>{location.consumer_ref}</strong>
                <span>Latitude {Number(location.latitude).toFixed(6)} · Longitude {Number(location.longitude).toFixed(6)}</span>
                <small>Precisão informada: {location.accuracy_m == null ? "não disponível" : "±" + number(Math.round(location.accuracy_m)) + " m"} · Capturada em {location.captured_at ? new Date(location.captured_at).toLocaleString("pt-BR") : "—"}</small>
                <small>Expira em {location.expires_at ? new Date(location.expires_at).toLocaleTimeString("pt-BR") : "—"}</small>
              </div>
              <a className="secondary" href={"https://www.google.com/maps?q=" + encodeURIComponent(location.latitude + "," + location.longitude)} target="_blank" rel="noreferrer">Abrir posição no mapa</a>
              <div className="admin-record-main">
                <strong>Mercados verificados em até 10 km ({number(location.nearby_market_count)})</strong>
                {location.nearby_markets?.length ? location.nearby_markets.map((market) => (
                  <div className="admin-item" key={market.id}>
                    <div className="admin-record-main">
                      <span>{market.name || market.brand || "Mercado cadastrado"}{market.brand && market.name ? " · " + market.brand : ""}</span>
                      <small>{market.address || "Endereço não informado"}{market.city ? " · " + market.city : ""}{market.state ? "/" + market.state : ""} · {number(market.distance_km)} km</small>
                    </div>
                    <a className="secondary" href={"https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent((market.name || "mercado") + " " + (market.address || "") + " " + (market.city || "") + " " + (market.state || ""))} target="_blank" rel="noreferrer">Ver mercado</a>
                  </div>
                )) : <p className="notice">Nenhum mercado verificado cadastrado em até 10 km. Consulte a busca de mercados no mapa para identificar estabelecimentos ainda não cadastrados.</p>}
                <a className="secondary" href={location.market_search_url} target="_blank" rel="noreferrer">Buscar mercados próximos no mapa</a>
              </div>
            </article>
          ))}
        </div>
      )}

      {tab === "carts" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Carrinhos em andamento</h3><span>{number(consumerCarts.summary?.cart_items)} produtos no carrinho</span></div>
          <p className="notice">Estes produtos ainda não representam vendas. Eles permanecem separados do histórico de compras e do faturamento.</p>
          {!consumerCarts.accounts.length && <p className="notice">Nenhum carrinho disponível para esta conta. Dados de outras contas só aparecem com autorização de compartilhamento detalhado.</p>}
          {consumerCarts.accounts.map((account, accountIndex) => (
            <section className="admin-record" key={accountIndex}>
              <div className="admin-record-main">
                <strong>{account.scope === "sua_conta" ? "Carrinho da sua conta" : "Carrinho compartilhado com consentimento"}</strong>
                <small>Cadastro em {account.created_at ? new Date(account.created_at).toLocaleDateString("pt-BR") : "—"} · Atualizado em {account.updated_at ? new Date(account.updated_at).toLocaleString("pt-BR") : "data não informada"}</small>
              </div>
              {!!account.cart_items?.length && <>
                <h4>Produtos no carrinho ({account.cart_items.length})</h4>
                {account.cart_items.map((item, index) => (
                  <div className="admin-item" key={index}>
                    <div className="admin-record-main">
                      <span>{item.name} · {number(item.quantity)} {item.unit}{item.unit_price == null ? "" : " · " + money(item.unit_price) + " / un."}</span>
                      <small>Origem: {item.source || "não informada"} · Tipo de preço: {item.price_type || "não informado"}{item.captured_at ? " · Capturado em " + new Date(item.captured_at).toLocaleString("pt-BR") : ""} · Evidência de etiqueta: {item.has_label_evidence ? "disponível" : "não enviada"}{item.ean ? " · EAN " + item.ean : ""}</small>
                    </div>
                    <strong>{item.line_total == null ? "—" : money(item.line_total)}</strong>
                  </div>
                ))}
              </>}
              {!!account.shopping_list_items?.length && <>
                <h4>Lista de compras ({account.shopping_list_items.length})</h4>
                {account.shopping_list_items.map((item, index) => (
                  <div className="admin-item" key={index}><span>{item.name} · {number(item.quantity)} {item.unit}</span><strong>{item.unit_price == null ? "Sem preço" : money(item.unit_price)}</strong></div>
                ))}
              </>}
            </section>
          ))}
          <p className="admin-footnote">A conta proprietária pode consultar os próprios dados. Carrinhos de outros consumidores só são exibidos quando há consentimento detalhado ativo. A visualização não altera nem finaliza compras.</p>
        </div>
      )}

      {tab === "reports" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Shopper Insights B2B</h3><span>Relatório analítico v1.0</span></div>
          <div className="admin-finance-form">
            <label>Período<select value={reportPeriod} onChange={(e) => setReportPeriod(e.target.value)}><option value="30">30 dias</option><option value="90">90 dias</option><option value="180">180 dias</option><option value="365">365 dias</option></select></label>
            <label>UF<input value={reportState} onChange={(e) => setReportState(e.target.value)} maxLength={2} placeholder="SP" /></label>
            <label>Região<input value={reportRegion} onChange={(e) => setReportRegion(e.target.value)} maxLength={20} placeholder="Sudeste" /></label>
            <label>Cidade<input value={reportCity} onChange={(e) => setReportCity(e.target.value)} maxLength={120} placeholder="Campinas" /></label>
            <label>Bandeira<input value={reportBrand} onChange={(e) => setReportBrand(e.target.value)} maxLength={120} placeholder="Rede" /></label>
            <label>Categoria<input value={reportCategory} onChange={(e) => setReportCategory(e.target.value)} maxLength={120} placeholder="Mercearia" /></label>
            <button type="button" disabled={busyId === "report"} onClick={generateReport}>{busyId === "report" ? "Gerando..." : "Gerar relatório"}</button>
          </div>
          <div className="admin-report-history">
            <button type="button" className="secondary" disabled={busyId === "report-history"} onClick={loadReportHistory}>{busyId === "report-history" ? "Carregando histórico..." : "Carregar histórico salvo"}</button>
            {reportHistory.map((saved) => <div className="admin-report-history-row" key={saved.report_id}>
              <span><strong>{saved.data_status}</strong> · {saved.period_start ? new Date(saved.period_start).toLocaleDateString("pt-BR") : "—"} a {saved.period_end ? new Date(saved.period_end).toLocaleDateString("pt-BR") : "—"}</span>
              <button className="secondary" disabled={busyId === saved.report_id} onClick={() => openSavedReport(saved.report_id)}>Abrir</button>
            </div>)}
          </div>
          {!report && <p className="notice">Selecione os filtros e gere uma apuração. O motor usa somente compras validadas, consentidas e grupos com pelo menos 30 consumidores distintos.</p>}
          {report && <>
            <div className="admin-report-summary">
              <div><span>Status da apuração</span><strong>{report.report_metadata?.data_status || "—"}</strong></div>
              <div><span>Compras incluídas</span><strong>{report.report_metadata?.sample_size_receipts == null ? "—" : number(report.report_metadata.sample_size_receipts)}</strong></div>
              <div><span>Consumidores no recorte</span><strong>{report.report_metadata?.sample_size_consumers == null ? "—" : number(report.report_metadata.sample_size_consumers)}</strong></div>
              <div><span>Supermercados incluídos</span><strong>{report.executive_kpis?.stores_included == null ? "—" : number(report.executive_kpis.stores_included)}</strong></div>
              <div><span>Ticket médio</span><strong>{report.executive_kpis?.average_ticket_brl == null ? "—" : money(report.executive_kpis.average_ticket_brl)}</strong></div>
              <div><span>Vendas agregadas incluídas</span><strong>{report.executive_kpis?.aggregate_sales_total_brl == null ? "—" : money(report.executive_kpis.aggregate_sales_total_brl)}</strong></div>
            </div>
            <p className="admin-footnote">{report.message} Período: {report.report_metadata?.period}. Amostra mínima: {report.report_metadata?.minimum_distinct_users} consumidores.</p>
            <div className="admin-list-heading"><h4>Desempenho de produtos</h4><div className="admin-report-export"><button className="secondary" disabled={busyId === "report-json"} onClick={downloadReportJson}>{busyId === "report-json" ? "Exportando..." : "Exportar JSON"}</button><button className="secondary" disabled={busyId === "report-pdf"} onClick={downloadReportPdf}>{busyId === "report-pdf" ? "Gerando PDF..." : "Baixar PDF"}</button></div></div>
            {!report.product_performance?.length && <p className="notice">Sem dados de produtos elegíveis neste recorte.</p>}
            {(report.product_performance || []).map((item, index) => <article className="admin-record" key={index}>
              <div className="admin-record-main"><strong>{item.product}</strong><span>{item.category} · {item.store}</span><small>{number(item.distinct_consumers)} consumidores elegíveis · quantidade {item.quantity_total}</small></div>
              <strong className="admin-record-total">{item.average_unit_price_brl == null ? "—" : money(item.average_unit_price_brl)}</strong>
            </article>)}
            <p className="admin-footnote">Afinidade de cesta, Share of Wallet, elasticidade, canibalização, mapa temporal, churn e migração permanecem explicitamente indisponíveis nesta versão do motor. Não são estimados nem simulados.</p>
          </>}
        </div>
      )}

      {tab === "catalog" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Catálogo de produtos</h3><span>{catalogItems.length} itens · limite 200</span></div>
          <form className="admin-finance-form" onSubmit={createCatalogItem}>
            <label>Produto<input required value={catalogName} onChange={(e) => setCatalogName(e.target.value)} maxLength={160} placeholder="Nome do produto" /></label>
            <label>Código interno / EAN/GTIN<input value={catalogSku} onChange={(e) => setCatalogSku(e.target.value)} maxLength={100} placeholder="Código do produto" /></label>
            <label>Categoria<input value={catalogCategory} onChange={(e) => setCatalogCategory(e.target.value)} maxLength={80} /></label>
            <label>Unidade<input value={catalogUnit} onChange={(e) => setCatalogUnit(e.target.value)} maxLength={20} /></label>
            <label>Preço de referência (R$)<input type="number" min="0" step="0.01" value={catalogPrice} onChange={(e) => setCatalogPrice(e.target.value)} /></label>
            <button type="submit" disabled={busyId === "catalog"}>{busyId === "catalog" ? "Salvando..." : "Adicionar produto"}</button>
          </form>
          {!catalogItems.length && <p className="notice">Catálogo vazio. Cadastre produtos para iniciar a normalização e gestão interna.</p>}
          {catalogItems.map((item) => <article className="admin-record" key={item.id}>
            <div className="admin-record-main"><strong>{item.name}</strong><span>{item.category} · {item.sku || "Sem EAN/SKU"} · {item.unit}</span><small>{item.status === "active" ? "Ativo" : item.status}</small></div>
            <strong className="admin-record-total">{item.reference_price == null ? "Sem preço" : money(item.reference_price)}</strong>
          </article>)}
          <p className="admin-footnote">O código é armazenado como informado; a validação formal do dígito verificador EAN/GTIN ainda precisa ser concluída. Preço de referência não é preço de prateleira observado.</p>
        </div>
      )}

      {tab === "partners" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Parceiros comerciais</h3><span>{partners.length} cadastros · limite 200</span></div>
          <form className="admin-finance-form" onSubmit={createPartner}>
            <label>Empresa<input required value={partnerName} onChange={(e) => setPartnerName(e.target.value)} maxLength={160} placeholder="Nome da empresa ou rede" /></label>
            <label>Contato<input value={partnerContact} onChange={(e) => setPartnerContact(e.target.value)} maxLength={120} placeholder="Responsável" /></label>
            <label>E-mail<input type="email" value={partnerEmail} onChange={(e) => setPartnerEmail(e.target.value)} maxLength={254} placeholder="contato@empresa.com" /></label>
            <label>Cidade<input value={partnerCity} onChange={(e) => setPartnerCity(e.target.value)} maxLength={100} /></label>
            <label>UF<input value={partnerState} onChange={(e) => setPartnerState(e.target.value)} maxLength={2} placeholder="SP" /></label>
            <button type="submit" disabled={busyId === "partner"}>{busyId === "partner" ? "Salvando..." : "Cadastrar prospect"}</button>
          </form>
          {!partners.length && <p className="notice">Nenhum parceiro cadastrado.</p>}
          {partners.map((partner) => <article className="admin-record" key={partner.id}>
            <div className="admin-record-main"><strong>{partner.name}</strong><span>{[partner.city, partner.state].filter(Boolean).join(" / ")} · {partner.status}</span><small>{partner.contact_name || "Contato não informado"} · {partner.email || "E-mail não informado"}</small></div>
          </article>)}
          <p className="admin-footnote">Cadastros iniciam como prospect. A ativação comercial e o compartilhamento de relatórios exigem contratos, finalidade definida e controles LGPD.</p>
        </div>
      )}

      {tab === "finance" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Livro financeiro</h3><span>{financeRows.length} lançamentos · limite 200</span></div>
          <form className="admin-finance-form" onSubmit={createFinanceEntry}>
            <label>Tipo<select value={financeType} onChange={(e) => setFinanceType(e.target.value)}><option value="expense">Despesa</option><option value="income">Receita</option></select></label>
            <label>Categoria<input required value={financeCategory} onChange={(e) => setFinanceCategory(e.target.value)} maxLength={80} placeholder="Ex.: infraestrutura" /></label>
            <label>Descrição<input value={financeDescription} onChange={(e) => setFinanceDescription(e.target.value)} maxLength={500} placeholder="Descrição do lançamento" /></label>
            <label>Valor (R$)<input required type="number" min="0.01" step="0.01" value={financeAmount} onChange={(e) => setFinanceAmount(e.target.value)} /></label>
            <label>Data<input required type="date" value={financeDate} onChange={(e) => setFinanceDate(e.target.value)} /></label>
            <button type="submit" disabled={busyId === "finance"}>{busyId === "finance" ? "Salvando..." : "Registrar lançamento"}</button>
          </form>
          {financeRows.length === 0 && <p className="notice">Nenhum lançamento financeiro registrado.</p>}
          {financeRows.map((row) => {
            const isTest = /teste|test/i.test(`${row.category} ${row.description}`);
            return <article className="admin-record" key={row.id}>
              <div className="admin-record-main"><strong>{row.category} {isTest ? "· Registro de teste" : ""}</strong><span>{row.description || "Sem descrição"} · {row.occurred_on}</span><small>{row.entry_type === "income" ? "Receita registrada" : "Despesa registrada"}</small></div>
              <strong className="admin-record-total">{row.entry_type === "income" ? "+" : "−"}{money(row.amount)}</strong>
            </article>;
          })}
          <p className="admin-footnote">Lançamentos são registros administrativos, não confirmação bancária nem faturamento auditado. Registros identificados como teste são exibidos separadamente e não devem ser tratados como resultado financeiro real.</p>
        </div>
      )}

      {tab === "audit" && !loading && (
        <div className="admin-list">
          <div className="admin-list-heading"><h3>Trilha de auditoria</h3><span>{auditRows.length} eventos · limite 100</span></div>
          {!auditRows.length && <p className="notice">Nenhuma ação de auditoria registrada.</p>}
          {auditRows.map((row) => <article className="admin-record" key={row.id}>
            <div className="admin-record-main"><strong>{row.module} · {row.action}</strong><span>{row.summary || "Sem resumo"}</span><small>{new Date(row.created_at).toLocaleString("pt-BR")} · Registro {row.record_id || "sem referência"}</small></div>
          </article>)}
          <div className="admin-list-heading"><h3>Auditorias fiscais por imagem</h3><span>{receiptImageAudits.length} registros</span></div>
          {!receiptImageAudits.length && <p className="notice">Nenhuma leitura de cupom por imagem foi registrada.</p>}
          {receiptImageAudits.map((row) => <article className="admin-record" key={row.id}>
            <div className="admin-record-main">
              <strong>{row.audit_status === "validated" ? "Auditoria validada" : row.audit_status === "divergence" ? "Divergência identificada" : row.audit_status === "needs_review" ? "Revisão necessária" : "Cupom extraído · aguardando comparativo"}</strong>
              <span>{Array.isArray(row.extracted_items) ? row.extracted_items.length : 0} itens · {row.total_amount == null ? "Total não identificado" : money(row.total_amount)}</span>
              <small>{row.created_at ? new Date(row.created_at).toLocaleString("pt-BR") : "Data não informada"} · Motor: {row.provider || "IA"}</small>
            </div>
            <strong className="admin-record-total">{row.audit_status === "divergence" ? "Verificar diferenças" : row.audit_status === "validated" ? "Sem divergências" : "Pendente"}</strong>
          </article>)}
          <p className="admin-footnote">Registros operacionais de auditoria. A imagem original do cupom não é armazenada nesta tabela nem exibida a parceiros comerciais.</p>
          <p className="admin-footnote">A trilha é somente leitura nesta tela. Acesso e alterações seguem as políticas RLS do Supabase.</p>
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
