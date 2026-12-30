export interface Overview { ledger:string; trades:number; entries:number; matched:number; match_rate:number; open_exceptions:number; stages:Record<string,number>; }
export interface Exc { id:number; trade_id:number; type:string; severity:string; reason:string; source:string; status:string; assignee:string|null; }
const base = import.meta.env.VITE_API_URL ?? "";
export const getOverview = ():Promise<Overview> => fetch(`${base}/api/overview`).then(r=>{if(!r.ok)throw new Error("overview failed");return r.json()});
export const getExceptions = (type=""):Promise<{count:number;items:Exc[]}> => fetch(`${base}/api/exceptions${type?`?type=${type}`:""}`).then(r=>r.json());
export const getEvaluation = () => fetch(`${base}/api/evaluation`).then(r=>r.json());
export const act = (id:number,action:string,actor="demo") => fetch(`${base}/api/exceptions/${id}/${action}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({actor})}).then(r=>r.json());

export const getAudit = () => fetch(`${base}/api/audit`).then(r=>r.json());
