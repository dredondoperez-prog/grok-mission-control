"""Charter-based task router.

Zero dependencies. Given a task description and a directory of JSON charters,
pick the agent whose charter fits best and say how sure we are.

Decision bands (tunable):
    confidence >= ASSIGN_THRESHOLD     -> assign directly
    ESCALATE_THRESHOLD <= c < ASSIGN   -> assign, but flag for a human glance
    confidence <  ESCALATE_THRESHOLD   -> do not guess: escalate to a human
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

ASSIGN_THRESHOLD = 0.85
ESCALATE_THRESHOLD = 0.5


@dataclass(frozen=True)
class Charter:
    id: str
    role: str
    keywords: tuple[str, ...]
    owns: tuple[str, ...] = ()
    refuses: tuple[str, ...] = ()
    can_act_externally: bool = False


@dataclass(frozen=True)
class Decision:
    action: str  # "assign" | "assign_flagged" | "escalate"
    agent: str | None
    confidence: float
    reason: str
    scores: dict = field(default_factory=dict)


def load_charters(directory: str | Path) -> list[Charter]:
    charters = []
    for path in sorted(Path(directory).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        charters.append(
            Charter(
                id=data["id"],
                role=data["role"],
                keywords=tuple(k.lower() for k in data["keywords"]),
                owns=tuple(data.get("owns", ())),
                refuses=tuple(data.get("refuses", ())),
                can_act_externally=bool(data.get("can_act_externally", False)),
            )
        )
    return charters


def _tokens(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()).strip() + " "


def score(task: str, charter: Charter) -> float:
    """Fraction of the task's distinct keyword hits, saturating at 3 hits."""
    haystack = _tokens(task)
    hits = sum(1 for kw in charter.keywords if _tokens(kw) in haystack)
    return min(hits / 3.0, 1.0)


def route(task: str, charters: Iterable[Charter]) -> Decision:
    charters = list(charters)
    if not charters:
        return Decision("escalate", None, 0.0, "no charters loaded")
    scores = {c.id: round(score(task, c), 3) for c in charters}
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    best_id, best = ranked[0]
    runner_up = ranked[1][1] if len(ranked) > 1 else 0.0

    if best == 0.0:
        return Decision("escalate", None, 0.0, "no charter matches this task", scores)
    # A tie between two charters is not confidence: shave it.
    confidence = best if best > runner_up else best * 0.6
    if confidence >= ASSIGN_THRESHOLD:
        return Decision("assign", best_id, confidence, "clear charter match", scores)
    if confidence >= ESCALATE_THRESHOLD:
        return Decision("assign_flagged", best_id, confidence, "plausible match, confirm first", scores)
    return Decision("escalate", None, confidence, "weak or ambiguous match", scores)


if __name__ == "__main__":
    import sys

    here = Path(__file__).parent / "charters"
    d = route(" ".join(sys.argv[1:]) or "research and compare competitor benchmark", load_charters(here))
    print(json.dumps(d.__dict__, indent=2))
