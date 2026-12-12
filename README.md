# grok-mission-control

A small, dependency-free reference kit for running a crew of specialised AI agents **without losing control of them**.

Two rules do most of the work:

1. **Route by charter, not by habit.** Every agent has a written charter (what it owns, what it refuses). A task goes to the agent whose charter fits. If nothing fits well, it goes to a human, not to "the agent that's free".
2. **Nothing irreversible without a named yes.** Building starts only after a person approves *that exact* spec. Sending, posting, deleting, spending, publishing, sharing: each needs an approval naming the action and its target.

Pure Python 3, standard library only. ~200 lines you can read in ten minutes and copy into your own orchestrator.

## The problem

Multi-agent setups fail in boring ways. A task lands on the wrong agent because it was the only one awake. A spec gets edited after it was approved and nobody notices. An agent sends an email because the prompt said "follow up". This kit makes those three failures impossible by construction, not by prompt wording.

## Architecture

```mermaid
flowchart LR
    T[Task] --> R{crew_router<br/>charter match}
    R -- "confidence ≥ 0.85" --> A[Assign directly]
    R -- "0.5 – 0.85" --> F[Assign + flag for a human glance]
    R -- "< 0.5 or no match" --> H[Escalate to human]
    A --> S{spec_gate<br/>spec complete and<br/>approved by name?}
    F --> S
    S -- no --> D[Draft spec, wait for approval]
    S -- yes --> I[Implement]
    I --> X{action_gate<br/>external action?}
    X -- "internal / reversible" --> OK[Proceed]
    X -- "send, post, delete,<br/>spend, publish, share" --> P{Approved for<br/>this action + target?}
    P -- yes --> OK
    P -- no --> DR[Prepare draft, stop, ask]
```

## Quickstart

```bash
git clone https://github.com/dredondoperez-prog/grok-mission-control.git
cd grok-mission-control
python3 -m unittest discover -s tests -v     # 16 tests, no installs
python3 crew_router.py "research and compare competitor benchmarks"
```

```python
from pathlib import Path
from crew_router import load_charters, route
from spec_gate import SpecGate, ActionGate

crew = load_charters(Path("charters"))
decision = route("draft a report on last week's incidents", crew)
print(decision.action, decision.agent, decision.confidence)   # assign_flagged docs-specialist 0.667

spec = {"goal": "...", "scope": "...", "plan": "...", "tasks": "...", "risks": "..."}
gate = SpecGate()
gate.approve(spec, approver="alice")      # fails if a section is empty
gate.require(spec)                        # raises if the spec changed afterwards

actions = ActionGate()
actions.approve("send", "team@example.com")
actions.execute("send", "team@example.com", lambda: print("sent"))   # ok
actions.execute("send", "everyone@example.com", lambda: None)        # GateError
```

## What's inside

| File | What it does |
|---|---|
| `crew_router.py` | Loads JSON charters, scores a task against each, returns `assign`, `assign_flagged` or `escalate`. Ties lower confidence instead of picking silently. |
| `spec_gate.py` | `SpecGate`: required sections plus approval bound to a hash of the spec, so any edit voids it. `ActionGate`: approvals scoped to (action, target); a decline stays declined until someone re-approves. |
| `charters/` | Three synthetic examples: `research-specialist`, `docs-specialist`, `ops-monitor`. |
| `tests/test_router.py` | 16 tests covering routing bands, ties, spec invalidation, scoped approvals. |

### A charter

```json
{
  "id": "docs-specialist",
  "role": "Writes and revises documents, READMEs, specs and slide outlines.",
  "keywords": ["document", "readme", "spec", "write", "draft", "report"],
  "owns": ["technical writing", "specs", "reports"],
  "refuses": ["publishing without approval"],
  "can_act_externally": false
}
```

Keyword scoring is deliberately simple so it's auditable. Swap `score()` for embeddings or an LLM call; keep the three bands and the gates.

## Design principles

- **Charter-based routing.** Fit to the role, never to availability. A task that fits nobody is a signal to a human, not a failure.
- **Spec first.** Constitution, specify, plan, tasks, implement. The gate enforces the "before implement" part.
- **Approval boundaries for outside actions.** Approval is per action and per target. "Looks fine" is not a send.
- **A decline is final.** No silent retry through another tool.
- **Zero-secret hygiene.** No keys in code, `.env` is git-ignored, examples are synthetic, the router needs no network.

## Built with Grok

I run a crew of specialised agents day to day on **Grok Bot**, with xAI models underneath. One orchestrator takes my requests, hands each to the specialist whose charter owns it, and brings back drafts and results. The rule that matters most in practice: the agents can prepare anything, but they send, post or delete only after I approve that specific action.

This repo is the generic skeleton of that workflow, written with Grok so others can reuse it. The charters here are invented examples; swap in your own roles.

## Roadmap

- [ ] Pluggable scorer (embedding / LLM) behind the same three bands
- [ ] Append-only audit log of decisions and approvals
- [ ] Charter linter (overlapping keywords, missing refusals)

## License

MIT. See [LICENSE](LICENSE). Issues and PRs welcome.

Built by [David Redondo](https://davidredondo.xyz) · [@davidjb89](https://x.com/davidjb89)
