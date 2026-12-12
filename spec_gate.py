"""Two gates that keep humans in charge.

1. SpecGate   - nothing is implemented until a spec has the required sections
                AND a human has approved that exact version of it.
2. ActionGate - anything that leaves the sandbox (send, post, delete, spend,
                publish, share) needs an approval that names the action and
                its target. A generic "ok" never counts.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

REQUIRED_SECTIONS = ("goal", "scope", "plan", "tasks", "risks")

EXTERNAL_ACTIONS = frozenset({"send", "post", "delete", "spend", "publish", "share"})


class GateError(Exception):
    pass


def fingerprint(spec: dict) -> str:
    """Stable hash of a spec. Editing the spec invalidates earlier approvals."""
    parts = [f"{k}={spec[k]!r}" for k in sorted(spec)]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def missing_sections(spec: dict) -> list[str]:
    return [s for s in REQUIRED_SECTIONS if not str(spec.get(s, "")).strip()]


@dataclass
class SpecGate:
    approved_fingerprint: str | None = None

    def approve(self, spec: dict, approver: str) -> str:
        if not approver.strip():
            raise GateError("approval needs a named approver")
        gaps = missing_sections(spec)
        if gaps:
            raise GateError(f"cannot approve an incomplete spec, missing: {', '.join(gaps)}")
        self.approved_fingerprint = fingerprint(spec)
        return self.approved_fingerprint

    def can_implement(self, spec: dict) -> bool:
        return (
            not missing_sections(spec)
            and self.approved_fingerprint is not None
            and self.approved_fingerprint == fingerprint(spec)
        )

    def require(self, spec: dict) -> None:
        if not self.can_implement(spec):
            raise GateError("spec is incomplete, unapproved, or changed since approval")


@dataclass
class ActionGate:
    """Approvals are scoped to (action, target). Declined means declined."""

    approvals: set = field(default_factory=set)
    declined: set = field(default_factory=set)

    def approve(self, action: str, target: str) -> None:
        self._check(action, target)
        self.declined.discard((action, target))
        self.approvals.add((action, target))

    def decline(self, action: str, target: str) -> None:
        self._check(action, target)
        self.approvals.discard((action, target))
        self.declined.add((action, target))

    def authorize(self, action: str, target: str) -> bool:
        """True only if this exact action on this exact target was approved."""
        if action not in EXTERNAL_ACTIONS:
            return True  # internal, reversible work needs no gate
        return (action, target) in self.approvals and (action, target) not in self.declined

    def execute(self, action: str, target: str, fn):
        if not self.authorize(action, target):
            raise GateError(f"'{action}' on '{target}' has no explicit approval; draft it and ask")
        return fn()

    @staticmethod
    def _check(action: str, target: str) -> None:
        if action not in EXTERNAL_ACTIONS:
            raise GateError(f"unknown external action: {action}")
        if not target.strip():
            raise GateError("approval must name its target")
