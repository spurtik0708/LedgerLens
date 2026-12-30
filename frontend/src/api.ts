export interface Overview { ledger:string; trades:number; entries:number; matched:number; match_rate:number; open_exceptions:number; stages:Record<string,number>; }
export interface Exc { id:number; trade_id:number; type:string; severity:string; reason:string; source:string; status:string; assignee:string|null; }
const base = import.meta.env.VITE_API_URL ?? "";
export const getOverview = ():Promise<Overview> => fetch(`${base}/api/overview`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(async()=>(await demo()).overview);
export const getExceptions = (type=""):Promise<{count:number;items:Exc[]}> => fetch(`${base}/api/exceptions${type?`?type=${type}`:""}`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(async()=>{const d=await demo();const items=d.exceptions.items.filter((i:any)=>!type||(i.types||[i.type]).includes(type));return{count:items.length,items}});
export const getEvaluation = () => fetch(`${base}/api/evaluation`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(async()=>(await demo()).evaluation);
export const act = (id:number,action:string,actor="demo") => fetch(`${base}/api/exceptions/${id}/${action}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({actor})}).then(r=>{if(!r.ok)throw 0;return r.json()});

export const getAudit = () => fetch(`${base}/api/audit`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(async()=>(await demo()).audit);

// Pages demo: generated demo.json from real pipeline (export_demo.py)
let _demo:any=null;
async function demo(){ if(!_demo) _demo=await fetch(`${import.meta.env.BASE_URL}demo.json`).then(r=>r.json()); return _demo; }

export const getInvestigator = () => fetch(`${base}/api/investigator`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(async()=>(await demo()).investigator);
