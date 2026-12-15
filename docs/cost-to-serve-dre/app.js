'use strict';
const $=id=>document.getElementById(id),fmt=n=>n===null?'—':new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n/100),esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let base,state={},result;const undoStack=[],redoStack=[];let editTimer,lastEditKey=null;const opened=new Map();
const months=[...new Set(BANK_DATA.custos.map(c=>c.mes))].sort();
$('month').innerHTML=months.map(m=>`<option>${m}</option>`).join('');$('month').value='2025-07';
$('exitProduct').innerHTML=BANK_DATA.produtos.map(p=>`<option value="${p.produto_id}">${esc(p.nome)}</option>`).join('');
function input(scope,key,field,value,label,money=false,disabled=false){
 return `<input class="edit ${money?'':'small'}" type="text" inputmode="${money?'decimal':'numeric'}" autocomplete="off" spellcheck="false" aria-label="${esc(label)}" title="Edite na célula. Cálculo ao digitar. Enter/Tab navega." data-scope="${scope}" data-key="${esc(key)}" data-field="${field}" data-money="${money}" data-current="${value}" value="${money?esc(fmt(value)):value}" ${disabled?'disabled':''}>`;
}
function row(label,b,s,note='',cls='',scenarioHTML=''){
 const delta=s===null||b===null?null:s-b,benefit=label.startsWith('Receita')||cls==='result';
 return `<tr class="${cls}"><td>${label}</td><td>${fmt(b)}</td><td>${scenarioHTML||fmt(s)}</td><td class="${delta!==null&&delta*(benefit?1:-1)<0?'neg':'pos'}">${fmt(delta)}</td><td class="note">${note}</td></tr>`;
}
function thead(){return '<thead><tr><th>Conta gerencial</th><th>Base</th><th>Cenário</th><th>Δ valor</th><th>Premissa / edição</th></tr></thead>';}
function dre(g,notes={}){return `<div class="wrap"><table>${thead()}<tbody>${row('Receita sintética',g.baseRevenue,g.revenue,notes.revenue||'Receitas fictícias; não derivadas das transações de custos.')}${row('(−) Custo de servir',g.baseService,g.service,notes.service?'Edite o total do canal para reaplicar o rateio. Ajuste manual de cenário.':'Custos fixos + variáveis do serviço ativo.','',notes.service||'')}${row('(−) Marketing incremental',0,g.marketing,notes.marketing?'Gasto incremental editável na célula de cenário.':'Somente investimento adicional informado.','',notes.marketing||'')}${row('(−) Custos remanescentes',0,g.stranded,'Saldo fixo de canais retirados. Produto excluído tem todas as receitas e custos zerados.')}${row('(=) Resultado gerencial',g.baseResult,g.result,'Antes de despesas centrais, tributos, funding e perdas.','result')}<tr><td>Clientes ativos sintéticos</td><td>${g.baseClients}</td><td>${g.clients}</td><td>${g.clients-g.baseClients}</td><td class="note">Novos clientes são uma coorte hipotética.</td></tr>${row('Custo de servir / cliente',g.baseCostPerClient,g.costPerClient,'Média do serviço ativo; exclui custos remanescentes e despesas centrais.')}</tbody></table></div>`;}
function draw(){
 $('scenarioFileStatus').textContent='';
 document.querySelectorAll('details[data-open]').forEach(d=>opened.set(d.dataset.open,d.open));
 result=CTS.evaluate(base,state);drawCube();const t=result.total;
 $('summary').innerHTML=[['Resultado da base',t.baseResult,'Inclui despesas centrais'],['Resultado do cenário',t.result,'Sem tributos/funding/perdas'],['Variação de resultado',t.result-t.baseResult,'Positivo = melhora aritmética'],['Custo de servir / cliente',t.costPerClient,t.clients+' clientes ativos sintéticos']].map(([label,n,note])=>`<div class="card"><span>${label}</span><strong class="${n<0?'neg':'pos'}">${fmt(n)}</strong><small>${note}</small></div>`).join('');
 $('tableRoot').innerHTML=result.products.map((p,pi)=>{
 const ps=state.products?.[p.id]||{};
 return `<details class="product" data-open="${p.id}" ${pi===0?'open':''}><summary>${esc(p.name)} · ${ps.enabled===false?'Excluído · ':''}Resultado cenário: ${fmt(p.result)}</summary><div class="body"><div class="product-controls"><label><input type="checkbox" aria-label="Manter ${esc(p.name)}" data-scope="products" data-key="${p.id}" data-field="enabled" ${ps.enabled!==false?'checked':''}>Manter produto</label><label>Fixo evitável ao retirar canal (%) ${input('products',p.id,'avoidablePct',ps.avoidablePct||0,'Fixo evitável '+p.name)}</label></div><p class="hint">Excluir produto zera todas as receitas e custos atribuídos a ele no cenário, sem redistribuí-los. É exclusão de recorte, não economia comprovada. O percentual acima vale para retirada apenas de canal.</p><div class="product-summary">${dre(p)}</div>${p.groups.map((g,gi)=>channel(g,gi===0)).join('')}</div></details>`;
 }).join('');
 $('central').innerHTML=`<h2>Conciliação do resultado consolidado</h2><div class="wrap"><table>${thead()}<tbody>${row('Controle de custos da base (imutável)',base.sourceCost,t.baseService+t.central,'Controle histórico da base; não é o custo do cenário.')}${row('Custos totais incluídos no cenário',t.baseService+t.central,t.service+t.stranded+t.marketing+t.central,'Inclui servir, marketing, remanescentes e centrais. Produtos excluídos não participam.')}${row('↳ Centrais / não atribuídos (incluídos)',t.central,t.central,'Mantidas separadas, inclusive ao retirar produto.')}${row('(=) Resultado consolidado',t.baseResult,t.result,'Receita − servir − marketing − remanescentes − centrais.','result')}</tbody></table></div><details class="subdetail"><summary>Áreas das despesas centrais</summary><div class="wrap"><table><tbody>${Object.entries(base.centralAreas).map(([a,c])=>`<tr><td>${esc(base.areas[a]||a)}</td><td>${fmt(c)}</td></tr>`).join('')}</tbody></table></div></details>`;
 document.querySelectorAll('details[data-open]').forEach(d=>{if(opened.has(d.dataset.open))d.open=opened.get(d.dataset.open);});
 $('undo').disabled=!undoStack.length;$('redo').disabled=!redoStack.length;
 const locks=Object.values(state.customers||{}).filter(v=>v.lockedCost!==undefined).length;
 $('allocationStatus').textContent=`${locks} custo(s) congelado(s) · Livre = recebe o saldo por peso · Ⅱ = valor fixo · Alterações de cenário, não da base.`;
}
function channel(g,open){
 const s=state.groups?.[g.key]||{};g.baseCostPerClient=g.baseService/g.baseClients;g.costPerClient=g.clients?g.service/g.clients:null;
 const disabled=!g.active;
 const marketing=input('groups',g.key,'marketing',g.marketing,'Marketing adicional '+g.key,true,disabled);
 const customers=g.customerRows.map(c=>`<tr><td>${c.id.endsWith('|NEW')?'Novos clientes (coorte)':esc(c.id.split('|').at(-1))}</td><td>${c.count}</td><td>${fmt(c.baseRevenue)}</td><td>${c.id.endsWith('|NEW')?fmt(c.revenue):input('customers',c.id,'revenue',(g.active?(state.customers?.[c.id]?.revenue??c.baseRevenue):0),'Receita '+c.id,true,disabled)}</td><td>${c.id.endsWith('|NEW')?fmt(c.cost):allocationCell(g,c)}</td><td>${c.count?fmt(c.cost/c.count):'—'}</td><td>${c.id.endsWith('|NEW')?'Peso médio × novos clientes':input('customers',c.id,'weight',c.weight,'Peso de rateio '+c.id,false,disabled)}</td></tr>`).join('');
 return `<details class="channel" data-open="${g.key}" ${open?'open':''}><summary>Canal ${esc(g.channel)} · Resultado: ${fmt(g.result)}</summary><div class="body"><label class="product-controls"><input type="checkbox" aria-label="Manter canal ${esc(g.key)}" data-scope="groups" data-key="${g.key}" data-field="enabled" ${s.enabled!==false?'checked':''}>Manter canal (sujeito ao produto ativo)</label>${dre(g,{marketing,service:poolCell(g)})}<div class="product-controls"><label>CAC hipotético (R$) ${input('groups',g.key,'cac',s.cac??100000,'CAC '+g.key,true,disabled)}</label><label>Resposta assumida (%) ${input('groups',g.key,'responsePct',s.responsePct||0,'Resposta '+g.key,false,disabled)}</label><span class="hint">${g.acquired} novos clientes hipotéticos no mês; sem prazo de maturação.</span></div><p class="hint">${g.assumedChannel?'Inclui custos sem canal medido: distribuição igual entre canais do produto, como premissa sintética explícita.':'Canal identificado nos registros de custo.'}</p><details class="subdetail" data-open="${g.key}-areas"><summary>Custos por área interna</summary><div class="wrap"><table><thead><tr><th>Área dona</th><th>Base</th><th>Serviço ativo</th><th>Remanescente</th></tr></thead><tbody>${Object.entries(g.areas).map(([a,v])=>`<tr><td>${esc(base.areas[a]||a)}</td><td>${fmt(v.base)}</td><td>${fmt(v.service)}</td><td>${fmt(v.stranded)}</td></tr>`).join('')}</tbody></table></div></details><details class="subdetail" data-open="${g.key}-customers" open><summary>Clientes fictícios e rateio · ${g.clients} ativos</summary><p class="hint">Receita de cenário e peso de rateio são editáveis. Pesos não são medição de consumo; alterar peso redistribui o mesmo custo do canal. Custos remanescentes ficam fora dos clientes. Edite um custo para fixar um alvo, ou use botão direito / Ⅱ para congelar o valor atual. O saldo é rateado entre as células livres.</p><div class="wrap"><table><thead><tr><th>Cliente / coorte</th><th>Quantidade ativa</th><th>Receita base</th><th>Receita cenário (R$)</th><th>Custo cenário editável (R$)</th><th>Custo / cliente</th><th>Peso sintético</th></tr></thead><tbody>${customers}</tbody></table></div></details></div></details>`;
}
function fail(e){
 const messages={'Invalid monetary cell':'Use valor monetário válido: 1234,56 ou R$ 1.234,56. Não use frações de centavo ou agrupamentos incorretos.','Invalid integer cell':'Use um inteiro não negativo, sem moeda ou casas decimais.','Unsafe monetary cell':'O valor excede a precisão inteira suportada.','Frozen values exceed pool':'Os valores congelados superam o custo disponível. Aumente o total ou libere uma trava.','All values frozen with remaining balance':'Todas as células estão congeladas, mas existe saldo. Libere ao menos uma para receber a diferença.','Invalid locked customer cost':'O custo congelado deve ser não negativo e respeitar o limite.','Invalid manual service budget':'O total do canal deve estar entre zero e R$ 10 milhões.','Invalid CAC cents':'O CAC precisa ser positivo e estar dentro do limite.','Invalid marketing cents':'Informe investimento não negativo dentro do limite.','Invalid response percent':'A resposta deve ser um inteiro entre 0 e 100%.','Invalid fixed avoidability percent':'O custo fixo evitável deve estar entre 0 e 100%.','Invalid customer revenue cents':'Informe receita não negativa dentro do limite.','Invalid synthetic customer weight':'Use peso inteiro entre 1 e 10.000.','Invalid new customers (maximum 10000)':'A hipótese excede o limite de 10.000 novos clientes por canal.'};
 $('error').hidden=false;$('error').textContent='Cenário não aplicado. Último resultado válido mantido. '+(messages[e.message]||e.message);
}
function applyState(next,editKey=null){
 for(const p of base.products){if(next.products?.[p.id]?.enabled===false){
  for(const g of base.groups.filter(g=>g.product===p.id)){
   if(next.groups?.[g.key])delete next.groups[g.key].serviceBudget;
   for(const c of g.customers)if(next.customers?.[c.id])delete next.customers[c.id].lockedCost;
  }
 }}
 CTS.evaluate(base,next);if(!editKey||lastEditKey!==editKey){undoStack.push(structuredClone(state));if(undoStack.length>50)undoStack.shift();}lastEditKey=editKey;redoStack.length=0;state=next;$('error').hidden=true;draw();
}
function updateInput(el){
 try{
  let v;if(el.type==='checkbox')v=el.checked;
  else v=CTS.parseCell(el.value,{money:el.dataset.money==='true',partial:true});
  const {scope,key,field}=el.dataset,next=structuredClone(state);
  if(next[scope]?.[key]?.[field]===v){el.removeAttribute('aria-invalid');$('error').hidden=true;return;}
  next[scope]??={};next[scope][key]??={};next[scope][key][field]=v;
  const raw=el.value,start=el.selectionStart,end=el.selectionEnd,focused=document.activeElement===el;
  applyState(next,scope+'|'+key+'|'+field);
  if(focused){const target=[...document.querySelectorAll('input[data-scope]')].find(x=>x.dataset.scope===scope&&x.dataset.key===key&&x.dataset.field===field);if(target){target.focus({preventScroll:true});if(target.type!=='checkbox'){target.value=raw;target.setSelectionRange(start,end);}}}
 }catch(error){if(el.type==='checkbox')el.checked=state[el.dataset.scope]?.[el.dataset.key]?.[el.dataset.field]??true;el.setAttribute('aria-invalid','true');fail(error);}
}
$('tableRoot').addEventListener('focusin',e=>{const el=e.target;if(!el.matches('input[data-scope]')||el.type==='checkbox')return;
 const key=el.dataset.scope+'|'+el.dataset.key+'|'+el.dataset.field;
 if(lastEditKey!==key)lastEditKey=null;
 if(el.dataset.money==='true')el.value=(Number(el.dataset.current)/100).toFixed(2).replace('.',',');
 el.select();
});
$('tableRoot').addEventListener('focusout',e=>{const el=e.target;if(!el.matches('input[data-scope]')||el.type==='checkbox'||!el.isConnected)return;
 if(!el.value.trim()){el.setAttribute('aria-invalid','true');fail(Error('Preencha a célula ou use Desfazer antes de salvar.'));return;}
 if(el.getAttribute('aria-invalid')!=='true'&&el.dataset.money==='true')el.value=fmt(Number(el.dataset.current));
});
$('tableRoot').addEventListener('input',e=>{const el=e.target;if(!el.dataset.scope||el.type==='checkbox')return;if(el.value.trim())updateInput(el);});
$('tableRoot').addEventListener('change',e=>{clearTimeout(editTimer);if(e.target.dataset.scope&&e.target.type==='checkbox')updateInput(e.target);});
function load(){try{clearTimeout(editTimer);base=CTS.build(BANK_DATA,{month:$('month').value,scenario:$('scenario').value},compareBank);state={};lastEditKey=null;undoStack.length=0;redoStack.length=0;opened.clear();$('error').hidden=true;draw();}catch(e){fail(e);}}
$('month').addEventListener('change',load);$('scenario').addEventListener('change',load);
$('reset').addEventListener('click',()=>{clearTimeout(editTimer);applyState({});});
$('exit').addEventListener('click',()=>{clearTimeout(editTimer);try{const id=$('exitProduct').value,next=structuredClone(state);next.products??={};next.products[id]??={};next.products[id].enabled=false;applyState(next);}catch(e){fail(e);}});
$('undo').addEventListener('click',()=>{clearTimeout(editTimer);if(undoStack.length){redoStack.push(structuredClone(state));state=undoStack.pop();lastEditKey=null;$('error').hidden=true;draw();}});
$('redo').addEventListener('click',()=>{clearTimeout(editTimer);if(redoStack.length){undoStack.push(structuredClone(state));state=redoStack.pop();lastEditKey=null;$('error').hidden=true;draw();}});
$('unlock').addEventListener('click',()=>{clearTimeout(editTimer);const next=structuredClone(state);Object.values(next.customers||{}).forEach(c=>delete c.lockedCost);applyState(next);});
$('export').addEventListener('click',()=>{
 const rows=[['product','channel','account','base_cents','scenario_cents']];for(const g of result.groups)for(const [name,b,s] of [['revenue',g.baseRevenue,g.revenue],['service',g.baseService,g.service],['marketing',0,g.marketing],['stranded',0,g.stranded],['result',g.baseResult,g.result]])rows.push([g.product,g.channel,name,b,s]);
 rows.push(['CENTRAL','NA','central',base.central,base.central],['TOTAL','ALL','result',result.total.baseResult,result.total.result]);
 const csv=rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n'),url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='cost-to-serve-dre-'+base.selection.month+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
let fileBusy=false;
function fileControls(busy){fileBusy=busy;$('saveScenario').disabled=busy;$('openScenario').disabled=busy;}
$('saveScenario').addEventListener('click',async()=>{
 if(fileBusy)return;
 fileControls(true);
 try{
  // A blank, partial or invalid draft must not silently export an older valid value.
  for(const el of $('tableRoot').querySelectorAll('input[data-scope]:not(:disabled)')){
   if(el.type==='checkbox')continue;
   if(el.getAttribute('aria-invalid')==='true')throw Error('Corrija a célula inválida antes de salvar.');
   CTS.parseCell(el.value,{money:el.dataset.money==='true'});
  }
  const selected={...base.selection},text=await CTSFiles.encode(base,state);
  const url=URL.createObjectURL(new Blob([text],{type:'application/json'})),a=document.createElement('a');
  a.href=url;a.download='cts-cenario-'+selected.month+'-'+selected.scenario+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('error').hidden=true;$('scenarioFileStatus').textContent='Download preparado. Guarde o arquivo para reabrir suas premissas e travas nesta mesma competência/base.';
 }catch(e){fail(e);}finally{fileControls(false);}
});
$('openScenario').addEventListener('click',()=>{if(!fileBusy)$('scenarioFile').click();});
$('scenarioFile').addEventListener('change',async()=>{
 const file=$('scenarioFile').files[0];if(!file||fileBusy)return;
 fileControls(true);
 const requestedBase=base,requestedState=JSON.stringify(state);
 try{
  if(file.size>CTSFiles.MAX_BYTES)throw Error('Arquivo de cenário excede 128 KiB.');
  const next=await CTSFiles.decode(requestedBase,await file.text());
  if(base!==requestedBase||JSON.stringify(state)!==requestedState)throw Error('O cenário mudou durante a leitura. Abra o arquivo novamente.');
  applyState(next);
  $('scenarioFileStatus').textContent='Cenário reaberto e recalculado. Use Desfazer para voltar ao cenário anterior.';
 }catch(e){fail(e);}finally{$('scenarioFile').value='';fileControls(false);}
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


function allocationCell(g,c){
 const locked=state.customers?.[c.id]?.lockedCost!==undefined;
 return `<span class="freeze-cell ${locked?'frozen':''}" data-freeze="customer" data-id="${esc(c.id)}" data-amount="${c.cost}">${input('customers',c.id,'lockedCost',c.cost,'Custo alocado '+c.id,true,!g.active)}<button class="pause" type="button" data-freeze-action="customer" data-id="${esc(c.id)}" aria-pressed="${locked}" aria-label="${locked?'Retomar rateio':'Congelar custo'} ${esc(c.id)}" title="${locked?'Retomar rateio automático':'Congelar o valor atual'}" ${!g.active?'disabled':''}>${locked?'Ⅱ':'○'}</button></span>`;
}
function poolCell(g){
 const manual=state.groups?.[g.key]?.serviceBudget!==undefined;
 return `<span class="freeze-cell ${manual?'frozen':''}" data-freeze="pool" data-id="${esc(g.key)}" data-amount="${g.service}">${input('groups',g.key,'serviceBudget',g.service,'Total de custo '+g.key,true,!g.active)}<button class="pause" type="button" data-freeze-action="pool" data-id="${esc(g.key)}" aria-pressed="${manual}" aria-label="${manual?'Retomar cálculo':'Congelar total'} ${esc(g.key)}" title="${manual?'Retomar cálculo pelas premissas':'Fixar total do canal'}" ${!g.active?'disabled':''}>${manual?'Ⅱ':'○'}</button></span>`;
}
function toggleFreeze(type,id){
 clearTimeout(editTimer);
 try{
  const next=structuredClone(state);
  if(type==='customer'){
   const row=result.groups.flatMap(g=>g.customerRows).find(c=>c.id===id);next.customers??={};next.customers[id]??={};
   if(next.customers[id].lockedCost!==undefined)delete next.customers[id].lockedCost;else next.customers[id].lockedCost=row.cost;
  }else{
   const g=result.groups.find(g=>g.key===id);next.groups??={};next.groups[id]??={};
   if(next.groups[id].serviceBudget!==undefined)delete next.groups[id].serviceBudget;else next.groups[id].serviceBudget=g.service;
  }
  applyState(next);
 }catch(e){fail(e);}
}
$('tableRoot').addEventListener('click',e=>{const b=e.target.closest('[data-freeze-action]');if(b)toggleFreeze(b.dataset.freezeAction,b.dataset.id);});
let contextTarget;
function closeMenu(){ $('cellMenu').hidden=true;if(contextTarget?.isConnected)contextTarget.querySelector('input')?.focus({preventScroll:true}); }
function showMenu(cell,x,y){
 if(cell.querySelector('input')?.disabled)return;
 clearTimeout(editTimer);
 const inputElement=cell.querySelector('input'),entered=document.activeElement===inputElement?Number(inputElement.value.replace(',','.')):Number(inputElement.dataset.current)/100;
 if(Number.isFinite(entered)&&Math.round(entered*100)!==Number(cell.dataset.amount)){
  updateInput(inputElement);
  cell=[...document.querySelectorAll('[data-freeze]')].find(c=>c.dataset.freeze===cell.dataset.freeze&&c.dataset.id===cell.dataset.id)||cell;
 }
 contextTarget=cell;const paused=cell.classList.contains('frozen');$('menuToggle').textContent=paused?'▶ Retomar cálculo automático':'Ⅱ Congelar este valor';
 const menu=$('cellMenu');menu.hidden=false;menu.style.left=Math.min(x,window.innerWidth-menu.offsetWidth-8)+'px';menu.style.top=Math.min(y,window.innerHeight-menu.offsetHeight-8)+'px';$('menuToggle').focus();
}
$('tableRoot').addEventListener('contextmenu',e=>{const cell=e.target.closest('[data-freeze]');if(cell){e.preventDefault();showMenu(cell,e.clientX,e.clientY);}});
$('menuToggle').addEventListener('click',()=>{const cell=contextTarget;$('cellMenu').hidden=true;toggleFreeze(cell.dataset.freeze,cell.dataset.id);});
document.addEventListener('pointerdown',e=>{if(!$('cellMenu').contains(e.target))$('cellMenu').hidden=true;});
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu();});
$('tableRoot').addEventListener('keydown',e=>{
 const cell=e.target.closest('[data-freeze]');
 if(e.target.matches('input[data-scope]')&&e.key==='F2'){e.preventDefault();e.target.select();return;}
 if(e.target.matches('input[data-scope]')&&e.key==='Escape'&&lastEditKey){e.preventDefault();$('undo').click();return;}
 if(cell&&(e.key==='ContextMenu'||(e.shiftKey&&e.key==='F10'))){e.preventDefault();const r=cell.getBoundingClientRect();showMenu(cell,r.left,r.bottom);}
 if((e.ctrlKey||e.metaKey)&&['z','y'].includes(e.key.toLowerCase())){e.preventDefault();$(e.key.toLowerCase()==='y'||e.shiftKey?'redo':'undo').click();return;}
 if(e.target.matches('input[data-scope]')&&['Enter','Tab','ArrowUp','ArrowDown'].includes(e.key)){
  const current=e.target,visible=[...$('tableRoot').querySelectorAll('input[data-scope]')].filter(x=>!x.disabled&&x.getClientRects().length);
  const candidates=e.key!=='Tab'?visible.filter(x=>x.dataset.field===current.dataset.field):visible;
  const target=candidates[candidates.indexOf(current)+((e.shiftKey||e.key==='ArrowUp')?-1:1)];
  if(e.key!=='Tab'||target){e.preventDefault();clearTimeout(editTimer);updateInput(current);if(target){const same=[...$('tableRoot').querySelectorAll('input[data-scope]')].find(x=>x.dataset.scope===target.dataset.scope&&x.dataset.key===target.dataset.key&&x.dataset.field===target.dataset.field);same?.focus({preventScroll:true});same?.select();}}
 }
});


// Spreadsheet paste is transactional: every target and the complete allocation must be valid.
$('tableRoot').addEventListener('paste',e=>{
 const origin=e.target;if(!origin.matches('input[data-scope]'))return;
 const text=e.clipboardData?.getData('text/plain');if(text===undefined)return;
 e.preventDefault();
 try{
  const rows=text.trimEnd().split(/\r?\n/).map(r=>r.split('\t')),table=origin.closest('table');
  const grid=[...table.querySelectorAll('tbody tr')].map(tr=>[...tr.querySelectorAll('input[data-scope]')].filter(i=>!i.disabled)).filter(r=>r.length);
  const ri=grid.findIndex(r=>r.includes(origin)),ci=grid[ri]?.indexOf(origin);if(ri<0)throw Error('Selecione uma célula editável.');
  const next=structuredClone(state);
  rows.forEach((row,i)=>row.forEach((raw,j)=>{
   const cell=grid[ri+i]?.[ci+j];if(!cell)throw Error('O intervalo colado excede as células editáveis desta tabela.');
   const n=CTS.parseCell(raw,{money:cell.dataset.money==='true'});
   const {scope,key,field}=cell.dataset;next[scope]??={};next[scope][key]??={};next[scope][key][field]=n;
  }));
  applyState(next);
 }catch(error){fail(error);}
});
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||$('simulation-panel').hidden||!(e.ctrlKey||e.metaKey)||!['z','y'].includes(e.key.toLowerCase()))return;
 e.preventDefault();$(e.key.toLowerCase()==='y'||e.shiftKey?'redo':'undo').click();
});
