/* Portable scenario assumptions. Results are always recomputed by the current engine. */
(function(root){
'use strict';
const engine=typeof module!=='undefined'&&module.exports?require('./scenario.js'):root.CTS;
const FORMAT='cost-to-serve-scenario',SCHEMA_VERSION=1,MAX_BYTES=131072;
const fields={products:['enabled','avoidablePct'],groups:['enabled','marketing','cac','responsePct','serviceBudget'],customers:['revenue','weight','lockedCost']};
function record(value){return value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.getPrototypeOf(value)===Object.prototype;}
function exactKeys(value,keys){return record(value)&&Object.keys(value).length===keys.length&&keys.every(key=>Object.hasOwn(value,key));}
function canonical(value){
 if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
 if(record(value))return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
 return JSON.stringify(value);
}
async function fingerprint(base){
 if(!root.crypto?.subtle)throw Error('Abra a página por HTTPS ou localhost para salvar e abrir cenários.');
 const digest=await root.crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(base)));
 return [...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('');
}
function validateState(base,state){
 if(!record(state))throw Error('Premissas do cenário inválidas.');
 for(const [scope,entries] of Object.entries(state)){
  if(!Object.hasOwn(fields,scope)||!record(entries))throw Error('Grupo de premissas inválido.');
  for(const values of Object.values(entries)){
   if(!record(values))throw Error('Premissas do cenário inválidas.');
   for(const [field,value] of Object.entries(values)){
    if(!fields[scope].includes(field)||(field==='enabled'?typeof value!=='boolean':!Number.isSafeInteger(value)))throw Error('Campo de cenário inválido.');
   }
  }
 }
 // validate references, business limits, locks and both financial projections.
 const result=engine.evaluate(base,state);engine.cube(base,result);
 // A removed product cannot carry hidden locks/overrides that reappear on restoration.
 for(const g of base.groups){
  if(state.products?.[g.product]?.enabled!==false)continue;
  if(state.groups?.[g.key]?.serviceBudget!==undefined||g.customers.some(c=>state.customers?.[c.id]?.lockedCost!==undefined))throw Error('Produto excluído não pode manter travas ou orçamento manual.');
 }
}
async function encode(base,state){
 validateState(base,state);
 // Capture the assumptions before awaiting the hash; later edits cannot alter this file.
 const saved=JSON.parse(JSON.stringify(state));
 const document={format:FORMAT,schemaVersion:SCHEMA_VERSION,ruleVersion:engine.RULE_VERSION,base:{...base.selection,sha256:await fingerprint(base)},state:saved};
 const text=JSON.stringify(document,null,2);
 if(new TextEncoder().encode(text).length>MAX_BYTES)throw Error('Arquivo de cenário excede 128 KiB.');
 return text;
}
async function decode(base,text){
 if(typeof text!=='string'||new TextEncoder().encode(text).length>MAX_BYTES)throw Error('Arquivo de cenário excede 128 KiB ou não é texto.');
 let document;try{document=JSON.parse(text);}catch{throw Error('Arquivo JSON inválido.');}
 if(!exactKeys(document,['format','schemaVersion','ruleVersion','base','state'])||document.format!==FORMAT||document.schemaVersion!==SCHEMA_VERSION)throw Error('Formato ou versão de arquivo não suportados.');
 if(document.ruleVersion!==engine.RULE_VERSION)throw Error('A versão das regras mudou. Este cenário precisa ser revisado.');
 if(!exactKeys(document.base,['month','scenario','sha256'])||typeof document.base.sha256!=='string'||!/^[0-9a-f]{64}$/.test(document.base.sha256))throw Error('Identificação da base inválida.');
 if(document.base.month!==base.selection.month||document.base.scenario!==base.selection.scenario)throw Error('Selecione a mesma competência e base de custos do arquivo antes de abri-lo.');
 if(document.base.sha256!==await fingerprint(base))throw Error('A base de cálculo mudou. O arquivo não foi aplicado.');
 validateState(base,document.state);
 return document.state;
}
const api={FORMAT,SCHEMA_VERSION,MAX_BYTES,encode,decode,fingerprint};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.CTSFiles=api;
})(typeof globalThis!=='undefined'?globalThis:this);
