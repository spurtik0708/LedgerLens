import { useEffect, useMemo, useState } from "react";
import { getOverview, getExceptions, getEvaluation, getAudit, getInvestigator, act, Overview, Exc } from "./api";

export default function App() {
  const [dark, setDark] = useState(true);
  const [tab, setTab] = useState<"overview"|"queue"|"eval"|"audit"|"investigator">("overview");
  const [ov, setOv] = useState<Overview|null>(null);
  const [items, setItems] = useState<Exc[]>([]);
  const [ev, setEv] = useState<any>(null);
  const [audit, setAudit] = useState<any[]>([]); const [investigator,setInvestigator]=useState<any>(null);
  const [err, setErr] = useState(""); const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState(""); const [demo, setDemo] = useState(0);
  const [search, setSearch] = useState(""); const [chat,setChat]=useState<{q:string;a:string}[]>([]); const [chatQ,setChatQ]=useState(""); const [decisions,setDecisions]=useState<Record<number,string>>({}); const [shownCount,setShownCount]=useState(50); const [allTypes,setAllTypes]=useState<string[]>([]);
  useEffect(() => { Promise.all([getOverview(), getExceptions(), getEvaluation(), getAudit(), getInvestigator()])
    .then(([o,e,v,a,inv]) => { setInvestigator(inv); setOv(o); setItems(e.items); setEv(v); setAudit(a.items||[]); setAllTypes([...new Set(e.items.flatMap((i:any)=>i.types||[i.type]))] as string[]); })
    .catch(() => setErr("Could not load demo data."))
    .finally(() => setLoading(false)); }, []);
  const shown = useMemo(()=>items.filter(i=>!search || String(i.trade_id).includes(search) || i.type.includes(search)),[items,search]);
  const byType = useMemo(()=>{const m:Record<string,number>={};items.forEach((i:any)=>(i.types||[i.type]).forEach((t:string)=>m[t]=(m[t]||0)+1));return Object.entries(m).sort((a,b)=>b[1]-a[1])},[items]);
  const demoSteps = ["Overview: match rate + open exceptions (SIMULATED ledger)",
    "Queue: filter, read plain-English reason, approve/reject (demo, resets on refresh)",
    "Evaluation: precision/recall/F1 rules vs rules+ML vs injected labels"];
  const doAct=(e:Exc,a:string)=>act(e.id,a).then(()=>getExceptions(filter).then(r=>setItems(r.items)))
    .catch(()=>{ const st=`${a==="approve"?"approved":"rejected"} (demo, resets on refresh)`;
      setDecisions(d=>({...d,[e.id]:st}));
      setOv(o=>o?{...o,open_exceptions:o.open_exceptions-1}:o);
      setAudit(x=>[{id:Date.now(),exception_id:e.id,action:a,actor:"demo visitor",created_at:new Date().toLocaleString()},...x]); });
  const ask=(q:string)=>{ const s=q.toLowerCase(); let a="I can answer about match rate, exceptions, evaluation, rule-based investigator, or a trade ID. Try: 'why 275 exceptions?'";
    if(!ov||!ev) a="Data still loading.";
    else if(s.includes("match")) a=`${ov.matched} of ${ov.trades} trades matched (${(ov.match_rate*100).toFixed(1)}%). Stages: ${JSON.stringify(ov.stages)}`;
    else if(s.includes("exception")||s.includes("275")) a=`${ov.open_exceptions} grouped exceptions (one per trade). By type: ${byType.map(([k,v])=>k+" "+v).join(", ")}`;
    else if(s.includes("f1")||s.includes("accuracy")||s.includes("evaluation")) a=`Rules F1 ${ev.rules_only.overall.f1}, rules+ML F1 ${ev.rules_ml.overall.f1}, recall ${ev.rules_ml.overall.recall} (synthetic labelled data).`;
    else if(s.includes("investigator")) a=investigator?`Free deterministic rule-based investigator: accuracy ${investigator.eval.investigator_accuracy}, baseline ${investigator.eval.baseline_accuracy}, $${investigator.eval.cost_per_case_usd}/case, ${investigator.eval.avg_steps} steps.`:"Rule-based investigator data loading.";
    else if(s.includes("simulat")||s.includes("real")) a="All demo data is synthetic, ledger is SIMULATED. No employer/client data.";
    else { const m=s.match(/\d+/); if(m){ const e=items.find(i=>i.trade_id===Number(m[0])); a=e?`Trade ${e.trade_id}: ${e.type}. ${e.reason}`:`No exception found for trade ${m[0]} in loaded data.`; } }
    setChat(c=>[...c,{q,a}]); setChatQ(""); };
  return <div className={dark?"app dark":"app light"}>
    <aside>
      <div className="logo">◉ LedgerLens</div>
      <div className="badge">SIMULATED LEDGER</div>
      <nav>{([["overview","▦ Overview"],["queue","⚠ Exceptions"],["eval","◎ Evaluation"],["audit","☰ Audit trail"],["investigator","🤖 Rule-based investigator"]] as const).map(([t,l]) =>
        <button key={t} className={tab===t?"on":""} onClick={()=>setTab(t)}>{l}</button>)}</nav>
      <div className="sidefoot">
        <button onClick={()=>{setDemo(1);setTab("overview")}}>▶ Guided demo</button>
        <button onClick={()=>setDark(!dark)}>{dark?"☀ Light":"🌙 Dark"}</button>
        <a href="https://github.com/spurtik0708/LedgerLens" target="_blank">GitHub ↗</a>
        <p>Replay demo · read-only<br/>Real pipeline output</p>
      </div>
    </aside>
    <main>
      <header><div><h1>Reconciliation Command Centre</h1>
        <p>BTC-USD · ETH-USD trades vs simulated internal ledger</p></div>
        <span className="live">● FEED: REPLAY</span></header>
      {demo>0 && <div className="demo">{demoSteps[demo-1]}
        <button onClick={()=>{ if(demo<3){setDemo(demo+1);setTab(demo===1?"queue":"eval")} else setDemo(0)}}>
        {demo<3?"Next →":"Finish"}</button></div>}
      {loading && <div className="skeleton">Loading pipeline…</div>}
      {err && <p className="err">{err}</p>}
      {!loading && !err && tab==="overview" && ov && <section>
        <div className="cards">
          {[["Trades",ov.trades],["Matched",ov.matched],["Match rate",`${(ov.match_rate*100).toFixed(1)}%`],["Open exceptions",ov.open_exceptions]].map(([l,v])=>
            <div className="card" key={l as string}><span>{l}</span><b>{v}</b></div>)}
        </div>
        <div className="grid2">
          <div className="panel"><h3>Matching stages</h3>
            {Object.entries(ov.stages).map(([k,v])=><div className="bar" key={k}><span>{k}</span>
              <div className="track"><div className="fill" style={{width:`${(v as number)/ov.matched*100}%`}}/></div><b>{v as number}</b></div>)}
          </div>
          <div className="panel"><h3>Exceptions by type</h3>
            {byType.map(([k,v])=><div className="bar" key={k}><span>{k}</span>
              <div className="track"><div className="fill warn" style={{width:`${v/Math.max(...byType.map(x=>x[1]))*100}%`}}/></div><b>{v}</b></div>)}
          </div>
        </div>
        {ev && <div className="panel"><h3>Detection quality</h3>
          <p>Rules F1 <b>{ev.rules_only.overall.f1}</b> → Rules+ML F1 <b>{ev.rules_ml.overall.f1}</b> · recall {ev.rules_ml.overall.recall}</p></div>}
      </section>}
      {tab==="queue" && <section>
        <p className="note">Demo mode: approve/reject works in browser only, resets on refresh.</p>
        <div className="toolbar">
          <select value={filter} onChange={e=>{setFilter(e.target.value);
            getExceptions(e.target.value).then(r=>setItems(r.items))}}>
            <option value="">All types</option>
            {allTypes.map(t=><option key={t}>{t}</option>)}
          </select>
          <input placeholder="Search trade / type…" value={search} onChange={e=>setSearch(e.target.value)}/>
          <span>{Math.min(shownCount,shown.length)} of {shown.length}</span>
        </div>
        {shown.length===0 ? <p>No exceptions — clean run 🎉</p> : shown.slice(0,shownCount).map(e =>
          <article key={e.id} className={`exc sev-${e.severity}`}>
            <div><b>{e.type}</b> <span className="pill">{e.severity}</span> <span className="pill">{e.source}</span>
            <span> trade {e.trade_id} · {decisions[e.id]||e.status}</span><p>{e.reason}</p></div>
            <div className="actions">
              <button className="ok" disabled={!!decisions[e.id]} onClick={()=>doAct(e,"approve")}>Approve</button>
              <button className="no" disabled={!!decisions[e.id]} onClick={()=>doAct(e,"reject")}>Reject</button>
            </div>
          </article>)}
      {shownCount<shown.length && <button onClick={()=>setShownCount(shownCount+50)}>Load more</button>}</section>}
      {tab==="eval" && ev && <section>
        <div className="panel"><h3>Overall</h3>
        <table><thead><tr><th>Mode</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
        <tbody>{[["Rules only",ev.rules_only],["Rules + ML",ev.rules_ml]].map(([n,m]:any)=>
          <tr key={n}><td>{n}</td><td>{m.overall.precision}</td><td>{m.overall.recall}</td><td><b>{m.overall.f1}</b></td></tr>)}</tbody></table></div>
        <div className="panel"><h3>F1 by error type (rules + ML)</h3>
        {Object.entries(ev.rules_ml.by_error_type).map(([t,m]:any)=>
          <div key={t} className="bar"><span>{t}</span>
            <div className="track"><div className="fill" style={{width:`${m.f1*100}%`}}/></div><b>{m.f1}</b></div>)}
        <p className="note">Synthetic labelled data, seed 42. Split entries correctly matched = normal.</p></div>
      </section>}
      {tab==="audit" && <section><div className="panel">
        {audit.length===0 ? <p>No actions yet in this demo.</p> :
        <table><thead><tr><th>Exception</th><th>Action</th><th>Actor</th><th>When</th></tr></thead>
        <tbody>{audit.map(a=><tr key={a.id}><td>{a.exception_id}</td><td>{a.action}</td>
          <td>{a.actor}</td><td>{a.created_at}</td></tr>)}</tbody></table>}</div></section>}
      {tab==="investigator" && investigator && <section>
        <p className="note">{investigator.label}</p>
        <div className="panel"><h3>Evaluation vs rules baseline</h3>
        <p>Rule-based investigator accuracy {investigator.eval.investigator_accuracy} · baseline {investigator.eval.baseline_accuracy} ·
        unsupported evidence {investigator.eval.unsupported_evidence} · steps {investigator.eval.avg_steps} ·
        latency {investigator.eval.avg_latency_ms}ms · cost ${investigator.eval.cost_per_case_usd}/case</p></div>
        {investigator.runs.map((r:any)=><div className="panel" key={r.trade_id}>
          <b>Trade {r.trade_id}: {r.cause}</b> · confidence {r.confidence}
          <p>Evidence IDs: {r.evidence.join(", ")} · Proposed: {r.action}</p>
          <ol>{r.trace.map((t:any)=><li key={t.step}>{t.tool}({JSON.stringify(t.args)})</li>)}</ol>
          <button className="ok" disabled={!!decisions[r.trade_id]} onClick={()=>setDecisions(d=>({...d,[r.trade_id]:"approved (demo, resets on refresh)"}))}>Approve</button>{" "}
          <button className="no" disabled={!!decisions[r.trade_id]} onClick={()=>setDecisions(d=>({...d,[r.trade_id]:"rejected (demo, resets on refresh)"}))}>Reject</button>
          {decisions[r.trade_id] && <span> {decisions[r.trade_id]}</span>}
        </div>)}
      </section>}
      <div className="panel"><h3>💬 Ask LedgerLens</h3>
        {chat.map((c,i)=><div key={i}><p><b>You:</b> {c.q}</p><p><b>LedgerLens:</b> {c.a}</p></div>)}
        <div className="toolbar"><input placeholder="Ask about exceptions, F1, rule-based investigator, trade 1085…" value={chatQ}
          onChange={e=>setChatQ(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&chatQ)ask(chatQ)}}/>
        <button className="ok" onClick={()=>chatQ&&ask(chatQ)}>Ask</button></div>
        <p className="note">Free rule-based chatbot over real demo data. No API key, no paid model.</p></div>
      <footer>LedgerLens · SIMULATED ledger · no employer/client data · live feed private only</footer>
    </main>
  </div>;
}
