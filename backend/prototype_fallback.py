"""Universal local prototype scaffold used when the AI provider is unavailable.

This fallback accepts any idea and produces an editable, interactive project
workbench. It is an exploratory scaffold, not a domain-validated simulator.
"""
from __future__ import annotations

import html
import re
from typing import Any


def _clean_idea(value: str) -> str:
    return " ".join(str(value or "").split()).strip()[:4000]


def _project_name(idea: str) -> str:
    words = re.findall(r"[\wÀ-ÿ'-]+", idea, flags=re.UNICODE)
    return " ".join(words[:7]).strip(" .,:;!?") or "Novo projeto"


def build_quota_fallback_prototype(idea: str) -> dict[str, Any]:
    """Build a safe, generic, interactive scaffold for any user idea."""
    clean = _clean_idea(idea)
    if len(clean) < 12:
        raise ValueError("Descreva a ideia com pelo menos 12 caracteres.")
    name = _project_name(clean)
    safe_name = html.escape(name)
    safe_idea = html.escape(clean)
    safe_js_idea = clean.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    # Domain-aware labels make the local HTML fallback reflect the user's subject.
    profiles = [
        (r"\b(financ|banc|saldo|pagamento|conta|or[cç]amento|transfer)\b", ("Saldo", "Receitas", "Despesas", "Entradas", "Capacidade de pagamento", "Gastos previstos", "Operações", "Saldo projetado")),
        (r"\b(sa[uú]de|cl[ií]nica|hospital|paciente|consulta|m[eé]dic|cuidado)\b", ("Pacientes", "Atendimentos", "Pendências", "Demanda", "Capacidade de atendimento", "Equipe disponível", "Atendimentos", "Fila estimada")),
        (r"\b(estoque|loja|varejo|produto|armaz[eé]m|invent[aá]rio)\b", ("Itens em estoque", "Vendas", "Risco de ruptura", "Demanda", "Capacidade de reposição", "Ritmo de vendas", "Itens processados", "Falta estimada")),
        (r"\b(educa[cç][aã]o|escola|curso|aluno|aula|ensino)\b", ("Alunos", "Concluídos", "Pendentes", "Matrículas", "Capacidade de turmas", "Ritmo de aprendizagem", "Alunos atendidos", "Atividades pendentes")),
        (r"\b(transporte|viagem|voo|avi[aã]o|rota|combust[ií]vel|log[ií]stica|entrega)\b", ("Viagens", "Concluídas", "Atrasos", "Demanda", "Capacidade operacional", "Recursos disponíveis", "Rotas atendidas", "Rotas pendentes")),
        (r"\b(venda|com[eé]rcio|e-commerce|pedido|cliente|marketplace)\b", ("Pedidos", "Vendas", "Pendências", "Demanda", "Capacidade de processamento", "Investimento comercial", "Pedidos atendidos", "Pedidos pendentes")),
    ]
    profile = next((labels for pattern, labels in profiles if re.search(pattern, clean, re.I)),
        ("Entradas", "Resultados", "Pendências", "Volume", "Capacidade", "Recursos", "Processados", "Pendentes"))
    metric_a, metric_b, metric_c, input_label, capacity_label, effort_label, done_label, pending_label = map(html.escape, profile)
    document = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nexuscore Idea Lab</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#070d18;color:#edf5ff;font:15px system-ui;padding:16px}main{max-width:1100px;margin:auto}.muted{color:#9eb0c8}.hero,.card{background:#111d30;border:1px solid #2a405e;border-radius:17px;padding:17px;margin:0 0 13px}.eyebrow{color:#75d8ec;font-size:12px;text-transform:uppercase;letter-spacing:.12em}.hero h1{font-size:clamp(22px,4vw,32px);margin:8px 0}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.metric{background:#0b1627;border:1px solid #2a405e;border-radius:13px;padding:13px}.metric b{font-size:25px;display:block;margin-top:5px}.layout{display:grid;grid-template-columns:1.1fr .9fr;gap:13px}.steps{display:grid;gap:9px}.step{display:flex;gap:10px;align-items:flex-start;padding:10px;background:#0b1627;border-radius:10px}.num{background:#174b66;color:#9be9fa;border-radius:9px;padding:4px 9px;font-weight:800}label{display:block;margin:12px 0 5px;color:#a9bad0}input,select{width:100%;padding:11px;border:1px solid #405675;border-radius:9px;background:#081322;color:white;font:inherit}input[type=range]{padding:0;accent-color:#22c8d8}button{border:0;border-radius:10px;padding:11px 14px;background:linear-gradient(100deg,#0891b2,#6557d8);color:white;font-weight:700;margin:8px 5px 0 0}button.secondary{background:#20344e;border:1px solid #3a5271}canvas{width:100%;height:190px;background:#081322;border-radius:10px}.flow{display:flex;gap:7px;align-items:center;flex-wrap:wrap}.node{padding:10px;border:1px solid #3a6885;border-radius:10px;background:#10283a}.arrow{color:#75d8ec}.log{max-height:180px;overflow:auto}.log p{border-bottom:1px solid #263b56;padding:7px 0;margin:0;font-size:13px}.notice{border-left:3px solid #d6a84e;padding:10px 12px;background:#30291b;color:#f3dda3;border-radius:8px;margin-top:12px}@media(max-width:720px){body{padding:10px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.layout{grid-template-columns:1fr}.hero,.card{padding:13px}}
</style></head><body><main>
<section class="hero"><div class="eyebrow">Nexuscore · bancada de criação</div><h1 id="title">''' + safe_name + r'''</h1><p>Ideia recebida: ''' + safe_idea + r'''</p><p class="muted">Estrutura exploratória criada localmente. Ajuste parâmetros, execute cenários e registre resultados.</p><div class="notice">Modo de contingência: este é um scaffold interativo genérico, não uma simulação especializada nem uma implementação final do domínio.</div></section>
<section class="grid"><div class="metric">''' + metric_a + r'''<b id="inputsOut">40</b></div><div class="metric">''' + metric_b + r'''<b id="capacityOut">30</b></div><div class="metric">''' + done_label + r'''<b id="doneOut">30</b></div><div class="metric">''' + pending_label + r'''<b id="pendingOut">10</b></div></section>
<div class="layout"><section class="card"><h2>Modelo de cenário</h2><p class="muted">Altere os parâmetros para observar como o cenário responde.</p>
<label for="inputRange">''' + input_label + r''' <strong id="inputValue">40</strong></label><input id="inputRange" type="range" min="0" max="100" value="40">
<label for="capacityRange">''' + capacity_label + r''' <strong id="capacityValue">30</strong></label><input id="capacityRange" type="range" min="0" max="100" value="30">
<label for="effortRange">''' + effort_label + r''' <strong id="effortValue">50</strong></label><input id="effortRange" type="range" min="0" max="100" value="50">
<button id="run">Executar cenário</button><button class="secondary" id="next">Avançar etapa</button><button class="secondary" id="reset">Reiniciar</button>
<p id="status" class="muted" aria-live="polite">Cenário pronto para execução.</p></section>
<section class="card"><h2>Fluxo visual</h2><div class="flow"><div class="node">Ideia</div><span class="arrow">→</span><div class="node">Entrada</div><span class="arrow">→</span><div class="node">Processamento</div><span class="arrow">→</span><div class="node">Resultado</div></div><h3>Plano inicial</h3><div class="steps"><div class="step"><span class="num">1</span><span>Definir objetivo, público e resultado esperado</span></div><div class="step"><span class="num">2</span><span>Identificar módulos, dados e regras do domínio</span></div><div class="step"><span class="num">3</span><span>Executar cenários e validar comportamento</span></div><div class="step"><span class="num">4</span><span>Refinar o protótipo para uma versão especializada</span></div></div></section></div>
<section class="card"><h2>Resultados do cenário</h2><canvas id="chart" width="900" height="210"></canvas><p class="muted" id="summary">Ajuste os parâmetros e execute o cenário.</p></section>
<section class="card"><h2>Registro de execução</h2><div class="log" id="log"><p>Nenhuma execução registrada.</p></div><label for="eventText">Nota / observação</label><input id="eventText" maxlength="180" placeholder="Registre uma hipótese ou observação"><button class="secondary" id="addNote">Registrar nota</button></section>
<footer class="muted">Demonstração local e fictícia. Sem chamadas de rede, serviços externos, autenticação ou persistência entre sessões. A Nexuscore deve especializar este modelo quando o provedor de IA estiver disponível.</footer>
</main><script>
(()=>{const $=id=>document.getElementById(id);let step=0,history=[];const vals=()=>({input:+$('inputRange').value,capacity:+$('capacityRange').value,effort:+$('effortRange').value});function draw(){const v=vals(),done=Math.min(v.input,v.capacity),pending=Math.max(0,v.input-done);$('inputValue').textContent=v.input;$('capacityValue').textContent=v.capacity;$('effortValue').textContent=v.effort;$('inputsOut').textContent=v.input;$('capacityOut').textContent=v.capacity;$('doneOut').textContent=done;$('pendingOut').textContent=pending;const c=$('chart'),ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);const data=[v.input,v.capacity,done,pending,v.effort];const labels=['''' + metric_a + r'''','''' + metric_b + r'''','''' + done_label + r'''','''' + pending_label + r'''','''' + effort_label + r''''];const max=Math.max(10,...data);data.forEach((n,i)=>{const x=30+i*170,h=(n/max)*145;ctx.fillStyle=['#22c8d8','#6475e8','#35d399','#f59e0b','#a78bfa'][i];ctx.fillRect(x,175-h,90,h);ctx.fillStyle='#dce9f8';ctx.font='14px system-ui';ctx.fillText(labels[i],x,198);ctx.fillText(String(n),x+35,165-h)});$('summary').textContent='Resultado exploratório: '+done+' unidades processadas e '+pending+' pendentes. Indicador de atendimento: '+(v.input?Math.round(done/v.input*100):100)+'%.'}function log(msg){history.unshift(new Date().toLocaleTimeString('pt-BR')+' · '+msg);$('log').innerHTML=history.slice(0,12).map(x=>'<p>'+x.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))+'</p>').join('')}function run(label){step++;draw();const v=vals();$('status').textContent='Etapa '+step+' executada. Cenário recalculado.';log(label+': entrada '+v.input+', capacidade '+v.capacity+', esforço '+v.effort+'.')}['inputRange','capacityRange','effortRange'].forEach(id=>$(id).addEventListener('input',draw));$('run').onclick=()=>run('Cenário');$('next').onclick=()=>run('Avanço de etapa');$('reset').onclick=()=>{step=0;history=[];$('inputRange').value=40;$('capacityRange').value=30;$('effortRange').value=50;$('status').textContent='Simulação reiniciada.';$('log').innerHTML='<p>Histórico limpo.</p>';draw()};$('addNote').onclick=()=>{const t=$('eventText').value.trim();if(!t)return;log('Nota: '+t);$('eventText').value=''};draw()})();
</script></body></html>'''
    return {
        "nome": f"Nexuscore Lab · {name}"[:160],
        "resumo": "Bancada interativa inicial criada a partir da ideia, com plano visual, parâmetros editáveis, execução de cenários, indicadores, gráfico e registro de eventos.",
        "objetivo": "Explorar a ideia em uma bancada local de demonstração.",
        "problema": clean[:2000],
        "proposta_valor": "Permitir experimentar uma estrutura inicial sem integrações externas.",
        "usuarios": ["Pessoa que propôs a ideia", "Equipe de produto e engenharia"],
        "modulos": ["Painel de cenário", "Controles e indicadores", "Registro de execução"],
        "regras_negocio": ["Os resultados são demonstrativos e não representam dados reais."],
        "plano_execucao": ["Definir objetivo e variáveis", "Executar cenários locais", "Validar regras específicas do domínio"],
        "pesquisa_pendente": ["Pesquisar requisitos e regras específicos do domínio antes de especializar o produto."],
        "visual_prompt": f"Ilustração conceitual original para a ideia: {clean[:600]}. Sem texto, estética editorial tecnológica, composição clara e acabamento profissional.",
        "funcionalidades": [
            "Painel visual com objetivo e ideia original",
            "Parâmetros editáveis para explorar cenários",
            "Execução e avanço de etapas",
            "Indicadores recalculados automaticamente",
            "Gráfico de resultados",
            "Registro de eventos e observações",
        ],
        "arquitetura": [
            "HTML, CSS e JavaScript autocontidos",
            "Estado mantido localmente no navegador",
            "Prévia executada em iframe isolado sem rede",
        ],
        "fluxos": [
            "Definir parâmetros do cenário",
            "Executar ou avançar uma etapa",
            "Observar indicadores e gráfico",
            "Registrar hipóteses e reiniciar o cenário",
        ],
        "premissas": [
            "O pedido foi convertido em uma estrutura exploratória genérica",
            "Parâmetros e resultados são demonstrativos e devem ser substituídos pelas regras específicas do domínio",
            "Nenhuma integração externa foi ativada",
        ],
        "riscos": [
            "Este scaffold não representa ainda um modelo especializado no domínio solicitado",
            "Resultados são fictícios e não devem orientar decisões reais",
            "Dados locais não persistem após recarregar",
        ],
        "dependencias": [
            "Regras específicas do domínio a serem detalhadas e validadas",
            "Integrações reais dependem de implementação e autorização separadas",
        ],
        "testes": [
            "Alterar os três parâmetros e verificar os indicadores",
            "Executar cenário e avançar etapas",
            "Registrar observação e reiniciar",
        ],
        "proximas_etapas": [
            "Refinar a análise do domínio e os requisitos",
            "Substituir parâmetros genéricos por variáveis específicas da ideia",
            "Validar regras, estados e resultados com testes",
            "Implementar integrações somente com autorização",
        ],
        "html": document,
    }
