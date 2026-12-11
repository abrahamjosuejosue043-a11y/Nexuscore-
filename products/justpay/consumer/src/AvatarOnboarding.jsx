import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, SkipForward, Sparkles } from "lucide-react";
import { AVATAR_CONFIG, JUSTCHAT_TOUR } from "./justchat.config.js";

function AvatarArtwork({ avatar, state }) {
  const common = { className: "jp-avatar-svg", viewBox: "0 0 320 300", role: "img", "aria-label": AVATAR_CONFIG[avatar]?.title || "Assistente JustChat" };
  return <svg {...common}>
    <defs>
      <linearGradient id="v3-armor" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#718da8"/><stop offset=".28" stopColor="#253b59"/><stop offset=".7" stopColor="#101d32"/><stop offset="1" stopColor="#526d89"/></linearGradient>
      <linearGradient id="v3-fox-face" x1="0" y1="0" x2="0.8" y2="1"><stop stopColor="#7187ad"/><stop offset=".52" stopColor="#263b60"/><stop offset="1" stopColor="#10182d"/></linearGradient>
      <linearGradient id="v3-owl-feather" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#8fb7c0"/><stop offset=".38" stopColor="#315767"/><stop offset="1" stopColor="#152a3b"/></linearGradient>
      <linearGradient id="v3-pearl" x1="0" y1="0" x2=".9" y2="1"><stop stopColor="#fff"/><stop offset=".4" stopColor="#c9e3e3"/><stop offset=".78" stopColor="#829da7"/><stop offset="1" stopColor="#e8ffff"/></linearGradient>
      <radialGradient id="v3-core"><stop stopColor="#fff"/><stop offset=".24" stopColor="#b9fbff"/><stop offset=".58" stopColor="#42cfff"/><stop offset="1" stopColor="#7759ed"/></radialGradient>
      <linearGradient id="v3-gold"><stop stopColor="#fff0a9"/><stop offset=".5" stopColor="#d4a94d"/><stop offset="1" stopColor="#76502c"/></linearGradient>
      <filter id="v3-glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      <filter id="v3-shadow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="8"/></filter>
    </defs>
    <ellipse cx="160" cy="278" rx="83" ry="11" fill="#000" opacity=".35" filter="url(#v3-shadow)"/>
    {avatar === "fox" && <g className="jp-character jp-fox-character">
      <g className="jp-fox-tail"><path d="M209 215q82-5 75 54-36 20-76-20l-21-15Z" fill="url(#v3-armor)" stroke="#54eaff" strokeWidth="4"/><path d="M263 244q19 12 17 25-29 11-52-5" fill="none" stroke="#a18aff" strokeWidth="10" strokeLinecap="round"/></g>
      <g className="jp-fox-ear-left"><path d="M94 105 76 12q-2-10 9-3l63 66Z" fill="url(#v3-armor)" stroke="#50eaff" strokeWidth="5"/><path d="m91 32 37 43-26 8Z" fill="#a16cf3" opacity=".85"/></g>
      <g className="jp-fox-ear-right"><path d="m207 105 22-93q2-10-9-3l-64 66Z" fill="url(#v3-armor)" stroke="#50eaff" strokeWidth="5"/><path d="m218 32-38 43 26 8Z" fill="#a16cf3" opacity=".85"/></g>
      <g className="jp-fox-body"><path d="M103 190q-5-31 22-43h70q29 13 24 43l17 77q-74 34-150 0Z" fill="url(#v3-armor)" stroke="#5beaff" strokeWidth="4"/><path d="m126 174 34 19 34-19 15 72q-49 23-98 0Z" fill="#14253f" stroke="#7669e8" strokeWidth="3"/><path d="m142 185 18 10 18-10-7 28h-22Z" fill="#3fe5f5" filter="url(#v3-glow)"/><path d="M125 225h70m-62 14h54" stroke="#5ceaff" strokeWidth="3" opacity=".8"/><path d="M144 262v16m32-16v16" stroke="#8d79ff" strokeWidth="7" strokeLinecap="round"/></g>
      <g className="jp-fox-arm jp-fox-arm-left"><path d="M119 163q-32-4-43 22l-23 44q-6 16 8 22 15 7 24-9l31-38 25-19Z" fill="url(#v3-armor)" stroke="#54eaff" strokeWidth="4"/><circle cx="82" cy="185" r="13" fill="#172a44" stroke="#9c83ff" strokeWidth="4"/><path d="M59 235q-28-9-34-29l-13-35q-3-13 8-17 11-3 16 9l12 24 10-28q5-11 15-7 10 5 5 16l-11 39Z" fill="url(#v3-armor)" stroke="#63eaff" strokeWidth="3"/><path d="m21 172-4-14m16 17-1-17m12 28 5-13" stroke="#b5faff" strokeWidth="4" strokeLinecap="round"/></g>
      <g className="jp-fox-arm jp-fox-arm-right"><path d="M201 163q31-6 47 17l27 29q12 13 1 24-12 12-25-1l-35-29-28-13Z" fill="url(#v3-armor)" stroke="#54eaff" strokeWidth="4"/><circle cx="248" cy="185" r="13" fill="#172a44" stroke="#9c83ff" strokeWidth="4"/><path d="M265 224q25-1 37-19l10-13q7-10-2-17-10-7-17 3l-12 11-8-18q-6-10-15-5-10 6-4 17l11 27Z" fill="url(#v3-armor)" stroke="#63eaff" strokeWidth="3"/><path d="m294 185 10-12m-18 12 5-16m-18 19-1-13" stroke="#b5faff" strokeWidth="4" strokeLinecap="round"/></g>
      <g className="jp-fox-head"><path d="M91 94q8-43 69-48 61 5 69 48l-9 56q-20 40-60 43-40-3-60-43Z" fill="url(#v3-fox-face)" stroke="#5aeaff" strokeWidth="4"/><path d="M97 124q-12 19-1 38 25 25 64 18 39 7 64-18 11-19-1-38-28 18-63 11-35 7-63-11Z" fill="#e3ecf5" stroke="#8cb8ca" strokeWidth="3"/><path d="M103 115q24-21 48-4l-5 30q-25 10-43-12Zm114 0q-24-21-48-4l5 30q25 10 43-12Z" fill="#0b1830" stroke="#9c80ff" strokeWidth="3"/><g className="jp-fox-eyes"><ellipse cx="130" cy="126" rx="12" ry="16" fill="#7b61e9" stroke="#d6c9ff" strokeWidth="2"/><ellipse cx="190" cy="126" rx="12" ry="16" fill="#7b61e9" stroke="#d6c9ff" strokeWidth="2"/><circle cx="133" cy="125" r="5" fill="#fff"/><circle cx="193" cy="125" r="5" fill="#fff"/></g><path d="m149 151 11-7 11 7-11 8Z" fill="#18243b" stroke="#e6f8ff" strokeWidth="2"/><g className="jp-fox-mouth"><path d="M143 163q17 21 34 0-3 24-17 24-14 0-17-24Z" fill="#401e38" stroke="#fff" strokeWidth="2"/><path d="M150 165h20" stroke="#fff" strokeWidth="4" strokeLinecap="round"/></g><path d="M103 100q25-19 43-5m31 0q18-14 43 5" fill="none" stroke="#a9f8ff" strokeWidth="4" strokeLinecap="round"/></g>
    </g>}
    {avatar === "owl" && <g className="jp-character jp-owl-character">
      <g className="jp-owl-wing jp-owl-wing-left"><path d="M116 155Q55 80 12 112q8 68 91 100l35-25Z" fill="url(#v3-owl-feather)" stroke="#68ddeb" strokeWidth="4"/>{[0,1,2,3].map((n)=><path key={n} d={`M${26+n*17} ${126+n*13}q-1 43 58 67`} fill="none" stroke="#a6eefa" strokeWidth="7" strokeLinecap="round" opacity=".8"/>)}</g>
      <g className="jp-owl-wing jp-owl-wing-right"><path d="M204 155q61-75 104-43-8 68-91 100l-35-25Z" fill="url(#v3-owl-feather)" stroke="#68ddeb" strokeWidth="4"/>{[0,1,2,3].map((n)=><path key={n} d={`M${294-n*17} ${126+n*13}q1 43-58 67`} fill="none" stroke="#a6eefa" strokeWidth="7" strokeLinecap="round" opacity=".8"/>)}</g>
      <g className="jp-owl-body"><path d="M87 168q-3-45 73-52 76 7 73 52l-15 104q-58 37-116 0Z" fill="url(#v3-owl-feather)" stroke="#56d7e8" strokeWidth="4"/><path d="M112 187q48-34 96 0l-10 72q-38 24-76 0Z" fill="#c7d7d4" opacity=".22" stroke="url(#v3-gold)" strokeWidth="3"/><path d="m117 190 43 20 43-20m-69 26 26 15 26-15" fill="none" stroke="url(#v3-gold)" strokeWidth="5" strokeLinecap="round"/><path d="M120 269v12m80-12v12" stroke="#d4b56d" strokeWidth="8" strokeLinecap="round"/></g>
      <g className="jp-owl-head"><path d="m88 90 9-69 48 41h31l48-41 9 69-7 64q-17 35-75 38-58-3-75-38Z" fill="url(#v3-owl-feather)" stroke="#62dce9" strokeWidth="4"/><path d="m98 34 37 35-31 23Zm124 0-37 35 31 23Z" fill="url(#v3-gold)" stroke="#ffe6a0" strokeWidth="3"/><g className="jp-owl-brows"><path d="M101 94q28-23 52-2m14 0q24-21 52 2" fill="none" stroke="url(#v3-gold)" strokeWidth="10" strokeLinecap="round"/></g><g className="jp-owl-eyes"><ellipse cx="132" cy="117" rx="31" ry="36" fill="#101c2c" stroke="url(#v3-gold)" strokeWidth="7"/><ellipse cx="188" cy="117" rx="31" ry="36" fill="#101c2c" stroke="url(#v3-gold)" strokeWidth="7"/><circle cx="132" cy="118" r="18" fill="#bd873d" filter="url(#v3-glow)"/><circle cx="188" cy="118" r="18" fill="#bd873d" filter="url(#v3-glow)"/><circle cx="132" cy="118" r="8" fill="#fff1bb"/><circle cx="188" cy="118" r="8" fill="#fff1bb"/></g><path d="m149 145 11 20 11-20-11-8Z" fill="url(#v3-gold)" stroke="#fff0bd" strokeWidth="2"/><path d="M132 174q28 15 56 0" fill="none" stroke="#72dce9" strokeWidth="4"/></g>
    </g>}
    {avatar === "core" && <g className="jp-character jp-energy-character">
      <circle cx="160" cy="150" r="104" fill="#173e79" opacity=".2" filter="url(#v3-shadow)"/>
      <g className="jp-core-orbit jp-core-orbit-a"><ellipse cx="160" cy="150" rx="139" ry="47" fill="none" stroke="#39eaff" strokeWidth="5" transform="rotate(-30 160 150)"/><ellipse cx="160" cy="150" rx="139" ry="47" fill="none" stroke="#8d69ff" strokeWidth="3" transform="rotate(30 160 150)"/></g>
      <g className="jp-core-orbit jp-core-orbit-b"><ellipse cx="160" cy="150" rx="118" ry="36" fill="none" stroke="#a4faff" strokeWidth="4" transform="rotate(72 160 150)"/><ellipse cx="160" cy="150" rx="118" ry="36" fill="none" stroke="#5e8cff" strokeWidth="3" transform="rotate(-72 160 150)"/></g>
      <g className="jp-core-arms"><path d="M68 133Q20 78 48 40q35 25 45 71m159 22q48-55 20-93-35 25-45 71M75 178Q20 212 50 257m170-79q55 34 25 79" fill="none" stroke="#53eaff" strokeWidth="10" strokeLinecap="round" filter="url(#v3-glow)"/></g>
      <circle className="jp-core-pulse" cx="160" cy="150" r="65" fill="#163a70" stroke="#75edff" strokeWidth="5"/><circle cx="160" cy="150" r="51" fill="url(#v3-core)" filter="url(#v3-glow)"/><circle cx="160" cy="150" r="28" fill="#f7ffff" opacity=".95"/><circle cx="160" cy="150" r="13" fill="#7adfff"/>
      <g className="jp-core-particles" fill="#d9ffff" filter="url(#v3-glow)"><circle cx="45" cy="85" r="5"/><circle cx="273" cy="83" r="5"/><circle cx="68" cy="237" r="4"/><circle cx="251" cy="235" r="4"/><circle cx="160" cy="16" r="4"/><circle cx="160" cy="285" r="4"/></g>
    </g>}
    {avatar === "robot" && <g className="jp-character jp-robot-character">
      <g className="jp-robot-antenna"><path d="M160 53V28" stroke="#a9e8d8" strokeWidth="8" strokeLinecap="round"/><circle cx="160" cy="21" r="12" fill="#83efce" stroke="#f0fffa" strokeWidth="4"/></g>
      <g className="jp-robot-body"><path d="M104 165q-47 8-47 60l14 46q89 34 178 0l14-46q0-52-47-60Z" fill="url(#v3-pearl)" stroke="#eaffff" strokeWidth="5"/><path d="M107 190q53 26 106 0" fill="none" stroke="#fff" strokeWidth="5" opacity=".8"/><rect x="139" y="190" width="42" height="14" rx="7" fill="#729b9c"/><circle cx="111" cy="224" r="7" fill="#82e9c7"/><circle cx="209" cy="224" r="7" fill="#5bdfff"/><path d="M130 264v13m60-13v13" stroke="#b7fff0" strokeWidth="7" strokeLinecap="round"/></g>
      <g className="jp-robot-arm jp-robot-arm-left"><path d="M103 182q-35-11-47 18l-19 33q-8 16 7 24 15 7 25-9l26-30 26-9Z" fill="url(#v3-pearl)" stroke="#dffff9" strokeWidth="4"/><circle cx="61" cy="204" r="14" fill="#8baab2" stroke="#eaffff" strokeWidth="4"/><path d="M43 244q-23-8-28-27l-7-24q-3-13 8-16 11-2 15 10l7 15 8-17q6-10 15-4 9 7 2 17l-8 29Z" fill="url(#v3-pearl)" stroke="#eaffff" strokeWidth="3"/></g>
      <g className="jp-robot-arm jp-robot-arm-right"><path d="M217 182q35-11 47 18l19 33q8 16-7 24-15 7-25-9l-26-30-26-9Z" fill="url(#v3-pearl)" stroke="#dffff9" strokeWidth="4"/><circle cx="259" cy="204" r="14" fill="#8baab2" stroke="#eaffff" strokeWidth="4"/><path d="M277 244q23-8 28-27l7-24q3-13-8-16-11-2-15 10l-7 15-8-17q-6-10-15-4-9 7-2 17l8 29Z" fill="url(#v3-pearl)" stroke="#eaffff" strokeWidth="3"/></g>
      <g className="jp-robot-head"><path d="M78 99q0-48 45-53h74q45 5 45 53v54q0 32-37 38H115q-37-6-37-38Z" fill="url(#v3-pearl)" stroke="#f0ffff" strokeWidth="5"/><path d="M96 65q64-25 128 0" fill="none" stroke="#fff" strokeWidth="6" opacity=".9"/><rect x="92" y="83" width="136" height="76" rx="29" fill="#071725" stroke="#7898a3" strokeWidth="4"/><g className="jp-robot-eyes"><path d="M117 111q14-22 28 0v15q-14 15-28 0Z" fill="#76f4df" filter="url(#v3-glow)"/><path d="M175 111q14-22 28 0v15q-14 15-28 0Z" fill="#65dfff" filter="url(#v3-glow)"/><path d="M135 140q25 17 50 0" fill="none" stroke="#a5ffed" strokeWidth="5" strokeLinecap="round"/></g><path d="M65 104h13m164 0h13" stroke="#79e8d4" strokeWidth="10" strokeLinecap="round"/></g>
      <g className="jp-robot-jet"><path d="M144 278q16 19 32 0l-16 22Z" fill="#62e8ff" filter="url(#v3-glow)"/><path d="M151 281q9 12 18 0" stroke="#fff" strokeWidth="3" fill="none"/></g>
    </g>}
  </svg>;
}

export function AvatarFigure({ avatar = "core", state = "idle", size = 112, className = "" }) {
  return <div className={`jp-avatar jp-avatar-${avatar} jp-avatar-${state} ${className}`} style={{ width: size, height: size }}>
    <span className="jp-avatar-aura"/><AvatarArtwork avatar={avatar} state={state}/><span className="jp-avatar-spark jp-spark-one"/><span className="jp-avatar-spark jp-spark-two"/>
  </div>;
}

export default function AvatarOnboarding({ initialAvatar = "core", onComplete }) {
  const [avatar, setAvatar] = useState(initialAvatar);
  const [phase, setPhase] = useState("selection");
  const [step, setStep] = useState(0);
  const [avatarState, setAvatarState] = useState("idle");
  const speechRef = useRef(null);
  const finishedRef = useRef(false);
  const finishTimer = useRef(null);
  const minimizeAndFinish = () => {
    if (finishedRef.current) return;
    finishedRef.current = true;
    window.speechSynthesis?.cancel?.();
    setPhase("minimizing");
    setAvatarState("minimize");
    finishTimer.current = window.setTimeout(() => onComplete(avatar), 1050);
  };
  useEffect(() => () => {
    window.speechSynthesis?.cancel?.();
    if (finishTimer.current) window.clearTimeout(finishTimer.current);
  }, []);
  useEffect(() => {
    if (phase !== "tour" || finishedRef.current) return;
    setAvatarState(step === 0 ? "greeting" : step === 1 ? "expressive_cue" : "talking");
    if (!( "speechSynthesis" in window) || !window.SpeechSynthesisUtterance) {
      const timer = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(4200, JUSTCHAT_TOUR[step].length * 48));
      return () => window.clearTimeout(timer);
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(JUSTCHAT_TOUR[step]);
    utterance.lang = "pt-BR"; utterance.rate = 1.02;
    utterance.pitch = avatar === "owl" ? .94 : avatar === "robot" ? 1.08 : 1;
    speechRef.current = utterance;
    utterance.onend = () => {
      if (finishedRef.current) return;
      if (step < JUSTCHAT_TOUR.length - 1) setStep(value => value + 1); else minimizeAndFinish();
    };
    utterance.onerror = () => {
      if (finishedRef.current) return;
      finishTimer.current = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(3800, JUSTCHAT_TOUR[step].length * 45));
    };
    window.speechSynthesis.speak(utterance);
    return () => { utterance.onend = null; utterance.onerror = null; };
  }, [phase, step, avatar]);
  const beginTour = id => {
    setAvatar(id);
    try { localStorage.setItem("jp-avatar-selected", JSON.stringify(id)); } catch {}
    setPhase("tour"); setStep(0);
  };
  return <div className={`jp-onboarding jp-onboarding-${phase}`}>
    <div className="jp-onboarding-top"><span className="jp-brand-mark"><Sparkles size={17}/> JUSTCHAT</span>{phase !== "selection" && <button className="jp-skip" onClick={minimizeAndFinish}><SkipForward size={15}/> Pular tour</button>}</div>
    {phase === "selection" ? <div className="jp-selection">
      <div className="jp-intro"><small>INNOVA XR · JUSTPAY.AI</small><h1>Escolha seu<br/><em>assistente inteligente.</em></h1><p>Selecione o personagem que vai acompanhar você no JustChat. Essa escolha pode ser alterada futuramente.</p></div>
      <div className="jp-avatar-grid">{Object.values(AVATAR_CONFIG).map(item => <button key={item.id} className={`jp-avatar-option ${avatar === item.id ? "selected" : ""}`} onClick={() => setAvatar(item.id)}><AvatarFigure avatar={item.id} state="idle" size={124}/><span>{item.title}</span><small>{item.id === "fox" ? "Ágil · Estratégica" : item.id === "owl" ? "Analítica · Confiável" : item.id === "core" ? "Neutra · Adaptável" : "Prático · Acolhedor"}</small>{avatar === item.id && <i><Check size={14}/></i>}</button>)}</div>
      <button className="jp-primary" onClick={() => beginTour(avatar)}>ESCOLHER E CONTINUAR <ArrowRight size={17}/></button>
    </div> : <div className="jp-tour"><div className="jp-tour-avatar"><AvatarFigure avatar={avatar} state={avatarState} size={phase === "minimizing" ? 42 : 190}/></div><div className="jp-tour-copy"><small>JUSTCHAT · APRESENTAÇÃO {Math.min(step + 1, 4)} / 4</small><div className="jp-tour-bubble">{phase === "minimizing" ? "Indo para o JustChat…" : JUSTCHAT_TOUR[step]}</div>{phase === "tour" && <div className="jp-tour-progress"><i style={{ width: ((step + 1) / 4 * 100) + "%" }}/></div>}</div></div>}
    <div className="jp-onboarding-footer">INNOVA XR · TECHNOLOGY SOLUTIONS</div>
  </div>;
}
