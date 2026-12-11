import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

function StartupErrorScreen({ error }) {
  const detail = error?.message || String(error || "Erro desconhecido");
  return (
    <main style={{ minHeight: "100dvh", display: "grid", placeItems: "center", padding: 24, boxSizing: "border-box", background: "#080d16", color: "#eaf4ff", fontFamily: "system-ui, sans-serif" }}>
      <section style={{ width: "min(100%, 520px)", padding: 24, border: "1px solid #d66b6b66", borderRadius: 18, background: "#111c2a" }}>
        <h1 style={{ marginTop: 0, fontSize: 21 }}>Não foi possível iniciar o JustPay</h1>
        <p style={{ color: "#b7c7d8", lineHeight: 1.6 }}>O aplicativo encontrou um erro durante a inicialização. Seus dados locais não foram apagados. Envie o diagnóstico abaixo ao suporte Innova XR.</p>
        <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", padding: 12, borderRadius: 10, background: "#080d16", color: "#ffbcbc", fontSize: 12 }}>{detail}</pre>
        <button onClick={() => window.location.reload()} style={{ minHeight: 44, width: "100%", border: 0, borderRadius: 10, background: "#80dfff", color: "#071321", fontWeight: 800 }}>Tentar abrir novamente</button>
      </section>
    </main>
  );
}

class GlobalErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
    this.handleGlobalError = event => this.setState({ error: event?.detail?.error || new Error("Falha JavaScript durante a inicialização.") });
  }
  static getDerivedStateFromError(error) { return { error }; }
  componentDidMount() { window.addEventListener("justpay:startup-error", this.handleGlobalError); }
  componentWillUnmount() { window.removeEventListener("justpay:startup-error", this.handleGlobalError); }
  componentDidCatch(error, info) { console.error("[JustPay startup]", error, info?.componentStack || ""); }
  render() { return this.state.error ? <StartupErrorScreen error={this.state.error} /> : this.props.children; }
}

window.addEventListener("error", event => {
  const error = event.error || new Error(event.message || "Erro JavaScript não identificado.");
  window.dispatchEvent(new CustomEvent("justpay:startup-error", { detail: { error } }));
});
window.addEventListener("unhandledrejection", event => {
  const error = event.reason instanceof Error ? event.reason : new Error(String(event.reason || "Promise rejeitada sem tratamento."));
  window.dispatchEvent(new CustomEvent("justpay:startup-error", { detail: { error } }));
});

const mount = document.getElementById("root");
if (!mount) {
  document.body.innerHTML = '<main style="min-height:100vh;padding:24px;background:#080d16;color:#eaf4ff;font:16px system-ui"><h1>JustPay: ponto de montagem ausente</h1><p>O elemento #root não foi encontrado em index.html.</p></main>';
} else {
  createRoot(mount).render(<React.StrictMode><GlobalErrorBoundary><App /></GlobalErrorBoundary></React.StrictMode>);
}
