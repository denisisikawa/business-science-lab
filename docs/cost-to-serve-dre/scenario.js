/* Synthetic managerial P&L scenario. Integer BRL cents; no forecasting or client facts. */
(function(root){
'use strict';
const sum=a=>a.reduce((s,n)=>s+n,0);
function integer(n,min,max,label){if(!Number.isSafeInteger(n)||n<min||n>max)throw Error('Invalid '+label);return n;}
function split(total,weights){
 integer(total,0,Number.MAX_SAFE_INTEGER,'allocation total');weights.forEach(w=>integer(w,0,Number.MAX_SAFE_INTEGER,'allocation weight'));
 const den=sum(weights);if(!den)throw Error('Zero allocation denominator');
 const big=BigInt(den),raw=weights.map(w=>BigInt(total)*BigInt(w));
 const out=raw.map(v=>Number(v/big));let left=total-sum(out);
 const order=raw.map((v,i)=>({i,r:v%big})).sort((a,b)=>a.r===b.r?a.i-b.i:(a.r>b.r?-1:1));
 for(let n=0;n<left;n++)out[order[n].i]++;
 return out;
}
function rebalance(total,weights,locks={}){
 integer(total,0,Number.MAX_SAFE_INTEGER,'allocation total');weights.forEach(w=>integer(w,1,Number.MAX_SAFE_INTEGER,'allocation weight'));
 const out=weights.map(()=>0),free=[];let frozen=0;
 for(const [key,value] of Object.entries(locks)){
  const i=Number(key);integer(i,0,weights.length-1,'lock index');integer(value,0,Number.MAX_SAFE_INTEGER,'locked cents');
  out[i]=value;frozen+=value;
 }
 weights.forEach((w,i)=>{if(!Object.hasOwn(locks,String(i)))free.push(i);});
 if(frozen>total)throw Error('Frozen values exceed pool');
 if(!free.length&&frozen!==total)throw Error('All values frozen with remaining balance');
 if(free.length){const shares=split(total-frozen,free.map(i=>weights[i]));free.forEach((i,j)=>out[i]=shares[j]);}
 if(sum(out)!==total)throw Error('Locked allocation mismatch');return out;
}
function parseCell(raw,{money=false,partial=false}={}){
 if(typeof raw!=='string')throw Error('Invalid cell number');
 let value=raw.trim();
 if(!money){if(!/^[0-9]+$/.test(value))throw Error('Invalid integer cell');return integer(Number(value),0,Number.MAX_SAFE_INTEGER,'integer cell');}
 value=value.replace(/^R\$[ \u00a0]*/,'');
 // Grouped BRL must include a decimal comma: 1.005 alone is NOT silently 1005.
 if(/^[1-9][0-9]{0,2}(?:[.][0-9]{3})+,[0-9]{1,2}$/.test(value))value=value.replace(/[.]/g,'');
 const pattern=partial?/^[0-9]+(?:[.,][0-9]{0,2})?$/:/^[0-9]+(?:[.,][0-9]{1,2})?$/;
 if(!pattern.test(value))throw Error('Invalid monetary cell');
 const [whole,fraction='']=value.replace(',','.').split('.');
 const cents=BigInt(whole)*100n+BigInt(fraction.padEnd(2,'0'));
 if(cents>BigInt(Number.MAX_SAFE_INTEGER))throw Error('Unsafe monetary cell');
 return Number(cents);
}
function build(data,selection,compare){
 const result=compare(data,selection,selection),groups=[];
 const volumes=data.volumetria.filter(r=>r.mes===selection.month&&r.cenario===selection.scenario);
 for(const product of data.produtos){
  const channels=[...new Set(volumes.filter(r=>r.produto_id===product.produto_id).map(r=>r.canal))].sort();
  for(const channel of channels){
   const key=product.produto_id+'|'+channel;
   groups.push({key,product:product.produto_id,channel,customers:[1,2,3].map((weight,i)=>({id:key+'|C'+(i+1),weight,revenue:1500000*weight})),costs:[]});
  }
 }
 let central=0;const centralAreas={};
 for(const row of result.rows){
  const pg=groups.filter(g=>g.product===row.product);
  if(!pg.length){central+=row.current;centralAreas[row.area]=(centralAreas[row.area]||0)+row.current;continue;}
  const matched=pg.filter(g=>g.channel===row.channel),targets=matched.length?matched:pg;
  // Unknown source channel is distributed equally as an EXPLICIT synthetic assumption.
  const allocated=split(row.current,targets.map(()=>1));
  targets.forEach((g,i)=>{
   const fact=data.custos.find(c=>c.mes===selection.month&&c.cenario===selection.scenario&&c.custo_id===row.id);
   const fixed=Math.round(Number(fact.valor_fixo_brl)*100),variable=Math.round(Number(fact.valor_variavel_brl)*100);
   const pieces=fixed+variable?split(allocated[i],[fixed,variable]):[allocated[i],0];
   g.costs.push({source:row.id,area:row.area,fixed:pieces[0],variable:pieces[1],assumedChannel:!matched.length});
  });
 }
 const baseCost=sum(groups.flatMap(g=>g.costs.map(c=>c.fixed+c.variable)))+central;
 if(baseCost!==result.sourceCurrent)throw Error('Source cost reconciliation failed');
 return {selection:{...selection},groups,central,centralAreas,sourceCost:result.sourceCurrent,products:data.produtos.map(p=>({id:p.produto_id,name:p.nome})),areas:Object.fromEntries(data.areas.map(a=>[a.area_id,a.nome]))};
}
function evaluate(base,state={}){
 const known={products:new Set(base.products.map(p=>p.id)),groups:new Set(base.groups.map(g=>g.key)),customers:new Set(base.groups.flatMap(g=>g.customers.map(c=>c.id)))};
 const allowed={products:['enabled','avoidablePct'],groups:['enabled','marketing','cac','responsePct','serviceBudget'],customers:['revenue','weight','lockedCost']};
 for(const scope of Object.keys(state)){
  if(!known[scope])throw Error('Unknown scenario scope');
  for(const [key,values] of Object.entries(state[scope])){
   if(!known[scope].has(key)||!values||typeof values!=='object')throw Error('Unknown scenario reference');
   for(const [field,value] of Object.entries(values)){
    if(!allowed[scope].includes(field))throw Error('Unknown scenario field');
    if(field==='enabled'&&typeof value!=='boolean')throw Error('Invalid enabled flag');
   }
  }
 }
 const groups=base.groups.map(g=>{
  const p=state.products?.[g.product]||{},s=state.groups?.[g.key]||{};
  const removed=p.enabled===false,active=!removed&&s.enabled!==false;
  const avoid=integer(p.avoidablePct??0,0,100,'fixed avoidability percent');
  const marketing=integer(s.marketing??0,0,1000000000,'marketing cents');
  const cac=integer(s.cac??100000,1,1000000000,'CAC cents');
  const response=integer(s.responsePct??0,0,100,'response percent');
  const acquired=active?Math.floor(marketing/cac*response/100):0;
  integer(acquired,0,10000,'new customers (maximum 10000)');
  const clients=g.customers.map(c=>{
   const edit=state.customers?.[c.id]||{};
   return {...c,scenarioRevenue:integer(edit.revenue??c.revenue,0,1000000000,'customer revenue cents'),scenarioWeight:integer(edit.weight??c.weight,1,10000,'synthetic customer weight')};
  });
  const avgTicket=Math.round(sum(clients.map(c=>c.scenarioRevenue))/clients.length);
  const revenue=active?sum(clients.map(c=>c.scenarioRevenue))+acquired*avgTicket:0;
  const areas={};let service=0,stranded=0;
  for(const c of g.costs){
   const cost=active?c.fixed+Math.round(c.variable*(clients.length+acquired)/clients.length):0;
   const remaining=active||removed?0:c.fixed-Math.round(c.fixed*avoid/100);
   service+=cost;stranded+=remaining;
   const a=areas[c.area]||(areas[c.area]={base:0,service:0,stranded:0});
   a.base+=c.fixed+c.variable;a.service+=cost;a.stranded+=remaining;
  }
  if(s.serviceBudget!==undefined){
   const budget=integer(s.serviceBudget,0,1000000000,'manual service budget');
   if(active){
    const entries=Object.entries(areas),weights=entries.map(([,v])=>v.service);
    const redistributed=budget?split(budget,weights):weights.map(()=>0);
    entries.forEach(([a],i)=>areas[a].service=redistributed[i]);service=budget;
   }
  }
  const baseService=sum(g.costs.map(c=>c.fixed+c.variable)),baseRevenue=sum(g.customers.map(c=>c.revenue));
  const weights=clients.map(c=>c.scenarioWeight);if(acquired)weights.push(Math.max(1,Math.round(sum(weights)/clients.length*acquired)));
  const locks={};clients.forEach((c,i)=>{const value=state.customers?.[c.id]?.lockedCost;if(value!==undefined&&!removed)locks[i]=integer(value,0,1000000000,'locked customer cost');});
  const costs=rebalance(service,weights,locks),baseCosts=split(baseService,g.customers.map(c=>c.weight));
  const customerRows=clients.map((c,i)=>({id:c.id,count:active?1:0,baseRevenue:c.revenue,revenue:active?c.scenarioRevenue:0,baseCost:baseCosts[i],cost:costs[i],weight:c.scenarioWeight}));
  if(acquired)customerRows.push({id:g.key+'|NEW',count:acquired,baseRevenue:0,revenue:acquired*avgTicket,baseCost:0,cost:costs[clients.length],weight:weights.at(-1)});
  if(sum(customerRows.map(c=>c.cost))!==service||sum(customerRows.map(c=>c.revenue))!==revenue)throw Error('Customer reconciliation failed');
  return {key:g.key,product:g.product,channel:g.channel,active,baseRevenue,revenue,baseService,service,stranded,marketing:active?marketing:0,baseClients:clients.length,clients:active?clients.length+acquired:0,acquired,areas,customerRows,assumedChannel:g.costs.some(c=>c.assumedChannel),baseResult:baseRevenue-baseService,result:revenue-service-stranded-(active?marketing:0)};
 });
 const totals=items=>{
  const t=Object.fromEntries(['baseRevenue','revenue','baseService','service','stranded','marketing','baseClients','clients','baseResult','result'].map(k=>[k,sum(items.map(g=>g[k]))]));
  t.baseCostPerClient=t.baseClients?t.baseService/t.baseClients:null;
  t.costPerClient=t.clients?t.service/t.clients:null;return t;
 };
 const products=base.products.map(p=>({...p,...totals(groups.filter(g=>g.product===p.id)),groups:groups.filter(g=>g.product===p.id)}));
 const total=totals(groups);total.central=base.central;total.baseResult-=base.central;total.result-=base.central;
 if(total.baseService+base.central!==base.sourceCost)throw Error('Baseline reconciliation failed');
 Object.values(total).filter(v=>v!==null).forEach(v=>{if(!Number.isFinite(v)||Math.abs(v)>Number.MAX_SAFE_INTEGER)throw Error('Unsafe financial result');});
 return {groups,products,total};
}
function cube(base,result){
 const facts=[];
 function add(scenario,product,channel,area,customer,kind,cents){if(cents)facts.push({scenario,period:base.selection.month,product,channel,area,customer,kind,cents});}
 // Allocate an area-by-customer matrix while preserving BOTH sets of integer margins.
 function matrix(rows,targets,emit){
  let remaining=[...targets];
  if(sum(rows.map(r=>r[1]))!==sum(targets))throw Error('Cube margins do not reconcile');
  rows.forEach(([area,amount],i)=>{
   const values=i===rows.length-1?remaining:[...(amount?split(amount,remaining):remaining.map(()=>0))];
   if(sum(values)!==amount)throw Error('Cube area total mismatch');
   values.forEach((v,j)=>{remaining[j]-=v;if(v)emit(area,j,v);});
  });
  if(remaining.some(v=>v!==0))throw Error('Cube customer total mismatch');
 }
 for(const g of result.groups){
  for(const scenario of ['BASE','WHAT_IF']){
   const clients=g.customerRows,targets=clients.map(c=>scenario==='BASE'?c.baseCost:c.cost);
   matrix(Object.entries(g.areas).map(([a,v])=>[a,scenario==='BASE'?v.base:v.service]),targets,(area,i,cents)=>add(scenario,g.product,g.channel,area,clients[i].id,'service',cents));
   clients.forEach(c=>add(scenario,g.product,g.channel,'NA',c.id,'revenue',scenario==='BASE'?c.baseRevenue:c.revenue));
   if(scenario==='WHAT_IF'){
    Object.entries(g.areas).forEach(([a,v])=>add(scenario,g.product,g.channel,a,'NA','stranded',v.stranded));
    add(scenario,g.product,g.channel,'MARKETING_HYPOTHESIS','NA','marketing',g.marketing);
   }
  }
 }
 for(const scenario of ['BASE','WHAT_IF'])Object.entries(base.centralAreas).forEach(([a,v])=>add(scenario,'CENTRAL','NA',a,'NA','central',v));
 return facts;
}
function pivot(facts,{rows='product',columns='channel',metric='service',product='ALL',channel='ALL'}={}){
 const dims=['product','channel','area','customer'];if(!dims.includes(rows)||!dims.includes(columns)||rows===columns)throw Error('Choose distinct cube dimensions');
 const kinds=metric==='totalCost'?['service','stranded','marketing','central']:[metric];
 if(!['service','stranded','marketing','central','revenue','totalCost'].includes(metric))throw Error('Unknown cube metric');
 if(metric==='revenue'&&(rows==='area'||columns==='area'))throw Error('Revenue has no internal-area allocation');
 const cells=new Map();
 for(const f of facts){
  if(!kinds.includes(f.kind)||(product!=='ALL'&&f.product!==product)||(channel!=='ALL'&&f.channel!==channel))continue;
  const r=f[rows],c=f[columns],key=JSON.stringify([r,c]);
  const cell=cells.get(key)||{row:r,column:c,base:0,current:0};cell[f.scenario==='BASE'?'base':'current']+=f.cents;cells.set(key,cell);
 }
 return [...cells.values()].sort((a,b)=>a.row.localeCompare(b.row)||a.column.localeCompare(b.column));
}
const api={RULE_VERSION:'cts-dre-v1',build,evaluate,split,rebalance,cube,pivot,parseCell};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.CTS=api;
})(typeof globalThis!=='undefined'?globalThis:this);
