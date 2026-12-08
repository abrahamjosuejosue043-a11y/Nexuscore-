import { useEffect, useMemo, useState } from "react";
import { createClient } from "@supabase/supabase-js";
import { ShieldCheck, ScanLine, ClipboardList, Scale, Settings, Bell, Plus, Minus, Trash2, ArrowRight, Check, AlertTriangle, MessageCircle, X, ShoppingCart, ChevronRight, Sparkles, MapPin, LockKeyhole, ReceiptText, Home as HomeIcon, LogOut, RefreshCw } from "lucide-react";

const API = (import.meta.env.VITE_API_BASE_URL || "https://justpay-ai-api-cs2f.onrender.com").replace(/\/$/, "");
const supabaseReady = Boolean(import.meta.env.VITE_SUPABASE_URL && import.meta.env.VITE_SUPABASE_ANON_KEY);
const supabase = supabaseReady ? createClient(import.meta.env.VITE_SUPABASE_URL, import.meta.env.VITE_SUPABASE_ANON_KEY) : null;
const CONSENT_VERSION = "justpay-consumer-v2-2026-12";
const demoProducts = [
  { id:"sukita-2l", name:"Sukita Laranja 2L PET", ean:null, shelf:5.49, receipt:6.90, category:"Bebidas", demoCase:true },
  { id:"engov-after", name:"Engov After 250ml Tangerina", ean:"7896094919709", shelf:7.59, receipt:7.59, category:"Cuidados" },
  { id:"panco-bebe", name:"Bolo Panco Bebezinho 210g", ean:null, shelf:13.78, receipt:13.78, category:"Padaria" },
  { id:"rosca-peso", name:"Rosca Recheada Chocolate (peso)", ean:"2810768010764", shelf:10.76, receipt:10.76, category:"Padaria", weighted:true, kg:0.36, kgPrice:29.90 }
];
const money = n => (Number(n)||0).toLocaleString("pt-BR",{style:"currency",currency:"BRL"});
const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; } };
function Brand({small=false}) { return <div className={`brand ${small?"brand-small":""}`}><span className="brand-mark"><ShieldCheck size={small?19:25}/><i /></span><span><b>JustPay<span>.AI</span></b><small> AUDITOR & ESCUDO DO CONSUMIDOR</small></span></div>; }

export default function App(){
  const [session,setSession]=useState(null), [authReady,setAuthReady]=useState(!supabaseReady), [authMode,setAuthMode]=useState("signin");
  const [screen,setScreen]=useState("home"), [userName,setUserName]=useState("");
  const [cartLimit,setCartLimit]=useState(()=>read("jp-limit",700));
  const [items,setItems]=useState(()=>read("jp-list",[]));
  const [cart,setCart]=useState(()=>read("jp-cart",[]));
  const [newItem,setNewItem]=useState("");
  const [consent,setConsent]=useState(()=>read("jp-consent-local",{requiredTerms:false,analytics:false,location:false,receiptShare:false}));
  const [consentPrompt,setConsentPrompt]=useState(false);
  const [notice,setNotice]=useState("");
  const [chat,setChat]=useState([{role:"assistant",content:"Olá! Eu sou a XR. Posso conversar sobre qualquer assunto. Quando falarmos de compras, também posso ajudar a conferir preços e explicar seus direitos como consumidor."}]);
  const [question,setQuestion]=useState("");
  const [busy,setBusy]=useState(false);
  const [receiptResult,setReceiptResult]=useState(null);
  const [showAllNews,setShowAllNews]=useState(false);
  const total=useMemo(()=>cart.reduce((sum,x)=>sum+x.price*x.qty,0),[cart]);
  const percent=cartLimit>0?Math.min(150,total/cartLimit*100):0;
  const discrepancies=useMemo(()=>cart.filter(x=>x.receiptPrice!==undefined && Math.abs(x.receiptPrice-x.price)>0.01),[cart]);
  useEffect(()=>{localStorage.setItem("jp-limit",JSON.stringify(cartLimit));},[cartLimit]);
  useEffect(()=>{localStorage.setItem("jp-list",JSON.stringify(items));},[items]);
  useEffect(()=>{localStorage.setItem("jp-cart",JSON.stringify(cart));},[cart]);
  useEffect(()=>{localStorage.setItem("jp-consent-local",JSON.stringify(consent));},[consent]);
  useEffect(()=>{
    if(!supabase){setAuthReady(true);return;}
    supabase.auth.getSession().then(({data})=>{setSession(data.session);setAuthReady(true);});
    const {data:{subscription}}=supabase.auth.onAuthStateChange((_e,s)=>setSession(s));
    return ()=>subscription.unsubscribe();
  },[]);
  const toast=msg=>{setNotice(msg);window.setTimeout(()=>setNotice(""),3200);};
  const saveConsent=async next=>{
    setConsent(next);
    if(supabase && session){
      try{
        const {error}=await fetch(API+"/api/consumer/consent",{method:"PUT",headers:{"Content-Type":"application/json",Authorization:"Bearer "+session.access_token},body:JSON.stringify({consent_version:CONSENT_VERSION,aggregate_analytics:next.analytics,detailed_analytics:false,location_while_using:next.location})});
        if(!error && !error.ok) throw new Error("Falha ao salvar consentimento");
      }catch(e){toast("Não foi possível sincronizar o consentimento. Ele permanece apenas neste dispositivo.");}
    }
  };
  const addProduct=(p)=>{
    setCart(prev=>{const found=prev.find(x=>x.id===p.id);return found?prev.map(x=>x.id===p.id?{...x,qty:x.qty+1}:x):[...prev,{...p,price:p.shelf,receiptPrice:p.receipt,qty:1}];});
    setItems(prev=>prev.map(x=>x.id===p.id?{...x,bought:true}:x));
    if(!consentPrompt && !read("jp-donation-explained",false)){setConsentPrompt(true);localStorage.setItem("jp-donation-explained","true");}
    toast(p.name+" adicionado à auditoria");
  };
  const updateQty=(id,delta)=>setCart(prev=>prev.map(x=>x.id===id?{...x,qty:Math.max(1,x.qty+delta)}:x));
  const startAudit=()=>{setScreen("audit");};
  const simulateReceipt=()=>{
    const result=cart.map(x=>({ ...x, difference:Number((((x.receiptPrice??x.price)-x.price)*x.qty).toFixed(2)) }));
    setReceiptResult(result);setScreen("proof");
  };
  const askXR=async()=>{
    const q=question.trim();if(!q)return;
    const contextTerms=/preço|preco|mercado|compra|comprar|carrinho|cupom|divergência|divergencia|estouro|economia|gôndola|gondola|promoção|promocao|barato|caro|oferta|lista|sukita/i;
    const context=contextTerms.test(q)?`\n\nCONTEXTO ATUAL DO JUSTPAY (dados da sessão do usuário): carrinho com ${cart.length} produtos e ${money(total)}; Alerta Antiestouro configurado em ${money(cartLimit)} e ${percent.toFixed(0)}% utilizado. Produtos: ${cart.map(x=>x.name+" — gôndola "+money(x.price)).join("; ")||"nenhum item bipado"}. Base informativa: CDC, especialmente arts. 30, 31 e 35, conforme aplicabilidade. Se houver divergência, explique que é necessário validar o cupom e as condições da oferta; não declare automaticamente que o preço de gôndola sempre prevalece.`:"";
    const prompt=q+context;
    setChat(prev=>[...prev,{role:"user",content:q}]);setQuestion("");setBusy(true);
    try{
      if(!session) throw new Error("Entre na sua conta para conversar com a XR.");
      const res=await fetch(API+"/api/ai/assistant",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+session.access_token},body:JSON.stringify({message:prompt,task:"consumer_xr"})});
      const data=await res.json();if(!res.ok)throw new Error(data.detail||"XR temporariamente indisponível.");
      setChat(prev=>[...prev,{role:"assistant",content:data.answer}]);
    }catch(e){setChat(prev=>[...prev,{role:"assistant",content:e.message+" Você pode continuar usando a demonstração das demais funções."}]);}
    finally{setBusy(false);}
  };
  const signIn=async(e)=>{
    e.preventDefault();const fd=new FormData(e.currentTarget);const email=fd.get("email"),password=fd.get("password"),name=fd.get("name");
    if(authMode==="signup"&&!consent.requiredTerms){toast("É necessário aceitar os Termos de Uso.");return;}
    if(!supabase){setUserName(String(name||"Consumidor"));setSession({demo:true});toast("Modo demonstração local ativado.");setScreen("home");return;}
    setBusy(true);
    try{
      const action=authMode;
      const result=action==="signup"?await supabase.auth.signUp({email,password,options:{data:{display_name:name}}}):await supabase.auth.signInWithPassword({email,password});
      if(result.error)throw result.error;
      setSession(result.data.session);setUserName(String(name||result.data.user?.email||"Consumidor"));setScreen("home");
      toast(action==="signup"?"Conta criada. Verifique seu e-mail se a confirmação estiver ativa.":"Bem-vindo ao JustPay.AI");
    }catch(err){toast(err.message||"Não foi possível entrar.");}
    finally{setBusy(false);}
  };
  const signOut=async()=>{if(supabase)await supabase.auth.signOut();setSession(null);setScreen("home");};
  if(!authReady)return <div className="loading"><Brand/><p>Preparando seu escudo...</p></div>;
  if(!session)return <div className="auth-shell"><div className="auth-glow"/><Brand/><div className="auth-card"><div className="eyebrow">PROTEÇÃO NO PONTO DE VENDA</div><h1>Seu preço merece<br/><em>ser respeitado.</em></h1><p>Audite a gôndola, confira o cupom e tenha informação para defender seus direitos.</p><form onSubmit={signIn}>{authMode==="signup"&&<label>Nome <input name="name" placeholder="Como podemos chamar você?" required /></label>}<label>E-mail <input name="email" type="email" placeholder="voce@email.com" required={supabaseReady}/></label><label>Senha <input name="password" type="password" minLength="8" placeholder="Mínimo de 8 caracteres" required={supabaseReady}/></label><label className="checkline"><input type="checkbox" checked={consent.requiredTerms} onChange={e=>setConsent(p=>({...p,requiredTerms:e.target.checked}))}/> Li e aceito os <a href="#termos" onClick={e=>{e.preventDefault();toast("Termos de Uso serão publicados antes do piloto.");}}>Termos de Uso</a>.</label><button className="primary full" type="submit" disabled={busy}>{busy?"Aguarde...":authMode==="signup"?"CRIAR CONTA":"ENTRAR"} <ArrowRight size={17}/></button>{supabaseReady&&<button className="ghost full" type="button" onClick={()=>setAuthMode(authMode==="signup"?"signin":"signup")}>{authMode==="signup"?"JÁ TENHO CONTA":"CRIAR UMA CONTA"}</button>}<button className="ghost full" type="button" onClick={()=>{setUserName("Piloto");setSession({demo:true});setScreen("home");toast("Modo demonstração local. Dados não enviados ao Manager.");}}>ENTRAR SEM CONTA • PILOTO</button></form><div className="auth-foot"><LockKeyhole size={14}/> Seus dados pessoais não aparecem nos relatórios comerciais.</div>{!supabaseReady&&<div className="demo-note">Ambiente de demonstração: autenticação e sincronização serão ativadas na implantação.</div>}</div><small className="company">INNOVA XR · TECHNOLOGY SOLUTIONS</small></div>;
  const nav=[["home","Início",HomeIcon],["list","Lista",ClipboardList],["audit","Bipar",ScanLine],["proof","Prova",Scale],["settings","Config.",Settings]];
  const go=key=>{setScreen(key);};
  const pctClass=percent>=95?"danger":percent>=80?"warning":"safe";
  return <div className="app-shell">
    <header className="topbar"><button className="brand-button" onClick={()=>go("home")}><Brand small/></button><div className="top-actions"><button className="icon-btn" aria-label="Novidades" onClick={()=>setShowAllNews(true)}><Bell size={19}/></button><button className="avatar" onClick={()=>go("settings")}>{(userName||"J").slice(0,1).toUpperCase()}</button></div></header>
    <main className="content">
      {screen==="home"&&<><div className="welcome"><div><div className="eyebrow">SEU ESCUDO NO SUPERMERCADO</div><h1>Olá{userName?", "+userName.split(" ")[0]:""},<br/>vamos conferir?</h1><p>Mais clareza entre a gôndola e o caixa.</p></div><div className="shield-hero"><ShieldCheck size={45}/></div></div>
        <section className="limit-card"><div className="card-top"><div><span className="eyebrow">ALERTA ANTIESTOURO DE CARRINHO</span><div className="limit-value">{money(total)} <small>/ {money(cartLimit)}</small></div></div><span className="pill">PROTEÇÃO ATIVA</span></div><div className="progress"><span className={pctClass} style={{width:Math.min(percent,100)+"%"}}/></div><div className="progress-meta"><span>{percent.toFixed(0)}% utilizado</span><button onClick={()=>go("settings")}>Editar valor</button></div>{percent>=95&&<div className="inline-alert red"><AlertTriangle size={16}/> 95% DO ALERTA ANTIESTOURO</div>}{percent>=80&&percent<95&&<div className="inline-alert yellow"><AlertTriangle size={16}/> 80% DO ALERTA ANTIESTOURO</div>}<button className="primary full" onClick={startAudit}>INICIAR AUDITORIA <ScanLine size={18}/></button><p className="microcopy">Não é orçamento mensal. É proteção no PDV.</p></section>
        <div className="section-heading"><h2>Novidades</h2><button onClick={()=>setShowAllNews(true)}>Ver todas <ChevronRight size={15}/></button></div><div className="news-grid"><article className="news-card"><span className="tag">EM BREVE</span><b>Geladeira Inteligente</b><p>Avisa o que acabou e monta sua lista.</p><button onClick={()=>toast("Interesse registrado neste dispositivo.")}>ME AVISE</button></article><article className="news-card"><span className="tag amber">EM TESTES</span><b>Carrinho Inteligente</b><p>Mais praticidade durante a compra.</p><button onClick={()=>toast("Interesse registrado neste dispositivo.")}>ME AVISE</button></article><article className="news-card"><span className="tag">NOVIDADE</span><b>Mapa Colaborativo</b><p>Preços da comunidade, sem expor pessoas.</p><button onClick={()=>toast("Interesse registrado neste dispositivo.")}>ME AVISE</button></article></div>
        <div className="quick-grid"><button onClick={()=>go("list")}><ClipboardList/><b>Lista Mestra</b><small>{items.length} itens</small></button><button onClick={()=>go("audit")}><ScanLine/><b>Auditoria Caixa</b><small>Conferir preços</small></button><button onClick={()=>go("proof")}><Scale/><b>Prova Legal CDC</b><small>Ver divergências</small></button></div>
        <button className="xr-banner" onClick={()=>go("xr")}><span className="xr-icon"><Sparkles/></span><span><b>Converse com a XR AI</b><small>Ajuda para compras e muito mais</small></span><ArrowRight/></button>
      </>}
      {screen==="list"&&<><div className="page-head"><div className="eyebrow">PLANEJE SUA IDA AO MERCADO</div><h1>Lista Mestra</h1><p>Organize o que precisa antes de chegar ao caixa.</p></div><form className="add-row" onSubmit={e=>{e.preventDefault();if(newItem.trim()){setItems(p=>[...p,{id:crypto.randomUUID(),name:newItem.trim(),bought:false}]);setNewItem("");}}}><input value={newItem} onChange={e=>setNewItem(e.target.value)} placeholder="Adicionar produto à lista"/><button className="primary" type="submit"><Plus/></button></form><div className="list-panel">{items.length===0?<div className="empty"><ClipboardList size={34}/><b>Sua lista está vazia</b><span>Adicione os produtos que pretende comprar.</span></div>:items.map(x=><div className="list-row" key={x.id}><input type="checkbox" checked={!!x.bought} onChange={()=>setItems(p=>p.map(i=>i.id===x.id?{...i,bought:!i.bought}:i))}/><span className={x.bought?"done":""}>{x.name}</span><button className="tiny-icon" onClick={()=>setItems(p=>p.filter(i=>i.id!==x.id))}><Trash2 size={16}/></button></div>)}</div><button className="primary full" onClick={()=>{const missing=items.filter(x=>!x.bought);if(missing.length&&!window.confirm("Faltam "+missing.length+" itens. Deseja ir para o caixa mesmo assim?"))return;go("audit");}}>IR PARA O CAIXA <ArrowRight size={17}/></button></>}
      {screen==="audit"&&<><div className="page-head"><div className="eyebrow">VISOR • OCR / BIPAGEM • 5–10 SEGUNDOS</div><h1>Auditoria de preços</h1><p>Adicione produtos à conferência e registre o preço visto na gôndola.</p></div><div className="scan-box"><ScanLine size={28}/><b>Bipagem por toque ou EAN</b><small>OCR real pela câmera será ativado após o MVP.</small><div className="ean-row"><input id="ean" placeholder="Digite o código EAN"/><button className="primary" onClick={()=>{const val=document.getElementById("ean").value;const p=demoProducts.find(x=>x.ean===val);if(p)addProduct(p);else toast("EAN não encontrado no catálogo de demonstração.");}}>BIPAR</button></div><span className="demo-label">CATÁLOGO DE TESTE • DADOS SIMULADOS</span></div><div className="section-heading"><h2>Produtos de teste</h2><span className="count">{demoProducts.length}</span></div><div className="product-list">{demoProducts.map(p=><div className="product-row" key={p.id}><div className="product-thumb">{p.weighted?"⚖️":"🛒"}</div><div className="product-info"><b>{p.name}</b><small>{p.ean} · {p.category}</small><strong>{money(p.shelf)} <small>gôndola</small></strong></div><button className="add-round" onClick={()=>addProduct(p)}><Plus/></button></div>)}</div><div className="cart-summary"><div><span>Itens no carrinho</span><b>{cart.reduce((s,x)=>s+x.qty,0)} · {money(total)}</b></div><button className="primary" onClick={()=>go("checkout")}>FECHAR COMPRA <ArrowRight size={16}/></button></div></>}
      {screen==="checkout"&&<><div className="page-head"><div className="eyebrow">CONFERÊNCIA DO CARRINHO</div><h1>Resumo da compra</h1><p>Confira os itens e valores antes de simular a leitura do cupom.</p></div>{cart.length===0?<div className="empty"><ShoppingCart/><b>Nenhum produto bipado</b><button className="primary" onClick={()=>go("audit")}>VOLTAR À AUDITORIA</button></div>:<><div className="list-panel">{cart.map(x=><div className="cart-row" key={x.id}><div><b>{x.name}</b><small>{money(x.price)} cada</small></div><div className="qty"><button onClick={()=>updateQty(x.id,-1)}><Minus size={14}/></button><b>{x.qty}</b><button onClick={()=>updateQty(x.id,1)}><Plus size={14}/></button></div><strong>{money(x.price*x.qty)}</strong></div>)}</div><div className="total-line"><span>Total estimado na gôndola</span><b>{money(total)}</b></div><div className="notice-box"><AlertTriangle size={17}/> A leitura do QR do cupom é simulada neste MVP. Nenhum documento fiscal real será validado nesta etapa.</div><button className="primary full" onClick={simulateReceipt}>SIMULAR CONFERÊNCIA DO CUPOM <ReceiptText size={18}/></button><button className="ghost full" onClick={()=>go("audit")}>REABRIR COMPRA</button></>}</>}
      {screen==="proof"&&<><div className="page-head"><div className="eyebrow">RESULTADO DA CONFERÊNCIA</div><h1>Prova Legal CDC</h1><p>Compare o preço registrado na gôndola com o valor de teste do cupom.</p></div>{receiptResult===null?<div className="empty"><Scale size={34}/><b>Nenhuma conferência realizada</b><button className="primary" onClick={()=>go("audit")}>INICIAR AUDITORIA</button></div>:<><div className={discrepancies.length?"result-banner red":"result-banner green"}>{discrepancies.length?<AlertTriangle/>:<Check/>}<div><b>{discrepancies.length?"DIVERGÊNCIA ENCONTRADA":"Tá tudo certo por aqui"}</b><small>{discrepancies.length?"Confira os valores antes de tomar qualquer providência.":"Nenhuma divergência nos itens de demonstração."}</small></div></div>{receiptResult.map(x=><div className="proof-row" key={x.id}><div><b>{x.name}</b><small>Gôndola {money(x.price)} · Caixa {money(x.receiptPrice??x.price)} {x.demoCase?"· CASE OFICIAL • Promoção 06/11 até 09/11/2026":""}</small></div><strong className={x.difference>0?"red-text":""}>{x.difference>0?"+ ":""}{money(x.difference)}</strong></div>)}{discrepancies.length>0&&<><div className="legal-note"><b>Informação ao consumidor</b><p>O CDC protege o direito à informação clara e à observância da oferta. A aplicação depende das circunstâncias e da confirmação dos dados. Esta demonstração não constitui laudo, notificação oficial nem garantia de reembolso.</p><small>Referências para análise: arts. 30, 31 e 35 do CDC. Procure o Procon ou orientação jurídica quando necessário.</small></div><button className="primary full" onClick={()=>toast("Modelo demonstrativo preparado. A emissão oficial será liberada após validação do fluxo de evidências.")}>GERAR NOTIFICAÇÃO CDC • DEMO</button></>}<div className="watermark">ID mascarado • JustPay.AI • {new Date().toLocaleString("pt-BR")}</div><button className="ghost full" onClick={()=>go("home")}>VOLTAR PARA INÍCIO</button></>}</>}
      {screen==="xr"&&<><div className="page-head"><div className="eyebrow">INNOVA XR · ASSISTENTE</div><h1>XR AI</h1><p>Conversa livre. Ajuda especializada quando o assunto é consumo.</p></div><div className="chat-panel">{chat.map((m,i)=><div className={"bubble "+m.role} key={i}>{m.content}</div>)}{busy&&<div className="bubble assistant">A XR está pensando...</div>}</div><form className="chat-input" onSubmit={e=>{e.preventDefault();askXR();}}><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Pergunte qualquer coisa à XR..."/><button className="primary" disabled={busy}><ArrowRight/></button></form>{!session?.access_token&&<small className="muted">A conversa conectada exige conta autenticada e serviço de IA configurado.</small>}</>}
      {screen==="settings"&&<><div className="page-head"><div className="eyebrow">SUA CONTA E PRIVACIDADE</div><h1>Configurações</h1><p>Você controla o que compartilha.</p></div><div className="settings-card"><div className="setting-row"><div><b>Alerta Antiestouro</b><small>Valor de referência durante a compra</small></div><strong>{money(cartLimit)}</strong></div><input className="range" type="range" min="100" max="3000" step="50" value={cartLimit} onChange={e=>setCartLimit(Number(e.target.value))}/><div className="setting-row"><div><b>Compartilhar dados anonimizados</b><small>Ajuda a formar indicadores coletivos de preços. Opcional.</small></div><input type="checkbox" checked={!!consent.analytics} onChange={e=>saveConsent({...consent,analytics:e.target.checked})}/></div><div className="setting-row"><div><b>Localização durante o uso</b><small>Opcional; usada somente com o app aberto.</small></div><input type="checkbox" checked={!!consent.location} onChange={e=>saveConsent({...consent,location:e.target.checked})}/></div><div className="setting-row"><div><b>Doação / contribuição do cupom</b><small>Compartilhamento de cópia anonimizada, sujeito a consentimento específico e validação técnica. Desligado por padrão.</small></div><input type="checkbox" checked={!!consent.receiptShare} onChange={e=>setConsent(p=>({...p,receiptShare:e.target.checked}))}/></div><div className="privacy-callout"><LockKeyhole size={17}/><span>O aceite dos Termos não ativa consentimentos opcionais. Você pode revogá-los nas configurações. Dados de demonstração ficam neste dispositivo.</span></div><div className="setting-row"><div><b>Como quer chamar a XR AI?</b><small>Nome exibido no assistente</small></div><input className="name-input" defaultValue="XR" maxLength={20}/></div><div className="setting-row"><div><b>Voz da XR</b><small>EM BREVE · LABORATÓRIO INNOVA XR</small></div><span className="pill muted-pill">EM BREVE</span></div></div><button className="ghost full" onClick={signOut}><LogOut size={17}/> SAIR DA CONTA</button><p className="microcopy center">ID mascarado será exibido após a emissão segura pelo backend.</p></>}
    </main>
    <nav className="bottom-nav">{nav.map(([key,label,Icon])=><button key={key} className={screen===key||(key==="audit"&&screen==="checkout")?"active":""} onClick={()=>go(key)}><Icon size={20}/><small>{label}</small></button>)}</nav>
    <button className="xr-fab" aria-label="Abrir XR AI" onClick={()=>go("xr")}><Sparkles size={25}/></button>
    {notice&&<div className="toast">{notice}</div>}
    {consentPrompt&&<div className="modal-backdrop"><div className="modal"><button className="modal-close" onClick={()=>setConsentPrompt(false)}><X/></button><ShieldCheck size={32}/><h2>Seus dados, suas escolhas</h2><p>O compartilhamento de dados de compra para inteligência coletiva é opcional. Você pode manter desligado e continuar usando as funções principais.</p><button className="primary full" onClick={()=>{setConsent(p=>({...p,receiptShare:false}));setConsentPrompt(false);}}>ENTENDI • MANTER DESLIGADO</button><button className="ghost full" onClick={()=>{setConsentPrompt(false);setScreen("settings");}}>QUERO CONHECER A CONTRIBUIÇÃO</button></div></div>}
    {showAllNews&&<div className="modal-backdrop"><div className="modal"><button className="modal-close" onClick={()=>setShowAllNews(false)}><X/></button><h2>Novidades JustPay.AI</h2><p>Recursos em preparação pela Innova XR.</p><ul className="news-list"><li><b>Geladeira Inteligente</b><small>EM BREVE · PRODUCT DISCOVERY</small></li><li><b>Carrinho Inteligente</b><small>EM TESTES · PRODUCT DISCOVERY</small></li><li><b>Mapa Colaborativo</b><small>NOVIDADE · PREÇOS DA COMUNIDADE</small></li></ul><button className="primary full" onClick={()=>setShowAllNews(false)}>FECHAR</button></div></div>}
  </div>;
}