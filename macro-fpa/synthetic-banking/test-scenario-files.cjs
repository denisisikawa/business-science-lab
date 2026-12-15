const assert=require('node:assert/strict'),fs=require('node:fs');
const dir='docs/banking-cost-sandbox/';
const {D,compare}=new Function(fs.readFileSync(dir+'data.js','utf8')+fs.readFileSync(dir+'model.js','utf8')+';return {D:BANK_DATA,compare:compareBank}')();
const CTS=require('../../docs/cost-to-serve-dre/scenario.js');
const Files=require('../../docs/cost-to-serve-dre/scenario-files.js');

async function main(){
 let roundTrips=0;
 for(let m=1;m<=12;m++)for(const scenario of ['realizado','orcado']){
  const base=CTS.build(D,{month:'2025-'+String(m).padStart(2,'0'),scenario},compare);
  const initial=CTS.evaluate(base),group=base.groups[0],client=group.customers[0].id;
  const state={groups:{[group.key]:{serviceBudget:initial.groups[0].service+101,marketing:1000000,cac:100000,responsePct:50}},customers:{[client]:{lockedCost:initial.groups[0].customerRows[0].cost,revenue:0,weight:999}},products:{[base.products.at(-1).id]:{enabled:false}}};
  const beforeBase=JSON.stringify(base),beforeState=JSON.stringify(state),expected=CTS.evaluate(base,state);
  const text=await Files.encode(base,state),restored=await Files.decode(base,text);
  assert.deepEqual(restored,state);
  assert.deepEqual(CTS.evaluate(base,restored),expected);
  assert.deepEqual(CTS.cube(base,CTS.evaluate(base,restored)),CTS.cube(base,expected));
  assert.equal(JSON.stringify(base),beforeBase);assert.equal(JSON.stringify(state),beforeState);
  assert.equal(CTS.evaluate(base,restored).groups[0].customerRows[0].cost,initial.groups[0].customerRows[0].cost);
  roundTrips++;
 }
 const base=CTS.build(D,{month:'2025-07',scenario:'realizado'},compare),initial=CTS.evaluate(base);
 const text=await Files.encode(base,{}),document=JSON.parse(text),before=JSON.stringify(base);
 let rejected=0;
 async function reject(document,pattern){await assert.rejects(Files.decode(base,JSON.stringify(document)),pattern);rejected++;}
 await reject({...document,format:'other'},/Formato/);
 await reject({...document,schemaVersion:2},/versão/);
 await reject({...document,ruleVersion:'future'},/regras mudou/);
 await reject({...document,base:{...document.base,month:'2025-08'}},/competência/);
 await reject({...document,base:{...document.base,scenario:'orcado'}},/competência/);
 await reject({...document,base:{...document.base,sha256:'0'.repeat(64)}},/base de cálculo mudou/);
 await reject({...document,base:{...document.base,unknown:1}},/Identificação/);
 await reject({...document,results:{revenue:999999999}},/Formato/);
 for(const state of [null,[],{products:[]},{groups:{[base.groups[0].key]:[]}},JSON.parse('{"__proto__":{}}'),{products:{UNKNOWN:{enabled:false}}},{groups:{[base.groups[0].key]:{cac:0}}},{customers:{[base.groups[0].customers[0].id]:{revenue:1.5}}},{customers:{[base.groups[0].customers[0].id]:{weight:null}}},{customers:{[base.groups[0].customers[0].id]:{lockedCost:1000000000}}},{groups:{[base.groups[0].key]:{unknown:1}}}]){
  await reject({...document,state});
 }
 const off=base.products[0].id,key=base.groups[0].key,client=base.groups[0].customers[0].id;
 await reject({...document,state:{products:{[off]:{enabled:false}},customers:{[client]:{lockedCost:0}}}},/Produto excluído/);
 await reject({...document,state:{products:{[off]:{enabled:false}},groups:{[key]:{serviceBudget:0}}}},/Produto excluído/);
 await assert.rejects(Files.decode(base,'{broken'),/JSON inválido/);rejected++;
 await assert.rejects(Files.decode(base,' '.repeat(Files.MAX_BYTES+1)),/128 KiB/);rejected++;
 await assert.rejects(Files.encode(base,{customers:{[client]:{revenue:null}}}));
 const zero={groups:{[key]:{serviceBudget:0}},customers:{[client]:{lockedCost:0,revenue:0}}};
 assert.deepEqual(await Files.decode(base,await Files.encode(base,zero)),zero);
 assert.equal(CTS.evaluate(base,zero).groups[0].service,0);
 // Same monthly total, altered attribution: only a base fingerprint exposes the drift.
 const drift=structuredClone(base);drift.groups[0].costs[0].fixed++;drift.groups[0].costs[1].fixed--;
 assert.equal(CTS.evaluate(drift).total.baseService,initial.total.baseService);
 await assert.rejects(Files.decode(drift,text),/base de cálculo mudou/);
 // Canonical hashing ignores object insertion order, preserving array order for tie-breaks.
 const reordered=Object.fromEntries(Object.entries(base).reverse());
 assert.equal(await Files.fingerprint(reordered),await Files.fingerprint(base));
 // Async downloads capture a stable set of assumptions even if editing continues.
 const changing={customers:{[client]:{revenue:1}}},pending=Files.encode(base,changing);
 changing.customers[client].revenue=2;
 assert.equal((await Files.decode(base,await pending)).customers[client].revenue,1);
 assert.equal(JSON.stringify(base),before);
 assert.deepEqual(CTS.evaluate(base).total,initial.total);
 console.log(`Scenario files: ${roundTrips} monthly/base round-trips preserve DRE, cube and locks; ${rejected} incompatible/malformed files rejected.`);
 console.log('Base drift with unchanged total rejected; async capture and base/state immutability passed.');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
