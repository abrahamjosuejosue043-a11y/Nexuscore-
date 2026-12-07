import React, { Suspense, lazy, useState } from "react";
import { supabase, supabaseConfigured } from "./lib/supabase.js";
const SupermarketMap = lazy(() => import("./SupermarketMap.jsx"));
import ManagerCopilot from "./ManagerCopilot.jsx";
import AdminOperations from "./AdminOperations.jsx";

const modules = [
  ["Catálogo e preços", "Cadastro, normalização EAN/GTIN, histórico e qualidade de preços"],
  ["Relatórios Shopper Insights B2B", "Motor analítico, contrato JSON, metodologia e exportação PDF"],
  ["Parceiros comerciais", "Cadastro, relacionamento, status e controles por parceiro"],
  ["Configurações e integrações", "Ambientes, integrações, alertas e governança operacional"]
];

export default function App() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [membership, setMembership] = useState(null);
  const [sessionEmail, setSessionEmail] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function signIn(event) {
    event.preventDefault();
    if (!supabase) return;
    setBusy(true);
    setMessage("");
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) {
      setMessage("Não foi possível entrar. Verifique as credenciais.");
      setBusy(false);
      return;
    }

    const { data: member, error: memberError } = await supabase
      .from("manager_memberships")
      .select("role, active")
      .eq("auth_user_id", data.user.id)
      .eq("active", true)
      .maybeSingle();

    if (memberError || !member) {
      await supabase.auth.signOut();
      setMessage("Esta conta não possui autorização ativa para o JustPay Manager.");
      setBusy(false);
      return;
    }

    setMembership(member);
    setSessionEmail(data.user.email ?? email);
    setBusy(false);
  }

  async function signOut() {
    if (supabase) await supabase.auth.signOut();
    setMembership(null);
    setSessionEmail("");
  }

  if (!supabaseConfigured) {
    return (
      <main className="screen">
        <section className="panel">
          <div className="brand-mark">JP</div>
          <p className="eyebrow">PAINEL ADMINISTRATIVO</p>
          <h1>JustPay Manager</h1>
          <p className="muted">A estrutura inicial está pronta. Configure VITE_SUPABASE_URL e VITE_SUPABASE_ANON_KEY no arquivo .env.local para conectar um projeto Supabase de desenvolvimento.</p>
          <p className="notice">Nenhuma conexão de produção foi configurada.</p>
        </section>
      </main>
    );
  }

  if (!membership) {
    return (
      <main className="screen">
        <section className="panel login-panel">
          <div className="brand-mark">JP</div>
          <p className="eyebrow">CENTRO DE COMANDO</p>
          <h1>JustPay Manager</h1>
          <p className="muted">Acesso exclusivo para integrantes autorizados da equipe.</p>
          <form onSubmit={signIn}>
            <label htmlFor="email">E-mail</label>
            <input id="email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
            <label htmlFor="password">Senha</label>
            <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            {message && <p className="error" role="alert">{message}</p>}
            <button type="submit" disabled={busy}>{busy ? "Verificando..." : "Entrar"}</button>
          </form>
          <p className="footnote">Cada integrante utiliza sua própria conta. O proprietário controla a autorização e as funções da equipe.</p>
        </section>
      </main>
    );
  }

  return (
    <main className="dashboard">
      <header className="topbar">
        <div className="brand"><span className="brand-mark small">JP</span><div><strong>JustPay Manager</strong><small>Centro de comando</small></div></div>
        <div className="account"><span>{sessionEmail} · {membership.role}</span><button className="secondary" onClick={signOut}>Sair</button></div>
      </header>
      <section className="welcome">
        <p className="eyebrow">AMBIENTE ADMINISTRATIVO</p>
        <h1>Central de comando</h1>
        <p className="muted">Seu assistente principal para analisar a plataforma, consultar indicadores autorizados e acompanhar a inteligência comercial.</p>
      </section>
      <ManagerCopilot />
      <Suspense fallback={<section className="map-section"><p className="muted">Carregando mapa e inteligência geográfica...</p></section>}><SupermarketMap /></Suspense>
      <AdminOperations role={membership.role} />
      <details className="planned-modules">
        <summary>Próximos módulos em desenvolvimento <span>Escopo ainda pendente</span></summary>
        <section className="module-grid">
          {modules.map(([title, description]) => (
            <article className="module-card" key={title}>
              <h2>{title}</h2>
              <p>{description}</p>
              <span className="status">Em implantação</span>
            </article>
          ))}
        </section>
      </details>
      <p className="footnote dashboard-note">O painel apresenta somente informações disponíveis e verificadas. Métricas sem dados permanecem vazias.</p>
    </main>
  );
}
