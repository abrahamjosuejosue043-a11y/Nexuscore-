"""Deterministic finance prototype fallback when the AI provider is rate-limited."""
from __future__ import annotations
import re
from typing import Any

def build_quota_fallback_prototype(idea: str) -> dict[str, Any]:
    if not re.search(r"\b(financ|saldo|receita|despesa|transfer|conta|banco|pagamento|or[cç]amento)\b", str(idea), re.I):
        raise ValueError("Sem modelo local validado para este domínio; aguarde a disponibilidade do provedor.")
    html = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Finance Lab</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:18px;background:#08101e;color:#edf6ff;font:15px system-ui}main{max-width:950px;margin:auto}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.card{background:#142238;border:1px solid #30445f;border-radius:15px;padding:16px;min-width:0}.wide{grid-column:span 2}h1{font-size:25px}.muted{color:#a6b7cc}.value{font-size:24px;font-weight:800;margin-top:8px}.green{color:#4ade80}.red{color:#fb7185}label{display:block;margin:12px 0 5px;color:#a6b7cc}input,select{width:100%;padding:12px;background:#091525;border:1px solid #405674;border-radius:9px;color:white;font:inherit}button{padding:12px;border:0;border-radius:9px;background:linear-gradient(100deg,#0891b2,#6366f1);color:white;font-weight:bold;margin:10px 5px 0 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:9px 3px;border-bottom:1px solid #30445f;font-size:13px}canvas{width:100%;height:170px}@media(max-width:650px){.grid{grid-template-columns:1fr}.wide{grid-column:auto}body{padding:10px}}
</style></head><body><main><h1>Finance Lab</h1><p class="muted">Simulação financeira local · dados fictícios</p><section class="grid">
<div class="card"><span class="muted">Saldo disponível</span><div class="value" id="bal">R$ 10.000,00</div></div><div class="card"><span class="muted">Receitas</span><div class="value green" id="inc">R$ 0,00</div></div><div class="card"><span class="muted">Despesas</span><div class="value red" id="exp">R$ 0,00</div></div>
<div class="card"><h3>Nova operação</h3><label>Tipo</label><select id="kind"><option value="in">Receita / depósito</option><option value="out">Despesa / saque</option><option value="transfer">Transferência fictícia</option></select><label>Valor (R$)</label><input id="amount" type="number" min=".01" step=".01" value="250"><label>Descrição</label><input id="desc" value="Operação de teste"><button id="add">Registrar operação</button><button id="reset">Reiniciar</button><p id="msg" class="muted">Pronto para simular.</p></div>
<div class="card wide"><h3>Evolução do saldo</h3><canvas id="chart" width="800" height="190"></canvas></div><div class="card wide"><h3>Histórico</h3><table><thead><tr><th>Tipo</th><th>Descrição</th><th>Valor</th><th>Saldo</th></tr></thead><tbody id="rows"><tr><td colspan="4">Nenhuma operação.</td></tr></tbody></table></div>
</section><p class="muted">Não conecta a bancos nem movimenta dinheiro real. Os dados ficam apenas nesta sessão e são apagados ao recarregar.</p></main>
<script>(()=>{let b=10000,inc=0,exp=0,h=[],p=[b];const $=x=>document.getElementById(x),fmt=x=>x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'});function render(){$('bal').textContent=fmt(b);$('inc').textContent=fmt(inc);$('exp').textContent=fmt(exp);$('rows').innerHTML=h.length?h.slice().reverse().map(x=>'<tr><td>'+x.k+'</td><td>'+x.d.replace(/[&<>"]/g,'')+'</td><td>'+fmt(x.v)+'</td><td>'+fmt(x.b)+'</td></tr>').join(''):'<tr><td colspan="4">Nenhuma operação.</td></tr>';let c=$('chart'),x=c.getContext('2d'),mn=Math.min(...p,0),mx=Math.max(...p,1);x.clearRect(0,0,c.width,c.height);x.strokeStyle='#4de2e8';x.lineWidth=3;x.beginPath();p.forEach((v,i)=>{let px=20+(c.width-40)*i/Math.max(1,p.length-1),py=c.height-15-(v-mn)/(mx-mn)*(c.height-30);i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()}$('add').onclick=()=>{let v=Number($('amount').value),k=$('kind').value,d=$('desc').value||'Operação';if(!Number.isFinite(v)||v<=0){$('msg').textContent='Informe valor maior que zero.';return}if(k!=='in'&&v>b){$('msg').textContent='Saldo insuficiente.';return}if(k==='in')inc+=v;else exp+=v;b+=k==='in'?v:-v;h.push({k:k==='in'?'Receita':k==='out'?'Despesa':'Transferência',d,v,b});p.push(b);$('msg').textContent='Operação simulada com sucesso.';render()};$('reset').onclick=()=>{b=10000;inc=exp=0;h=[];p=[b];$('msg').textContent='Simulação reiniciada.';render()};render()})();</script></body></html>'''
    return {
      "nome":"Nexuscore Finance Lab",
      "resumo":"Simulador local de finanças com saldo, receitas, despesas, transferências fictícias, gráfico e histórico.",
      "problema":"Testar operações financeiras e observar seus efeitos no saldo sem movimentar dinheiro real.",
      "usuarios":["Usuários que desejam testar um app financeiro","Equipe de produto e engenharia"],
      "funcionalidades":["Saldo inicial de demonstração","Registrar receitas e depósitos","Registrar despesas e saques","Transferências fictícias","Validação de saldo insuficiente","Gráfico de evolução do saldo","Histórico de operações","Reiniciar simulação"],
      "arquitetura":["HTML, CSS e JavaScript autocontidos","Estado mantido na memória do navegador","Execução em iframe isolado sem acesso à rede"],
      "fluxos":["Selecionar operação","Informar valor e descrição","Validar saldo disponível","Atualizar indicadores, gráfico e histórico"],
      "premissas":["Todos os valores são fictícios","Transferências são simuladas como saídas","Dados não persistem após recarregar"],
      "riscos":["Não há conexão bancária","Não há autenticação nem persistência","Não utilizar para movimentações ou decisões financeiras reais"],
      "dependencias":["Nenhuma dependência externa","Integração bancária futura exigirá backend seguro e autorização"],
      "testes":["Registrar receita","Registrar despesa","Tentar despesa acima do saldo","Verificar atualização do gráfico","Reiniciar e conferir indicadores"],
      "proximas_etapas":["Definir regras de contas e categorias","Projetar backend e banco de dados","Implementar autenticação e auditoria","Integrar serviços somente após aprovação"],
      "html":html
    }
