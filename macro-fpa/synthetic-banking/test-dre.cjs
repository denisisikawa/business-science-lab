const assert=require('node:assert/strict'),fs=require('node:fs');
const dir='docs/banking-cost-sandbox/';
const {D,compare}=new Function(fs.readFileSync(dir+'data.js','utf8')+fs.readFileSync(dir+'model.js','utf8')+';return {D:BANK_DATA,compare:compareBank}')();
const {build,evaluate,split,rebalance,cube,pivot,parseCell}=require('../../docs/cost-to-serve-dre/scenario.js');
let count=0;
for(let m=1;m<=12;m++)for(const scenario of ['realizado','orcado']){
 const b=build(D,{month:'2025-'+String(m).padStart(2,'0'),scenario},compare), before=JSON.stringify(b),r=evaluate(b);
 assert.equal(r.total.baseResult,r.total.result);assert.equal(r.total.service+r.total.central,b.sourceCost);
 assert.equal(r.groups.reduce((s,g)=>s+g.customerRows.reduce((a,c)=>a+c.cost,0),0),r.total.service);
 const product=b.products[0].id,off=evaluate(b,{products:{[product]:{enabled:false}}}),p=off.products.find(p=>p.id===product);
 assert.equal(p.revenue,0);assert.equal(p.service,0);assert.equal(p.stranded,0);assert.equal(p.marketing,0);assert.equal(p.result,0);assert.equal(p.costPerClient,null);
 const closedChannel=evaluate(b,{groups:{[b.groups[0].key]:{enabled:false}}});assert.ok(closedChannel.groups[0].stranded>0);
 const allAvoid=evaluate(b,{products:{[product]:{avoidablePct:100}},groups:{[b.groups[0].key]:{enabled:false}}});assert.equal(allAvoid.groups[0].stranded,0);
 const key=b.groups[0].key,spend=1000000;
 const noResponse=evaluate(b,{groups:{[key]:{marketing:spend}}});assert.equal(noResponse.total.result,r.total.result-spend);assert.equal(noResponse.total.clients,r.total.clients);
 const growth=evaluate(b,{groups:{[key]:{marketing:spend,cac:100000,responsePct:50}}});assert.equal(growth.groups[0].acquired,5);
 assert.equal(growth.groups[0].customerRows.at(-1).count,5);assert.ok(growth.groups[0].revenue>r.groups[0].revenue);
 const client=b.groups[0].customers[0].id,edited=evaluate(b,{customers:{[client]:{weight:999,revenue:0}}});assert.equal(edited.total.service,r.total.service);assert.equal(edited.total.revenue,r.total.revenue-b.groups[0].customers[0].revenue);
 const lockedTrial=evaluate(b,{customers:{[b.groups[0].customers[0].id]:{lockedCost:r.groups[0].customerRows[0].cost}},groups:{[b.groups[0].key]:{serviceBudget:r.groups[0].service+1}}});
 assert.equal(lockedTrial.groups[0].customerRows[0].cost,r.groups[0].customerRows[0].cost);
 for(const scenarioResult of [r,off,growth,lockedTrial]){
  const facts=cube(b,scenarioResult);
  assert.equal(new Set(facts.map(f=>JSON.stringify([f.scenario,f.period,f.product,f.channel,f.area,f.customer,f.kind]))).size,facts.length);
  for(const g of scenarioResult.groups)for(const [area,amounts] of Object.entries(g.areas)){
   assert.equal(facts.filter(f=>f.scenario==='WHAT_IF'&&f.kind==='service'&&f.product===g.product&&f.channel===g.channel&&f.area===area).reduce((s,f)=>s+f.cents,0),amounts.service);
  }

  for(const rows of ['product','area','customer']){
   const cells=pivot(facts,{rows,columns:'channel',metric:'totalCost'});
   assert.equal(cells.reduce((s,c)=>s+c.base,0),b.sourceCost);
   assert.equal(cells.reduce((s,c)=>s+c.current,0),scenarioResult.total.service+scenarioResult.total.stranded+scenarioResult.total.marketing+b.central);
  }
  for(const g of scenarioResult.groups)for(const c of g.customerRows){
   assert.equal(facts.filter(f=>f.scenario==='WHAT_IF'&&f.kind==='service'&&f.customer===c.id).reduce((s,f)=>s+f.cents,0),c.cost);
  }
 }
 assert.equal(JSON.stringify(b),before);count++;
}
const b=build(D,{month:'2025-07',scenario:'realizado'},compare),key=b.groups[0].key;
assert.throws(()=>evaluate(b,{groups:{[key]:{cac:0}}}));assert.throws(()=>evaluate(b,{groups:{[key]:{marketing:-1}}}));assert.throws(()=>evaluate(b,{products:{P01:{avoidablePct:101}}}));
assert.deepEqual(split(101,[1,1,1]),[34,34,33]);assert.throws(()=>split(10,[0,0]));
console.log(count+' monthly baseline/exit/marketing/customer scenarios passed; invalid inputs and cent allocation passed');

assert.throws(()=>evaluate(b,{products:{UNKNOWN:{enabled:false}}}));
assert.throws(()=>evaluate(b,{groups:{[key]:{enabled:'false'}}}));
assert.throws(()=>evaluate(b,{customers:{[b.groups[0].customers[0].id]:{weight:0}}}));

assert.throws(()=>pivot([],{rows:'area',columns:'product',metric:'revenue'}));
assert.throws(()=>pivot([],{rows:'product',columns:'product'}));

// Constraints must hold exactly, including zero locks and a fully frozen pool.
assert.deepEqual(rebalance(100,[1,1,1],{0:40}),[40,30,30]);
assert.deepEqual(rebalance(100,[1,1],{0:0}),[0,100]);
assert.deepEqual(rebalance(101,[1,1,1],{0:40}),[40,31,30]);
assert.deepEqual(rebalance(100,[1,1],{0:40,1:60}),[40,60]);
assert.throws(()=>rebalance(30,[1,1],{0:40}));
assert.throws(()=>rebalance(101,[1,1],{0:40,1:60}));
const first=b.groups[0],customer=first.customers[0].id,initial=evaluate(b),initialCost=initial.groups[0].customerRows[0].cost;
const locked={customers:{[customer]:{lockedCost:initialCost}},groups:{[first.key]:{serviceBudget:initial.groups[0].service+10001}}};
const changed=evaluate(b,locked);
assert.equal(changed.groups[0].customerRows[0].cost,initialCost);
assert.equal(changed.groups[0].service,initial.groups[0].service+10001);
assert.equal(changed.groups[0].customerRows.reduce((s,c)=>s+c.cost,0),changed.groups[0].service);
const reweighted=structuredClone(locked);reweighted.customers[first.customers[1].id]={weight:999};
assert.equal(evaluate(b,reweighted).groups[0].customerRows[0].cost,initialCost);
const removedWithLocks=evaluate(b,{...locked,products:{[first.product]:{enabled:false}}});
assert.equal(removedWithLocks.products.find(p=>p.id===first.product).result,0);
assert.ok(removedWithLocks.groups.filter(g=>g.product===first.product).every(g=>g.revenue===0&&g.service===0&&g.stranded===0&&g.marketing===0&&g.customerRows.every(c=>c.revenue===0&&c.cost===0)));
const facts=cube(b,changed);assert.equal(facts.filter(f=>f.scenario==='WHAT_IF'&&f.kind==='service'&&f.customer===customer).reduce((s,f)=>s+f.cents,0),initialCost);
console.log('Frozen-cell constraints, pool overrides, conflicts and cube margins passed');

assert.deepEqual(rebalance(0,[1,2],{0:0,1:0}),[0,0]);

// Entry and clipboard share a strict, exact-cent parser.
const acceptedMoney=[['0',0],['0,01',1],['1234,56',123456],['1234.56',123456],['R$ 1.234,56',123456],['R$\u00a01.234,56',123456],['12.345.678,90',1234567890],['1.234,5',123450],['0001.20',120]];
for(const [raw,expected] of acceptedMoney)assert.equal(parseCell(raw,{money:true}),expected);
for(const raw of ['1.2.3,45','12.34,56','R$ 1 234,56','1.005','1,005','1,234.56','NaN','Infinity','1e3','-1','1,','', 'R$','12\t34','90071992547409.92'])assert.throws(()=>parseCell(raw,{money:true}),raw);
assert.equal(parseCell('12,',{money:true,partial:true}),1200);
assert.equal(parseCell('12.',{money:true,partial:true}),1200);
assert.equal(parseCell('12'),12);
for(const raw of ['1,5','1.5','R$ 1','1 2','-1'])assert.throws(()=>parseCell(raw));
console.log('Monetary parser: 9 valid formats, 15 rejected monetary formats, integer/partial-entry checks passed');
