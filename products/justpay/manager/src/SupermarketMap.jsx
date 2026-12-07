import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import SpecificCommercialIndicators from "./SpecificCommercialIndicators.jsx";
import "maplibre-gl/dist/maplibre-gl.css";

const API_BASE = (import.meta.env.VITE_MANAGER_API_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const clean = (value) => String(value || "").trim();
const uniqueSorted = (values) => [...new Set(values.map(clean).filter(Boolean))].sort((a, b) => a.localeCompare(b, "pt-BR"));
const formatBRL = (value) => Number.isFinite(Number(value)) ? Number(value).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }) : "—";

const BRAZIL_STATES = [
  ["AC","Acre","Norte","12"],["AL","Alagoas","Nordeste","27"],["AP","Amapá","Norte","16"],["AM","Amazonas","Norte","13"],
  ["BA","Bahia","Nordeste","29"],["CE","Ceará","Nordeste","23"],["DF","Distrito Federal","Centro-Oeste","53"],["ES","Espírito Santo","Sudeste","32"],
  ["GO","Goiás","Centro-Oeste","52"],["MA","Maranhão","Nordeste","21"],["MT","Mato Grosso","Centro-Oeste","51"],["MS","Mato Grosso do Sul","Centro-Oeste","50"],
  ["MG","Minas Gerais","Sudeste","31"],["PA","Pará","Norte","15"],["PB","Paraíba","Nordeste","25"],["PR","Paraná","Sul","41"],
  ["PE","Pernambuco","Nordeste","26"],["PI","Piauí","Nordeste","22"],["RJ","Rio de Janeiro","Sudeste","33"],["RN","Rio Grande do Norte","Nordeste","24"],
  ["RS","Rio Grande do Sul","Sul","43"],["RO","Rondônia","Norte","11"],["RR","Roraima","Norte","14"],["SC","Santa Catarina","Sul","42"],
  ["SP","São Paulo","Sudeste","35"],["SE","Sergipe","Nordeste","28"],["TO","Tocantins","Norte","17"]
].map(([code,name,region,ibgeId]) => ({code,name,region,ibgeId,verified_stores:0}));
const BRAZIL_REGIONS = ["Norte","Nordeste","Centro-Oeste","Sudeste","Sul"].map((name) => ({
  name,
  states: BRAZIL_STATES.filter((state) => state.region === name).length,
  verified_stores: 0
}));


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
  const markersLayer = useRef([]);
  const [stores, setStores] = useState([]);
  const [summary, setSummary] = useState({ verified: 0, mapped: 0, without_coordinates: 0 });
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [regionFilter, setRegionFilter] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [geography, setGeography] = useState({ regions: [], states: [], cities: [], brands: [], verified_store_count: 0 });
  const [cityCatalog, setCityCatalog] = useState([]);
  const [cityCatalogStatus, setCityCatalogStatus] = useState("idle");
  const [cityFilter, setCityFilter] = useState("");
  const [brandFilter, setBrandFilter] = useState("");
  const [unitFilter, setUnitFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [selected, setSelected] = useState(null);
  const [periodDays, setPeriodDays] = useState("90");
  const [indicators, setIndicators] = useState({ stores: [], regions: [], products: [], distinct_consumers: null, events_analyzed: null, minimum_distinct_users: 30, data_status: "loading" });
  const [indicatorStatus, setIndicatorStatus] = useState("loading");
  const [indicatorError, setIndicatorError] = useState("");
  const [mapUpdatedAt, setMapUpdatedAt] = useState(null);
  const [mapTarget, setMapTarget] = useState(null);
  const [mapSearchStatus, setMapSearchStatus] = useState("idle");
  const [mapReady, setMapReady] = useState(false);
  const [historySnapshots, setHistorySnapshots] = useState([]);
  const [historyFrom, setHistoryFrom] = useState("");
  const [historyTo, setHistoryTo] = useState("");
  const [historyDataStatus, setHistoryDataStatus] = useState("");
  const [historyCount, setHistoryCount] = useState(0);
  const [historySeries, setHistorySeries] = useState([]);
  const [historySeriesStatus, setHistorySeriesStatus] = useState("idle");
  const [selectedHistorySnapshot, setSelectedHistorySnapshot] = useState(null);
  const [historyStatus, setHistoryStatus] = useState("idle");
  const [historyMessage, setHistoryMessage] = useState("");
  const [historyIntegrityStatus, setHistoryIntegrityStatus] = useState("idle");
  const [historyIntegrityResult, setHistoryIntegrityResult] = useState(null);
  const [comparisonDimension, setComparisonDimension] = useState("store");
  const [comparisonData, setComparisonData] = useState({ data_status: "loading", comparisons: [], count: 0, message: "" });
  const [comparisonStatus, setComparisonStatus] = useState("idle");
  const [comparisonError, setComparisonError] = useState("");

  useEffect(() => {
    let cancelled = false;
    let refreshing = false;
    async function loadMapData() {
      if (refreshing || document.visibilityState === "hidden") return;
      refreshing = true;
      setError("");
      try {
        const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
        const token = data?.session?.access_token;
        if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
        const headers = { Authorization: `Bearer ${token}` };
        const options = { headers, cache: "no-store" };
        const [mapResult, indicatorResult, geographyResult] = await Promise.allSettled([
          fetch(`${API_BASE}/api/manager/stores/map`, options),
          fetch(`${API_BASE}/api/manager/map/indicators?period_days=${periodDays}`, options),
          fetch(`${API_BASE}/api/manager/intelligence/geography`, options)
        ]);
        if (cancelled) return;
        if (mapResult.status === "fulfilled") {
          const response = mapResult.value;
          const payload = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(payload.detail || "Não foi possível carregar os supermercados.");
          setStores(Array.isArray(payload.stores) ? payload.stores : []);
          setSummary(payload.summary || { verified: 0, mapped: 0, without_coordinates: 0 });
          setStatus("ready");
          setMapUpdatedAt(payload.updated_at || new Date().toISOString());
        } else {
          throw mapResult.reason || new Error("Falha ao atualizar o mapa.");
        }
        if (geographyResult.status === "fulfilled") {
          const response = geographyResult.value;
          const payload = await response.json().catch(() => ({}));
          if (response.ok) setGeography(payload);
        }
        if (indicatorResult.status === "fulfilled") {
          const response = indicatorResult.value;
          const payload = await response.json().catch(() => ({}));
          if (!response.ok) {
            setIndicatorStatus("error");
            setIndicatorError(payload.detail || "Indicadores comerciais indisponíveis.");
          } else {
            setIndicators(payload);
            setIndicatorStatus("ready");
            setIndicatorError("");
          }
        } else {
          setIndicatorStatus("error");
          setIndicatorError(indicatorResult.reason?.message || "Falha ao atualizar indicadores.");
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Falha ao carregar o mapa.");
          setStatus("error");
        }
      } finally {
        refreshing = false;
      }
    }
    loadMapData();
    const refreshTimer = window.setInterval(loadMapData, 5 * 60 * 1000);
    const handleVisibility = () => { if (document.visibilityState === "visible") loadMapData(); };
    document.addEventListener("visibilitychange", handleVisibility);
    return () => {
      cancelled = true;
      window.clearInterval(refreshTimer);
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [periodDays]);

  useEffect(() => {
    if (!stateFilter) {
      setCityCatalog([]);
      setCityCatalogStatus("idle");
      return undefined;
    }
    const controller = new AbortController();
    setCityCatalog([]);
    setCityCatalogStatus("loading");
    fetch(`https://servicodados.ibge.gov.br/api/v1/localidades/estados/${encodeURIComponent(stateFilter)}/municipios?orderBy=nome`, {
      signal: controller.signal,
      headers: { Accept: "application/json" }
    })
      .then((response) => {
        if (!response.ok) throw new Error("Catálogo de municípios indisponível.");
        return response.json();
      })
      .then((items) => {
        setCityCatalog(Array.isArray(items) ? items.map((item) => ({ id: String(item.id), name: item.nome })).filter((item) => item.id && item.name) : []);
        setCityCatalogStatus("ready");
      })
      .catch((err) => {
        if (err.name !== "AbortError") setCityCatalogStatus("error");
      });
    return () => controller.abort();
  }, [stateFilter]);

  useEffect(() => {
    if (!mapElement.current || mapInstance.current) return;
    const map = new maplibregl.Map({
      container: mapElement.current,
      style: "https://tiles.openfreemap.org/styles/liberty",
      center: [-51.9, -14.2],
      zoom: 4,
      attributionControl: true
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
    mapInstance.current = map;
    markersLayer.current = [];
    const handleMapLoad = () => setMapReady(true);
    map.on("load", handleMapLoad);
    if (map.loaded()) setMapReady(true);
    return () => {
      map.off("load", handleMapLoad);
      setMapReady(false);
      markersLayer.current.forEach((marker) => marker.remove());
      markersLayer.current = [];
      map.remove();
      mapInstance.current = null;
    };
  }, []);

  const states = geography.states?.length ? geography.states : BRAZIL_STATES;
  const cities = stateFilter
    ? (cityCatalogStatus === "ready" ? cityCatalog : uniqueSorted((geography.cities || [])
      .filter((city) => city.state === stateFilter).map((city) => city.name)).map((name) => ({ id: "", name })))
    : [];
  const brands = uniqueSorted([...(geography.brands || []), ...stores.map((store) => store.brand)]);
  const categories = uniqueSorted((indicators.products || []).map((product) => product.category));
  const hasNonGeographicFilter = Boolean(brandFilter || unitFilter || categoryFilter);
  const filteredProducts = (indicators.products || []).filter((product) => {
    const indicatorStore = (indicators.stores || []).find((store) => String(store.store_id) === String(product.store_id));
    const mappedStore = stores.find((store) => String(store.id) === String(product.store_id));
    const storeInfo = indicatorStore || mappedStore;
    const productState = clean(storeInfo?.state);
    const productCity = clean(storeInfo?.city);
    const productBrand = clean(storeInfo?.brand);
    const productRegion = states.find((state) => state.code === productState)?.region || "";
    return (!categoryFilter || clean(product.category) === categoryFilter)
      && (!stateFilter || productState === stateFilter)
      && (!regionFilter || productRegion === regionFilter)
      && (!cityFilter || productCity === cityFilter)
      && (!brandFilter || productBrand === brandFilter)
      && (!unitFilter || clean(product.store_name) === unitFilter);
  });
  const filteredRegions = (indicators.regions || []).filter((region) =>
    (!stateFilter || clean(region.state) === stateFilter)
    && (!regionFilter || clean(region.region) === regionFilter)
  );
  const units = uniqueSorted(stores
    .filter((store) => (!stateFilter || clean(store.state) === stateFilter)
      && (!cityFilter || clean(store.city) === cityFilter)
      && (!brandFilter || clean(store.brand) === brandFilter))
    .map((store) => store.name));

  const visibleStores = stores.filter((store) => {
    const term = appliedSearch.trim().toLocaleLowerCase("pt-BR");
    const matchesSearch = !term || [store.name, store.brand, store.city, store.state, store.address]
      .some((value) => String(value || "").toLocaleLowerCase("pt-BR").includes(term));
    return matchesSearch
      && (!regionFilter || states.find((state) => state.code === clean(store.state))?.region === regionFilter)
      && (!stateFilter || clean(store.state) === stateFilter)
      && (!cityFilter || clean(store.city) === cityFilter)
      && (!brandFilter || clean(store.brand) === brandFilter)
      && (!unitFilter || clean(store.name) === unitFilter);
  });

  async function applySearch() {
    const term = search.trim();
    setAppliedSearch(term);
    setSelected(null);
    setMapSearchStatus("loading");
    const stateName = states.find((state) => state.code === stateFilter)?.name || stateFilter;
    const place = cityFilter
      ? cityFilter + ", " + stateName + ", Brasil"
      : stateFilter
        ? stateName + ", Brasil"
        : term;
    if (!place) {
      setMapTarget(null);
      setMapSearchStatus("idle");
      return;
    }
    try {
      // Geocodificação baseada nos códigos oficiais do IBGE, sem depender do Photon.
      const normalize = (value) => String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("pt-BR").trim();
      let municipalityId = "";
      let municipalityLabel = "";
      const stateId = states.find((state) => state.code === stateFilter)?.ibgeId
        || BRAZIL_STATES.find((state) => state.code === stateFilter)?.ibgeId;
      if (cityFilter) {
        const selectedCity = cityCatalog.find((city) => typeof city === "object" && normalize(city.name) === normalize(cityFilter));
        municipalityId = selectedCity?.id || "";
        municipalityLabel = cityFilter;
      } else if (!stateFilter && term) {
        const lookupUrl = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios?nome=" + encodeURIComponent(term);
        const lookupResponse = await fetch(lookupUrl, { headers: { Accept: "application/json" } });
        if (!lookupResponse.ok) throw new Error("Catálogo geográfico do IBGE indisponível");
        const municipalities = await lookupResponse.json();
        const found = Array.isArray(municipalities)
          ? municipalities.find((item) => normalize(item.nome) === normalize(term))
            || municipalities.find((item) => normalize(item.nome).includes(normalize(term)))
          : null;
        if (found) {
          municipalityId = String(found.id);
          municipalityLabel = found.nome;
        }
      }
      let geoUrl = "";
      let zoom = 4;
      if (municipalityId) {
        geoUrl = "https://servicodados.ibge.gov.br/api/v3/malhas/municipios/" + municipalityId + "?formato=application/vnd.geo+json&qualidade=intermediaria";
        zoom = 11;
      } else if (stateFilter && stateId) {
        geoUrl = "https://servicodados.ibge.gov.br/api/v3/malhas/estados/" + stateId + "?formato=application/vnd.geo+json&qualidade=minima";
        zoom = 6;
      }
      if (!geoUrl) {
        setMapTarget(null);
        setMapSearchStatus("not_found");
        return;
      }
      const geoResponse = await fetch(geoUrl, { headers: { Accept: "application/geo+json, application/json" } });
      if (!geoResponse.ok) throw new Error("Malha territorial do IBGE indisponível");
      const geo = await geoResponse.json();
      const positions = [];
      const collect = (coordinates) => {
        if (!Array.isArray(coordinates)) return;
        if (coordinates.length >= 2 && Number.isFinite(Number(coordinates[0])) && Number.isFinite(Number(coordinates[1])) && !Array.isArray(coordinates[0])) {
          positions.push([Number(coordinates[0]), Number(coordinates[1])]);
          return;
        }
        coordinates.forEach(collect);
      };
      collect(geo?.features?.[0]?.geometry?.coordinates || geo?.geometry?.coordinates || []);
      if (!positions.length) throw new Error("A malha territorial não contém coordenadas utilizáveis");
      const west = Math.min(...positions.map((point) => point[0]));
      const east = Math.max(...positions.map((point) => point[0]));
      const south = Math.min(...positions.map((point) => point[1]));
      const north = Math.max(...positions.map((point) => point[1]));
      setMapTarget({ center: [(west + east) / 2, (south + north) / 2], zoom, label: municipalityLabel || place });
      setMapSearchStatus("ready");
    } catch {
      setMapTarget(null);
      setMapSearchStatus("error");
    }
  }

  async function loadCommercialComparisons() {
    setComparisonStatus("loading");
    setComparisonError("");
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const params = new URLSearchParams({
        dimension: comparisonDimension,
        period_days: periodDays
      });
      if (categoryFilter && comparisonDimension === "store") params.set("category", categoryFilter);
      if (stateFilter) params.set("state", stateFilter);
      if (regionFilter) params.set("region", regionFilter);
      if (cityFilter) params.set("city", cityFilter);
      if (brandFilter) params.set("brand", brandFilter);
      const response = await fetch(`${API_BASE}/api/manager/comparisons?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store"
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível carregar as comparações comerciais.");
      setComparisonData(payload);
      setComparisonStatus("ready");
    } catch (err) {
      setComparisonStatus("error");
      setComparisonError(err.message || "Falha ao consultar comparações.");
    }
  }

  async function loadCommercialHistory() {
    setHistoryStatus("loading");
    setHistoryMessage("");
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const params = new URLSearchParams({ limit: "100", offset: "0" });
      if (historyFrom) params.set("captured_from", historyFrom);
      if (historyTo) params.set("captured_to", historyTo);
      if (historyDataStatus) params.set("data_status", historyDataStatus);
      const response = await fetch(`${API_BASE}/api/manager/commercial-history?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store"
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível consultar o histórico.");
      setHistorySnapshots(Array.isArray(payload.snapshots) ? payload.snapshots : []);
      setHistoryCount(Number(payload.count || 0));
      setHistoryStatus("ready");
    } catch (err) {
      setHistoryStatus("error");
      setHistoryMessage(err.message || "Falha ao consultar o histórico.");
    }
  }

  async function validateCommercialHistoryIntegrity() {
    setHistoryIntegrityStatus("loading");
    setHistoryIntegrityResult(null);
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const response = await fetch(API_BASE + "/api/manager/commercial-history/integrity", {
        headers: { Authorization: "Bearer " + token }, cache: "no-store"
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível validar a integridade do histórico.");
      setHistoryIntegrityResult(payload);
      setHistoryIntegrityStatus("ready");
    } catch (err) {
      setHistoryIntegrityStatus("error");
      setHistoryMessage(err.message || "Falha na validação da integridade histórica.");
    }
  }
  async function loadCommercialHistorySeries() {
    setHistorySeriesStatus("loading");
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const response = await fetch(`${API_BASE}/api/manager/commercial-history/series?period_days=365&limit=100`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store"
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível carregar a evolução histórica.");
      setHistorySeries(Array.isArray(payload.points) ? payload.points : []);
      setHistorySeriesStatus("ready");
    } catch (err) {
      setHistorySeriesStatus("error");
      setHistoryMessage(err.message || "Falha ao carregar a evolução histórica.");
    }
  }

  async function viewCommercialSnapshot(snapshotId) {
    setHistoryStatus("loading");
    setHistoryMessage("");
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const response = await fetch(`${API_BASE}/api/manager/commercial-history/${snapshotId}`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store"
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível abrir esta apuração.");
      if (payload.snapshot?.data_status !== "available") throw new Error("Esta apuração não contém indicadores disponíveis.");
      setSelectedHistorySnapshot(payload.snapshot);
      setHistoryStatus("ready");
    } catch (err) {
      setHistoryStatus("error");
      setHistoryMessage(err.message || "Falha ao abrir a apuração histórica.");
    }
  }

  async function captureCommercialSnapshot() {
    setHistoryStatus("saving");
    setHistoryMessage("");
    try {
      const { data } = await (await import("./lib/supabase.js")).supabase.auth.getSession();
      const token = data?.session?.access_token;
      if (!token) throw new Error("Sua sessão expirou. Entre novamente no Manager.");
      const response = await fetch(`${API_BASE}/api/manager/commercial-history/snapshots?period_days=${periodDays}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` }
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Não foi possível registrar o histórico.");
      if (!payload.saved && payload.status === "waiting_for_consumer_data") {
        setHistoryMessage("Estrutura pronta. Aguardando dados reais do JustPay.AI; nenhum registro fictício foi criado.");
        setHistoryStatus("ready");
        return;
      }
      if (!payload.saved && payload.status === "insufficient_anonymous_cohort") {
        setHistoryMessage(payload.message || "A amostra ainda não atingiu o mínimo de consumidores; nada foi gravado.");
        setHistoryStatus("ready");
        return;
      }
      setHistoryMessage("Apuração histórica registrada com dados agregados validados.");
      await loadCommercialHistory();
    } catch (err) {
      setHistoryStatus("error");
      setHistoryMessage(err.message || "Falha ao registrar o histórico.");
    }
  }

  function resetFilters() {
    setSearch("");
    setAppliedSearch("");
    setRegionFilter("");
    setStateFilter("");
    setCityFilter("");
    setBrandFilter("");
    setUnitFilter("");
    setCategoryFilter("");
    setMapTarget(null);
    setMapSearchStatus("idle");
    setSelected(null);
  }

  useEffect(() => {
    const map = mapInstance.current;
    if (!map || !mapReady) return;
    markersLayer.current.forEach((marker) => marker.remove());
    markersLayer.current = [];
    const bounds = [];
    visibleStores.forEach((store) => {
      const lat = Number(store.latitude);
      const lng = Number(store.longitude);
      if (!Number.isFinite(lat) || !Number.isFinite(lng)) return;
      const markerElement = document.createElement("div");
      const term = appliedSearch.trim().toLocaleLowerCase("pt-BR");
      const matchesAppliedSearch = !!term && [store.name, store.brand, store.city, store.state, store.address]
        .some((value) => String(value || "").toLocaleLowerCase("pt-BR").includes(term));
      markerElement.className = matchesAppliedSearch ? "store-marker store-marker--match" : "store-marker";
      markerElement.setAttribute("role", "button");
      markerElement.setAttribute("aria-label", store.name || "Supermercado verificado");
      const popup = new maplibregl.Popup({ offset: 18 }).setDOMContent(markerPopup(store));
      const marker = new maplibregl.Marker({ element: markerElement, anchor: "center" })
        .setLngLat([lng, lat]).setPopup(popup).addTo(map);
      markerElement.addEventListener("click", () => setSelected(store));
      markersLayer.current.push(marker);
      if (matchesAppliedSearch && visibleStores.length === 1) popup.addTo(map);
      bounds.push([lng, lat]);
    });
    if (mapTarget) {
      map.resize();
      map.flyTo({ center: mapTarget.center, zoom: mapTarget.zoom, essential: true, duration: 1200 });
    } else if (bounds.length === 1) map.flyTo({ center: bounds[0], zoom: 12, essential: true });
    else if (bounds.length > 1) {
      const fit = bounds.reduce((result, point) => result.extend(point), new maplibregl.LngLatBounds(bounds[0], bounds[0]));
      map.fitBounds(fit, { padding: 48, maxZoom: 12, duration: 700 });
    } else {
      map.flyTo({ center: [-51.9, -14.2], zoom: 4, essential: true });
    }
  }, [visibleStores, appliedSearch, mapTarget, mapReady]);

  const historyChartRows = historySeries
    .filter((point) => point.data_status === "available" && Number.isFinite(Number(point.metrics?.validated_purchase_events)))
    .map((point) => ({ ...point, value: Number(point.metrics.validated_purchase_events) }));
  const historyChartMin = Math.min(...historyChartRows.map((point) => point.value), 0);
  const historyChartMax = Math.max(...historyChartRows.map((point) => point.value), 1);
  const historyChartPoints = historyChartRows.map((point, index) => ({
    x: historyChartRows.length < 2 ? 12 : 12 + index * (376 / (historyChartRows.length - 1)),
    y: 112 - ((point.value - historyChartMin) / Math.max(1, historyChartMax - historyChartMin)) * 92,
    ...point
  }));

  return (
    <section className="map-section">
      <div className="map-heading">
        <div>
          <p className="eyebrow">INTELIGÊNCIA GEOGRÁFICA</p>
          <h2>Mapa de supermercados</h2>
          <p className="muted">Unidades ativas com cadastro e localização verificados.</p>
        </div>
        <form className="map-search-form" role="search" onSubmit={(event) => { event.preventDefault(); applySearch(); }}>
          <input className="map-search" aria-label="Buscar supermercado" placeholder="Buscar rede, cidade ou unidade" value={search} onChange={(event) => setSearch(event.target.value)} />
          <button type="submit" className="primary map-search-button">Buscar</button>
        </form>
      </div>

      <div className="map-period-filter">
        <label htmlFor="map-period">Período dos indicadores comerciais</label>
        <select id="map-period" value={periodDays} onChange={(event) => setPeriodDays(event.target.value)}>
          <option value="30">Últimos 30 dias</option>
          <option value="90">Últimos 90 dias</option>
          <option value="180">Últimos 180 dias</option>
          <option value="365">Últimos 12 meses</option>
        </select>
      </div>
      <div className="map-filters" aria-label="Filtros do mapa">
        <label>Região
          <select value={regionFilter} onChange={(event) => { setRegionFilter(event.target.value); setStateFilter(""); setCityFilter(""); setUnitFilter(""); }}>
            <option value="">Todas as regiões</option>
            {(geography.regions?.length ? geography.regions : BRAZIL_REGIONS).map((region) => <option key={region.name} value={region.name}>{region.name}</option>)}
          </select>
        </label>
        <label>Estado
          <select value={stateFilter} onChange={(event) => { setStateFilter(event.target.value); setCityFilter(""); setUnitFilter(""); }}>
            <option value="">Todos os estados</option>
            {states.filter((state) => !regionFilter || state.region === regionFilter).map((state) => <option key={state.code} value={state.code}>{state.name} ({state.code})</option>)}
          </select>
        </label>
        <label>Cidade
          <select value={cityFilter} onChange={(event) => { setCityFilter(event.target.value); setUnitFilter(""); }} disabled={!stateFilter || cityCatalogStatus === "loading" || !cities.length}>
            <option value="">{!stateFilter ? "Selecione um estado primeiro" : cityCatalogStatus === "loading" ? "Carregando municípios…" : "Todas as cidades"}</option>
            {cities.map((city) => <option key={city.id || city.name} value={city.name}>{city.name}</option>)}
          </select>
        </label>
        <label>Rede / bandeira
          <select value={brandFilter} onChange={(event) => { setBrandFilter(event.target.value); setUnitFilter(""); }}>
            <option value="">Todas as redes</option>
            {brands.map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
          {!brands.length && <small className="filter-hint">Disponível após o cadastro e a verificação das redes.</small>}
        </label>
        <label>Unidade
          <select value={unitFilter} onChange={(event) => setUnitFilter(event.target.value)}>
            <option value="">Todas as unidades</option>
            {units.length === 0 && <option value="" disabled>Sem unidades cadastradas</option>}
            {units.map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
        <label>Categoria de produto
          <select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
            <option value="">Todas as categorias</option>
            {categories.length === 0 && <option value="" disabled>Sem categorias disponíveis</option>}
            {categories.map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
        <button type="button" className="secondary map-reset" onClick={resetFilters}>Limpar filtros</button>
      </div>
      {cityCatalogStatus === "error" && stateFilter && <p className="map-message">Não foi possível carregar a lista oficial de municípios. Tente selecionar o estado novamente.</p>}
      <p className="map-filter-count">{visibleStores.length} unidade(s) correspondem aos filtros{appliedSearch ? ` · busca aplicada: “${appliedSearch}”` : ""}</p>
      {mapSearchStatus === "loading" && <p className="map-message">Localizando a cidade ou região no mapa…</p>}
      {mapSearchStatus === "ready" && mapTarget && <p className="map-message">Mapa centralizado em {mapTarget.label}. Marcadores aparecem somente para supermercados verificados.</p>}
      {mapSearchStatus === "not_found" && <p className="map-message">Não foi possível localizar esse termo no mapa. Confira a cidade ou o estado informado.</p>}
      {mapSearchStatus === "error" && <p className="map-message">O serviço de localização geográfica está temporariamente indisponível. Tente novamente.</p>}
      <div className="regional-overview" aria-label="Cobertura regional de supermercados verificados">
        <div className="regional-overview-heading"><strong>Estrutura regional do Brasil</strong><span>{geography.verified_store_count || 0} unidades verificadas</span></div>
        <div className="regional-overview-grid">
          {(geography.regions?.length ? geography.regions : BRAZIL_REGIONS).map((region) => <div key={region.name} className={regionFilter === region.name ? "active" : ""}>
            <strong>{region.name}</strong><span>{region.states} estados</span><small>{region.verified_stores} unidades verificadas</small>
          </div>)}
        </div>
      </div>


      <section className="commercial-indicators" aria-label="Indicadores comerciais agregados">
        <div className="commercial-heading">
          <div><h3>Inteligência comercial</h3><p>Somente compras validadas e grupos com pelo menos 30 consumidores distintos</p></div>
          <span>{indicatorStatus === "ready" ? "Atualizado " + new Date(indicators.updated_at).toLocaleString("pt-BR") : indicatorStatus === "loading" ? "Atualizando…" : "Indisponível"}</span>
        </div>
        <details className="advanced-history">
          <summary>Histórico e ferramentas avançadas</summary>
          <div className="commercial-history-actions">
          <button type="button" className="secondary" onClick={loadCommercialHistory} disabled={historyStatus === "loading" || historyStatus === "saving"}>Consultar histórico</button>
          <button type="button" className="secondary" onClick={loadCommercialHistorySeries} disabled={historySeriesStatus === "loading"}>{historySeriesStatus === "loading" ? "Carregando evolução…" : "Carregar evolução"}</button>
          <button type="button" className="secondary" onClick={validateCommercialHistoryIntegrity} disabled={historyIntegrityStatus === "loading"}>{historyIntegrityStatus === "loading" ? "Validando…" : "Validar integridade"}</button>
          <button type="button" className="primary" onClick={captureCommercialSnapshot} disabled={historyStatus === "loading" || historyStatus === "saving" || indicatorStatus !== "ready" || indicators.data_status !== "available"}>{historyStatus === "saving" ? "Registrando…" : "Registrar apuração histórica"}</button>
        </div>
        {historyIntegrityStatus === "ready" && historyIntegrityResult && <div className="commercial-history-integrity">
          <strong>Integridade histórica: {historyIntegrityResult.status === "passed" ? "aprovada" : "requer atenção"}</strong>
          <p className="map-message">{historyIntegrityResult.total_snapshots} apuração(ões) analisada(s) · {historyIntegrityResult.valid_snapshots} válida(s) · {historyIntegrityResult.invalid_snapshots} inválida(s) · {historyIntegrityResult.duplicate_payload_groups} grupo(s) duplicado(s)</p>
          <div className="commercial-history-integrity-checks">
            {Object.entries(historyIntegrityResult.checks || {}).map(([key, value]) => <span key={key}>{key.replaceAll("_", " ")}: {value}</span>)}
          </div>
        </div>}
        {historyIntegrityStatus === "error" && <p className="map-message map-error">Não foi possível concluir a auditoria de integridade.</p>}
        {historyMessage && <p className="map-message">{historyMessage}</p>}
        {historySeriesStatus === "error" && <p className="map-message map-error">{historyMessage}</p>}
        {historySeriesStatus === "ready" && <div className="commercial-history-chart">
          <div className="commercial-history-chart-heading">
            <strong>Evolução das compras validadas</strong>
            <span>{historyChartRows.length} apuração(ões) elegíveis</span>
          </div>
          {historyChartRows.length >= 2 ? <>
            <svg viewBox="0 0 400 132" role="img" aria-label="Gráfico de evolução das compras validadas por apuração histórica">
              <line x1="12" y1="112" x2="388" y2="112" className="history-chart-axis" />
              <line x1="12" y1="20" x2="388" y2="20" className="history-chart-grid" />
              <polyline points={historyChartPoints.map((point) => `${point.x},${point.y}`).join(" ")} className="history-chart-line" fill="none" />
              {historyChartPoints.map((point) => <circle key={point.id} cx={point.x} cy={point.y} r="3.5" className="history-chart-dot"><title>{new Date(point.captured_at).toLocaleDateString("pt-BR")}: {point.value.toLocaleString("pt-BR")} compras</title></circle>)}
            </svg>
            <div className="commercial-history-chart-scale"><span>{historyChartMin.toLocaleString("pt-BR")} compras</span><span>{historyChartMax.toLocaleString("pt-BR")} compras</span></div>
          </> : <p className="map-message">São necessárias pelo menos duas apurações reais elegíveis para mostrar uma tendência. Apurações vazias ou suprimidas não são plotadas.</p>}
        </div>}
        {historyStatus === "error" && <p className="map-message map-error">{historyMessage}</p>}
        <div className="commercial-history-browser">
          <div className="commercial-history-filters">
            <label>Capturada a partir de
              <input type="date" value={historyFrom} onChange={(event) => setHistoryFrom(event.target.value)} />
            </label>
            <label>Capturada até
              <input type="date" value={historyTo} onChange={(event) => setHistoryTo(event.target.value)} />
            </label>
            <label>Status da apuração
              <select value={historyDataStatus} onChange={(event) => setHistoryDataStatus(event.target.value)}>
                <option value="">Todos os status</option>
                <option value="available">Disponível</option>
                <option value="suppressed">Suprimida por privacidade</option>
                <option value="empty">Sem dados</option>
              </select>
            </label>
            <button type="button" className="primary" onClick={loadCommercialHistory} disabled={historyStatus === "loading"}>{historyStatus === "loading" ? "Consultando…" : "Aplicar filtros"}</button>
            <button type="button" className="secondary" onClick={() => { setHistoryFrom(""); setHistoryTo(""); setHistoryDataStatus(""); }} disabled={historyStatus === "loading"}>Limpar</button>
          </div>
          <div className="commercial-history-list-heading"><h4>Histórico de apurações</h4><span>{historyCount} registro(s) encontrados · exibindo até 100</span></div>
          {historySnapshots.length > 0 ? <div className="comparison-table-wrap">
            <table className="comparison-table commercial-history-table">
              <thead><tr><th>Data da captura</th><th>Período analisado</th><th>Status</th><th>Amostra mínima</th><th>Ação</th></tr></thead>
              <tbody>{historySnapshots.map((snapshot) => <tr key={snapshot.id}>
                <td>{new Date(snapshot.captured_at).toLocaleString("pt-BR")}</td>
                <td>{new Date(snapshot.period_start).toLocaleDateString("pt-BR")} – {new Date(snapshot.period_end).toLocaleDateString("pt-BR")}</td>
                <td>{snapshot.data_status === "available" ? "Disponível" : snapshot.data_status === "suppressed" ? "Suprimida" : "Sem dados"}</td>
                <td>{snapshot.minimum_distinct_users} consumidores</td>
                <td><button type="button" className="secondary" onClick={() => viewCommercialSnapshot(snapshot.id)} disabled={historyStatus === "loading" || snapshot.data_status !== "available"}>Abrir</button></td>
              </tr>)}</tbody>
            </table>
          </div> : historyStatus === "ready" ? <p className="map-message">Nenhuma apuração corresponde aos filtros. Tente ampliar o intervalo ou selecionar outro status.</p> : null}
        </div>
        {selectedHistorySnapshot && <div className="commercial-history-detail">
          <h4>Detalhes da apuração selecionada</h4>
          <p>Capturada em {new Date(selectedHistorySnapshot.captured_at).toLocaleString("pt-BR")} · período de {new Date(selectedHistorySnapshot.period_start).toLocaleDateString("pt-BR")} a {new Date(selectedHistorySnapshot.period_end).toLocaleDateString("pt-BR")}</p>
          <div className="commercial-stats">
            <div><strong>{selectedHistorySnapshot.indicators?.stores?.length || 0}</strong><span>Unidades agregadas</span></div>
            <div><strong>{selectedHistorySnapshot.indicators?.events_analyzed ?? "—"}</strong><span>Compras validadas</span></div>
            <div><strong>{selectedHistorySnapshot.indicators?.distinct_consumers ?? "—"}</strong><span>Consumidores distintos</span></div>
            <div><strong>{selectedHistorySnapshot.minimum_distinct_users}</strong><span>Mínimo de consumidores</span></div>
          </div>
          {!!selectedHistorySnapshot.indicators?.products?.length && <div className="commercial-product-list">
            <h4>Faixas de preços registradas</h4>
            {selectedHistorySnapshot.indicators.products.slice(0, 8).map((product, index) => <div key={product.store_id + "-" + product.product_name + "-" + index}>
              <strong>{product.product_name}</strong><span>{product.store_name} · {product.category}</span>
              <small>{formatBRL(product.price_band_low_brl)} – {formatBRL(product.price_band_high_brl)} · média {formatBRL(product.average_unit_price_brl)}</small>
            </div>)}
          </div>}
          <button type="button" className="secondary" onClick={() => setSelectedHistorySnapshot(null)}>Fechar detalhes</button>
        </div>}
        {historyStatus === "ready" && historySnapshots.length === 0 && <p className="map-message">Ainda não há apurações históricas registradas.</p>}
        </details>
        {indicatorStatus === "ready" && <>
          <div className="commercial-stats">
            <div><strong>{indicators.stores?.length || 0}</strong><span>Unidades com amostra segura</span></div>
            <div><strong>{indicators.events_analyzed ?? "—"}</strong><span>Compras validadas no período</span></div>
            <div><strong>{indicators.distinct_consumers ?? "—"}</strong><span>Consumidores agregados</span></div>
            <div><strong>{indicators.regions?.length || 0}</strong><span>Estados com dados suficientes</span></div>
          </div>
          {indicators.data_status === "suppressed" && <p className="map-message">Existem registros validados, mas os grupos ainda não atingem o mínimo de 30 consumidores distintos. Os indicadores permanecem ocultos por privacidade.</p>}
          {indicators.data_status === "empty" && <p className="map-message">Ainda não existem compras validadas com consentimento ativo para análise agregada neste período.</p>}
          {!!indicators.regions?.length && !hasNonGeographicFilter && <div className="commercial-region-list">
            <h4>Desempenho por estado</h4>
            {filteredRegions.map((region) => <div key={region.state}><strong>{region.state}</strong><span>{region.region}</span><span>{region.validated_purchase_events} compras validadas</span><span>{region.stores_with_data} unidades</span></div>)}
          </div>}
          {!!indicators.regions?.length && hasNonGeographicFilter && <p className="map-message">A visão por estado é agregada geograficamente. Para evitar apresentar totais que não correspondem aos filtros de rede, unidade ou categoria, ela fica oculta enquanto esses filtros estiverem ativos. As faixas de preço respeitam os filtros selecionados.</p>}
          {!!indicators.products?.length && <div className="commercial-product-list">
            <h4>Faixas de preços observadas</h4>
            {filteredProducts.slice(0, 8).map((product, index) => <div key={product.store_id + "-" + product.product_name + "-" + index}>
              <strong>{product.product_name}</strong><span>{product.store_name} · {product.category}</span>
              <small>{formatBRL(product.price_band_low_brl)} – {formatBRL(product.price_band_high_brl)} · média {formatBRL(product.average_unit_price_brl)}</small>
            </div>)}
          </div>}
        </>}
        {indicatorStatus === "error" && <p className="map-message map-error">Não foi possível carregar os indicadores comerciais. {indicatorError}</p>}
      </section>
      <SpecificCommercialIndicators
        periodDays={periodDays}
        regionFilter={regionFilter}
        stateFilter={stateFilter}
        cityFilter={cityFilter}
        brandFilter={brandFilter}
        unitFilter={unitFilter}
        categoryFilter={categoryFilter}
        stores={stores}
      />
      <section className="comparison-panel" aria-label="Comparações comerciais">
        <div className="comparison-heading">
          <div>
            <p className="eyebrow">INTELIGÊNCIA COMERCIAL</p>
            <h3>Comparações comerciais</h3>
            <p>Compare supermercados, redes e regiões usando o mesmo período e filtros. Somente grupos com pelo menos 30 consumidores distintos são considerados.</p>
          </div>
          <button type="button" className="primary" onClick={loadCommercialComparisons} disabled={comparisonStatus === "loading"}>{comparisonStatus === "loading" ? "Consultando…" : "Atualizar comparação"}</button>
        </div>
        <div className="comparison-controls">
          <label>Comparar por
            <select value={comparisonDimension} onChange={(event) => setComparisonDimension(event.target.value)}>
              <option value="store">Supermercado</option>
              <option value="network">Rede / bandeira</option>
              <option value="state">Estado</option>
              <option value="city">Cidade</option>
              <option value="region">Região</option>
            </select>
          </label>
          <div className="comparison-filter-summary">
            <span>Filtros aplicados</span>
            <strong>{[
              regionFilter || "Brasil inteiro",
              stateFilter || null,
              cityFilter || null,
              brandFilter || null,
              categoryFilter || null
            ].filter(Boolean).join(" · ")}</strong>
            <small>Altere Região, Estado, Cidade, Rede/Bandeira e Categoria nos filtros gerais acima. As comparações acompanham essas seleções.</small>
          </div>
          <div><span>Período</span><strong>{periodDays === "365" ? "Últimos 12 meses" : `Últimos ${periodDays} dias`}</strong></div>
        </div>
        {comparisonStatus === "idle" && <p className="map-message">Selecione a dimensão e atualize para consultar os dados autorizados.</p>}
        {comparisonStatus === "loading" && <p className="map-message">Consultando indicadores agregados…</p>}
        {comparisonStatus === "error" && <p className="map-message map-error" role="alert">{comparisonError}</p>}
        {comparisonStatus === "ready" && <>
          <div className="comparison-status-line">
            <span>Status: <strong>{comparisonData.data_status || "indisponível"}</strong></span>
            <span>{comparisonData.count || 0} grupo(s)</span>
            <span>Amostra mínima: {comparisonData.minimum_distinct_users || 30}</span>
          </div>
          {comparisonData.message && <p className="map-message">{comparisonData.message}</p>}
          {!!comparisonData.comparisons?.length && <div className="comparison-table-wrap">
            <table className="comparison-table">
              <thead><tr>
                <th>{comparisonDimension === "store" ? "Supermercado" : comparisonDimension === "network" ? "Rede" : comparisonDimension === "state" ? "Estado" : comparisonDimension === "city" ? "Cidade" : "Região"}</th>
                {comparisonDimension === "store" && categoryFilter ? <><th>Preço médio</th><th>Quantidade</th></> : <>
                  {comparisonDimension === "network" && <th>Unidades</th>}
                  {comparisonDimension === "region" && <th>Estados</th>}
                  {comparisonDimension === "city" && <th>Unidades</th>}
                  <th>Compras validadas</th>
                  {(comparisonDimension === "store" || comparisonDimension === "network" || comparisonDimension === "city") && <th>Vendas agregadas</th>}
                  {(comparisonDimension === "store" || comparisonDimension === "network" || comparisonDimension === "city") && <th>Ticket médio</th>}
                  {comparisonDimension === "state" && <th>Unidades com dados</th>}
                </>}
              </tr></thead>
              <tbody>
                {comparisonData.comparisons.map((item) => <tr key={item.id}>
                  <td>{item.name || item.id}</td>
                  {comparisonDimension === "store" && categoryFilter ? <>
                    <td>{formatBRL(item.average_unit_price_brl)}</td>
                    <td>{Number(item.quantity_total || 0).toLocaleString("pt-BR")}</td>
                  </> : <>
                    {comparisonDimension === "network" && <td>{item.stores_count ?? "—"}</td>}
                    {comparisonDimension === "region" && <td>{item.states_count ?? "—"}</td>}
                    {comparisonDimension === "city" && <td>{item.stores_count ?? "—"}</td>}
                    <td>{Number(item.validated_purchase_events || 0).toLocaleString("pt-BR")}</td>
                    {(comparisonDimension === "store" || comparisonDimension === "network" || comparisonDimension === "city") && <td>{formatBRL(item.aggregate_sales_total_brl)}</td>}
                    {(comparisonDimension === "store" || comparisonDimension === "network" || comparisonDimension === "city") && <td>{formatBRL(item.average_ticket_brl)}</td>}
                    {comparisonDimension === "state" && <td>{item.stores_with_data ?? "—"}</td>}
                  </>}
                </tr>)}
              </tbody>
            </table>
          </div>}
        </>}
      </section>
      <div className="map-stats">
        <div><strong>{summary.verified}</strong><span>Unidades verificadas</span></div>
        <div><strong>{summary.mapped}</strong><span>No mapa</span></div>
        <div><strong>{summary.without_coordinates}</strong><span>Sem coordenadas</span></div>
      </div>
      {status === "loading" && <p className="map-message">Carregando unidades verificadas…</p>}
      {status === "error" && <p className="map-message map-error" role="alert">{error}</p>}
      <p className="map-refresh-note">Mapa atualizado: {mapUpdatedAt ? new Date(mapUpdatedAt).toLocaleString("pt-BR") : "aguardando atualização"} · atualização automática a cada 5 minutos</p>
      <div className="map-canvas" ref={mapElement} role="application" aria-label="Mapa interativo de supermercados" />
      {status === "ready" && stores.length === 0 && <p className="map-message">Ainda não existem supermercados verificados cadastrados. Os filtros serão preenchidos automaticamente quando unidades reais forem cadastradas e verificadas.</p>}
      {status === "ready" && stores.length > 0 && visibleStores.length === 0 && <p className="map-message">Nenhuma unidade corresponde à combinação atual de filtros. Ajuste ou limpe os filtros.</p>}
      {selected && <div className="selected-store"><strong>{selected.name}</strong><span>{selected.brand} · {[selected.city, selected.state].filter(Boolean).join(" / ")}</span><button type="button" className="secondary" onClick={() => setSelected(null)}>Fechar detalhes</button></div>}
      <p className="map-footnote">Os filtros geográficos restringem unidades e indicadores regionais. Categoria restringe a lista de preços agregados. Somente dados validados e grupos com pelo menos 30 consumidores distintos são exibidos; filtros sem dados permanecem vazios.</p>
    </section>
  );
}
