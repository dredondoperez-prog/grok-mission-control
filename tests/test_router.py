import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crew_router as cr  # noqa: E402
import spec_gate as sg  # noqa: E402

CHARTERS = cr.load_charters(Path(__file__).resolve().parent.parent / "charters")

GOOD_SPEC = {
    "goal": "Ship a status page",
    "scope": "Read-only page",
    "plan": "Static HTML",
    "tasks": "1. build 2. review",
    "risks": "stale data",
}


class RouterTests(unittest.TestCase):
    def test_loads_three_example_charters(self):
        self.assertEqual({c.id for c in CHARTERS}, {"research-specialist", "docs-specialist", "ops-monitor"})

    def test_clear_match_is_assigned_directly(self):
        d = cr.route("research the market and compare each competitor benchmark", CHARTERS)
        self.assertEqual((d.action, d.agent), ("assign", "research-specialist"))

    def test_partial_match_is_flagged(self):
        d = cr.route("draft a report", CHARTERS)
        self.assertEqual(d.agent, "docs-specialist")
        self.assertEqual(d.action, "assign_flagged")

    def test_unknown_task_escalates_to_human(self):
        d = cr.route("book a table for dinner", CHARTERS)
        self.assertEqual((d.action, d.agent), ("escalate", None))

    def test_tie_does_not_pretend_to_be_confident(self):
        d = cr.route("write a report and monitor the dashboard", CHARTERS)
        self.assertNotEqual(d.action, "assign")

    def test_no_charters_escalates(self):
        self.assertEqual(cr.route("anything", []).action, "escalate")


class SpecGateTests(unittest.TestCase):
    def test_unapproved_spec_cannot_be_implemented(self):
        self.assertFalse(sg.SpecGate().can_implement(GOOD_SPEC))

    def test_incomplete_spec_cannot_be_approved(self):
        bad = dict(GOOD_SPEC, risks="")
        with self.assertRaises(sg.GateError):
            sg.SpecGate().approve(bad, "alice")

    def test_approval_requires_named_approver(self):
        with self.assertRaises(sg.GateError):
            sg.SpecGate().approve(GOOD_SPEC, "  ")

    def test_approved_spec_passes(self):
        gate = sg.SpecGate()
        gate.approve(GOOD_SPEC, "alice")
        self.assertTrue(gate.can_implement(GOOD_SPEC))
        gate.require(GOOD_SPEC)

    def test_editing_spec_invalidates_approval(self):
        gate = sg.SpecGate()
        gate.approve(GOOD_SPEC, "alice")
        changed = dict(GOOD_SPEC, scope="Read-write page")
        self.assertFalse(gate.can_implement(changed))
        with self.assertRaises(sg.GateError):
            gate.require(changed)


class ActionGateTests(unittest.TestCase):
    def test_external_action_blocked_without_approval(self):
        gate = sg.ActionGate()
        with self.assertRaises(sg.GateError):
            gate.execute("send", "team@example.com", lambda: "sent")

    def test_approval_is_scoped_to_target(self):
        gate = sg.ActionGate()
        gate.approve("send", "team@example.com")
        self.assertEqual(gate.execute("send", "team@example.com", lambda: "sent"), "sent")
        self.assertFalse(gate.authorize("send", "everyone@example.com"))

    def test_decline_is_final_until_explicitly_reapproved(self):
        gate = sg.ActionGate()
        gate.approve("delete", "report.md")
        gate.decline("delete", "report.md")
        self.assertFalse(gate.authorize("delete", "report.md"))

    def test_internal_actions_need_no_gate(self):
        self.assertTrue(sg.ActionGate().authorize("read", "anything"))

    def test_approval_must_name_a_target(self):
        with self.assertRaises(sg.GateError):
            sg.ActionGate().approve("post", "")


if __name__ == "__main__":
    unittest.main()
