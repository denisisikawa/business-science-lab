'use strict';
const $=id=>document.getElementById(id);
const money=cents=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'USD'}).format(cents/100);
const cases={
 clean:{button:'1 · Tudo confere',title:'Os três registros concordam.',story:'Os itens A e B têm US$ 100 esperados, faturados e lançados em janeiro.',posting:'Valores e meses conferem nos registros recebidos.',lesson:'O resultado vale para essas evidências. Ele não comprova que todos os registros da empresa chegaram nem que a política contábil real foi atendida.'},
 billing:{button:'2 · Cobrou 80, lançou 80',title:'O lançamento acompanha uma cobrança errada.',story:'A deveria gerar US$ 100, mas foi cobrado e lançado por US$ 80. B continua com US$ 100.',posting:'Faturado e lançado concordam. O problema está antes, na cobrança de A.',lesson:'A conferência precisa de duas perguntas independentes. Aprovar somente o segundo controle deixaria US$ 20 de diferença de faturamento sem investigação.'},
 missing:{button:'3 · Faltou lançamento',title:'A cobrança existe. Seu lançamento não chegou.',story:'A e B foram faturados por US$ 100 cada. Apenas B possui lançamento no extrato.',posting:'A não possui registro de lançamento. O relatório mantém o item e mostra a ausência.',lesson:'Ausência de evidência é diferente de um registro com valor zero. Aqui faltam US$ 100 lançados, mas o alerta não identifica sozinho se houve erro de integração, atraso ou outro motivo.'},
 under:{button:'4 · Lançou a menos',title:'O lançamento cobre apenas parte do valor.',story:'A foi faturado por US$ 100 e lançado por US$ 90. B permanece correto.',posting:'Há US$ 10 a menos nos lançamentos de A.',lesson:'Comece pelos registros que formam A. Confirme parcelas, valores e período antes de propor um ajuste.'},
 over:{button:'5 · Lançou a mais',title:'O extrato registra mais que a cobrança.',story:'A foi faturado por US$ 100 e lançado por US$ 110. B permanece correto.',posting:'Há US$ 10 a mais nos lançamentos de A.',lesson:'Um excesso pode exigir uma investigação diferente de uma falta. Mantenha os sentidos separados; um lançamento adicional não prova receita nova.'},
 period:{button:'6 · O mês mudou',title:'O valor bate. A competência diverge.',story:'A foi faturado em janeiro, mas seu lançamento de US$ 100 está em fevereiro. Os valores totais ainda coincidem.',posting:'A tem valor correto, mas está em outro mês segundo a regra fictícia deste caso.',lesson:'O controle temporal encontra algo que a soma não mostra. Os US$ 100 fora do mês não são uma nova falta para somar a outra exposição; descrevem o período desse mesmo registro.'},
 offset:{button:'7 · O total escondeu',title:'O total bateu. Dois itens estão diferentes.',story:'A tem US$ 90 lançados em vez de US$ 100; B tem US$ 110 lançados em vez de US$ 100. No total, US$ 200 dos dois lados.',posting:'A tem US$ 10 a menos; B tem US$ 10 a mais. Dois itens exigem investigação.',lesson:'A diferença líquida é zero, mas os controles por item apontam duas divergências. Os dois lados não autorizam declarar US$ 20 de prejuízo ou recuperação.'},
 split:{button:'8 · Duas parcelas válidas',title:'Dois lançamentos podem explicar um único item.',story:'A tem lançamentos de US$ 60 e US$ 40, com IDs diferentes, no mesmo mês. B tem um lançamento de US$ 100.',posting:'As parcelas de A somam US$ 100. Elas são aceitas pelo contrato deste controle.',lesson:'Quantidade de linhas não basta para concluir duplicidade. Preserve IDs e o grão, confira a soma e o mês. Repetir o mesmo ID continua sendo um erro de integridade.'}
};
let examples;
function element(tag,text,cls){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;}
function control(title,value,explanation,review){const box=element('article',undefined,'control');box.dataset.state=review?'review':'ok';box.append(element('h3',title),element('strong',value),element('p',explanation));return box;}
function render(id,updateHash=true){
 const value=examples.find(item=>item.id===id),copy=cases[id];if(!value||!copy)throw Error('Caso desconhecido.');
 document.querySelectorAll('#caseButtons button').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.case===id)));
 $('caseNumber').textContent=copy.button;$('caseTitle').textContent=copy.title;$('caseStory').textContent=copy.story;
 $('caseRows').replaceChildren(...value.items.map(item=>{
  const row=element('tr'),periods=[...new Set(item.entries.map(entry=>entry.period))];
  for(const text of [item.item,money(item.expected),money(item.billed),money(item.posted),periods.length?periods.join(' · ')+(item.entries.length>1?' · '+item.entries.length+' lançamentos':''):'Ausente'])row.append(element('td',text));
  return row;
 }));
 const total=element('tr');for(const text of ['Total',money(value.expected),money(value.billed),money(value.posted),''])total.append(element('td',text));$('caseTotal').replaceChildren(total);
 const billingReview=value.billing_issues.length>0;
 const billingValue=billingReview?[value.billing_under?money(value.billing_under)+' a menos':'',value.billing_over?money(value.billing_over)+' a mais':''].filter(Boolean).join(' · '):'Sem diferença neste recorte';
 const billingExplanation=billingReview?'O esperado e o faturado de A diferem. Confira a cobrança antes de avaliar uma correção.':'Os valores faturados concordam com o esperado neste caso.';
 const postingValue=value.exception_items?'Revisar '+value.exception_items+' '+(value.exception_items===1?'item':'itens'):'Valores e mês conferem';
 $('controlResults').replaceChildren(control('1 · Esperado × faturado',billingValue,billingExplanation,billingReview),control('2 · Faturado × lançado',postingValue,copy.posting,value.exception_items>0));
 $('caseLesson').textContent=copy.lesson;$('caseEvidence').textContent=JSON.stringify(value,null,2);$('example').hidden=false;
 if(updateHash)history.replaceState(null,'','#caso-'+id);
}
async function init(){
 try{
  const response=await fetch('guide-cases.json');if(!response.ok)throw Error('Não foi possível carregar os exemplos.');
  const data=await response.json();if(data.schema_version!==1||data.currency!=='USD'||data.amount_unit!=='cent'||data.examples.length!==8||Object.keys(cases).some(id=>!data.examples.find(item=>item.id===id)))throw Error('Contrato dos exemplos incompatível.');
  examples=data.examples;
  $('caseButtons').replaceChildren(...Object.entries(cases).map(([id,copy])=>{const button=element('button',copy.button);button.dataset.case=id;button.setAttribute('aria-controls','example');button.setAttribute('aria-pressed','false');button.onclick=()=>render(id);return button;}));
  const selected=location.hash.startsWith('#caso-')?location.hash.slice(6):'billing';render(Object.hasOwn(cases,selected)?selected:'billing',false);
  $('loadStatus').textContent='Exemplos pré-calculados pelo motor Python e conferidos pelas verificações automáticas do GitHub. Trocar o caso aqui não altera sua simulação no sandbox.';
  if(location.hash.startsWith('#caso-'))$('laboratorio').scrollIntoView({block:'start'});
  else if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView({block:'start'});
 }catch(error){$('loadStatus').textContent='Os exemplos não foram carregados. '+error.message+' Você pode ler a história e o glossário ou abrir o sandbox.';}
}
window.addEventListener('hashchange',()=>{
 const selected=location.hash.startsWith('#caso-')?location.hash.slice(6):null;
 if(examples&&selected&&Object.hasOwn(cases,selected)){render(selected,false);$('laboratorio').scrollIntoView({block:'start'});}
});
init();
