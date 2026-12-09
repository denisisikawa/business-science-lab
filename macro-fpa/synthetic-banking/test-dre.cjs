const assert=require('node:assert/strict'),fs=require('node:fs');
const dir='docs/banking-cost-sandbox/';
const {D,compare}=new Function(fs.readFileSync(dir+'data.js','utf8')+fs.readFileSync(dir+'model.js','utf8')+';return {D:BANK_DATA,compare:compareBank}')();
const {build,evaluate,split,cube,pivot}=require('../../docs/cost-to-serve-dre/scenario.js');
let count=0;
for(let m=1;m<=12;m++)for(const scenario of ['realizado','orcado']){
 const b=build(D,{month:'2025-'+String(m).padStart(2,'0'),scenario},compare), before=JSON.stringify(b),r=evaluate(b);
 assert.equal(r.total.baseResult,r.total.result);assert.equal(r.total.service+r.total.central,b.sourceCost);
 assert.equal(r.groups.reduce((s,g)=>s+g.customerRows.reduce((a,c)=>a+c.cost,0),0),r.total.service);
 const product=b.products[0].id,off=evaluate(b,{products:{[product]:{enabled:false}}}),p=off.products.find(p=>p.id===product);
 assert.equal(p.revenue,0);assert.equal(p.service,0);assert.ok(p.stranded>0);assert.equal(p.costPerClient,null);
 const allAvoid=evaluate(b,{products:{[product]:{enabled:false,avoidablePct:100}}});assert.equal(allAvoid.products.find(p=>p.id===product).stranded,0);
 const key=b.groups[0].key,spend=1000000;
 const noResponse=evaluate(b,{groups:{[key]:{marketing:spend}}});assert.equal(noResponse.total.result,r.total.result-spend);assert.equal(noResponse.total.clients,r.total.clients);
 const growth=evaluate(b,{groups:{[key]:{marketing:spend,cac:100000,responsePct:50}}});assert.equal(growth.groups[0].acquired,5);
 assert.equal(growth.groups[0].customerRows.at(-1).count,5);assert.ok(growth.groups[0].revenue>r.groups[0].revenue);
 const client=b.groups[0].customers[0].id,edited=evaluate(b,{customers:{[client]:{weight:999,revenue:0}}});assert.equal(edited.total.service,r.total.service);assert.equal(edited.total.revenue,r.total.revenue-b.groups[0].customers[0].revenue);
 for(const scenarioResult of [r,off,growth]){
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
