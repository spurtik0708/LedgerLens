"""Export real pipeline output to frontend/public/demo.json for Pages.
No hand-typed numbers. SIMULATED ledger, replay data."""
import json, pathlib
from collections import Counter
from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile
from app.detection import rule_flags, ml_flags, evaluate, group_flags
from app.investigator import Tools, investigate
from app.investigator_eval import run_eval

def build():
    trades = synthetic_trades(2000, seed=42)
    entries, errors = build_ledger(trades, seed=42, error_rate=0.15)
    recon = reconcile(trades, entries)
    flags = rule_flags(trades, entries, recon)
    all_flags = flags + ml_flags(trades, entries)
    return {
        "overview": {"ledger": "SIMULATED", "trades": len(trades),
            "entries": len(entries), "matched": len(recon.matches),
            "match_rate": round(len(recon.matches)/len(trades), 4),
            "open_exceptions": len(group_flags(all_flags)),
            "stages": dict(Counter(m.stage for m in recon.matches))},
        "exceptions": {"count": len(group_flags(all_flags)), "items": [
            dict(id=i+1, trade_id=g["trade_id"], type=", ".join(g["types"]),
                 types=g["types"], severity=g["severity"],
                 reason=" ".join(g["reasons"]), reasons=g["reasons"],
                 source=g["source"], status="open", assignee=None)
            for i, g in enumerate(group_flags(all_flags))]},
        "evaluation": {"ledger": "SIMULATED",
            "rules_only": evaluate(flags, errors),
            "rules_ml": evaluate(all_flags, errors)},
        "audit": {"items": []},
        "investigator": {"label": "Saved real runs, free deterministic rule-based investigator, $0, synthetic data",
            "eval": run_eval(),
            "runs": [investigate(g["trade_id"], Tools(trades, entries, group_flags(all_flags)))
                     for g in group_flags(all_flags)[:5]]}}

if __name__ == "__main__":
    out = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build()))
    print("wrote", out)
