import React from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

class StartupErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error) {
    console.error("JustPay Manager render error:", error);
  }

  render() {
    if (this.state.error) {
      return (
        <main className="screen">
          <section className="panel">
            <div className="brand-mark">JP</div>
            <p className="eyebrow">FALHA AO INICIAR</p>
            <h1>JustPay Manager</h1>
            <p className="muted">O painel encontrou um erro ao carregar. A mensagem técnica está abaixo para facilitar a correção.</p>
            <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", color: "#b42318", fontSize: 12 }}>{String(this.state.error?.message || this.state.error)}</pre>
            <button onClick={() => window.location.reload()}>Tentar novamente</button>
          </section>
        </main>
      );
    }
    return this.props.children;
  }
}

const rootElement = document.getElementById("root");
const root = createRoot(rootElement);

root.render(
  <main className="screen">
    <section className="panel">
      <div className="brand-mark">JP</div>
      <p className="eyebrow">INICIALIZANDO</p>
      <h1>JustPay Manager</h1>
      <p className="muted">Carregando o ambiente administrativo…</p>
    </section>
  </main>
);

window.addEventListener("error", (event) => {
  console.error("JustPay Manager window error:", event.error || event.message);
});

window.addEventListener("unhandledrejection", (event) => {
  console.error("JustPay Manager async error:", event.reason);
});

import("./App.jsx")
  .then(({ default: App }) => {
    root.render(
      <StartupErrorBoundary>
        <App />
      </StartupErrorBoundary>
    );
  })
  .catch((error) => {
    console.error("JustPay Manager startup error:", error);
    root.render(
      <main className="screen">
        <section className="panel">
          <div className="brand-mark">JP</div>
          <p className="eyebrow">FALHA AO INICIAR</p>
          <h1>JustPay Manager</h1>
          <p className="muted">O navegador não conseguiu carregar um dos módulos do painel.</p>
          <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", color: "#b42318", fontSize: 12 }}>{String(error?.message || error)}</pre>
          <button onClick={() => window.location.reload()}>Tentar novamente</button>
        </section>
      </main>
    );
  });
