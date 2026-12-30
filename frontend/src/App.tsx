import { useEffect, useState } from "react";
import { getOverview, getExceptions, getEvaluation, getAudit, act, Overview, Exc } from "./api";

export default function App() {
  const [dark, setDark] = useState(true);
  const [tab, setTab] = useState<"overview"|"queue"|"eval"|"audit">("overview");
  const [ov, setOv] = useState<Overview|null>(null);
  const [items, setItems] = useState<Exc[]>([]);
  const [ev, setEv] = useState<any>(null); const [audit, setAudit] = useState<any[]>([]);
  const [err, setErr] = useState(""); const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState(""); const [demo, setDemo] = useState(0);
  useEffect(() => { Promise.all([getOverview(), getExceptions(), getEvaluation(), getAudit()])
    .then(([o,e,v,a]) => { setOv(o); setItems(e.items); setEv(v); setAudit(a.items||[]); })
    .catch(() => setErr("API unreachable — is the backend running?"))
    .finally(() => setLoading(false)); }, []);
  const demoSteps = ["Overview: match rate + open exceptions (SIMULATED ledger)",
    "Queue: filter by type, read plain-English reason, approve/reject",
    "Evaluation: precision/recall/F1 rules vs rules+ML vs injected labels"];
  return <div className={dark?"dark":"light"}>
    <header><h1>LedgerLens <span>SIMULATED</span></h1>
      <button onClick={()=>setDark(!dark)}>{dark?"☀️":"🌙"}</button>
      <button onClick={()=>{setDemo(1);setTab("overview")}}>▶ Guided demo</button></header>
    {demo>0 && <div className="demo">{demoSteps[demo-1]}
      <button onClick={()=>{ if(demo<3){setDemo(demo+1);setTab(demo===1?"queue":"eval")} else setDemo(0)}}>
      {demo<3?"Next":"Finish"}</button></div>}
    <nav>{(["overview","queue","eval","audit"] as const).map(t =>
      <button key={t} className={tab===t?"on":""} onClick={()=>setTab(t)}>{t}</button>)}</nav>
    {loading && <p>Loading…</p>} {err && <p className="err">{err}</p>}
    {!loading && !err && tab==="overview" && ov && <section>
      <div className="cards">
        <div>Trades<b>{ov.trades}</b></div><div>Matched<b>{ov.matched}</b></div>
        <div>Match rate<b>{(ov.match_rate*100).toFixed(1)}%</b></div>
        <div>Open exceptions<b>{ov.open_exceptions}</b></div></div>
      <p>Stages: {Object.entries(ov.stages).map(([k,v])=>`${k} ${v}`).join(" · ")}</p></section>}
    {tab==="queue" && <section><p>Demo mode: approve/reject works in browser only, resets on refresh.</p>
      <select value={filter} onChange={e=>{setFilter(e.target.value);
        getExceptions(e.target.value).then(r=>setItems(r.items))}}>
        <option value="">All types</option>
        {["missing","duplicate","amount_mismatch","quantity_mismatch","late_posting","unusual_activity"].map(t=><option key={t}>{t}</option>)}
      </select>
      {items.length===0 ? <p>No exceptions — clean run 🎉</p> : items.map(e =>
        <article key={e.id}><b>{e.type}</b> · {e.severity} · trade {e.trade_id} · {e.status}
          <p>{e.reason}</p>
          <button onClick={()=>act(e.id,"approve").then(()=>getExceptions(filter).then(r=>setItems(r.items))).catch(()=>setItems(items.map(x=>x.id===e.id?{...x,status:"approved (demo, resets on refresh)"}:x)))}>Approve</button>
          <button onClick={()=>act(e.id,"reject").then(()=>getExceptions(filter).then(r=>setItems(r.items))).catch(()=>setItems(items.map(x=>x.id===e.id?{...x,status:"rejected (demo, resets on refresh)"}:x)))}>Reject</button>
        </article>)}</section>}
    {tab==="eval" && ev && <section>
      <table><thead><tr><th>Mode</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
      <tbody>{[["Rules only",ev.rules_only],["Rules + ML",ev.rules_ml]].map(([n,m]:any)=>
        <tr key={n}><td>{n}</td><td>{m.overall.precision}</td><td>{m.overall.recall}</td><td>{m.overall.f1}</td></tr>)}</tbody></table>
      <h3>F1 by error type (rules + ML)</h3>
      {Object.entries(ev.rules_ml.by_error_type).map(([t,m]:any)=>
        <div key={t} className="bar"><span>{t}</span>
          <div className="track"><div className="fill" style={{width:`${m.f1*100}%`}}/></div>
          <b>{m.f1}</b></div>)}
    </section>}
    {tab==="audit" && <section>{audit.length===0 ? <p>No actions yet.</p> :
      <table><thead><tr><th>Exception</th><th>Action</th><th>Actor</th><th>When</th></tr></thead>
      <tbody>{audit.map(a=><tr key={a.id}><td>{a.exception_id}</td><td>{a.action}</td>
        <td>{a.actor}</td><td>{a.created_at}</td></tr>)}</tbody></table>}</section>}
  </div>;
}
