import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");

function markerPopup(store) {
  const content = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = store.name || "Supermercado";
  const brand = document.createElement("div");
  brand.textContent = store.brand || "";
  const address = document.createElement("div");
  address.textContent = [store.address, store.city, store.state].filter(Boolean).join(", ");
  const status = document.createElement("small");
  status.textContent = "Cadastro verificado";
  content.append(title, brand, address, status);
  return content;
}

export default function SupermarketMap() {
  const mapElement = useRef(null);
  const mapInstance = useRef(null);
  const markersLayer = useRef(null);
  const [stores, setStores] = useState([]);
  const [summary, setSummary] = useState({ verified: 0, mapped: 0, without_coordinates: 0 });
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    let cancelled = false;
    async function loadStores() {
      setStatus("loading");
      setError("");
      try {
        const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
        const token = data?.session?.access_token;
        if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
        const response = await fetch(`${API_BASE}/api/manager/stores/map`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.detail || "Não foi possível carregar os supermercados.");
        if (!cancelled) {
          setStores(Array.isArray(payload.stores) ? payload.stores : []);
          setSummary(payload.summary || { verified: 0, mapped: 0, without_coordinates: 0 });
          setStatus("ready");
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Falha ao carregar o mapa.");
          setStatus("error");
        }
      }
    }
    loadStores();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!mapElement.current || mapInstance.current) return;
    const map = L.map(mapElement.current, { scrollWheelZoom: false }).setView([-14.2, -51.9], 4);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(map);
    mapInstance.current = map;
    markersLayer.current = L.layerGroup().addTo(map);
    return () => {
      map.remove();
      mapInstance.current = null;
      markersLayer.current = null;
    };
  }, []);

  const visibleStores = stores.filter((store) => {
    const term = search.trim().toLocaleLowerCase("pt-BR");
    return !term || [store.name, store.brand, store.city, store.state, store.address]
      .some((value) => String(value || "").toLocaleLowerCase("pt-BR").includes(term));
  });

  useEffect(() => {
    if (!mapInstance.current || !markersLayer.current) return;
    markersLayer.current.clearLayers();
    const bounds = [];
    visibleStores.forEach((store) => {
      const lat = Number(store.latitude);
      const lng = Number(store.longitude);
      if (!Number.isFinite(lat) || !Number.isFinite(lng)) return;
      const marker = L.marker([lat, lng], {
        icon: L.divIcon({ className: "", html: '<span class="store-marker"></span>', iconSize: [18, 18], iconAnchor: [9, 9] })
      }).addTo(markersLayer.current);
      marker.bindPopup(markerPopup(store));
      marker.on("click", () => setSelected(store));
      bounds.push([lat, lng]);
    });
    if (bounds.length) mapInstance.current.fitBounds(bounds, { padding: [28, 28], maxZoom: 12 });
    else mapInstance.current.setView([-14.2, -51.9], 4);
  }, [visibleStores]);

  return (
    <section className="map-section">
      <div className="map-heading">
        <div>
          <p className="eyebrow">INTELIGÊNCIA GEOGRÁFICA</p>
          <h2>Mapa de supermercados</h2>
          <p className="muted">Unidades ativas com cadastro e localização verificados.</p>
        </div>
        <input className="map-search" aria-label="Buscar supermercado" placeholder="Buscar rede, cidade ou unidade" value={search} onChange={(event) => setSearch(event.target.value)} />
      </div>
      <div className="map-stats">
        <div><strong>{summary.verified}</strong><span>Unidades verificadas</span></div>
        <div><strong>{summary.mapped}</strong><span>No mapa</span></div>
        <div><strong>{summary.without_coordinates}</strong><span>Sem coordenadas</span></div>
      </div>
      {status === "loading" && <p className="map-message">Carregando unidades verificadas…</p>}
      {status === "error" && <p className="map-message map-error" role="alert">{error}</p>}
      <div className="map-canvas" ref={mapElement} role="application" aria-label="Mapa interativo de supermercados" />
      {status === "ready" && stores.length === 0 && <p className="map-message">Ainda não existem supermercados verificados cadastrados. O mapa não exibirá pontos fictícios.</p>}
      {selected && <div className="selected-store"><strong>{selected.name}</strong><span>{selected.brand} · {[selected.city, selected.state].filter(Boolean).join(" / ")}</span><button type="button" className="secondary" onClick={() => setSelected(null)}>Fechar detalhes</button></div>}
      <p className="map-footnote">Os marcadores representam estabelecimentos cadastrados, não consumidores nem compras. Dados comerciais serão exibidos somente após validação e agregação adequada.</p>
    </section>
  );
}
