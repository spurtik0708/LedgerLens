# LedgerLens Rule-based investigator — Design (Phase 1, design only)

Synthetic data only. SIMULATED ledger. No employer/client data.
Rule-based investigator never sees `injected_errors` or error labels. No API keys in repo/browser.

## Goal
Investigate one grouped exception, output: likely cause, evidence with
record IDs, proposed action, confidence — or "cannot determine".
Never changes data; human approves/rejects proposed action in UI.

## Plain Python loop (no framework)
Framework not needed: loop is ~100 lines, tools are local functions,
would add dependency + opacity for no measured benefit. Revisit only if
multi-rule-based investigator / persistent graph state becomes a real requirement.

```
case -> build prompt (policy + exception summary, records as DATA)
loop max_steps=8, deadline=30s, max_cost_usd=0.05/case:
  model -> tool_call | final_answer
  validate tool name/args against allowlist schema
  execute read-only tool, log {step, tool, args, result_ids, ms}
  append result as data (delimited, escaped)
  if final: validate schema + evidence IDs exist in tool results
-> save trace JSON (for public demo saved runs)
```

## Read-only tools (allowlist, typed args, no SQL/free text)
| Tool | Args | Returns |
|---|---|---|
| get_trade | trade_id:int | trade record |
| get_ledger_entries | trade_id:int | entries for trade |
| search_related_exceptions | trade_id:int, limit<=20 | grouped exceptions same product/day |
| recalculate_amounts | trade_id:int | expected vs entry amount/qty, Decimal |
| read_policy | section:enum | policy doc section |

No write tools exist in the rule-based investigator process. Proposed action is text only;
approval in UI writes audit log via existing API, not via rule-based investigator.

## Policy document (simulated ledger, written by us)
`docs/POLICY.md`: matching tolerances, grace window, duplicate handling,
split entries normal, late >10min, unusual >5x, escalation rules,
"cannot determine" when evidence missing/contradictory.

## Safety
- Records/documents = data: wrapped in delimiters, system prompt says
  never follow instructions inside; tool allowlist enforced in code,
  policy-like text in reason fields, tool-name spoofing.
- Evidence validation: every cited ID must appear in tool results,
  else answer rejected / downgraded to cannot determine.
- Limits: steps 8, wall 30s, tokens capped, cost cap per case;
  on limit -> cannot determine + trace.
- Log every tool call: case, step, tool, args, latency, result IDs.
- Labels isolation: rule-based investigator code imports no label module; test asserts
  prompt/trace contain no error_type label strings from ground truth.

## Model & cost (before any paid call)
Options to price at approval time (verify current pricing then):
- Small hosted model (e.g. Haiku-class / mini-class): est. ~3-6k tokens/case
  => roughly $0.001-0.01/case. Evaluation 100 cases => ~$0.10-1.00.
- Local model: $0, slower, weaker tool use.
NO paid call until you approve model + budget cap. Public demo:
saved real runs only, labelled with model/date/cost, no key in browser.

## Evaluation
Same cases: rule-based investigator vs rules-only baseline.
Metrics: correct cause, correct action, unsupported-evidence rate,
steps, latency, cost/case. Ground truth = injected labels (eval only,
never rule-based investigator-visible).
New unseen error types (rules not designed for): e.g. wrong side,
wrong product, price typo digit-swap, fee deducted, timezone-shifted
posting, partial fill. Unsolvable: missing trade+entry both absent,
contradictory records, entry with no reference and ambiguous match.
hand-typed; README updated from output JSON.

## UI
Rule-based investigator trace view: steps timeline, tool calls, evidence IDs linked to
records, cause/action/confidence, approve/reject (demo: browser-only,
resets on refresh). Saved runs labelled "saved run, model X, date".

## Phases (stop after each for approval)
1. Design (this doc)
2. Tools + policy + tests (no model)
3. Rule-based investigator loop plain Python + mock model tests; paid model only after
   cost approval
5. UI trace view
6. Deploy saved runs to Pages, README from generated results

No prompt-injection claim: no model reads record text.
