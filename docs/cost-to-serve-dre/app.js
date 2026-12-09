'use strict';
const $=id=>document.getElementById(id),fmt=n=>n===null?'—':new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n/100),esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let base,state={},result;const opened=new Map();
const months=[...new Set(BANK_DATA.custos.map(c=>c.mes))].sort();
$('month').innerHTML=months.map(m=>`<option>${m}</option>`).join('');$('month').value='2025-07';
$('exitProduct').innerHTML=BANK_DATA.produtos.map(p=>`<option value="${p.produto_id}">${esc(p.nome)}</option>`).join('');
function input(scope,key,field,value,label,money=false,disabled=false){return `<input class="edit ${money?'':'small'}" type="text" inputmode="${money?'decimal':'numeric'}" aria-label="${esc(label)}" data-scope="${scope}" data-key="${esc(key)}" data-field="${field}" data-money="${money}" value="${money?(value/100).toFixed(2):value}" ${disabled?'disabled':''}>`;}
function row(label,b,s,note='',cls=''){
 const delta=s===null||b===null?null:s-b,benefit=label.startsWith('Receita')||cls==='result';
 return `<tr class="${cls}"><td>${label}</td><td>${fmt(b)}</td><td>${fmt(s)}</td><td class="${delta!==null&&delta*(benefit?1:-1)<0?'neg':'pos'}">${fmt(delta)}</td><td class="note">${note}</td></tr>`;
}
function thead(){return '<thead><tr><th>Conta gerencial</th><th>Base</th><th>Cenário</th><th>Δ valor</th><th>Premissa / edição</th></tr></thead>';}
function dre(g,notes={}){return `<div class="wrap"><table>${thead()}<tbody>${row('Receita sintética',g.baseRevenue,g.revenue,notes.revenue||'Receitas fictícias; não derivadas das transações de custos.')}${row('(−) Custo de servir',g.baseService,g.service,'Custos fixos + variáveis do serviço ativo.')}${row('(−) Marketing incremental',0,g.marketing,notes.marketing||'Somente investimento adicional informado.')}${row('(−) Custos remanescentes',0,g.stranded,'Custos fixos da operação retirada que não foram declarados evitáveis.')}${row('(=) Resultado gerencial',g.baseResult,g.result,'Antes de despesas centrais, tributos, funding e perdas.','result')}<tr><td>Clientes ativos sintéticos</td><td>${g.baseClients}</td><td>${g.clients}</td><td>${g.clients-g.baseClients}</td><td class="note">Novos clientes são uma coorte hipotética.</td></tr>${row('Custo de servir / cliente',g.baseCostPerClient,g.costPerClient,'Média do serviço ativo; exclui custos remanescentes e despesas centrais.')}</tbody></table></div>`;}
function draw(){
 document.querySelectorAll('details[data-open]').forEach(d=>opened.set(d.dataset.open,d.open));
 result=CTS.evaluate(base,state);drawCube();const t=result.total;
 $('summary').innerHTML=[['Resultado da base',t.baseResult,'Inclui despesas centrais'],['Resultado do cenário',t.result,'Sem tributos/funding/perdas'],['Variação de resultado',t.result-t.baseResult,'Positivo = melhora aritmética'],['Custo de servir / cliente',t.costPerClient,t.clients+' clientes ativos sintéticos']].map(([label,n,note])=>`<div class="card"><span>${label}</span><strong class="${n<0?'neg':'pos'}">${fmt(n)}</strong><small>${note}</small></div>`).join('');
 $('tableRoot').innerHTML=result.products.map((p,pi)=>{
 const ps=state.products?.[p.id]||{};
 return `<details class="product" data-open="${p.id}" ${pi===0?'open':''}><summary>${esc(p.name)} · Resultado cenário: ${fmt(p.result)}</summary><div class="body"><div class="product-controls"><label><input type="checkbox" aria-label="Manter ${esc(p.name)}" data-scope="products" data-key="${p.id}" data-field="enabled" ${ps.enabled!==false?'checked':''}>Manter produto</label><label>Fixo evitável ao retirar (%) ${input('products',p.id,'avoidablePct',ps.avoidablePct||0,'Fixo evitável '+p.name)}</label></div><p class="hint">Hipótese de redução de custo fixo, não economia contratual comprovada. Retirar não redistribui despesas para os demais produtos.</p><div class="product-summary">${dre(p)}</div>${p.groups.map((g,gi)=>channel(g,gi===0)).join('')}</div></details>`;
 }).join('');
 $('central').innerHTML=`<h2>Conciliação do resultado consolidado</h2><div class="wrap"><table>${thead()}<tbody>${row('Custo de origem conciliado',base.sourceCost,t.baseService+t.central,'Base: produtos + corporativo/capacidade não atribuída.')}${row('(−) Despesas centrais / não atribuídas',t.central,t.central,'Mantidas separadas, inclusive ao retirar produto.')}${row('(=) Resultado consolidado',t.baseResult,t.result,'Receita − servir − marketing − remanescentes − centrais.','result')}</tbody></table></div><details class="subdetail"><summary>Áreas das despesas centrais</summary><div class="wrap"><table><tbody>${Object.entries(base.centralAreas).map(([a,c])=>`<tr><td>${esc(base.areas[a]||a)}</td><td>${fmt(c)}</td></tr>`).join('')}</tbody></table></div></details>`;
 document.querySelectorAll('details[data-open]').forEach(d=>{if(opened.has(d.dataset.open))d.open=opened.get(d.dataset.open);});
}
function channel(g,open){
 const s=state.groups?.[g.key]||{};g.baseCostPerClient=g.baseService/g.baseClients;g.costPerClient=g.clients?g.service/g.clients:null;
 const disabled=!g.active;
 const marketing=input('groups',g.key,'marketing',s.marketing||0,'Marketing adicional '+g.key,true,disabled);
 const customers=g.customerRows.map(c=>`<tr><td>${c.id.endsWith('|NEW')?'Novos clientes (coorte)':esc(c.id.split('|').at(-1))}</td><td>${c.count}</td><td>${fmt(c.baseRevenue)}</td><td>${c.id.endsWith('|NEW')?fmt(c.revenue):input('customers',c.id,'revenue',state.customers?.[c.id]?.revenue??c.baseRevenue,'Receita '+c.id,true,disabled)}</td><td>${fmt(c.cost)}</td><td>${c.count?fmt(c.cost/c.count):'—'}</td><td>${c.id.endsWith('|NEW')?'Peso médio × novos clientes':input('customers',c.id,'weight',c.weight,'Peso de rateio '+c.id,false,disabled)}</td></tr>`).join('');
 return `<details class="channel" data-open="${g.key}" ${open?'open':''}><summary>Canal ${esc(g.channel)} · Resultado: ${fmt(g.result)}</summary><div class="body"><label class="product-controls"><input type="checkbox" aria-label="Manter canal ${esc(g.key)}" data-scope="groups" data-key="${g.key}" data-field="enabled" ${s.enabled!==false?'checked':''}>Manter canal (sujeito ao produto ativo)</label>${dre(g,{marketing})}<div class="product-controls"><label>CAC hipotético (R$) ${input('groups',g.key,'cac',s.cac??100000,'CAC '+g.key,true,disabled)}</label><label>Resposta assumida (%) ${input('groups',g.key,'responsePct',s.responsePct||0,'Resposta '+g.key,false,disabled)}</label><span class="hint">${g.acquired} novos clientes hipotéticos no mês; sem prazo de maturação.</span></div><p class="hint">${g.assumedChannel?'Inclui custos sem canal medido: distribuição igual entre canais do produto, como premissa sintética explícita.':'Canal identificado nos registros de custo.'}</p><details class="subdetail" data-open="${g.key}-areas"><summary>Custos por área interna</summary><div class="wrap"><table><thead><tr><th>Área dona</th><th>Base</th><th>Serviço ativo</th><th>Remanescente</th></tr></thead><tbody>${Object.entries(g.areas).map(([a,v])=>`<tr><td>${esc(base.areas[a]||a)}</td><td>${fmt(v.base)}</td><td>${fmt(v.service)}</td><td>${fmt(v.stranded)}</td></tr>`).join('')}</tbody></table></div></details><details class="subdetail" data-open="${g.key}-customers"><summary>Clientes fictícios e rateio · ${g.clients} ativos</summary><p class="hint">Receita de cenário e peso de rateio são editáveis. Pesos não são medição de consumo; alterar peso redistribui o mesmo custo do canal. Custos remanescentes ficam fora dos clientes.</p><div class="wrap"><table><thead><tr><th>Cliente / coorte</th><th>Quantidade ativa</th><th>Receita base</th><th>Receita cenário (R$)</th><th>Custo cenário</th><th>Custo / cliente</th><th>Peso sintético</th></tr></thead><tbody>${customers}</tbody></table></div></details></div></details>`;
}
function fail(e){
 const messages={'Invalid CAC cents':'O CAC precisa ser positivo e estar dentro do limite.','Invalid marketing cents':'Informe investimento não negativo dentro do limite.','Invalid response percent':'A resposta deve ser um inteiro entre 0 e 100%.','Invalid fixed avoidability percent':'O custo fixo evitável deve estar entre 0 e 100%.','Invalid customer revenue cents':'Informe receita não negativa dentro do limite.','Invalid synthetic customer weight':'Use peso inteiro entre 1 e 10.000.','Invalid new customers (maximum 10000)':'A hipótese excede o limite de 10.000 novos clientes por canal.'};
 $('error').hidden=false;$('error').textContent='Cenário não aplicado. Último resultado válido mantido. '+(messages[e.message]||e.message);
}
$('tableRoot').addEventListener('change',e=>{
 const el=e.target;if(!el.dataset.scope)return;
 try{
  let v;if(el.type==='checkbox')v=el.checked;
  else{const s=el.value.trim();if(!/^\d+([.,]\d{1,2})?$/.test(s))throw Error('Use número não negativo, sem separador de milhar.');v=Number(s.replace(',','.'));if(el.dataset.money==='true')v=Math.round(v*100);else if(!Number.isInteger(v))throw Error('Use percentual/peso inteiro.');}
  const next=structuredClone(state),{scope,key,field}=el.dataset;next[scope]??={};next[scope][key]??={};next[scope][key][field]=v;
  CTS.evaluate(base,next);state=next;$('error').hidden=true;draw();
 }catch(error){fail(error);}
});
function load(){try{base=CTS.build(BANK_DATA,{month:$('month').value,scenario:$('scenario').value},compareBank);state={};opened.clear();$('error').hidden=true;draw();}catch(e){fail(e);}}
$('month').addEventListener('change',load);$('scenario').addEventListener('change',load);$('reset').addEventListener('click',()=>{state={};$('error').hidden=true;draw();});
$('exit').addEventListener('click',()=>{const id=$('exitProduct').value;state.products??={};state.products[id]??={};state.products[id].enabled=false;draw();});
$('export').addEventListener('click',()=>{
 const rows=[['product','channel','account','base_cents','scenario_cents']];for(const g of result.groups)for(const [name,b,s] of [['revenue',g.baseRevenue,g.revenue],['service',g.baseService,g.service],['marketing',0,g.marketing],['stranded',0,g.stranded],['result',g.baseResult,g.result]])rows.push([g.product,g.channel,name,b,s]);
 rows.push(['CENTRAL','NA','central',base.central,base.central],['TOTAL','ALL','result',result.total.baseResult,result.total.result]);
 const csv=rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n'),url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='cost-to-serve-dre-'+base.selection.month+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
load();

function activateTab(selected){
 const ids=['simulation','method','architecture'];ids.forEach(id=>{const active=id===selected;$(id+'-panel').hidden=!active;$(id+'-tab').setAttribute('aria-selected',String(active));$(id+'-tab').tabIndex=active?0:-1;});
 const hashes={simulation:'#simulacao',method:'#metodo',architecture:'#arquitetura'};history.replaceState(null,'',hashes[selected]);
}
['simulation','method','architecture'].forEach((id,i,ids)=>{
 $(id+'-tab').addEventListener('click',()=>activateTab(id));
 $(id+'-tab').addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();const n=e.key==='Home'?0:e.key==='End'?ids.length-1:(i+(e.key==='ArrowRight'?1:-1)+ids.length)%ids.length;activateTab(ids[n]);$(ids[n]+'-tab').focus();}});
});
function lesson(){
 const simple=Number($('simpleCases').value),complex=Number($('complexCases').value),minutes=simple*2+complex*6,cost=minutes*200,idle=Math.max(0,1200000-cost),volume=simple+complex;
 $('simpleCount').value=simple;$('complexCount').value=complex;
 $('lessonResults').innerHTML=[['Volume de casos',String(volume)],['Mix complexo',volume?(complex/volume*100).toFixed(1)+'%':'—'],['Trabalho à taxa de referência',fmt(cost)]].map(([l,v])=>`<div class="card"><span>${l}</span><strong>${v}</strong></div>`).join('');
 $('lessonEquation').textContent=minutes>6000?`Sobrecarga: ${minutes-6000} minutos além da capacidade. ${fmt(cost)} é custo requerido à taxa de referência; não é despesa realizada nem alocação conciliada à equipe existente.`:`${minutes} min consumidos × R$ 2/min = ${fmt(cost)} de trabalho. Capacidade ociosa: ${fmt(idle)}. Trabalho + ociosidade = R$ 12.000,00.`;
}
$('simpleCases').addEventListener('input',lesson);$('complexCases').addEventListener('input',lesson);lesson();activateTab(location.hash==='#metodo'?'method':location.hash==='#arquitetura'?'architecture':'simulation');


function cubeLabel(value,dimension){
 if(dimension==='area')return value==='MARKETING_HYPOTHESIS'?'Marketing (hipótese)':base.areas[value]||value;
 if(dimension==='product')return base.products.find(p=>p.id===value)?.name||value;
 return value;
}
function drawCube(){
 if(!$('cubeProduct').options.length){
  $('cubeProduct').innerHTML='<option value="ALL">Todos</option>'+base.products.map(p=>`<option value="${p.id}">${esc(p.name)}</option>`).join('')+'<option value="CENTRAL">Centrais / não atribuídos</option>';
  $('cubeChannel').innerHTML='<option value="ALL">Todos</option>'+[...new Set(base.groups.map(g=>g.channel).concat('NA'))].sort().map(c=>`<option>${esc(c)}</option>`).join('');
 }
 try{
  const facts=CTS.cube(base,result),rows=$('cubeRows').value,columns=$('cubeColumns').value;
  const cells=CTS.pivot(facts,{rows,columns,metric:$('cubeMetric').value,product:$('cubeProduct').value,channel:$('cubeChannel').value});
  const rr=[...new Set(cells.map(c=>c.row))],cc=[...new Set(cells.map(c=>c.column))];
  const show=(b,c)=>`<strong>${fmt(c)}</strong><br><small class="hint">Base ${fmt(b)}<br>Δ ${fmt(c-b)}</small>`;
  const tb=cells.reduce((s,c)=>s+c.base,0),tc=cells.reduce((s,c)=>s+c.current,0);
  $('cubeTable').innerHTML=`<table><thead><tr><th>${esc($('cubeRows').selectedOptions[0].textContent)}</th>${cc.map(c=>`<th>${esc(cubeLabel(c,columns))}</th>`).join('')}<th>Total</th></tr></thead><tbody>${rr.map(r=>{const rc=cells.filter(c=>c.row===r);return `<tr><td>${esc(cubeLabel(r,rows))}</td>${cc.map(c=>{const v=rc.find(x=>x.column===c);return `<td>${show(v?.base||0,v?.current||0)}</td>`;}).join('')}<td>${show(rc.reduce((s,c)=>s+c.base,0),rc.reduce((s,c)=>s+c.current,0))}</td></tr>`;}).join('')}<tr class="result"><td>Total</td>${cc.map(c=>{const v=cells.filter(x=>x.column===c);return `<td>${show(v.reduce((s,c)=>s+c.base,0),v.reduce((s,c)=>s+c.current,0))}</td>`;}).join('')}<td>${show(tb,tc)}</td></tr></tbody></table>`;
  $('cubeMessage').textContent=`Competência ${base.selection.month} · ${facts.length} fatos na projeção local · Valores em BRL; ${cells.length} combinações no recorte. Os custos por área e cliente preservam os totais da DRE.`;
 }catch(e){$('cubeTable').innerHTML='';$('cubeMessage').textContent=e.message==='Revenue has no internal-area allocation'?'Receitas não têm atribuição por área interna. Escolha produto, canal ou cliente.':e.message==='Choose distinct cube dimensions'?'Escolha dimensões diferentes nas linhas e colunas.':'Não foi possível montar este recorte.';}
}
['cubeRows','cubeColumns','cubeMetric','cubeProduct','cubeChannel'].forEach(id=>$(id).addEventListener('change',drawCube));
$('cubeExport').addEventListener('click',()=>{
 const facts=CTS.cube(base,result),fields=['scenario','period','product','channel','area','customer','kind','cents'];
 const csv=[fields,...facts.map(f=>fields.map(k=>f[k]))].map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='cost-to-serve-cube-'+base.selection.month+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
