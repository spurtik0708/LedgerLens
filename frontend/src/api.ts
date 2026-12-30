export interface Overview { ledger:string; trades:number; entries:number; matched:number; match_rate:number; open_exceptions:number; stages:Record<string,number>; }
export interface Exc { id:number; trade_id:number; type:string; severity:string; reason:string; source:string; status:string; assignee:string|null; }
const base = import.meta.env.VITE_API_URL ?? "";
export const getOverview = ():Promise<Overview> => fetch(`${base}/api/overview`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(()=>DEMO.overview as Overview);
export const getExceptions = (type=""):Promise<{count:number;items:Exc[]}> => fetch(`${base}/api/exceptions${type?`?type=${type}`:""}`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(()=>({count:DEMO.exceptions.items.filter(i=>!type||i.type===type).length,items:DEMO.exceptions.items.filter(i=>!type||i.type===type)} as any));
export const getEvaluation = () => fetch(`${base}/api/evaluation`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(()=>DEMO.evaluation);
export const act = (id:number,action:string,actor="demo") => fetch(`${base}/api/exceptions/${id}/${action}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({actor})}).then(r=>r.json());

export const getAudit = () => fetch(`${base}/api/audit`).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(()=>DEMO.audit);

// GitHub Pages demo fallback: baked measured replay data (read-only)
export const DEMO = {
  overview: {ledger:"SIMULATED",trades:2000,entries:2057,matched:1915,match_rate:0.9575,open_exceptions:316,stages:{exact:1777,fuzzy:96,many_to_one:42}},
  exceptions: {count:3,items:[
    {id:1,trade_id:1085,type:"unusual_activity",severity:"medium",reason:"IsolationForest outlier: quantity ratio 20.0x trade size.",source:"ml",status:"open",assignee:null},
    {id:2,trade_id:204,type:"missing",severity:"high",reason:"Trade 204 has no matching SIMULATED ledger entry after grace window.",source:"rule",status:"open",assignee:null},
    {id:3,trade_id:517,type:"duplicate",severity:"medium",reason:"SIMULATED ledger entry is an extra duplicate posting.",source:"rule",status:"open",assignee:null}]},
  evaluation: {ledger:"SIMULATED",
    rules_only:{overall:{precision:0.6899,recall:0.8165,f1:0.7479}},
    rules_ml:{overall:{precision:0.6512,recall:1.0,f1:0.7888},
      by_error_type:{amount_mismatch:{f1:1},duplicate:{f1:1},late_posting:{f1:1},missing:{f1:1},quantity_mismatch:{f1:0.6667},unusual_activity:{f1:0.6853}}}},
  audit: {items:[]}
};
