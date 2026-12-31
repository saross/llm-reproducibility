#!/usr/bin/env python3
"""Tests for gate 1.3's issues, rulings, and admission (foundation 3).

Specification: ``wiki/planning/reproduction-gate-1-3-design.md`` §6. Every
flag and review obligation is an ``Issue``: its message, with a stable id
(``code:subject``) and an evidence fingerprint. A human ruling binds to both,
so it lapses when the evidence changes but survives an unchanged re-run
(Astra's design review, point 7). These tests pin:

1. Issue identity: an issue is its message (so text-based relays keep
   working), and its fingerprint follows the evidence, not the wording.
2. Ruling matching and admitted coverage: unruled issues exclude their
   targets (all targets when none are named), negative rulings exclude,
   structural exclusions hold whatever the ruling, and a gate failure
   admits nothing.
3. ``rule-flags``: rulings bind to the authoritative report's fingerprints,
   need a decision valid for the issue's kind and a note, and refuse ids
   the report does not list.
4. ``admission``: the reasons an attempt cannot enter study data.
5. ``human-queue`` lists every issue as ruled or unruled.

The gate-level integration (issues and ``coverage_admitted`` in a real
``check_attempt`` report) is in ``test_reproduction_lane.GateTests``.

Run: ``venv/bin/python -m pytest tests/test_rulings.py -q``
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_script(name: str, filename: str):
    """Import a hyphen-named script as a module (test_reconcile pattern)."""
    spec = importlib.util.spec_from_loader(
        name, importlib.machinery.SourceFileLoader(
            name, str(REPO_ROOT / "scripts" / filename)))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lane = load_script("reproduction_lane_rulings", "reproduction-lane.py")


def write(path: Path, text: str) -> None:
    """Create a file (and parents) with content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def edit_flag(digest: str = "a" * 64, targets: tuple[str, ...] = ("T01",)):
    """An edited-copy flag on authors-code/analysis.R."""
    return lane.Issue.flag("edited-copy", "authors-code/analysis.R", "it differs",
                           prefix=lane.FLAG_EDIT_PREFIX, targets=targets,
                           files={"authors-code/analysis.R": digest})


def semantics_obligation(digest: str = "b" * 64):
    """The wrapper-semantics obligation every attempt with wrappers raises."""
    return lane.Issue.obligation("wrapper-semantics", "wrappers", "confirm the wrappers",
                                 files={"run-analysis.R": digest})


class IssueTests(unittest.TestCase):
    """Issue identity and fingerprints."""

    def test_an_issue_is_its_message(self):
        flag = edit_flag()
        self.assertEqual(flag, lane.FLAG_EDIT_PREFIX + "it differs")
        self.assertIsInstance(flag, str)
        self.assertEqual(json.loads(json.dumps([flag])), [str(flag)])
        self.assertEqual(flag.issue_id, "edited-copy:authors-code/analysis.R")

    def test_fingerprint_follows_evidence_not_wording(self):
        base = edit_flag()
        reworded = lane.Issue.flag("edited-copy", "authors-code/analysis.R", "reworded",
                                   targets=("T01",),
                                   files={"authors-code/analysis.R": "a" * 64})
        self.assertEqual(base.fingerprint(), reworded.fingerprint())
        self.assertNotEqual(base.fingerprint(), edit_flag(digest="c" * 64).fingerprint())
        self.assertNotEqual(base.fingerprint(), edit_flag(targets=("T02",)).fingerprint())

    def test_policy_version_expires_only_its_own_code(self):
        flag, obligation = edit_flag(), semantics_obligation()
        before = flag.fingerprint(), obligation.fingerprint()
        lane.ISSUE_POLICY["edited-copy"] = 2
        try:
            self.assertNotEqual(flag.fingerprint(), before[0])
            self.assertEqual(obligation.fingerprint(), before[1])
        finally:
            del lane.ISSUE_POLICY["edited-copy"]

    def test_plain_strings_become_unclassified_issues(self):
        records = lane.issue_records([lane.FLAG_PREFIX + "old site", "an obligation"])
        self.assertEqual([r["kind"] for r in records], ["flag", "obligation"])
        self.assertEqual({r["code"] for r in records}, {"unclassified"})


class AdmittedCoverageTests(unittest.TestCase):
    """Ruling matching and coverage_admitted."""

    LOCKED = ("T01", "T02", "T03")

    def admitted(self, issues, rulings, verdict="pass", structural=None) -> dict:
        return lane.admitted_coverage(verdict, [i.record() for i in issues], rulings,
                                      list(self.LOCKED), list(self.LOCKED), structural or {})

    def ruling(self, issue, decision: str) -> dict:
        record = issue.record()
        return {"issue_id": record["id"], "fingerprint": record["fingerprint"],
                "decision": decision}

    def test_unruled_issue_excludes_its_targets(self):
        report = self.admitted([edit_flag()], [])
        self.assertEqual(report["excluded_targets"], ["T01"])
        self.assertEqual(report["unruled_issues"], ["edited-copy:authors-code/analysis.R"])

    def test_unruled_issue_without_targets_excludes_all(self):
        self.assertEqual(self.admitted([semantics_obligation()], [])["targets_admitted"], 0)

    def test_rulings_admit_or_exclude(self):
        obligation = semantics_obligation()
        discharged = self.admitted([obligation], [self.ruling(obligation, "discharged")])
        self.assertEqual(discharged["targets_admitted"], 3)
        excluded = self.admitted([obligation], [self.ruling(obligation, "excluded")])
        self.assertEqual(excluded["targets_admitted"], 0)

    def test_a_ruling_lapses_when_the_evidence_changes(self):
        """Astra's acceptance test: a changed input under an unchanged message."""
        ruled = self.ruling(semantics_obligation(), "discharged")
        changed = semantics_obligation(digest="d" * 64)
        self.assertEqual(str(changed), str(semantics_obligation()))
        self.assertEqual(self.admitted([changed], [ruled])["targets_admitted"], 0)

    def test_latest_matching_ruling_wins(self):
        obligation = semantics_obligation()
        rulings = [self.ruling(obligation, "excluded"), self.ruling(obligation, "discharged")]
        self.assertEqual(self.admitted([obligation], rulings)["targets_admitted"], 3)

    def test_structural_exclusion_holds_whatever_the_ruling(self):
        flag = edit_flag()
        report = self.admitted([flag], [self.ruling(flag, "admissible")],
                               structural={"declared edit": {"T01"}})
        self.assertEqual(report["excluded_targets"], ["T01"])

    def test_a_failed_gate_admits_nothing(self):
        self.assertEqual(self.admitted([], [], verdict="fail")["targets_admitted"], 0)


class RuleFlagsTests(unittest.TestCase):
    """rule-flags, admission, and the issue listing in human-queue."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = root / "run-config.yaml"
        self.config.write_text(json.dumps({
            "run_id": "run-x", "attempt": 2, "effort": "medium",
            "output_root": str(root / "outputs"),
            "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
            "schemas": {"plan": "p", "execution": "e", "review": "r",
                        "comparison_record": "c"},
            "blinding": {"forbidden_substrings": []},
            "papers": [{"slug": "paper-a"}]}), encoding="utf-8")
        self.dir = root / "outputs" / "paper-a" / "reproduction" / "attempt-02"
        # Admission checks every issue's targets against the locked plan
        # (gate 1.3.2), so the attempt has one, as every real attempt does.
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {
            "paper_slug": "paper-a",
            "verification_targets": [{"target_id": t} for t in ("T01", "T02", "T03")]}}))
        self.issues = [edit_flag(), semantics_obligation()]
        self.report(verdict="pass")
        self.rulings_file = root / "rulings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def report(self, verdict: str, runs: dict | None = None) -> None:
        integrity = {"runs": runs} if runs is not None else {}
        write(self.dir / lane.GATE_FILE, json.dumps({
            "verdict": verdict, "flags": [str(self.issues[0])], "code_integrity": integrity,
            "issues": [i.record() for i in self.issues]}))

    def run_audit(self, executor: dict | None = None, reviewer: dict | None = None,
                  reviewed: list[str] | None = None, **fields) -> None:
        """Write a run audit from (agent audit record, payload) pairs (F8).

        ``reviewed`` is the attempt states the workflow's gate checks
        recorded; by default, the attempt's state now (D-Astra-3).
        """
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        roles = {"executor": (executor or {**clean, "agent_id": "e1"},
                              {"status": "OK", "verdict": "SUCCESSFUL"}),
                 "reviewer": (reviewer or {**clean, "agent_id": "r1"},
                              {"status": "OK", "overall": "CONFIRMED"})}
        roles.update(fields.pop("roles", {}))
        doc = lane.attempt_run_audit(lane.load_config(self.config), "wf_x", self.dir, roles,
                                     [lane.artefact_state(self.dir)] if reviewed is None
                                     else reviewed)
        doc.update(fields)
        write(self.dir / lane.RUN_AUDIT_FILE, json.dumps(doc))

    def audited(self) -> dict:
        """The identities the run audit cleared, as persist-results binds them."""
        doc = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())
        return {"run_id": doc["run_id"], "workflow_run": doc["workflow_run"],
                "roles": {role: {"agent_id": entry["agent_id"],
                                 "payload_sha256": entry["payload_sha256"]}
                          for role, entry in doc["roles"].items()}}

    def admit(self, bound: dict | None = None) -> dict:
        """Admission for the results the run audit cleared, unless ``bound``
        names others; with no run audit, for no result."""
        if bound is None and (self.dir / lane.RUN_AUDIT_FILE).is_file():
            bound = self.audited()
        return lane.admission(self.dir, bound)

    def rule(self, *entries: dict) -> int:
        self.rulings_file.write_text(json.dumps(list(entries)), encoding="utf-8")
        return lane.cmd_rule_flags(argparse.Namespace(
            config=self.config, slug="paper-a", approver="Shawn", rulings=self.rulings_file))

    def test_rulings_bind_to_the_reports_fingerprints(self):
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "note": "wrappers only set paths"})
        stored = json.loads((self.dir / lane.RULINGS_FILE).read_text())["rulings"]
        self.assertEqual(stored[0]["fingerprint"], self.issues[1].fingerprint())
        self.assertEqual(stored[0]["approver"], "Shawn")

    def test_refusals(self):
        for entry in ({"issue": "nope:x", "decision": "discharged", "note": "n"},
                      {"issue": "wrapper-semantics:wrappers", "decision": "admissible",
                       "note": "a flag's decision on an obligation"},
                      {"issue": "edited-copy:authors-code/analysis.R",
                       "decision": "admissible", "note": "  "}):
            with self.assertRaises(lane.LaneError, msg=entry):
                self.rule(entry)
        self.assertFalse((self.dir / lane.RULINGS_FILE).exists())

    def test_admission_reasons(self):
        reasons = " | ".join(self.admit()["reasons"])
        self.assertIn("predates gate 1.3", reasons)
        self.assertIn("2 unruled issue(s)", reasons)
        self.assertIn("no transcript audit", reasons)
        self.report(verdict="pass", runs={"credited_runs": ["run-01"],
                                          "runs": {"run-01": {"state": "complete"}}})
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "note": "checked"},
                  {"issue": "edited-copy:authors-code/analysis.R",
                   "decision": "fail-and-uplift", "note": "a logic edit"})
        write(self.dir / lane.AUDIT_FILE, json.dumps({"contaminating": []}))
        self.assertIn("no run audit recorded", " | ".join(self.admit()["reasons"]))
        self.run_audit()
        verdict = self.admit()
        self.assertEqual((verdict["eligible"], verdict["reasons"]), (True, []))
        self.report(verdict="fail", runs={"credited_runs": ["run-01"],
                                          "runs": {"run-01": {"state": "incomplete"}}})
        reasons = " | ".join(self.admit()["reasons"])
        self.assertIn("run-01 is incomplete", reasons)
        self.assertIn("verdict is 'fail'", reasons)

    def test_a_transcript_audit_flag_is_listed_ruled_and_admitted(self):
        """Spec §12: a host run before the final run is a flag in the audit,
        which the human queue lists and rule-flags rules like any other."""
        host = lane.Issue.flag("host-run", "run-analysis.R", "the executor ran it on the host",
                               files={"run-analysis.R": "abc"})
        write(self.dir / lane.AUDIT_FILE, json.dumps({"contaminating": [],
                                                      "issues": [host.record()]}))
        self.report(verdict="pass", runs={"credited_runs": ["run-01"],
                                          "runs": {"run-01": {"state": "complete"}}})
        self.run_audit()
        statuses = {i["id"] for i in lane.issue_statuses(lane.load_config(self.config))}
        self.assertIn("host-run:run-analysis.R", statuses)
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "note": "checked"},
                  {"issue": "edited-copy:authors-code/analysis.R",
                   "decision": "fail-and-uplift", "note": "a logic edit"})
        reasons = " | ".join(self.admit()["reasons"])
        self.assertIn("1 unruled transcript-audit issue(s): host-run:run-analysis.R", reasons)
        self.rule({"issue": "host-run:run-analysis.R", "decision": "admissible",
                   "note": "a parse check before the run"})
        self.assertTrue(self.admit()["eligible"])

    # The gate 1.3 final review's F8 (2026-10-12): admission reads the run
    # audit, so receipts, blinding, and review questions block it.

    def eligible_but_for_the_run_audit(self) -> None:
        self.report(verdict="pass", runs={"credited_runs": ["run-01"],
                                          "runs": {"run-01": {"state": "complete"}}})
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "note": "checked"},
                  {"issue": "edited-copy:authors-code/analysis.R",
                   "decision": "fail-and-uplift", "note": "a logic edit"})
        write(self.dir / lane.AUDIT_FILE, json.dumps({"contaminating": []}))

    def reasons(self) -> str:
        return " | ".join(self.admit()["reasons"])

    def test_an_unclean_role_cannot_be_ruled_into_admission(self):
        self.eligible_but_for_the_run_audit()
        invalid = {"clean": False, "receipts": {"valid": False, "problems": [
            "declared pull truncated (a partial shell read): tax.md"]},
            "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        self.run_audit(executor=invalid)
        self.assertIn("the run audit found the executor unclean: declared pull truncated",
                      self.reasons())
        blinded = {"clean": False, "receipts": {"valid": True, "problems": []},
                   "blinding": {"contaminating": [{"path": "attempt-02/x", "rule": "r"}],
                                "warnings": []}, "writes_outside_scope": []}
        self.run_audit(reviewer=blinded)
        self.assertIn("the run audit found the reviewer unclean: blinded access",
                      self.reasons())

    def test_a_missing_review_blocks_admission(self):
        self.eligible_but_for_the_run_audit()
        self.run_audit()
        doc = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())
        del doc["roles"]["reviewer"]
        write(self.dir / lane.RUN_AUDIT_FILE, json.dumps(doc))
        self.assertIn("the run audit has no reviewer", self.reasons())

    def test_review_concerns_and_escalations_are_issues_to_rule(self):
        self.eligible_but_for_the_run_audit()
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": [
                     {"path": "x/verification-strategies.md", "rule": "named in output",
                      "command": "ls refs"}]}, "writes_outside_scope": []}
        executor = {"status": "ESCALATE", "verdict": "SUCCESSFUL", "escalations": [
            {"kind": "PAPER_ERROR", "target_id": "T01", "detail": "8 cells off by one"}]}
        reviewer = {"status": "OK", "overall": "QUALIFIED", "dimensions": {
            k: {"verdict": "CONCERN" if k == "methodological_soundness" else "PASS",
                "findings": []} for k in lane.DIMENSION_KEYS},
            "verdict_challenge": {"reviewer_supports_verdict": True}}
        quiet = {**clean, "blinding": {"contaminating": [], "warnings": []}}
        self.run_audit(roles={"executor": (clean, executor), "reviewer": (quiet, reviewer)})
        statuses = {i["id"]: i["status"] for i in lane.issue_statuses(
            lane.load_config(self.config))}
        for issue_id in ("escalation:executor:PAPER_ERROR:T01", "review:qualified",
                         "blinding-warning:executor:x/verification-strategies.md"):
            self.assertEqual(statuses.get(issue_id), "unruled", issue_id)
        self.assertIn("3 unruled run-audit issue(s)", self.reasons())
        self.rule({"issue": "escalation:executor:PAPER_ERROR:T01", "decision": "admissible",
                   "note": "confirmed against S3"},
                  {"issue": "review:qualified", "decision": "admissible",
                   "note": "the method change was ruled separately"},
                  {"issue": "blinding-warning:executor:x/verification-strategies.md",
                   "decision": "admissible", "note": "a directory listing, not a read"})
        self.assertTrue(self.admit()["eligible"])

    def test_the_run_audit_is_bound_to_the_launch_and_the_plan(self):
        self.eligible_but_for_the_run_audit()
        write(self.dir / lane.APPROVAL_FILE, json.dumps({"plan_sha256": "a" * 64}))
        doc_report = json.loads((self.dir / lane.GATE_FILE).read_text())
        doc_report["launch_commit"] = "c" * 40
        write(self.dir / lane.GATE_FILE, json.dumps(doc_report))
        self.run_audit(launch_commit="d" * 40, plan_sha256="b" * 64)
        reasons = self.reasons()
        self.assertIn("launch commit is not the gate report's", reasons)
        self.assertIn("under a different approved plan", reasons)

    EXECUTION = {"status": "OK", "paper_slug": "paper-a", "verdict": "SUCCESSFUL"}
    REVIEW = {"status": "OK", "paper_slug": "paper-a", "overall": "CONFIRMED"}
    # Reasons that say the run audit is not bound to the results persisted.
    BINDING = ("has no reviewer", "not 'wf_", "cleared reviewer agent", "payload digest",
               "attempt has changed", "no in-workflow gate check", "does not bind")

    def workflow(self, name: str, agents: list[tuple[str, str, dict]],
                 gate_states: tuple[str, ...] = ()) -> Path:
        """A workflow run directory for paper-a.

        One transcript per (agent id, type, payload), returning the payload
        through StructuredOutput, and one ungoverned gate agent per state in
        ``gate_states``, whose check-attempt printed that state.
        """
        run = Path(self.tmp.name) / name
        run.mkdir()
        prompts = {"e": f"  Paper: paper-a\n  Attempt directory: {self.dir}\n",
                   "r": "  Paper: paper-a\n  Review the attempt for paper-a.\n"}
        spawns = [(agent_id, agent_type, prompts[agent_type],
                   {"type": "tool_use", "id": "s", "name": "StructuredOutput", "input": payload},
                   "accepted") for agent_id, agent_type, payload in agents]
        spawns += [(f"gate{n}", "general-purpose", "  Paper: paper-a\n  Mechanical check.\n",
                    {"type": "tool_use", "id": "s", "name": "Bash", "input": {
                        "command": f"venv/bin/python scripts/reproduction-lane.py "
                                   f"check-attempt {self.dir}"}},
                    json.dumps({"verdict": "pass", "artefact_state_sha256": state}, indent=2))
                   for n, state in enumerate(gate_states)]
        for agent_id, agent_type, prompt, call, output in spawns:
            lines = [{"message": {"role": "user", "content": prompt}},
                     {"message": {"role": "assistant", "content": [call]}},
                     {"message": {"role": "user", "content": [
                         {"type": "tool_result", "tool_use_id": "s", "content": output}]}}]
            (run / f"agent-{agent_id}.jsonl").write_text(
                "\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
            (run / f"agent-{agent_id}.meta.json").write_text(
                json.dumps({"agentType": agent_type}), encoding="utf-8")
        return run

    def audit_run(self, run: Path) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_audit_run(argparse.Namespace(config=self.config, run_dir=run,
                                                  out=Path(self.tmp.name) / f"{run.name}.json"))

    def test_audit_run_binds_both_roles_through_the_real_command(self):
        """Fable's delta review, D-1: the reviewer's prompt has no "Attempt
        directory:" line, so audit-run must bind it by its Paper: line, or
        no attempt is ever admissible. Astra's delta review, D-Astra-3: each
        role is bound to its accepted payload, and the attempt to the state
        the workflow's gate check recorded before the review."""
        state = lane.artefact_state(self.dir)
        self.audit_run(self.workflow("wf_test", [("aaa", "e", self.EXECUTION),
                                                 ("bbb", "r", self.REVIEW)], (state,)))
        doc = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())
        self.assertEqual((sorted(doc["roles"]), doc["missing_roles"]),
                         (["executor", "reviewer"], []))
        self.assertEqual((doc["roles"]["reviewer"]["agent_id"],
                          doc["roles"]["reviewer"]["payload_sha256"],
                          doc["reviewed_state_sha256"]),
                         ("bbb", lane.json_digest(self.REVIEW), state))
        reasons = " | ".join(self.admit()["reasons"])
        for absent in self.BINDING:
            self.assertNotIn(absent, reasons)

    def test_audit_run_refuses_two_results_for_one_paper(self):
        """D-Astra-3: a retried reviewer in the same workflow is ambiguous;
        version 1.0 kept whichever transcript sorted last."""
        run = self.workflow("wf_dup", [("aaa", "e", self.EXECUTION), ("bbb", "r", self.REVIEW),
                                       ("ccc", "r", self.REVIEW)])
        with self.assertRaisesRegex(lane.LaneError, "two r results for paper-a"):
            self.audit_run(run)
        self.assertFalse((self.dir / lane.RUN_AUDIT_FILE).exists())

    def test_admission_binds_the_results_being_persisted(self):
        """D-Astra-3: another workflow, a reviewer retry, a changed payload,
        a missing role, no named result, or an old audit is not cleared;
        unchanged matching identities are."""
        self.eligible_but_for_the_run_audit()
        self.run_audit()
        self.assertEqual(self.admit()["reasons"], [])
        audited = self.audited()
        other = {**audited, "workflow_run": "wf_new"}
        retry = json.loads(json.dumps(audited))
        retry["roles"]["reviewer"]["agent_id"] = "r2"
        changed = json.loads(json.dumps(audited))
        changed["roles"]["executor"]["payload_sha256"] = lane.json_digest(
            {"status": "OK", "verdict": "PARTIAL"})
        missing = json.loads(json.dumps(audited))
        del missing["roles"]["reviewer"]
        for bound, expected in (
                (other, "for workflow_run 'wf_x', not 'wf_new'"),
                (retry, "cleared reviewer agent 'r1', not 'r2'"),
                (changed, "the executor's result is not the one the run audit cleared"),
                (missing, "has no reviewer result")):
            verdict = self.admit(bound)
            self.assertFalse(verdict["eligible"], expected)
            self.assertIn(expected, " | ".join(verdict["reasons"]))
        self.assertIn("no result was named", " | ".join(lane.admission(self.dir)["reasons"]))
        doc = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())
        doc["run_audit_version"] = "1.0"
        write(self.dir / lane.RUN_AUDIT_FILE, json.dumps(doc))
        self.assertIn("which does not bind results", " | ".join(self.admit(audited)["reasons"]))

    def test_a_review_covers_only_the_state_it_was_handed(self):
        """D-Astra-3: post-review records leave the reviewed state alone; a
        changed comparison does not, and a re-audit cannot launder it, since
        the gate check before the review recorded the old state."""
        self.eligible_but_for_the_run_audit()
        reviewed = lane.artefact_state(self.dir)
        self.run_audit()
        for name in (lane.EXECUTION_FILE, lane.REVIEW_FILE):
            write(self.dir / name, "{}")
        self.assertEqual(self.admit()["reasons"], [])
        write(self.dir / "comparisons" / "comparison.json", json.dumps({"verdict": "PARTIAL"}))
        changed = "has changed since the gate check that preceded its review"
        self.assertIn(changed, " | ".join(self.admit()["reasons"]))
        self.run_audit(reviewed=[reviewed])
        self.assertIn(changed, " | ".join(self.admit()["reasons"]))
        self.run_audit(reviewed=[])
        self.assertIn("no in-workflow gate check recorded", " | ".join(self.admit()["reasons"]))
        self.run_audit(reviewed=[reviewed, lane.artefact_state(self.dir)])
        self.assertIn("2 different attempt states", " | ".join(self.admit()["reasons"]))

    def test_persist_results_needs_the_audit_of_its_own_workflow(self):
        """Astra's probe through the real commands: a retried review in a new
        workflow is persisted ineligible while the run audit is the old
        workflow's; the old workflow's own results bind to it."""
        schemas = REPO_ROOT / "reproduction-system" / "schemas"
        config = json.loads(self.config.read_text())
        config["schemas"] = {"plan": str(schemas / "reproduction-plan-output.json"),
                             "execution": str(schemas / "reproduction-execution-output.json"),
                             "review": str(schemas / "adversarial-review-output.json"),
                             "comparison_record": str(schemas / "comparison-record.json")}
        self.config.write_text(json.dumps(config), encoding="utf-8")
        self.eligible_but_for_the_run_audit()
        state = lane.artefact_state(self.dir)
        old = self.workflow("wf_old", [("e1", "e", self.EXECUTION), ("r1", "r", self.REVIEW)],
                            (state,))
        self.audit_run(old)
        new = self.workflow("wf_new", [("e1", "e", self.EXECUTION), ("r2", "r", self.REVIEW)],
                            (state,))

        def persist(run: Path, force: bool) -> dict:
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                lane.cmd_persist_results(argparse.Namespace(
                    config=self.config, run_dir=run, force=force, record_unruled=False))
            return json.loads((self.dir / lane.REVIEW_FILE).read_text())

        for agent in ("e1", "r2"):
            path = new / f"agent-{agent}.jsonl"
            path.write_text(path.read_text(encoding="utf-8").replace(
                "Paper: paper-a\\n", "Paper: paper-a\\n  Provenance: run t; launch commit "
                + "c" * 40 + "; reasoning effort pinned: high.\\n", 1), encoding="utf-8")
        with mock.patch.object(lane, "contract_schema", wraps=lane.contract_schema) as asked:
            saved = persist(new, False)
        self.assertEqual((saved["workflow_run"], saved["agent_id"]), ("wf_new", "r2"))
        # Each answer is held to its own schema at its launch, and what is wrong with
        # it is kept.
        self.assertEqual([call.args[1:] for call in asked.call_args_list],
                         [("execution", "c" * 40), ("review", "c" * 40)])
        self.assertTrue(any("schema violation" in n for n in saved["orchestrator_notes"]))
        reasons = " | ".join(saved["admission"]["reasons"])
        self.assertFalse(saved["admission"]["eligible"])
        self.assertIn("for workflow_run 'wf_old', not 'wf_new'", reasons)
        self.assertIn("cleared reviewer agent 'r1', not 'r2'", reasons)
        reasons = " | ".join(persist(old, True)["admission"]["reasons"])
        for absent in self.BINDING:
            self.assertNotIn(absent, reasons)

    def test_human_queue_lists_issues_as_ruled_or_unruled(self):
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "note": "checked"})
        statuses = {i["id"]: i["status"] for i in lane.issue_statuses(
            lane.load_config(self.config))}
        self.assertEqual(statuses, {"edited-copy:authors-code/analysis.R": "unruled",
                                    "wrapper-semantics:wrappers": "ruled"})
        scopes = {i["id"]: i["scope"] for i in lane.issue_statuses(
            lane.load_config(self.config))}
        self.assertEqual(scopes, {"edited-copy:authors-code/analysis.R": "targets",
                                  "wrapper-semantics:wrappers": "paper"})

    # Gate 1.3.2, criterion 1: a ruling may dispose of single targets.

    def comparison(self) -> None:
        """T01 and T02 reproduced, T03 a minor discrepancy."""
        write(self.dir / "comparisons" / "comparison.json", json.dumps({"targets": [
            {"target_id": "T01", "outcome": "EXACT_MATCH"},
            {"target_id": "T02", "outcome": "EXACT_MATCH"},
            {"target_id": "T03", "outcome": "MINOR_DISCREPANCY"}]}))

    def test_target_scoped_parts_of_a_ruling_are_stored(self):
        self.comparison()
        self.rule({"issue": "wrapper-semantics:wrappers", "decision": "discharged",
                   "targets": {"T02": "excluded"}, "classification": {"T03": "PAPER_ERROR"},
                   "note": "T02 rests on the second wrapper; T03 differs in content"})
        stored = json.loads((self.dir / lane.RULINGS_FILE).read_text())["rulings"][0]
        self.assertEqual((stored["targets"], stored["classification"]),
                         ({"T02": "excluded"}, {"T03": "PAPER_ERROR"}))
        self.assertNotIn("verdict", stored)

    def test_target_scoped_refusals(self):
        """An unknown or out-of-scope target, a decision the kind does not
        take, a classification that would create credit or is no outcome, a
        verdict off the review flag, and a note that does not say why for a
        target singled out are all refused, and nothing is recorded."""
        self.comparison()
        wrappers = {"issue": "wrapper-semantics:wrappers", "decision": "discharged"}
        edit = {"issue": "edited-copy:authors-code/analysis.R", "decision": "admissible"}
        for entry, expected in (
                ({**wrappers, "targets": {"T99": "excluded"}, "note": "T99"},
                 "'T99', which is not a locked target"),
                ({**edit, "targets": {"T02": "excluded"}, "note": "T02"},
                 "T02, outside the issue's targets (T01)"),
                ({**wrappers, "targets": {"T02": "admissible"}, "note": "T02"},
                 "but obligations are ruled discharged"),
                ({**wrappers, "classification": {"T03": "EXACT_MATCH"}, "note": "T03"},
                 "a ruling never creates credit"),
                ({**wrappers, "classification": {"T03": "FINE"}, "note": "T03"},
                 "not a comparison outcome"),
                ({**wrappers, "verdict": "PARTIAL", "note": "partial"},
                 "only on the review's verdict flag"),
                ({**wrappers, "targets": {"T02": "excluded"}, "note": "the second wrapper"},
                 "does not name T02"),
                ({**wrappers, "targets": [], "note": "none"}, "must map target ids")):
            with self.assertRaisesRegex(lane.LaneError, re.escape(expected), msg=entry):
                self.rule(entry)
        self.assertFalse((self.dir / lane.RULINGS_FILE).exists())

    def test_admission_fails_on_an_unknown_target_or_no_plan(self):
        """Gate 1.3.2: a target the plan does not lock would exclude nothing."""
        self.issues = [edit_flag(targets=("T09",)), semantics_obligation()]
        self.report(verdict="pass")
        self.assertIn("edited-copy:authors-code/analysis.R names targets not in the locked "
                      "plan: ['T09']", self.reasons())
        (self.dir / lane.PLAN_FILE).unlink()
        self.assertIn("no readable approved plan", self.reasons())


# ---------------------------------------------------------------------------
# Gate 1.3.2, criterion 1: target-scoped concerns and the adjudicated result
# ---------------------------------------------------------------------------

def scoped_ruling(issue, decision: str, **parts) -> dict:
    """A stored ruling on an issue, with any target-scoped parts."""
    record = issue.record()
    return {"issue_id": record["id"], "fingerprint": record["fingerprint"],
            "decision": decision, **parts}


def review_concern(cid: str, targets: tuple[str, ...] = ("T02",), **fields) -> dict:
    """A concern as a v1.4 reviewer states it."""
    return {"concern_id": cid, "dimension": "methodological_soundness",
            "scope": "targets" if targets else "paper", "targets": list(targets),
            "summary": f"concern {cid}", "evidence": ["comparisons/t02.csv"], **fields}


def method_row(target: str, as_planned: str = "yes", **fields) -> dict:
    """A reviewer's method row for one target (criterion 2)."""
    departs = as_planned != "yes"
    return {"target_id": target, "as_planned": as_planned,
            "aspects": ["method"] if as_planned == "no" else [],
            "departure": f"{target} compared another way" if departs else None,
            "outcome_affected": "no", "after_published_value": "unknown",
            "evidence": ["comparisons/t02.csv"] if departs else [], **fields}


def review_payload(*concerns: dict, concern_dims: tuple[str, ...] = ("methodological_soundness",),
                   version: str = "v1.4", rows: list[dict] | None = None, **fields) -> dict:
    """A QUALIFIED v1.4 review stating ``concerns``, and by default a method
    row ``yes`` for each of T01 to T03."""
    return {"status": "OK", "paper_slug": "paper-a", "overall": "QUALIFIED",
            "receipts": {"agent_version": f"adversarial-reviewer {version}"},
            "dimensions": {k: {"verdict": "CONCERN" if k in concern_dims else "PASS",
                               "findings": []} for k in lane.DIMENSION_KEYS},
            "verdict_challenge": {"executor_verdict": "SUCCESSFUL",
                                  "reviewer_supports_verdict": True, "rationale": "r"},
            "concerns": list(concerns),
            "method_assessment": [method_row(t) for t in ("T01", "T02", "T03")]
            if rows is None else rows, **fields}


class ScopedCoverageTests(unittest.TestCase):
    """admitted_coverage with per-target decisions and ruled classifications."""

    LOCKED = ["T01", "T02", "T03"]

    def admitted(self, issues, rulings, reproduced=("T01", "T02", "T03")) -> dict:
        return lane.admitted_coverage("pass", [i.record() for i in issues], rulings,
                                      self.LOCKED, list(reproduced), {})

    @staticmethod
    def concern_flag(subject: str, targets: tuple[str, ...]):
        return lane.Issue.flag("review-concern", subject, "a concern", targets=targets,
                               files={"concern": subject})

    def test_scope_is_stated_without_changing_any_fingerprint(self):
        """The scope derives from the targets the print already covers, so
        stating it lapses none of the rulings made before gate 1.3.2."""
        for issue, scope in ((edit_flag(), "targets"), (semantics_obligation(), "paper")):
            record = issue.record()
            self.assertEqual((record["scope"], lane.issue_scope(record)), (scope, scope))
            self.assertEqual(record["fingerprint"], lane.json_digest(
                {"code": issue.code, "policy": 1, "subject": issue.subject,
                 "targets": list(issue.targets), "files": issue.files}))

    def test_a_per_target_decision_disposes_of_that_target_alone(self):
        obligation = semantics_obligation()
        report = self.admitted([obligation], [scoped_ruling(obligation, "discharged",
                                                            targets={"T02": "excluded"})])
        self.assertEqual((report["targets_admitted"], report["excluded_targets"]), (2, ["T02"]))
        self.assertIn("wrapper-semantics:wrappers ruled excluded on T02", report["reasons"])
        kept = self.admitted([obligation], [scoped_ruling(obligation, "excluded",
                                                          targets={"T01": "discharged"})])
        self.assertEqual(kept["excluded_targets"], ["T02", "T03"])

    def test_several_concerns_on_one_target(self):
        first, second = self.concern_flag("C1", ("T02",)), self.concern_flag("C2", ("T02",))
        one_out = self.admitted([first, second], [scoped_ruling(first, "admissible"),
                                                  scoped_ruling(second, "excluded")])
        self.assertEqual(one_out["excluded_targets"], ["T02"])
        both_in = self.admitted([first, second], [scoped_ruling(first, "admissible"),
                                                  scoped_ruling(second, "admissible")])
        self.assertEqual(both_in["targets_admitted"], 3)

    def test_one_concern_on_several_targets(self):
        shared = self.concern_flag("C1", ("T01", "T02"))
        report = self.admitted([shared], [scoped_ruling(shared, "admissible",
                                                        targets={"T02": "excluded"})])
        self.assertEqual((report["targets_admitted"], report["excluded_targets"]), (2, ["T02"]))
        unruled = self.admitted([shared], [])
        self.assertEqual(unruled["excluded_targets"], ["T01", "T02"])

    def test_a_ruled_classification_removes_credit_but_never_adds_it(self):
        obligation = semantics_obligation()
        relabelled = self.admitted([obligation], [scoped_ruling(
            obligation, "discharged", classification={"T02": "PAPER_ERROR"})])
        self.assertEqual(relabelled["excluded_targets"], ["T02"])
        # A hand-edited ruling that would credit T03 adds nothing.
        upgraded = self.admitted([obligation], [scoped_ruling(
            obligation, "discharged", classification={"T03": "EXACT_MATCH"})],
            reproduced=("T01", "T02"))
        self.assertEqual(upgraded["targets_admitted"], 2)

    def test_conflicting_classifications_exclude_the_target(self):
        first, second = self.concern_flag("C1", ("T02",)), self.concern_flag("C2", ("T02",))
        report = self.admitted([first, second], [
            scoped_ruling(first, "admissible", classification={"T02": "WITHIN_PRECISION"}),
            scoped_ruling(second, "admissible", classification={"T02": "EXACT_MATCH"})])
        self.assertEqual(report["excluded_targets"], ["T02"])
        self.assertTrue(any("conflicting" in r for r in report["reasons"]))


class ReviewConcernTests(unittest.TestCase):
    """A v1.4 reviewer's concerns, each its own scoped issue (gate 1.3.2)."""

    LOCKED = ["T01", "T02", "T03"]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,2\n")

    def tearDown(self):
        self.tmp.cleanup()

    def issues(self, payload: dict, role: str = "reviewer") -> dict[str, dict]:
        return {r["id"]: r for r in lane.issue_records(
            lane.review_issues(role, payload, [], self.dir, self.LOCKED))}

    def test_each_concern_is_its_own_scoped_issue(self):
        found = self.issues(review_payload(review_concern("C1"), review_concern("C2", ())))
        self.assertEqual(sorted(found), ["review-concern:C1", "review-concern:C2",
                                         "review:qualified"])
        self.assertEqual((found["review-concern:C1"]["targets"],
                          found["review-concern:C1"]["scope"]), (["T02"], "targets"))
        self.assertEqual(found["review-concern:C2"]["scope"], "paper")
        self.assertIn("comparisons/t02.csv", found["review-concern:C1"]["files"])
        self.assertIn("a human rules the verdict", found["review:qualified"]["message"])

    def test_a_concern_lapses_when_its_evidence_changes(self):
        payload = review_payload(review_concern("C1"))
        before = self.issues(payload)["review-concern:C1"]["fingerprint"]
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,3\n")
        self.assertNotEqual(self.issues(payload)["review-concern:C1"]["fingerprint"], before)

    def test_a_malformed_concern_bears_on_the_whole_paper(self):
        """Shawn, 2026-10-18: a slip costs a ruling, not a re-run. While
        unruled, a paper-wide issue excludes every target, so nothing a
        reviewer mistyped can pass silently."""
        for fields, defect in (
                ({"targets": ["T99"]}, "not in the locked plan: ['T99']"),
                ({"targets": [], "scope": "targets"}, "scoped to targets but names none"),
                ({"scope": "paper"}, "paper-wide but names targets"),
                ({"dimension": "provenance"}, "which the review does not mark CONCERN"),
                ({"evidence": ["comparisons/absent.csv"]}, "is not a file in the attempt"),
                ({"evidence": ["../../etc/passwd"]}, "is not a file in the attempt"),
                ({"evidence": []}, "cites no evidence")):
            issue = self.issues(review_payload(review_concern("C1", **fields)))[
                "review-concern:C1"]
            self.assertEqual(issue["scope"], "paper", fields)
            self.assertIn(defect, issue["message"], fields)

    def test_a_repeated_id_does_not_hide_a_concern(self):
        found = self.issues(review_payload(review_concern("C1"), review_concern("C1", ("T03",))))
        self.assertEqual(found["review-concern:C1"]["targets"], ["T02"])
        self.assertEqual(found["review-concern:C1#2"]["scope"], "paper")
        self.assertIn("used by an earlier concern", found["review-concern:C1#2"]["message"])

    def test_missing_concerns_are_paper_wide_flags(self):
        uncovered = self.issues(review_payload(
            review_concern("C1"), concern_dims=("methodological_soundness",
                                                "confirmation_bias")))
        self.assertEqual(uncovered["review-defect:uncovered:confirmation_bias"]["scope"],
                         "paper")
        no_list = review_payload()
        del no_list["concerns"]
        self.assertIn("review-defect:no-concerns", self.issues(no_list))
        # A v1.3 review's prose findings keep the single verdict flag.
        legacy = review_payload(version="v1.3")
        del legacy["concerns"]
        self.assertEqual(sorted(self.issues(legacy)), ["review:qualified"])

    def test_scalar_collections_are_defects_not_crashes(self):
        """Astra's review, D-Astra-132-3: a scalar where a list belongs is a
        paper-wide defect, never a crash."""
        for field, defect in (("targets", "its targets are not a list"),
                              ("evidence", "its evidence is not a list")):
            concern = review_concern("C1")
            concern[field] = 1
            issue = self.issues(review_payload(concern))["review-concern:C1"]
            self.assertEqual(issue["scope"], "paper", field)
            self.assertIn(defect, issue["message"], field)
        for dimension in ([], {}):
            odd = review_concern("C1", dimension=dimension)
            issue = self.issues(review_payload(odd))["review-concern:C1"]
            self.assertEqual(issue["scope"], "paper", dimension)
            self.assertIn("breaks the concern schema at dimension", issue["message"])
        lacking = review_concern("C1")
        del lacking["summary"]
        self.assertIn("it lacks summary",
                      self.issues(review_payload(lacking))["review-concern:C1"]["message"])
        found = self.issues({"status": "ESCALATE", "escalations": 1}, role="executor")
        self.assertEqual(found["escalation:executor:malformed"]["scope"], "paper")
        found = self.issues({"status": "ESCALATE", "escalations": ["T03 is off"]},
                            role="executor")
        self.assertIn("escalation:executor:item-0", found)
        # A dimension that is not an object marks nothing CONCERN, so the
        # concern under it is malformed, and nothing crashes.
        odd = review_payload(review_concern("C1"))
        odd["dimensions"] = {"methodological_soundness": "CONCERN"}
        self.assertIn("which the review does not mark CONCERN",
                      self.issues(odd)["review-concern:C1"]["message"])

    def test_an_escalation_on_an_unknown_target_is_paper_wide(self):
        found = self.issues({"status": "ESCALATE", "escalations": [
            {"kind": "PAPER_ERROR", "target_id": "T99", "detail": "d"},
            {"kind": "OTHER", "target_id": "T03", "detail": "d"}]}, role="executor")
        self.assertEqual(found["escalation:executor:PAPER_ERROR:T99"]["scope"], "paper")
        self.assertEqual(found["escalation:executor:OTHER:T03"]["targets"], ["T03"])

    def test_an_absolute_evidence_path_binds_the_same_file(self):
        relative = self.issues(review_payload(review_concern("C1")))["review-concern:C1"]
        absolute = self.issues(review_payload(review_concern(
            "C1", evidence=[str(self.dir / "comparisons" / "t02.csv")])))["review-concern:C1"]
        self.assertEqual(absolute["scope"], "targets")
        self.assertEqual(absolute["files"]["comparisons/t02.csv"],
                         relative["files"]["comparisons/t02.csv"])

    def test_a_slip_leaves_the_role_clean(self):
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {"verification_targets": [
            {"target_id": t} for t in self.LOCKED]}}))
        doc = lane.attempt_run_audit(
            {"run_id": "t"}, "wf_x", self.dir,
            {"executor": (clean, {"status": "OK"}),
             "reviewer": (clean, review_payload(review_concern("C1", targets=["T99"])))})
        self.assertTrue(doc["roles"]["reviewer"]["clean"])
        self.assertIn("review-concern:C1", [i["id"] for i in doc["issues"]])


def condition(plan: str, script: str | None = "keep <- d[d$freq > 2, ]", same: str = "yes",
              file: str | None = "compare.R") -> dict:
    """One condition of a v1.5 method row."""
    return {"plan": plan, "file": None if script is None else file, "script": script, "same": same}


class RowConditionTests(unittest.TestCase):
    """The plan's conditions in each method row (reviewer v1.5; Shawn, 2026-12-29).

    In a trial the comparison looked up 291 pairs where the plan has the 32 of
    a frequency above 2. The reviewer had read both in full, and its row said
    that the method followed the plan.
    """

    METHOD = ("Run the authors' code unmodified. A read-only lookup of the S1 objects carrying "
              "both motifs of each frequency > 2 bigram (T04, S2), compared with the 130 "
              "\"boxed\" cells to 2 dp.")
    GOOD = [condition("Run the authors' code unmodified", "source('S2.R')", file="run.R"),
            condition("each frequency > 2 bigram"),
            condition("compared with the 130 \"boxed\" cells to 2 dp", "round(x, 2) == boxed")]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / "paper-a" / "reproduction" / "attempt-01"
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {"verification_targets": [
            {"target_id": "T01", "comparison_method": self.METHOD}]}}))
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,2\n")
        write(self.dir / "run.R", "source('S2.R')\n")
        write(self.dir / "compare.R", "d <- read.csv(\"t.csv\")\nkeep <- d[d$freq > 2,\n     ]\n"
              "ok <- round(x, 2) == boxed\nmsg <- \"the \u2018boxed\u2019 cells\"\n")

    def issues(self, conditions, as_planned: str = "yes", version: str = "v1.5", **fields) -> dict:
        row = method_row("T01", as_planned, **fields)
        if conditions is not None:
            row["conditions"] = conditions
        return {r["id"]: r["message"] for r in lane.issue_records(lane.method_issues(
            review_payload(rows=[row], version=version), ["T01"], self.dir))}

    def test_a_list_that_holds_raises_nothing(self):
        self.assertEqual(self.issues(self.GOOD), {})
        for path in ("/review/attempt/compare.R", str(self.dir / "compare.R")):
            self.assertEqual(self.issues([
                self.GOOD[0], *({**c, "file": path} for c in self.GOOD[1:])]), {}, path)

    def test_a_method_of_two_sentences_is_more_than_one_condition(self):
        """The whole method beside any line held every number, and compared nothing."""
        for quote in (self.METHOD, "each frequency > 2 bigram"):
            self.assertIn("lists one condition for a comparison_method of 2 sentences",
                          self.issues([condition(quote)])["method-unassessed:T01"])
            # Said twice it is still one, and in a row that is no "yes" too.
            twice = [condition(quote), condition(quote, "round(x, 2) == boxed")]
            self.assertIn("lists one condition", self.issues(twice)["method-unassessed:T01"])
            twice[1]["plan"] = quote.replace("'", "’").replace(" ", "  ")
            self.assertIn("lists one condition", self.issues(
                twice, "unable_to_verify")["method-unverified:T01"])
        halves = [condition(part) for part in self.METHOD.split(". ")]
        self.assertEqual(self.issues(halves), {})
        one = {"as_planned": "yes", "conditions": [condition("Compare all 63 cells by value")]}
        self.assertEqual(lane.condition_defects(one, self.dir, "Compare all 63 cells by value"), [])

    def test_where_a_sentence_ends(self):
        """Two methods of the plans held so far were taken for one sentence (2026-12-31)."""
        for method, sentences in (
                ("Compare, read-only. (i) Look up S1. (ii) Look up the map. (iii) Plot", 4),
                ("Draw it (with the package they used). k is checked by hand", 2),
                ("Compare the cells. (The rest is by eye)", 2), ("Compare to 2. Then plot", 2),
                ("Compare the cells (all). Then plot", 2), ("Run 'a'. Then plot", 2),
                ("Run `a`. Then plot", 2), ('Run "a". Then plot', 2),
                ("The cells of Fig. 3b, i.e. all, and approx. (as before) ten", 1),
                ("Compare the 2.5 and v1.2 cells", 1)):
            self.assertEqual(len(lane.SENTENCE_RE.split(method)), sentences, method)

    def test_the_plan_does_not_show_what_was_done(self):
        """Every condition of a plan stands word for word in the plan."""
        write(self.dir / "superseded" / "compare.R", "keep <- d[d$freq > 2, ]\n")
        for name in (lane.PLAN_VIEW_FILE, lane.APPROVAL_FILE):
            write(self.dir / name, self.METHOD)
        quote = "both motifs of each frequency > 2 bigram"
        for name in (lane.PLAN_FILE, f"./{lane.PLAN_FILE}", f"/review/attempt/{lane.PLAN_FILE}",
                     lane.PLAN_VIEW_FILE, lane.APPROVAL_FILE):
            message = self.issues([*self.GOOD, condition(quote, quote, file=name)])[
                "method-unassessed:T01"]
            self.assertIn("cannot show that", message, name)
        self.assertIn("cannot show that", self.issues([*self.GOOD, condition(
            quote, file="superseded/compare.R")])["method-unassessed:T01"])

    def test_a_method_that_cannot_be_read_is_told(self):
        """Without it neither the quotations nor the numbers can be checked."""
        for plan in ('{"plan": {"verification_targets": []}}', "no JSON", json.dumps(
                {"plan": {"verification_targets": [
                    {"target_id": "T01", "comparison_method": " "}]}})):
            write(self.dir / lane.PLAN_FILE, plan)
            self.assertIn("comparison_method for it cannot be read",
                          self.issues(self.GOOD)["method-unassessed:T01"], plan)
            self.assertIn("comparison_method for it cannot be read", self.issues(
                self.GOOD, "no")["method-deviation:reviewer:T01"], plan)

    def test_a_target_with_no_row_is_told_through_the_review(self):
        found = {i["id"] for i in lane.issue_records(lane.review_issues(
            "reviewer", review_payload(review_concern("C1"), rows=[], version="v1.5"), [],
            self.dir, ["T01"]))}
        self.assertIn("method-unassessed:T01", found)

    def test_evidence_that_is_no_text_is_a_defect_and_no_crash(self):
        for version in ("v1.4", "v1.5"):
            self.assertIn("evidence", self.issues(self.GOOD, version=version, evidence=[
                {"path": "compare.R"}])["method-unassessed:T01"])
        self.assertIn("breaks the row schema", self.issues(
            [*self.GOOD, {**condition("frequency"), "file": 5}])["method-unassessed:T01"])

    def test_none_is_not_a_file_that_is_cited(self):
        gone = [condition("each frequency > 2 bigram", word, "no", file=word)
                for word in ("none", "`none`", None)]
        row = {**method_row("T01", "no"), "conditions": [*self.GOOD, *gone]}
        self.assertEqual(lane.cited_files(review_payload(rows=[row], version="v1.5")),
                         ["compare.R", "comparisons/t02.csv", "run.R"])

    def test_a_condition_that_is_passed_over_leaves_the_target_unassessed(self):
        """The trial's own fault: nothing in the script tells that a limit is gone."""
        found = self.issues([self.GOOD[0], condition("A read-only lookup of the S1 objects "
                                                     "carrying both motifs"), self.GOOD[2]])
        message = found.pop("method-unassessed:T01")
        self.assertEqual(found, {})
        self.assertIn("passes over 1 number(s)", message)
        self.assertIn("each frequency > 2 bigram", message)
        # Every place counts, not every value: the 2 of "2 dp" does not stand for this one. The
        # digits of T04 and S2 are names, and need no quotation.
        self.assertIn("passes over 2 number(s)", self.issues(
            [condition("each frequency > 2 bigram")])["method-unassessed:T01"])

    def test_a_condition_that_differs_makes_a_departure(self):
        gone = [*self.GOOD[:1], condition("each frequency > 2 bigram", None, "no"), self.GOOD[2]]
        self.assertIn("not every condition is the same",
                      self.issues(gone)["method-unassessed:T01"])
        self.assertEqual(list(self.issues(gone, "no")), ["method-deviation:reviewer:T01"])
        # The definition says to write `none`; the word is as good as an empty field.
        for word in ("none", "`none`", "None", "null", ""):
            for file in (None, word):
                written = [gone[0], {**gone[1], "script": word, "file": file}, gone[2]]
                self.assertNotIn("its list", self.issues(written, "no")[
                    "method-deviation:reviewer:T01"], (word, file))
        self.assertNotIn("its list", self.issues(gone, "no")["method-deviation:reviewer:T01"])
        self.assertIn("neither the method nor the inputs are named", self.issues(
            gone, "no", aspects=["classification"])["method-deviation:reviewer:T01"])
        self.assertIn("could not verify", self.issues(
            gone, "unable_to_verify")["method-unverified:T01"])

    def test_each_quotation_must_be_in_its_source(self):
        for wrong, said in (
                (condition("each frequency > 3 bigram"), "is not in the plan's"),
                (condition("frequency", "keep <- d[d$freq > 3, ]"), "is not in compare.R"),
                (condition("frequency", file="gone.R"), "gone.R is not a file in the attempt"),
                (condition("frequency", file="../../../x"), "is not a file in the attempt"),
                (condition("frequency", "d <-"), "too short"),
                (condition("frequency", None), "no line is quoted for it"),
                ({**condition("frequency"), "file": None}, "a line without a file"),
                ({**condition("frequency", same="no"), "script": None}, "a file without a line"),
                (condition("frequency", None, "unable"), "not every condition is the same")):
            message = self.issues([*self.GOOD, wrong])["method-unassessed:T01"]
            self.assertIn(said, message)
            self.assertNotIn("passes over", message)

    def test_a_faulty_list_never_hides_a_departure(self):
        """The reviewer's finding stands, and its flag says what is wrong with the list."""
        found = self.issues([condition("frequency", "no such line")], "no")
        message = found.pop("method-deviation:reviewer:T01")
        self.assertEqual(found, {})
        self.assertIn("T01 compared another way", message)
        self.assertIn("is not in compare.R", message)
        self.assertIn("passes over 3 number(s)", message)

    def test_a_quotation_may_be_written_as_reviewers_write(self):
        method = lane.in_plain_signs(self.METHOD)
        spans = lambda quote: lane.quoted_spans(quote, method)  # noqa: E731
        for quote in ("each  frequency >\n2 bigram", "the 130 \\\"boxed\\\" cells",
                      "the 130 “boxed” cells", "Run the authors’ code", "both motifs ... 130",
                      "A read-only lookup … each frequency > 2"):
            self.assertTrue(spans(quote), quote)
        # Words left out at the start or the end, or marked in brackets.
        for quote in ("Run the authors' code ...", "... carrying both motifs", "…each frequency",
                      "both motifs [...] 130", "both motifs [ … ] 130", "to 2 dp....",
                      "code unmodi..."):
            self.assertTrue(spans(quote), quote)
        for quote in ("", " ", "...", "130 ... both motifs", "both motifs ... 131", "Frequency",
                      "both motifs .. 130", "A read-only ... 130 ... frequency"):
            self.assertEqual(spans(quote), [], quote)
        # In the plan the limit on what is left out does not hold.
        self.assertEqual(self.issues([
            condition("Run the authors' code ... to 2 dp"), *self.GOOD]), {})
        # What is left out is not covered.
        self.assertIn("passes over 1 number(s)", self.issues([
            condition("Run the authors' code ... each frequency"),
            condition("compared with the 130 ... to 2 dp")])["method-unassessed:T01"])

    def test_a_quotation_does_not_stop_inside_a_number(self):
        """The first half of 25 is not the 2 that the plan asks for."""
        for source, inside, whole in (
                ("d[d$freq > 25, ]", "d$freq > 2", "d$freq > 25"),
                ("d[d$freq > 2.5, ]", "d$freq > 2", "d$freq > 2.5"),
                ("d[d$freq > 1,224]", "d$freq > 1", "d$freq > 1,224"),
                ("d[d$p < 1e-5, ]", "d$p < 1", "d$p < 1e-5"),
                ("d[d$n < 1e5, ]", "d$n < 1", "d$n < 1e5"),
                ("d[d$n < 1E+5, ]", "d$n < 1", "d$n < 1E+5"),
                ("125 cells, by name", "25 cells", "125 cells"),
                ("0.25 of the cells", "25 of the", "0.25 of the"),
                ("1,224 of the cells", "224 of the", "1,224 of the")):
            for tail in ("", " ..."):
                self.assertEqual(lane.quoted_spans(inside + tail, source), [], source)
                self.assertTrue(lane.quoted_spans(whole + tail, source), source)
        # A list of numbers may be quoted from any of them, and a name to its last sign.
        for source, quote in (("x <- c(1,2,3)", "2,3)"), ("x <- c(1,2,3)", "x <- c(1"),
                              ("plot(fig5b)", "plot(fig5"), ("to 2. Then", "to 2"),
                              ("x <- c(1,2000)", "2000)"), ("x <- c(1,2000)", "x <- c(1"),
                              ("d <- read.csv(f)", "csv(f)"), ("plot(fig5b)", "plot(fig")):
            self.assertTrue(lane.quoted_spans(quote, source), quote)

    def test_two_lines_do_not_make_one(self):
        """``...`` leaves something out of a line: it does not join two that are far apart."""
        write(self.dir / "far.R", "keep <- d[d$freq > 25, ]\n" + "x <- 1\n" * 60
              + "other <- e[e$n > 2, ]\n")
        def said(line: str) -> str:
            return self.issues([*self.GOOD, condition("each frequency", line, file="far.R")]).get(
                "method-unassessed:T01", "")
        self.assertIn("is not in far.R", said("keep <- d[ ... e$n > 2, ]"))
        self.assertIn("is not in far.R", said("keep <- d[d$freq > 2 ... , ]"))
        self.assertIn("too short", said("k ... e ... d"))
        self.assertEqual(said("keep <- ... > 25, ]"), "")
        # A human is told of the limit where it may be the reason, and only there.
        self.assertIn("stand more than 200 characters apart", said("keep <- d[ ... e$n > 2, ]"))
        self.assertNotIn("apart", said("keep <- e[e$n > 2, ]"))
        # The nearest place is not always the first.
        self.assertEqual(said("x <- 1 ... other <- e"), "")

    def test_how_much_may_be_left_out(self):
        def found(quote: str, source: str) -> bool:
            return bool(lane.quoted_spans(quote, source, lane.LONGEST_GAP))
        for left_out, there in ((200, True), (201, False)):
            source = "keep" + "x" * left_out + "> 25, ] <- end" + "y" * 50
            for end in ("> 25", "> 25, ] <- end"):
                self.assertEqual(found(f"keep ... {end}", source), there, (left_out, end))
            self.assertFalse(found("keep ... > 2", source), left_out)  # the 2 of 25
        # Each gap has the limit, and each part comes after the one before it.
        chain = "first" + "x" * 150 + "second" + "x" * 150 + "third"
        self.assertTrue(found("first ... second ... third", chain))
        self.assertFalse(found("first ... third", chain))
        self.assertFalse(found("first ... third ... second", chain))
        # In a plan nothing is too far, and every place of one part is given.
        self.assertTrue(lane.quoted_spans("first ... third", chain))
        self.assertEqual(len(lane.quoted_spans("xx-1 ...", "xx-1, xx-1, xx-1")), 3)

    def test_a_large_file_is_searched_in_time(self):
        """A quotation with a wrong end took minutes in a real file of 672 kB (2026-12-31)."""
        source = '"BE1", 2.5, 6666666667 ' * 6_000
        began = time.monotonic()
        for quote in ('"B ... not in the file', '"B ... 666666666'):
            self.assertEqual(lane.quoted_spans(quote, source, lane.LONGEST_GAP), [])
        # It takes 0.04 seconds, and to the end of the file each time about eight.
        self.assertLess(time.monotonic() - began, 2)

    def test_a_bare_number_that_stands_twice_covers_neither(self):
        method = "Keep each frequency > 2, and compare the 130 cells to 2 dp"
        def missed(*quotes: str) -> list[str]:
            return lane.condition_defects({"as_planned": "yes", "conditions": [
                condition(q) for q in quotes]}, self.dir, method)
        self.assertIn("passes over 3 number(s)", missed("2")[0])
        self.assertIn("passes over 2 number(s)", missed("2", "130")[0])
        self.assertIn("passes over 2 number(s)", missed("2 ... 130 ... 2")[0])
        self.assertEqual(missed("frequency > 2", "130", "2 dp"), [])
        method = "Keep > 2 in A and > 2 in B"  # a sign beside it is no word
        self.assertIn("passes over 2 number(s)", missed("> 2")[0])
        self.assertEqual(missed("> 2 in A", "> 2 in B"), [])

    def test_a_number_may_begin_with_its_point(self):
        for method in ("Keep results with p < .05 only", "Print by '%.4f' only"):
            self.assertIn("passes over 1 number(s)", lane.condition_defects(
                {"as_planned": "yes", "conditions": [condition(method[:5])]}, self.dir, method)[0])
        self.assertEqual(lane.PLAN_NUMBER_RE.findall("T04 and S2.5, but .05, 0.05, and 1,224"),
                         [".05", "0.05", "1,224"])

    def said(self, conditions, **fields) -> str:
        """What the flag on a target left unassessed says, or nothing."""
        return self.issues(conditions, **fields).get("method-unassessed:T01", "")

    def test_a_number_hidden_behind_dots_is_passed_over(self):
        """The part left out is not covered by what stands on each side of it."""
        self.assertIn("passes over 1 number(s)", self.said([
            self.GOOD[0], condition("A read-only lookup ... compared with"),
            condition('the 130 "boxed" cells to 2 dp')]))

    def test_the_numbers_of_a_method(self):
        text = "cols 16-30, 31:289 (165/106/20), 4dp, k=3, above 0.9, 1,000, T04, S2, C12, v1.2"
        self.assertEqual(lane.PLAN_NUMBER_RE.findall(text), [
            "16", "30", "31", "289", "165", "106", "20", "4", "3", "0.9", "1,000"])
        # A quotation may begin at a number, and half of one is not the number.
        self.assertEqual(self.said([*self.GOOD[:2], condition('130 "boxed" cells to 2 dp')]), "")
        for halves in (("compared with the 13", '"boxed" cells to 2 dp'),
                       ("compared with the", '30 "boxed" cells to 2 dp')):
            self.assertIn("passes over", self.said([
                *self.GOOD[:2], *map(condition, halves)]), halves)

    def test_only_a_file_of_the_attempt_can_be_quoted(self):
        """A real file, with the very line in it, and in the wrong place."""
        write(self.dir.parent / "other.R", "keep <- d[d$freq > 2, ]\n")
        write(Path(self.tmp.name) / "corpus" / "paper-a" / "s.R", "keep <- d[d$freq > 2, ]\n")
        with mock.patch.dict(os.environ, CORPUS_ROOT=str(Path(self.tmp.name) / "corpus")):
            for file in ("../other.R", "$CORPUS_ROOT/paper-a/s.R", "comparisons"):
                self.assertIn("is not a file in the attempt", self.said(
                    [*self.GOOD, condition("frequency", file=file)]), file)
        # And a line is looked for in the file that it is said to be in.
        self.assertIn("is not in compare.R", self.said(
            [*self.GOOD, condition("frequency", "source('S2.R')", file="compare.R")]))

    def test_real_files_and_real_signs(self):
        """What a real review quoted: a script's dashes and letters, a line cut in the middle
        of a statement, a comment, and prose. An old script need not be UTF-8."""
        write(self.dir / "s.R", "n <- 1\nab<-1\n# T03 — Fig. 2, by Kjær\nkeep <- f(d,\n  2)\n"
              "none_left <- 0\n")
        write(self.dir / "report.md", "The map agrees by eye – every\nclass is there.\n")
        (self.dir / "latin.R").write_bytes("keep <- d[d$k == 'Ertebølle', ]\n".encode("latin-1"))
        for file, line in (("s.R", "n <- 1"), ("s.R", "none_left <- 0"),
                           ("s.R", "# T03 - Fig. 2, by Kjær"),
                           ("s.R", "# T03 — Fig. 2, by Kjær"), ("s.R", "keep <- f(d,"),
                           ("report.md", "agrees by eye - every class"),
                           ("latin.R", "keep <- d[d$k =="),
                           ("compare.R", "msg <- \"the 'boxed' cells\"")):
            self.assertEqual(self.said([*self.GOOD, condition("frequency", line, file=file)]),
                             "", line)
        for line in ("ab<-1", " <-   1  "):  # five characters
            self.assertIn("too short", self.said(
                [*self.GOOD, condition("frequency", line, file="s.R")]), line)

    def test_a_plan_may_hold_any_signs(self):
        for signs, plain in (("‘a’ “b”", "'a' \"b\""), ("16–30 — a\u2011b", "16-30 - a-b")):
            self.assertEqual(lane.in_plain_signs(signs), plain)
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {"verification_targets": [
            {"target_id": "T01", "comparison_method": "The authors’ code,\ncols 16–30"}]}}))
        self.assertEqual(self.said([condition("The authors’ code, cols 16–30")]), "")
        self.assertEqual(self.said([condition("The authors' code, cols 16-30")]), "")

    def test_what_is_wrong_with_the_list_of_any_other_row(self):
        differs, unable = (condition("each frequency > 2 bigram", None, same)
                           for same in ("no", "unable"))
        flag = "method-unverified:T01"
        self.assertNotIn("its list", self.issues(
            [self.GOOD[0], unable, self.GOOD[2]], "unable_to_verify")[flag])
        gone = [self.GOOD[0], differs, self.GOOD[2]]
        self.assertIn("a condition differs, but it says",
                      self.issues(gone, "unable_to_verify")[flag])
        flag = "method-deviation:reviewer:T01"
        self.assertNotIn("its list", self.issues(gone, "no", aspects=["inputs"])[flag])
        self.assertIn("neither the method", self.issues(gone, "no", aspects=["tolerance"])[flag])

    def test_every_later_reviewer_is_held_to_its_list(self):
        for version in ("v1.5", "v1.6", "v1.10", "v2.0"):
            self.assertIn("it lacks conditions", self.said(None, version=version), version)
        # And the registered ones are: their version is what switches the check on.
        registry = yaml.safe_load((REPO_ROOT / "manifest.yaml").read_text(encoding="utf-8"))
        for name in ("adversarial-reviewer", "adversarial-reviewer-boxed"):
            version = registry["agent_definitions"][name]["version"]
            self.assertGreaterEqual(lane.agent_version(
                {"receipts": {"agent_version": f"{name} v{version}"}}), lane.ROW_CONDITIONS_FROM)

    def test_the_schema_asks_for_each_part_of_a_condition(self):
        fields = lane.review_definition("condition")
        self.assertEqual(sorted(fields["required"]), ["file", "plan", "same", "script"])
        self.assertFalse(fields["additionalProperties"])
        self.assertEqual(fields["properties"], {
            "plan": {"type": "string", "minLength": 1}, "file": {"type": ["string", "null"]},
            "script": {"type": ["string", "null"]},
            "same": {"type": "string", "enum": ["yes", "no", "unable"]}})
        self.assertIn("conditions", lane.review_definition("method_row")["required"])

    def test_an_earlier_reviewer_is_read_as_before(self):
        self.assertEqual(self.issues(None, version="v1.4"), {})
        # Rulings hang on the fingerprint: this one is what the lane gave before v1.5.
        issue, = lane.issue_records(lane.method_issues(review_payload(
            rows=[method_row("T01", "no")], version="v1.4"), ["T01"], self.dir))
        self.assertEqual(issue["fingerprint"],
                         "c3ce65597559a3f80c185a314c46fcb19f4014d87170aff100afa2e7c627405f")
        self.assertIn("it lacks conditions", self.issues(None)["method-unassessed:T01"])
        self.assertIn("conditions", self.issues([])["method-unassessed:T01"])
        self.assertIn("conditions", self.issues([{"plan": "frequency"}])["method-unassessed:T01"])

    def test_a_changed_script_needs_a_new_ruling(self):
        def prints(folder: str) -> str:
            row = {**method_row("T01", "no"), "conditions": [
                {**c, "file": folder + c["file"]} for c in self.GOOD]}
            issue, = lane.issue_records(lane.method_issues(
                review_payload(rows=[row], version="v1.5"), ["T01"], self.dir))
            return issue["fingerprint"]
        folders = ("", "/review/attempt/")  # however the reviewer names it
        was = [prints(folder) for folder in folders]
        write(self.dir / "compare.R", (self.dir / "compare.R").read_text() + "# later\n")
        for folder, before in zip(folders, was):
            self.assertNotEqual(prints(folder), before, folder)

    def test_the_trials_own_case_on_the_real_plan(self):
        """T06 of attempt 03, as its reviewer would have had to write it."""
        attempt = (REPO_ROOT / "studies/open-science-compliance/outputs/herskind-riede-2024"
                   / "reproduction/attempt-03")
        method = lane.planned_methods(attempt)["T06"]
        script = "single_cls <- pairs$classes[pairs$single_class]"
        told = ["Run the authors' code unmodified.", "a read-only lookup of the Chronology values "
                "of S1 objects carrying both motifs", "flagging bigrams confined to a single "
                "chronology class, compared with the boxed cells"]
        row = {"as_planned": "yes", "aspects": [], "conditions": [
            condition(plan, script, file="compare-results.R") for plan in told]}
        said = lane.condition_defects(row, attempt, method)
        self.assertEqual(len(said), 1)
        self.assertIn("frequency > 2 bigram", said[0])
        row["conditions"].append(condition("each frequency > 2 bigram", script,
                                           file="compare-results.R"))
        self.assertEqual(lane.condition_defects(row, attempt, method), [])

    def test_every_real_plan_can_be_quoted_whole(self):
        found = 0
        for path in (REPO_ROOT / "studies/open-science-compliance/outputs").glob(
                f"*/reproduction/*/{lane.PLAN_FILE}"):
            for target, method in lane.planned_methods(path.parent).items():
                row = {"as_planned": "no", "aspects": ["method"], "conditions": [
                    condition(part, None, "no") for part in re.split(r"(?<=\.) ", method)] * 2}
                self.assertEqual(lane.condition_defects(row, None, method), [], target)
                found += 1
        self.assertGreater(found, 80)

    def test_both_definitions_say_it_in_the_approved_words(self):
        told = (
            "`conditions`: the list described below, one entry for each condition: `plan` (its "
            "quotation), `file` and `script` (a file in the attempt, and the quotation from it; "
            "both `null` for `none`), and `same`: `yes`, `no`, or `unable` when the artefacts "
            "cannot show it;",
            "Where the plan asks for what no comparison script does, such as the run itself or a "
            "comparison by eye, quote the line of the run script, the log, or the report that "
            "shows it was done. Copy quotations rather than retyping them; `...` may stand for "
            "words left out. The lane checks that each is in its file, and that no number in "
            "`comparison_method` was passed over.")
        approved = (
            "For every target, before you judge its row, list each condition in the "
            "plan's `comparison_method`: every threshold, subset, filter, named input, "
            "and rule of comparison. Quote it in the plan's own words. Beside it, quote "
            "the line of the comparison script that carries it out, or write `none`. A "
            "condition with `none`, or whose line does something wider, narrower, or "
            "different, is a departure: `as_planned` is `no`, with the aspect `method` or "
            "`inputs`, whatever the result, and whether or not anyone declared it.")
        for name in ("adversarial-reviewer", "adversarial-reviewer-boxed"):
            text = (REPO_ROOT / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8")
            for words in (approved, *told):
                self.assertIn(words, " ".join(text.split()), name)


class InferredRuleTests(unittest.TestCase):
    """A credit that rests on an inferred rule is put to a human, whatever the
    reviewer says (the reviewer pilot, 2026-12-31: herskind T17)."""

    SAYS = "Count the objects with two of the motifs. This rule is inferred from Table 3."

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def flags(self, outcome: str = "EXACT_MATCH", applied=(), **target) -> list[dict]:
        """The flags on a plan with one target, T01, and one that says nothing."""
        target = {"target_id": "T01", "comparison_method": self.SAYS, **target}
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {
            "rules_applied": applied, "verification_targets": [
                target, {"target_id": "T02", "comparison_method": "Compare by value"}]}}))
        write(self.dir / lane.COMPARISON_FILE, json.dumps({"targets": [
            {"target_id": t, "outcome": outcome} for t in ("T01", "T02")]}))
        return lane.issue_records(lane.inferred_rule_issues(self.dir))

    def test_a_credited_target_is_asked_about(self):
        for outcome in lane.REPRODUCED_OUTCOMES:
            flag, = self.flags(outcome)
            self.assertEqual((flag["id"], flag["kind"], flag["targets"]),
                             ("inferred-rule:T01", "flag", ["T01"]))
            self.assertIn("This rule is inferred from Table 3", flag["message"])
        for outcome in ("PAPER_ERROR", "MINOR_DISCREPANCY", "CANNOT_COMPARE"):
            self.assertEqual(self.flags(outcome), [], outcome)

    def test_wherever_the_plan_says_it(self):
        for said in ("We infer the cut-off", "INFERRED", "inferring it", "The text infers this"):
            self.assertTrue(self.flags(comparison_method="Compare", tolerance=said), said)
        for other in ("Bayesian inference", "inferential tests", "Compare by value", None, 3):
            self.assertEqual(self.flags(comparison_method=other), [], other)

    def test_what_the_plan_states_of_the_rule_is_quoted_and_never_settles_it(self):
        """Attempt 05 stated the condition, and wrongly (Shawn, 2026-10-21)."""
        def rule(credit: str, rule_id: str = "Q5", target: str = "T01", **more) -> list[dict]:
            return [{"rule_id": rule_id, "applications": [
                {"target_id": target, "credit": credit, "conditions": [
                    {"condition_id": "no-authors-code", "holds": "yes", "evidence": "none"},
                    {"condition_id": "inputs-from-authors-code", "holds": "yes",
                     "evidence": "read by PART 1"}], **more}]}]
        flag, = self.flags(applied=rule("creditable"))
        self.assertIn("of those inputs: yes, “read by PART 1”", flag["message"])
        # What the plan denies itself is never credited.
        for rule_id in ("Q5", "R2"):  # by any rule, as the gate reads it
            self.assertEqual(self.flags(applied=rule("not-creditable", rule_id)), [])
        nothing = "states nothing of those inputs"
        for applied in (rule("not-creditable", target="T02"), rule("creditable", "R1"), [], None,
                        "Q5", ["Q5"], [{"rule_id": "Q5"}], rule("creditable", conditions=3),
                        [{"rule_id": "Q5", "applications": ["T01"]}]):
            flag, = self.flags(applied=applied)
            self.assertIn(nothing, flag["message"], applied)
        prints = {self.flags(applied=a)[0]["fingerprint"] for a in ([], rule("creditable"))}
        self.assertEqual(len(prints), 2)

    def test_the_rules_own_condition_says_it_too(self):
        """Attempt 05 calls T14's rule inferred in its risks, and not in its entry: a fresh
        reader found that the first version of this check missed it."""
        def stated(holds: str) -> list[dict]:
            return [{"rule_id": "Q5", "applications": [
                {"target_id": "T01", "credit": "creditable", "conditions": [
                    {"condition_id": "printed-inputs", "holds": holds,
                     "evidence": "on the printed bars it gives 5"}]}]}]
        for holds in ("yes", "unknown", "no"):
            flag, = self.flags(comparison_method="A pre-stated reading", applied=stated(holds))
            self.assertIn("inferred (“on the printed bars it gives 5”)", flag["message"])
        self.assertEqual(self.flags(comparison_method="A lookup",
                                    applied=stated("not-applicable")), [])

    def test_it_is_asked_whatever_became_of_the_review(self):
        """In an execute run, with a review, an escalation, or no answer at all."""
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        self.flags()
        for review in (review_payload(), {"status": "ESCALATE"}, None):
            doc = lane.attempt_run_audit({"run_id": "t"}, "wf_x", self.dir, {
                "executor": (clean, {"status": "OK"}), "reviewer": (clean, review)})
            self.assertIn("inferred-rule:T01", [i["id"] for i in doc["issues"]], review)

    def test_a_malformed_comparison_asks_nothing(self):
        self.flags()
        for broken in ("[]", "null", '"x"', '{"targets": 3}', '{"targets": ["T01"]}',
                       '{"targets": [{"target_id": "T01", "outcome": ["EXACT_MATCH"]}]}'):
            write(self.dir / lane.COMPARISON_FILE, broken)
            self.assertEqual(lane.inferred_rule_issues(self.dir), [], broken)

    def test_a_ruling_lapses_with_the_plan_or_the_outcome(self):
        prints = {self.flags(*given, **more)[0]["fingerprint"] for given, more in (
            ((), {}), (("WITHIN_PRECISION",), {}), ((), {"tolerance": "exact"}))}
        self.assertEqual(len(prints), 3)

    def test_a_plan_that_cannot_be_read_asks_nothing(self):
        """The gate fails such an attempt, and the audit must not crash on it."""
        self.assertEqual(lane.inferred_rule_issues(self.dir), [])
        for plan in ("no JSON", "{}", '{"plan": 3}', '{"plan": {"verification_targets": ["T01"]}}'):
            write(self.dir / lane.PLAN_FILE, plan)
            self.assertEqual(lane.inferred_rule_issues(self.dir), [], plan)

    def test_the_plans_held_so_far(self):
        """What would be asked, were every target credited. T17 of attempt 04 and T15 of
        attempt 05 are the same inferred rule, and Shawn has refused both."""
        attempts = (REPO_ROOT / "studies" / "open-science-compliance" / "outputs"
                    / "herskind-riede-2024" / "reproduction")
        for attempt, ids in (("attempt-03", ["T12", "T20"]), ("attempt-04", ["T17"]),
                             ("attempt-05", ["T06", "T11", "T13", "T14", "T15"])):
            record = json.loads((attempts / attempt / lane.PLAN_FILE).read_text(encoding="utf-8"))
            write(self.dir / lane.PLAN_FILE, json.dumps(record))
            write(self.dir / lane.COMPARISON_FILE, json.dumps({"targets": [
                {"target_id": t["target_id"], "outcome": "EXACT_MATCH"}
                for t in record["plan"]["verification_targets"]]}))
            found = lane.inferred_rule_issues(self.dir)
            self.assertEqual([i.subject for i in found], ids, attempt)
        self.assertIn("inputs: yes, “Presence columns are read from `data` created by executing "
                      "the authors' PART 1.”", str(found[-1]))


class MethodRowTests(unittest.TestCase):
    """The reviewer's per-target method rows (gate 1.3.2, criterion 2).

    T01's record says as planned, T02's declares a departure, and T03's
    declares nothing, so each row is read against a different executor
    claim.
    """

    LOCKED = ["T01", "T02", "T03"]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,2\n")
        self.records({"T01": True, "T02": False, "T03": None})

    def tearDown(self):
        self.tmp.cleanup()

    def records(self, declared: dict[str, bool | None]) -> None:
        write(self.dir / "comparisons" / "comparison.json", json.dumps({"targets": [
            {"target_id": t, "outcome": "EXACT_MATCH",
             **({} if d is None else {"method_as_planned": d})} for t, d in declared.items()]}))

    def issues(self, rows: list[dict] | None, version: str = "v1.4") -> dict[str, dict]:
        payload = review_payload(rows=rows or [], version=version)
        if rows is None:
            del payload["method_assessment"]
        return {r["id"]: r for r in lane.issue_records(lane.method_issues(
            payload, self.LOCKED, self.dir))}

    def test_each_executor_claim_against_each_row(self):
        found = self.issues([method_row("T01", "no"), method_row("T02", "no"),
                             method_row("T03", "unable_to_verify")])
        self.assertEqual(sorted(found), ["method-deviation:reviewer:T01",
                                         "method-deviation:reviewer:T02",
                                         "method-unverified:T03"])
        self.assertIn("[undeclared: the executor recorded it as planned]",
                      found["method-deviation:reviewer:T01"]["message"])
        self.assertIn("[declared by the executor too]",
                      found["method-deviation:reviewer:T02"]["message"])
        self.assertEqual(found["method-deviation:reviewer:T01"]["targets"], ["T01"])
        self.assertIn("the executor made no declaration", found["method-unverified:T03"]["message"])

    def test_an_as_planned_claim_never_suppresses_the_reviewer(self):
        found = self.issues([method_row("T01", "unable_to_verify"), method_row("T02"),
                             method_row("T03")])
        self.assertIn("which does not settle it", found["method-unverified:T01"]["message"])
        # A "yes" against T02's declared departure is a disagreement to rule;
        # agreement on T03 raises nothing.
        self.assertEqual(sorted(found), ["method-disagreement:T02", "method-unverified:T01"])

    def test_missing_repeated_and_malformed_rows_leave_their_target_unassessed(self):
        found = self.issues([method_row("T01", "no", aspects=[]), method_row("T02"),
                             method_row("T02", "no")])
        self.assertEqual(sorted(found), ["method-unassessed:T01", "method-unassessed:T02",
                                         "method-unassessed:T03"])
        self.assertIn("names no aspect", found["method-unassessed:T01"]["message"])
        self.assertIn("2 method rows", found["method-unassessed:T02"]["message"])
        self.assertIn("no method row", found["method-unassessed:T03"]["message"])
        self.assertEqual(found["method-unassessed:T03"]["targets"], ["T03"])
        for fields, defect in (({"evidence": []}, "cites no evidence"),
                               ({"evidence": ["absent.R"]}, "is not a file"),
                               ({"departure": " "}, "says neither what departed"),
                               ({"aspects": ["mood"]}, "not among method"),
                               ({"outcome_affected": "maybe"}, "its outcome_affected")):
            found = self.issues([method_row("T01", "no", **fields), method_row("T02"),
                                 method_row("T03")])
            self.assertIn(defect, found["method-unassessed:T01"]["message"], fields)

    def test_a_contradictory_or_incomplete_row_leaves_its_target_unassessed(self):
        """Astra's review, D-Astra-132-2: a 'yes' that describes a departure,
        and a row missing its fields, raised nothing and was credited. Both
        now leave the target unassessed, the row kept in the fingerprint."""
        contradictory = method_row("T01", "yes", aspects=["inputs"], outcome_affected="yes",
                                   departure="reconstructed inputs replaced the authors' outputs")
        found = self.issues([contradictory, method_row("T02"), method_row("T03")])
        message = found["method-unassessed:T01"]["message"]
        for defect in ("names aspects that departed (inputs)", "describes a departure",
                       "says the outcome was affected"):
            self.assertIn(defect, message)
        self.assertEqual(found["method-unassessed:T01"]["files"]["row"],
                         lane.json_digest(contradictory))
        sparse = {"target_id": "T01", "as_planned": "yes", "outcome_affected": "no",
                  "after_published_value": "unknown"}
        found = self.issues([sparse, method_row("T02"), method_row("T03")])
        self.assertIn("it lacks aspects, departure, evidence",
                      found["method-unassessed:T01"]["message"])

    def test_each_shape_of_a_required_collection(self):
        """Astra's re-check (D-Astra-132-2 residual): presence is not validity.
        A null, a scalar, an object, or an absent key leaves the target
        unassessed; a valid empty list on a 'yes' row does not."""
        for value in (None, 1, {}, "absent"):
            for field in ("aspects", "evidence"):
                row = method_row("T01")
                if value == "absent":
                    del row[field]
                else:
                    row[field] = value
                found = self.issues([row, method_row("T02"), method_row("T03")])
                self.assertIn("method-unassessed:T01", found, (field, value))
        # Valid empty lists leave every target assessed; T02's declared
        # departure against a 'yes' is the fixture's expected disagreement.
        self.assertEqual(sorted(self.issues([method_row(t) for t in self.LOCKED])),
                         ["method-disagreement:T02"])

    def test_scalar_collections_in_a_row_are_defects_not_crashes(self):
        for field in ("aspects", "evidence"):
            found = self.issues([method_row("T01", "no", **{field: 1}), method_row("T02"),
                                 method_row("T03")])
            self.assertIn(f"its {field} are not a list" if field == "aspects"
                          else "its evidence is not a list",
                          found["method-unassessed:T01"]["message"], field)

    def test_a_row_for_an_unlocked_target_is_paper_wide(self):
        found = self.issues([method_row(t) for t in self.LOCKED] + [method_row("T99")])
        self.assertEqual(found["review-defect:method-row:T99"]["scope"], "paper")

    def test_a_review_without_rows(self):
        """v1.4 must give rows; on a gate 1.3.2 attempt, so must any reviewer,
        since the gate no longer raises the method-adherence obligation; a
        v1.3 review of a 1.3.1 attempt keeps that obligation instead."""
        self.assertIn("review-defect:no-method-assessment", self.issues(None))
        write(self.dir / lane.GATE_FILE, json.dumps({"gate_version": "1.3.1"}))
        self.assertEqual(self.issues(None, version="v1.3"), {})
        write(self.dir / lane.GATE_FILE, json.dumps({"gate_version": "1.3.2"}))
        self.assertIn("review-defect:no-method-assessment", self.issues(None, version="v1.3"))

    def test_a_changed_declaration_needs_a_new_ruling(self):
        rows = [method_row("T01", "no"), method_row("T02"), method_row("T03")]
        before = self.issues(rows)["method-deviation:reviewer:T01"]["fingerprint"]
        self.records({"T01": False, "T02": False, "T03": None})
        self.assertNotEqual(self.issues(rows)["method-deviation:reviewer:T01"]["fingerprint"],
                            before)


class AdjudicationTests(unittest.TestCase):
    """adjudicate and verify_adjudicated on a synthetic eligible attempt."""

    LOCKED = ("T01", "T02", "T03")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = root / "run-config.yaml"
        self.config.write_text(json.dumps({
            "run_id": "run-x", "attempt": 2, "effort": "medium",
            "output_root": str(root / "outputs"),
            "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
            "schemas": {name: str(REPO_ROOT / "reproduction-system" / "schemas" / file)
                        for name, file in (
                            ("plan", "reproduction-plan-output.json"),
                            ("execution", "reproduction-execution-output.json"),
                            ("review", "adversarial-review-output.json"),
                            ("comparison_record", "comparison-record.json"))},
            "blinding": {"forbidden_substrings": []},
            "papers": [{"slug": "paper-a"}]}), encoding="utf-8")
        self.dir = root / "outputs" / "paper-a" / "reproduction" / "attempt-02"
        self.rulings_file = root / "rulings.json"
        (self.dir / lane.RECORDS_DIR).mkdir(parents=True)
        self.build()

    def build(self, rules_applied: list[dict] | None = None,
              declared: dict[str, bool] | None = None) -> None:
        """The attempt, eligible but unruled, under a plan with ``rules_applied``,
        the comparison declaring ``method_as_planned`` as ``declared`` says."""
        write(self.dir / lane.PLAN_FILE, json.dumps({"plan": {
            "paper_slug": "paper-a",
            "verification_targets": [{"target_id": t} for t in self.LOCKED],
            **({"rules_applied": rules_applied} if rules_applied else {})}}))
        plan_sha = lane.sha256_file(self.dir / lane.PLAN_FILE)
        write(self.dir / "comparisons" / "comparison.json", json.dumps({
            "paper_slug": "paper-a", "plan_sha256": plan_sha, "verdict": "SUCCESSFUL",
            "targets": [{"target_id": t, "outcome": outcome,
                         **({"method_as_planned": (declared or {})[t]}
                            if t in (declared or {}) else {})}
                        for t, outcome in (("T01", "EXACT_MATCH"), ("T02", "EXACT_MATCH"),
                                           ("T03", "MINOR_DISCREPANCY"))]}))
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,2\n")
        issues = [semantics_obligation(),
                  lane.Issue.flag("method-deviation", "T01", "T01 departed", targets=("T01",),
                                  files={"record": "x"})]
        records = [i.record() for i in issues]
        write(self.dir / lane.GATE_FILE, json.dumps({
            "gate_version": lane.GATE_VERSION, "checked_at": "2026-10-18T00:00:00+00:00",
            "verdict": "pass", "plan_sha256": plan_sha, "flags": [str(issues[1])],
            "coverage": {"targets_enumerated": 3, "targets_reproduced": 2,
                         "coverage_fraction": 0.6667},
            "coverage_admitted": lane.admitted_coverage("pass", records, [], list(self.LOCKED),
                                                        ["T01", "T02"], {}),
            "code_integrity": {"runs": {"credited_runs": ["run-01"],
                                        "runs": {"run-01": {"state": "complete"}}}},
            "issues": records}))
        write(self.dir / lane.AUDIT_FILE, json.dumps({"contaminating": [], "issues": []}))
        self.execution = {"status": "ESCALATE", "paper_slug": "paper-a",
                          "verdict": "SUCCESSFUL", "escalations": [
                              {"kind": "OTHER", "target_id": "T03", "detail": "two cells"}]}
        self.audit(review_payload(review_concern("C1"), review_concern(
            "C2", (), evidence=[lane.PLAN_FILE])))

    def tearDown(self):
        self.tmp.cleanup()

    def audit(self, review: dict, reviewed: list[str] | None = None) -> None:
        """The run audit and persisted results for ``review``, as the post-run
        order leaves them; by default the attempt was reviewed as it stands."""
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        roles = {"executor": ({**clean, "agent_id": "e1"}, self.execution),
                 "reviewer": ({**clean, "agent_id": "r1"}, review)}
        write(self.dir / lane.RUN_AUDIT_FILE, json.dumps(lane.attempt_run_audit(
            lane.load_config(self.config), "wf_x", self.dir, roles,
            [lane.artefact_state(self.dir)] if reviewed is None else reviewed)))
        for name, agent_id, payload in ((lane.EXECUTION_FILE, "e1", self.execution),
                                        (lane.REVIEW_FILE, "r1", review)):
            write(self.dir / name, json.dumps({"record_version": "1.0", "run_id": "run-x",
                                               "workflow_run": "wf_x", "agent_id": agent_id,
                                               "admission": {"eligible": True},
                                               "payload": payload}))

    def rule(self, *entries: dict) -> None:
        self.rulings_file.write_text(json.dumps(list(entries)), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_rule_flags(argparse.Namespace(config=self.config, slug="paper-a",
                                                   approver="Shawn", rulings=self.rulings_file))

    def rule_all(self, **changes: dict) -> None:
        """Rule every issue admissible (or discharged), with ``changes`` by id."""
        issue_ids = lane.attempt_issues(self.dir, json.loads(
            (self.dir / lane.GATE_FILE).read_text()))
        entries = []
        for issue_id, issue in issue_ids.items():
            decision = "discharged" if issue["kind"] == "obligation" else "admissible"
            entries.append({"issue": issue_id, "decision": decision,
                            "note": f"checked ({issue_id})", **changes.get(issue_id, {})})
        self.rule(*entries)

    def adjudicated(self) -> dict:
        return lane.adjudicate(self.dir)

    def persist(self, review: dict) -> tuple[int, str]:
        """The real persist-results, on a workflow run of this attempt's two
        roles whose results are those the run audit cleared."""
        run = Path(self.tmp.name) / "wf_x"
        run.mkdir(exist_ok=True)
        prompts = {"e": f"  Paper: paper-a\n  Attempt directory: {self.dir}\n",
                   "r": "  Paper: paper-a\n  Review the attempt.\n"}
        for agent_id, agent_type, payload in (("e1", "e", self.execution), ("r1", "r", review)):
            lines = [{"message": {"role": "user", "content": prompts[agent_type]}},
                     {"message": {"role": "assistant", "content": [
                         {"type": "tool_use", "id": "s", "name": "StructuredOutput",
                          "input": payload}]}},
                     {"message": {"role": "user", "content": [
                         {"type": "tool_result", "tool_use_id": "s", "content": "accepted"}]}}]
            (run / f"agent-{agent_id}.jsonl").write_text(
                "\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
            (run / f"agent-{agent_id}.meta.json").write_text(
                json.dumps({"agentType": agent_type}), encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            status = lane.cmd_persist_results(argparse.Namespace(
                config=self.config, run_dir=run, force=True, record_unruled=False))
        return status, err.getvalue()

    def write_adjudicated(self, check: bool = False) -> int:
        """Run the adjudicate command (``--check`` when ``check``)."""
        with contextlib.redirect_stdout(io.StringIO()):
            return lane.cmd_adjudicate(argparse.Namespace(attempt_dir=self.dir, check=check))

    def credit(self, result: dict) -> dict[str, str]:
        return {row["target_id"]: row["credit"] for row in result["targets"]}

    def test_the_result_is_derived_per_target(self):
        self.rule_all(**{"review-concern:C1": {"decision": "excluded",
                                               "note": "C1 is right about T02"},
                         "escalation:executor:OTHER:T03": {
                             "classification": {"T03": "PAPER_ERROR"},
                             "note": "T03 differs in content, so PAPER_ERROR"}})
        result = self.adjudicated()
        self.assertEqual(self.credit(result), {"T01": "credited", "T02": "excluded",
                                               "T03": "not-reproduced"})
        self.assertEqual((result["coverage"]["targets_enumerated"],
                          result["coverage"]["targets_credited"]), (3, 1))
        t03 = result["targets"][2]
        self.assertEqual((t03["raw_outcome"], t03["ruled_outcome"]),
                         ("MINOR_DISCREPANCY", "PAPER_ERROR"))
        self.assertEqual(t03["classification_set_by"]["issue_id"],
                         "escalation:executor:OTHER:T03")
        self.assertIn("review-concern:C1 ruled excluded", result["targets"][1]["reasons"])
        self.assertEqual(result["verdict"]["ruled"], "SUCCESSFUL")
        self.assertIsNone(result["verdict"]["set_by"])
        self.assertEqual(result["history"]["raw_coverage"]["targets_reproduced"], 2)
        self.assertEqual(result["history"]["gate_coverage_admitted"]["targets_admitted"], 0)
        self.assertEqual({i["issue_id"] for i in result["paper_issues"]},
                         {"wrapper-semantics:wrappers", "review-concern:C2",
                          "review:qualified"})

    def test_several_concerns_on_one_target(self):
        self.audit(review_payload(review_concern("C1"), review_concern("C3")))
        self.rule_all(**{"review-concern:C3": {"decision": "excluded", "note": "T02 fails"}})
        self.assertEqual(self.credit(self.adjudicated())["T02"], "excluded")
        self.rule({"issue": "review-concern:C3", "decision": "admissible",
                   "note": "on reflection, T02 holds"})
        self.assertEqual(self.credit(self.adjudicated())["T02"], "credited")

    def test_one_concern_on_several_targets(self):
        self.audit(review_payload(review_concern("C1", ("T01", "T02"))))
        self.rule_all(**{"review-concern:C1": {"targets": {"T02": "excluded"},
                                               "note": "it holds for T02 only"}})
        result = self.adjudicated()
        self.assertEqual((self.credit(result)["T01"], self.credit(result)["T02"]),
                         ("credited", "excluded"))
        bearing = {i["issue_id"]: i["decision"] for i in result["targets"][1]["issues"]}
        self.assertEqual(bearing["review-concern:C1"], "excluded")

    def test_a_paper_wide_concern(self):
        self.rule_all(**{"review-concern:C2": {"decision": "excluded", "note": "all fall"}})
        self.assertEqual(self.adjudicated()["coverage"]["targets_credited"], 0)
        self.rule({"issue": "review-concern:C2", "decision": "admissible",
                   "targets": {"T01": "fail-and-uplift"}, "note": "only T01 rests on it"})
        result = self.adjudicated()
        self.assertEqual(self.credit(result), {"T01": "uplift", "T02": "credited",
                                               "T03": "not-reproduced"})
        self.assertEqual(result["coverage"]["uplift_targets"], ["T01"])

    def test_the_verdict_is_ruled_on_the_review_flag(self):
        self.rule_all(**{"review:qualified": {"verdict": "PARTIAL",
                                              "note": "the uncredited target matters"}})
        verdict = self.adjudicated()["verdict"]
        self.assertEqual((verdict["executor"], verdict["ruled"],
                          verdict["set_by"]["issue_id"]),
                         ("SUCCESSFUL", "PARTIAL", "review:qualified"))

    def test_a_target_planned_not_creditable_is_never_credited(self):
        """Criterion 3 (Shawn, 2026-10-18): the approved plan's exclusion
        holds whatever the outcome and whatever the rulings."""
        self.build(rules_applied=[{"rule_id": "Q5", "quotation": "q", "applications": [
            {"target_id": "T02", "conditions": [], "credit": "not-creditable"}]}])
        self.rule_all()
        result = self.adjudicated()
        self.assertEqual(self.credit(result)["T02"], "excluded")
        self.assertIn("not creditable under Q5 by the approved plan",
                      result["targets"][1]["reasons"])

    def test_the_verdict_ruling_is_bound_to_the_challenge(self):
        """Astra's review, D-Astra-132-1: a fresh review that stops supporting
        the verdict, challenges another, or argues otherwise needs a new
        ruling on the verdict flag; an unchanged one keeps it."""
        self.rule_all(**{"review:qualified": {"verdict": "SUCCESSFUL",
                                              "note": "the review supports the verdict"}})
        self.assertEqual(self.adjudicated()["verdict"]["ruled"], "SUCCESSFUL")
        original = json.loads((self.dir / lane.REVIEW_FILE).read_text())["payload"]
        self.audit(original)
        self.assertEqual(self.adjudicated()["verdict"]["set_by"]["issue_id"], "review:qualified")
        for change in ({"reviewer_supports_verdict": False}, {"executor_verdict": "PARTIAL"},
                       {"rationale": "SUCCESSFUL is not supported"}):
            changed = json.loads(json.dumps(original))
            changed["verdict_challenge"].update(change)
            self.audit(changed)
            with self.assertRaisesRegex(lane.LaneError, "review:qualified is unruled",
                                        msg=change):
                self.adjudicated()

    def test_a_null_row_is_unassessed_through_persistence(self):
        """Astra's re-check (D-Astra-132-2 residual), through the real
        commands: a 'yes' row with null aspects and evidence, against an
        executor's as-planned claim, blocks persistence until ruled, and
        the ruling decides T01's credit."""
        self.build(declared={"T01": True})
        rows = [method_row(t) for t in self.LOCKED]
        rows[0].update(aspects=None, evidence=None)
        review = review_payload(review_concern("C1"), review_concern(
            "C2", (), evidence=[lane.PLAN_FILE]), rows=rows)
        self.audit(review)
        status, err = self.persist(review)
        self.assertEqual(status, 1)
        self.assertIn("method-unassessed:T01", err)
        self.assertFalse(json.loads((self.dir / lane.REVIEW_FILE).read_text())[
            "admission"]["eligible"])
        with self.assertRaisesRegex(lane.LaneError, "persisted ineligible"):
            self.adjudicated()
        self.rule_all(**{"method-unassessed:T01": {"decision": "excluded",
                                                   "note": "T01's row was never completed"}})
        self.assertEqual(self.persist(review)[0], 0)
        self.assertEqual(self.credit(self.adjudicated())["T01"], "excluded")

    def test_a_malformed_dimensions_block_through_persistence(self):
        """Astra's re-check (D-Astra-132-3 residual): a dimension given as the
        scalar 'CONCERN' is a paper-wide defect in the audit, and the real
        persist-results records the uncomputable count instead of crashing."""
        review = review_payload(review_concern("C1"), review_concern(
            "C2", (), evidence=[lane.PLAN_FILE]))
        review["dimensions"]["methodological_soundness"] = "CONCERN"
        self.audit(review)
        issues = lane.attempt_issues(self.dir, lane.read_record(self.dir, lane.GATE_FILE))
        self.assertEqual(issues["review-defect:dimensions"]["scope"], "paper")
        self.assertEqual(issues["review-concern:C1"]["scope"], "paper")
        self.rule_all()
        self.assertEqual(self.persist(review)[0], 0)
        notes = json.loads((self.dir / lane.REVIEW_FILE).read_text())["orchestrator_notes"]
        self.assertIn("concern count cannot be computed", " | ".join(notes))
        self.assertEqual(self.adjudicated()["coverage"]["targets_credited"], 2)

    def test_a_contradictory_row_is_not_credited_silently(self):
        """D-Astra-132-2 through audit, admission, and adjudication, against an
        executor's as-planned claim: the target waits for a ruling, and the
        ruling, not the row, decides."""
        self.build(declared={"T01": True})
        rows = [method_row(t) for t in self.LOCKED]
        rows[0].update(aspects=["inputs"], outcome_affected="yes",
                       departure="reconstructed inputs replaced the authors' outputs")
        self.audit(review_payload(review_concern("C1"), review_concern(
            "C2", (), evidence=[lane.PLAN_FILE]), rows=rows))
        issues = lane.attempt_issues(self.dir, lane.read_record(self.dir, lane.GATE_FILE))
        self.assertIn("the executor recorded it as planned",
                      issues["method-unassessed:T01"]["message"])
        audit = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())
        bound = {"run_id": audit["run_id"], "workflow_run": audit["workflow_run"],
                 "roles": {role: {"agent_id": entry["agent_id"],
                                  "payload_sha256": entry["payload_sha256"]}
                           for role, entry in audit["roles"].items()}}
        self.assertIn("method-unassessed:T01",
                      " | ".join(lane.admission(self.dir, bound)["reasons"]))
        with self.assertRaisesRegex(lane.LaneError, "method-unassessed:T01 is unruled"):
            self.adjudicated()
        self.rule_all(**{"method-unassessed:T01": {"decision": "excluded",
                                                   "note": "T01's inputs were reconstructed"}})
        result = self.adjudicated()
        self.assertEqual(self.credit(result)["T01"], "excluded")

    def test_a_slip_costs_a_ruling_not_a_rerun(self):
        """Shawn, 2026-10-18: a concern naming an unknown target bears on the
        whole paper; ruled per target, the attempt is final with no re-run."""
        self.audit(review_payload(review_concern("C1", ("T99",)), review_concern("C2", ())))
        with self.assertRaisesRegex(lane.LaneError, "review-concern:C1 is unruled"):
            self.adjudicated()
        self.rule_all(**{"review-concern:C1": {"targets": {"T02": "excluded"},
                                               "note": "it meant T02, not T99"}})
        self.assertEqual(self.credit(self.adjudicated())["T02"], "excluded")

    def test_written_only_when_final(self):
        with self.assertRaisesRegex(lane.LaneError, "not final") as raised:
            lane.cmd_adjudicate(argparse.Namespace(attempt_dir=self.dir, check=False))
        self.assertIn("review-concern:C1 is unruled", str(raised.exception))
        self.assertFalse((self.dir / lane.ADJUDICATED_FILE).exists())
        with self.assertRaisesRegex(lane.LaneError, "no adjudicated result"):
            lane.verify_adjudicated(self.dir)

    def test_a_result_persisted_ineligible_needs_persisting_again(self):
        """Spec §6: only a fresh persist-results makes a record eligible, so
        adjudication cannot launder one persisted with --record-unruled."""
        self.rule_all()
        record = json.loads((self.dir / lane.EXECUTION_FILE).read_text())
        record["admission"] = {"eligible": False, "reasons": ["2 unruled issue(s)"]}
        write(self.dir / lane.EXECUTION_FILE, json.dumps(record))
        with self.assertRaisesRegex(lane.LaneError, "execution-report.json was persisted "
                                                    "ineligible"):
            self.adjudicated()

    def test_incomplete_dispositions_are_not_final(self):
        """Conflicting classifications, and a hand-edited ruling that would
        create credit, leave the result unwritten."""
        self.rule_all(**{"escalation:executor:OTHER:T03": {
                             "classification": {"T03": "PAPER_ERROR"}, "note": "T03 content"},
                         "review-concern:C2": {"classification": {"T03": "MAJOR_DISCREPANCY"},
                                               "note": "T03 is major"}})
        with self.assertRaisesRegex(lane.LaneError, "T03 has conflicting ruled classifications"):
            self.adjudicated()
        doc = json.loads((self.dir / lane.RULINGS_FILE).read_text())
        doc["rulings"] = [{**r, "classification": {"T03": "EXACT_MATCH"}}
                          if r["issue_id"] == "escalation:executor:OTHER:T03" else
                          {k: v for k, v in r.items() if k != "classification"}
                          for r in doc["rulings"]]
        write(self.dir / lane.RULINGS_FILE, json.dumps(doc))
        with self.assertRaisesRegex(lane.LaneError, "a ruling never creates credit"):
            self.adjudicated()

    def test_a_changed_ruling_makes_the_stored_result_stale(self):
        """The study reads through verify_adjudicated, which re-derives the
        record; writing the record leaves the reviewed state alone."""
        self.rule_all()
        state = lane.artefact_state(self.dir)
        self.assertEqual(self.write_adjudicated(), 0)
        self.assertEqual(lane.artefact_state(self.dir), state)
        self.assertEqual(lane.verify_adjudicated(self.dir)["coverage"]["targets_credited"], 2)
        self.assertEqual(self.write_adjudicated(check=True), 0)
        self.rule({"issue": "review-concern:C1", "decision": "excluded", "note": "T02 fails"})
        with self.assertRaisesRegex(lane.LaneError, "stale"):
            lane.verify_adjudicated(self.dir)
        self.write_adjudicated()
        self.assertEqual(lane.verify_adjudicated(self.dir)["coverage"]["excluded_targets"],
                         ["T02"])

    def test_changed_evidence_needs_a_new_review_and_a_new_ruling(self):
        self.rule_all()
        write(self.dir / "comparisons" / "t02.csv", "a,b\n1,3\n")
        with self.assertRaisesRegex(lane.LaneError, "has changed since the gate check"):
            self.adjudicated()
        # A fresh review of the changed attempt binds the concern to the new
        # file, so the old ruling on it no longer applies.
        self.audit(json.loads((self.dir / lane.REVIEW_FILE).read_text())["payload"])
        with self.assertRaisesRegex(lane.LaneError, "review-concern:C1 is unruled"):
            self.adjudicated()


ATTEMPT_04 = (REPO_ROOT / "studies" / "open-science-compliance" / "outputs"
              / "herskind-riede-2024" / "reproduction" / "attempt-04")


@unittest.skipUnless((ATTEMPT_04 / lane.GATE_FILE).is_file(),
                     "attempt 04's records are not in this checkout")
class PilotAdjudicationTests(unittest.TestCase):
    """Gate 1.3.2's acceptance fixture: attempt 04's real records, in a copy.

    Shawn's rulings of 2026-10-17 exclude T17 (ruling Q5, under amendment 3
    §7(d)) and record T03 as PAPER_ERROR, but only in their notes, so the
    lane admitted 14/18. Restated with target-scoped parts, the same
    records derive 13/18 with T17 alone excluded, all 18 in the
    denominator, and T03 shown as PAPER_ERROR, keeping the raw 14/18 and
    the pre-ruling 0/18 as history. The real attempt is never written.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.dir = root / "outputs" / "herskind-riede-2024" / "reproduction" / "attempt-04"
        shutil.copytree(ATTEMPT_04, self.dir)
        self.config = root / "run-config.yaml"
        self.config.write_text(json.dumps({
            "run_id": "gate-1-3-1-pilot-rerun-2026-10", "attempt": 4, "effort": "high",
            "output_root": str(root / "outputs"),
            "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
            "schemas": {"plan": "p", "execution": "e", "review": "r",
                        "comparison_record": "c"},
            "blinding": {"forbidden_substrings": []},
            "papers": [{"slug": "herskind-riede-2024"}]}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def as_ruled_on_2026_10_17(self) -> None:
        """The copy's rulings as they stood before the restatement: the
        2026-10-17 rulings, none with target-scoped parts."""
        path = self.dir / lane.RULINGS_FILE
        doc = json.loads(path.read_text())
        doc["rulings"] = [r for r in doc["rulings"]
                          if not any(k in r for k in ("targets", "classification", "verdict"))]
        write(path, json.dumps(doc))
        (self.dir / lane.ADJUDICATED_FILE).unlink(missing_ok=True)

    def restate_rulings(self) -> None:
        """The two rulings' target-scoped parts, as Shawn's notes state them."""
        rulings = Path(self.tmp.name) / "rulings.json"
        rulings.write_text(json.dumps([
            {"issue": "review:qualified", "decision": "admissible",
             "targets": {"T17": "excluded"}, "verdict": "SUCCESSFUL",
             "note": "Restates the 2026-10-17 ruling: T17 is not creditable under amendment 3 "
                     "s7(d) (ruling Q5), since its rule was applied to S1, not to outputs of "
                     "the authors' code; the verdict SUCCESSFUL stands."},
            {"issue": "escalation:executor:OTHER:T03", "decision": "admissible",
             "classification": {"T03": "PAPER_ERROR"},
             "note": "Restates the 2026-10-17 ruling: T03 is recorded as PAPER_ERROR, not "
                     "MINOR_DISCREPANCY; its two cells differ in content against S1."}]),
            encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_rule_flags(argparse.Namespace(config=self.config,
                                                   slug="herskind-riede-2024",
                                                   approver="fixture", rulings=rulings))

    def test_the_notes_alone_leave_the_lanes_14_of_18(self):
        self.as_ruled_on_2026_10_17()
        result = lane.adjudicate(self.dir)
        self.assertEqual(result["coverage"]["targets_credited"], 14)
        self.assertIn("T17", result["coverage"]["credited_targets"])
        self.assertEqual(result["targets"][2]["ruled_outcome"], "MINOR_DISCREPANCY")

    def test_the_ruled_result_is_13_of_18(self):
        self.as_ruled_on_2026_10_17()
        self.restate_rulings()
        result = lane.adjudicate(self.dir)
        coverage = result["coverage"]
        self.assertEqual((coverage["targets_enumerated"], coverage["targets_credited"],
                          coverage["excluded_targets"], coverage["uplift_targets"]),
                         (18, 13, ["T17"], []))
        self.assertEqual(coverage["not_reproduced_targets"], ["T01", "T03", "T04", "T05"])
        self.assertEqual(len(result["targets"]), 18)
        rows = {row["target_id"]: row for row in result["targets"]}
        self.assertEqual((rows["T03"]["raw_outcome"], rows["T03"]["ruled_outcome"],
                          rows["T03"]["classification_set_by"]["issue_id"]),
                         ("MINOR_DISCREPANCY", "PAPER_ERROR", "escalation:executor:OTHER:T03"))
        self.assertEqual((rows["T17"]["raw_outcome"], rows["T17"]["credit"]),
                         ("EXACT_MATCH", "excluded"))
        self.assertIn("review:qualified ruled excluded on T17", rows["T17"]["reasons"])
        self.assertEqual((result["verdict"]["ruled"], result["verdict"]["set_by"]["issue_id"]),
                         ("SUCCESSFUL", "review:qualified"))
        history = result["history"]
        self.assertEqual((history["raw_coverage"]["targets_reproduced"],
                          history["gate_coverage_admitted"]["targets_admitted"]), (14, 0))
        # Written, the record leaves the reviewed state alone and reads back.
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_adjudicate(argparse.Namespace(attempt_dir=self.dir, check=False))
        self.assertEqual(lane.verify_adjudicated(self.dir)["coverage"]["targets_credited"], 13)
        self.assertEqual(lane.artefact_state(self.dir), json.loads(
            (self.dir / lane.RUN_AUDIT_FILE).read_text())["reviewed_state_sha256"])

    # Criterion 2's fixture: the departures the v1.3 reviewer found in prose
    # (Shawn's ruling on method-adherence:targets, 2026-10-17), stated as
    # v1.4 rows against attempt 04's real comparison and declarations.
    DEPARTURES = {
        "T01": (["method", "tolerance"], "a numeric pixel comparison with an executor-chosen "
                "one-object threshold, where the plan says visual"),
        "T03": (["method", "classification"], "all 1,176 pairs checked, and a tolerance "
                "failure classified MINOR_DISCREPANCY"),
        "T04": (["method"], "positions compared by Spearman correlation"),
        "T12": (["inputs"], "the Bigrams.csv export instead of the Part 3 table"),
        "T13": (["inputs"], "the aid's quanteda calls instead of the captured token_freqs"),
    }

    def method_flags(self, **overrides: str) -> dict[str, dict]:
        locked = lane.locked_targets(self.dir)
        rows = []
        for target in locked:
            aspects, departure = self.DEPARTURES.get(target, ([], None))
            verdict = overrides.get(target, "no" if departure else "yes")
            rows.append({"target_id": target, "as_planned": verdict,
                         "aspects": aspects if verdict == "no" else [],
                         "departure": departure if verdict == "no" else None,
                         "outcome_affected": "no", "after_published_value": "unknown",
                         "evidence": ["comparisons/compare.py", lane.PLAN_FILE]
                         if verdict == "no" else []})
        payload = {"status": "OK", "receipts": {"agent_version": "adversarial-reviewer v1.4"},
                   "method_assessment": rows}
        return {r["id"]: r for r in lane.issue_records(
            lane.method_issues(payload, locked, self.dir))}

    def test_the_four_undeclared_departures_are_flagged(self):
        """Criterion 2's fixture: the executor recorded T01, T03, T04, and
        T12 as planned and declared T13. Each departure is its own flag on
        its target, the four marked undeclared, and nothing else is raised."""
        found = self.method_flags()
        self.assertEqual(sorted(found), [f"method-deviation:reviewer:{t}"
                                         for t in ("T01", "T03", "T04", "T12", "T13")])
        for target in ("T01", "T03", "T04", "T12"):
            issue = found[f"method-deviation:reviewer:{target}"]
            self.assertEqual(issue["targets"], [target])
            self.assertIn("[undeclared: the executor recorded it as planned]", issue["message"])
        self.assertIn("[declared by the executor too]",
                      found["method-deviation:reviewer:T13"]["message"])
        # Had the reviewer judged T13 as planned, the roles would disagree.
        self.assertIn("method-disagreement:T13", self.method_flags(T13="yes"))

    def test_a_v1_3_review_keeps_its_verdict_fingerprint(self):
        """D-Astra-132-1's fix binds the verdict challenge from reviewer v1.4
        only, so the fingerprint attempt 04's ruling binds to is unchanged."""
        payload = json.loads((self.dir / lane.REVIEW_FILE).read_text())["payload"]
        recorded = {i["id"]: i["fingerprint"] for i in json.loads(
            (self.dir / lane.RUN_AUDIT_FILE).read_text())["issues"]}
        recomputed = {i.issue_id: i.fingerprint() for i in lane.review_issues(
            "reviewer", payload, [], self.dir, lane.locked_targets(self.dir))}
        self.assertEqual(recomputed["review:qualified"], recorded["review:qualified"])

    def test_the_recorded_result_is_current(self):
        """Shawn approved the restated rulings (2026-10-18); the attempt's own
        adjudicated result, as committed, still derives from its records."""
        if not (ATTEMPT_04 / lane.ADJUDICATED_FILE).is_file():
            self.skipTest("attempt 04 has no adjudicated result in this checkout")
        stored = lane.verify_adjudicated(self.dir)
        self.assertEqual((stored["coverage"]["targets_credited"],
                          stored["coverage"]["excluded_targets"],
                          stored["verdict"]["ruled"]), (13, ["T17"], "SUCCESSFUL"))


# ---------------------------------------------------------------------------
# Gate 1.3.2, criterion 3: lodged rules quoted whole, application checked
# ---------------------------------------------------------------------------

LODGED_TEXT = (REPO_ROOT / "studies" / "open-science-compliance" / "prereg"
               / "osf-amendment-3.txt")


@unittest.skipUnless((ATTEMPT_04 / lane.PLAN_FILE).is_file(),
                     "attempt 04's plan is not in this checkout")
class LodgedRuleTests(unittest.TestCase):
    """Plans quote the lodged rules whole and state every condition per target.

    Attempt 04's approved plan is the negative fixture: its T17 cites ruling
    Q5 and states the consequence without the input condition. The same
    plan with Q5 quoted whole and applied passes; quoted whole but applied
    on the wrong branch, it fails.
    """

    def setUp(self):
        self.rules = lane.load_lodged_rules()
        self.record = json.loads((ATTEMPT_04 / lane.PLAN_FILE).read_text(encoding="utf-8"))

    def applied(self, t17_credit: str = "not-creditable", t17_inputs: str = "no",
                quotation: str | None = None) -> dict:
        """Attempt 04's plan with the rules its targets cite applied."""
        plan = json.loads(json.dumps(self.record["plan"]))
        plan["rules_applied"] = [
            {"rule_id": "Q5", "quotation": quotation or self.rules["Q5"]["text"],
             "applications": [{"target_id": "T17", "credit": t17_credit, "conditions": [
                 {"condition_id": "no-authors-code", "holds": "yes",
                  "evidence": "no authors' code counts the objects bearing the strings"},
                 {"condition_id": "printed-inputs", "holds": "unknown",
                  "evidence": "whether the inferred rule gives the printed 10 is known once run"},
                 {"condition_id": "inputs-from-authors-code", "holds": t17_inputs,
                  "evidence": "an S1 lookup: its inputs are the deposited data, not outputs "
                              "of executing the authors' code"},
                 {"condition_id": "reconstructed-inputs", "holds": "no",
                  "evidence": "S1 is the authors' deposited data"}]}]},
            {"rule_id": "R1", "quotation": self.rules["R1"]["text"],
             "applications": [{"target_id": t, "conditions": [], "credit": "creditable"}
                              for t in ("T01", "T03", "T04")]},
            {"rule_id": "R4", "quotation": self.rules["R4"]["text"],
             "applications": [{"target_id": t, "conditions": [], "credit": "creditable"}
                              for t in ("T14", "T15")]}]
        return plan

    def test_the_registry_quotes_its_sources_word_for_word(self):
        """The registry amends nothing: each text is in its source at the
        stated version, and each of the amendment's rules in the lodged text."""
        lodged = lane.normalised(LODGED_TEXT.read_text(encoding="utf-8")).replace('"', "")
        for rule_id, rule in self.rules.items():
            source = REPO_ROOT / rule["source"]
            text = lane.normalised(rule["text"])
            if source.suffix == ".yaml":
                config = yaml.safe_load(source.read_text(encoding="utf-8"))
                self.assertIn(text, [lane.normalised(r) for r in config["rulings"]], rule_id)
                self.assertEqual(config["config_version"], rule["source_version"], rule_id)
            else:
                body = source.read_text(encoding="utf-8")
                self.assertIn(text, lane.normalised(body), rule_id)
                self.assertIn(f"v{rule['source_version']}", body[:400], rule_id)
            if str(rule["lodged"]).startswith("OSF amendment 3"):
                self.assertIn(text.replace('"', ""), lodged, rule_id)

    def test_attempt_04s_plan_is_caught_where_it_paraphrased(self):
        problems = " | ".join(lane.rule_problems(self.record["plan"], self.rules))
        self.assertIn("T17 cites Q5, but the plan does not apply it", problems)
        for target, rule_id in (("T01", "R1"), ("T03", "R1"), ("T04", "R1"),
                                ("T14", "R4"), ("T15", "R4")):
            self.assertIn(f"{target} cites {rule_id}", problems)

    def test_an_r_version_is_not_a_ruling(self):
        """'R4.3.2' names R's version, not ruling R4; 'R4' and 'R4.' cite it."""
        plan = self.applied()
        target = plan["verification_targets"][1]
        for text, cited in (("built on R4.3.2", False), ("per R4", True),
                            ("as R4. says", True)):
            target["comparison_method"] = text
            problems = " | ".join(lane.rule_problems(plan, self.rules))
            self.assertEqual(f"{target['target_id']} cites R4" in problems, cited, text)

    def test_the_rule_quoted_whole_and_applied_passes(self):
        plan = self.applied()
        self.assertEqual(lane.rule_problems(plan, self.rules), [])
        self.assertEqual(lane.plan_exclusions(plan),
                         {"not creditable under Q5 by the approved plan": {"T17"}})

    def test_the_right_quotation_on_the_wrong_branch_fails(self):
        problems = lane.rule_problems(self.applied(t17_credit="creditable"), self.rules)
        self.assertEqual(problems, ["Q5 on T17: inputs-from-authors-code is 'no', so Q5 makes "
                                    "the target not creditable, but the plan marks it "
                                    "'creditable'"])
        # Shawn, 2026-10-19: the plan settles whether its own inputs are the
        # authors' outputs, so "unknown" cannot keep T17 creditable; "yes"
        # can, and whether it is true is the approver's check.
        self.assertEqual(lane.rule_problems(
            self.applied(t17_credit="creditable", t17_inputs="yes"), self.rules), [])

    def test_unknown_is_refused_where_the_plan_decides(self):
        """A side agent's route (2026-10-19): Q5's input condition left
        'unknown' would let a T17-style credit through. Where the run
        decides (Q5's printed values), 'unknown' stays allowed."""
        for credit in ("creditable", "not-creditable"):
            problems = lane.rule_problems(
                self.applied(t17_credit=credit, t17_inputs="unknown"), self.rules)
            self.assertEqual(problems, ["Q5 on T17: condition inputs-from-authors-code is "
                                        "settled at planning, so it cannot be 'unknown': say "
                                        "yes, no, or not-applicable from what the planned "
                                        "method uses"], credit)
        decided = {cid: c["decided_at"] for cid, c in self.rules["Q5"]["conditions"].items()}
        self.assertEqual(decided, {"no-authors-code": "plan", "printed-inputs": "execution",
                                   "inputs-from-authors-code": "plan",
                                   "reconstructed-inputs": "plan"})
        self.assertEqual(self.rules["R2"]["conditions"]["inputs-unobtainable"]["decided_at"],
                         "execution")

    def test_a_condition_without_decided_at_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = Path(tmp) / "rules.yaml"
            registry.write_text(yaml.safe_dump({"rules": {"Q9": {
                "text": "a rule", "conditions": {"c": {"clause": "a rule",
                                                       "not_creditable_when": "no"}}}}}))
            with self.assertRaisesRegex(lane.LaneError, "decided_at None"):
                lane.load_lodged_rules(registry)

    def test_scalar_collections_are_plan_errors(self):
        """Astra's review, D-Astra-132-3: no crash, a blocking problem."""
        plan = self.applied()
        plan["rules_applied"][1]["applications"] = 1
        plan["rules_applied"][0]["applications"][0]["conditions"] = 1
        problems = " | ".join(lane.rule_problems(plan, self.rules))
        self.assertIn("R1: its applications are not a list", problems)
        self.assertIn("Q5 on T17: its conditions are not a list", problems)
        self.assertIn("does not say whether no-authors-code", problems)
        view = lane.render_plan({"plan": plan, "run_id": "r", "workflow_run": "w",
                                 "agent_id": "a"})
        self.assertIn("### Q5", view)

    def test_a_malformed_plan_costs_only_its_own_paper(self):
        """Through the real persist-plans: one paper's malformed rules are a
        readable block; the other paper's plan and the triage are written."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schemas = REPO_ROOT / "reproduction-system" / "schemas"
            config = root / "run-config.yaml"
            config.write_text(json.dumps({
                "run_id": "r", "attempt": 5, "effort": "high", "output_root": str(root / "out"),
                "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
                "schemas": {"plan": str(schemas / "reproduction-plan-output.json"),
                            "execution": "e", "review": "r", "comparison_record": "c"},
                "blinding": {"forbidden_substrings": []},
                "papers": [{"slug": "herskind-riede-2024"}, {"slug": "paper-b"}]}))
            good = self.applied()
            bad = {**self.applied(), "paper_slug": "paper-b"}
            bad["rules_applied"][0]["applications"] = 1
            run = root / "wf_plan"
            run.mkdir()
            for agent_id, plan in (("g1", good), ("b1", bad)):
                prompt = (f"  Paper: {plan['paper_slug']}\n  Provenance: run r; launch commit "
                          f"{'a' * 40}; reasoning effort pinned: high.\n")
                lines = [{"message": {"role": "user", "content": prompt}},
                         {"message": {"role": "assistant", "content": [
                             {"type": "tool_use", "id": "s", "name": "StructuredOutput",
                              "input": plan}]}},
                         {"message": {"role": "user", "content": [
                             {"type": "tool_result", "tool_use_id": "s",
                              "content": "accepted"}]}}]
                (run / f"agent-{agent_id}.jsonl").write_text(
                    "\n".join(json.dumps(line) for line in lines) + "\n")
                (run / f"agent-{agent_id}.meta.json").write_text(json.dumps({"agentType": "p"}))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                status = lane.cmd_persist_plans(argparse.Namespace(config=config, run_dir=run,
                                                                   force=False))
            self.assertEqual(status, 1)
            self.assertIn("BLOCKED paper-b", err.getvalue())
            self.assertIn("Q5: its applications are not a list", err.getvalue())
            written = root / "out" / "herskind-riede-2024" / "reproduction" / "attempt-05"
            self.assertTrue((written / lane.PLAN_FILE).is_file())
            self.assertIn("## Lodged rules applied",
                          (written / lane.PLAN_VIEW_FILE).read_text())
            self.assertFalse((root / "out" / "paper-b").exists())
            self.assertTrue((root / "triage-wf_plan.md").is_file())

    def test_a_paraphrase_or_a_fragment_fails(self):
        whole = self.rules["Q5"]["text"]
        fragment = whole[:whole.index(", and it is credited only")] + "."
        for quotation in (self.record["plan"]["verification_targets"][16]["comparison_method"],
                          fragment):
            self.assertIn("Q5: the quotation is not the lodged rule word for word",
                          " | ".join(lane.rule_problems(self.applied(quotation=quotation),
                                                        self.rules)))

    def test_every_condition_is_stated_once_with_evidence(self):
        plan = self.applied()
        conditions = plan["rules_applied"][0]["applications"][0]["conditions"]
        conditions[2] = {"condition_id": "made-up", "holds": "maybe", "evidence": " "}
        plan["rules_applied"][1]["applications"].append(
            {"target_id": "T99", "conditions": [], "credit": "creditable"})
        plan["rules_applied"][2]["applications"].append(
            {"target_id": "T14", "conditions": [], "credit": "creditable"})
        plan["rules_applied"].append({"rule_id": "Q9", "quotation": "q", "applications": []})
        plan["rules_applied"].append(dict(plan["rules_applied"][2]))
        problems = " | ".join(lane.rule_problems(plan, self.rules))
        for expected in ("'made-up' is not one of Q5's conditions",
                         "does not say whether inputs-from-authors-code holds",
                         "R1 on T99: 'T99' is not one of the plan's targets",
                         "R4 on T14: applied more than once",
                         "'Q9', which is not a lodged rule",
                         "R4 is applied in more than one rules_applied entry"):
            self.assertIn(expected, problems)
        conditions[2] = {"condition_id": "inputs-from-authors-code", "holds": "maybe",
                         "evidence": " "}
        problems = " | ".join(lane.rule_problems(plan, self.rules))
        self.assertIn("holds 'maybe'", problems)
        self.assertIn("inputs-from-authors-code gives no evidence", problems)

    def test_a_malformed_plan_is_reported_not_crashed_on(self):
        """persist-plans checks a payload even when its schema fails."""
        plan = self.applied()
        plan["rules_applied"][0]["applications"][0]["conditions"].append("text")
        plan["rules_applied"][1]["applications"].append(None)
        plan["rules_applied"].append(["not", "an", "object"])
        problems = " | ".join(lane.rule_problems(plan, self.rules))
        for expected in ("Q5 on T17: a condition is not an object",
                         "R1: an application is not an object",
                         "a rules_applied entry is not an object"):
            self.assertIn(expected, problems)
        self.assertEqual(lane.plan_exclusions(plan),
                         {"not creditable under Q5 by the approved plan": {"T17"}})
        self.assertEqual(lane.rule_problems({"rules_applied": "Q5"}, self.rules),
                         ["rules_applied is not a list"])

    def test_approval_checks_the_rules_and_binds_the_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "run-config.yaml"
            config.write_text(json.dumps({
                "run_id": "r", "attempt": 4, "effort": "high", "output_root": str(root),
                "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
                "schemas": {"plan": "p", "execution": "e", "review": "r",
                            "comparison_record": "c"},
                "blinding": {"forbidden_substrings": []},
                "papers": [{"slug": "herskind-riede-2024"}]}), encoding="utf-8")
            target = root / "herskind-riede-2024" / "reproduction" / "attempt-04"
            write(target / lane.PLAN_FILE, json.dumps(self.record))
            approve = argparse.Namespace(config=config, slug="herskind-riede-2024",
                                         decision="approve", approver="Shawn", note="",
                                         force=False)
            with self.assertRaisesRegex(lane.LaneError, "T17 cites Q5"):
                lane.cmd_approve(approve)
            self.assertFalse((target / lane.APPROVAL_FILE).exists())
            write(target / lane.PLAN_FILE, json.dumps({**self.record, "plan": self.applied()}))
            with contextlib.redirect_stdout(io.StringIO()):
                lane.cmd_approve(approve)
            approval = json.loads((target / lane.APPROVAL_FILE).read_text())
            self.assertEqual(approval["lodged_rules_sha256"],
                             lane.sha256_file(REPO_ROOT / lane.LODGED_RULES_FILE))

    def test_a_configuration_cannot_reword_a_ruling(self):
        r1 = self.rules["R1"]["text"]
        given = {r["rule_id"]: r for r in lane.lodged_rules_args({"rulings": [r1]})}
        self.assertEqual([c["condition_id"] for c in given["Q5"]["conditions"]],
                         ["no-authors-code", "printed-inputs", "inputs-from-authors-code",
                          "reconstructed-inputs"])
        with self.assertRaisesRegex(lane.LaneError, "words ruling R1 differently"):
            lane.lodged_rules_args({"rulings": [r1.replace("read-only", "simple")]})
        with self.assertRaisesRegex(lane.LaneError, "'R9' is not in the lodged-rule registry"):
            lane.lodged_rules_args({"rulings": ["R9 Something new."]})

    def test_the_plan_view_sets_each_condition_beside_the_rule(self):
        view = lane.render_plan({"plan": self.applied(), "run_id": "r", "workflow_run": "w",
                                 "agent_id": "a"})
        self.assertIn("## Lodged rules applied", view)
        self.assertIn("| T17 | inputs-from-authors-code | no | an S1 lookup", view)
        self.assertIn("not-creditable", view)


# ---------------------------------------------------------------------------
# Gate 1.3.2, criterion 4: the planner pilot's labelled fixture (check 5)
# ---------------------------------------------------------------------------

PILOT_FIXTURE = REPO_ROOT / "tests" / "fixtures" / "planner-pilot-t15-approver-amendment.json"
PILOT = json.loads(PILOT_FIXTURE.read_text(encoding="utf-8"))


def pilot_plan(amend: bool = True, credit: str | None = None) -> dict:
    """The held planner-pilot plan record, with the fixture's amendment.

    Kept in step with ``test_reproduction_lane.pilot_plan`` (each test module
    here is self-contained). The source must be the plan Shawn held, and the
    planner's values as the fixture records them, so exactly one condition
    and one credit change; the record carries the fixture's label.

    Args:
        amend: False returns the plan as the planner wrote it.
        credit: overrides the amended credit (to test the wrong branch).
    """
    source = REPO_ROOT / PILOT["source_plan"]
    if lane.sha256_file(source) != PILOT["source_plan_sha256"]:
        raise AssertionError(f"{PILOT['source_plan']} is not the held plan")
    record = json.loads(source.read_text(encoding="utf-8"))
    if not amend:
        return record
    change = PILOT["amendment"]
    [application] = [a for entry in record["plan"]["rules_applied"]
                     if entry["rule_id"] == change["rule_id"]
                     for a in entry["applications"] if a["target_id"] == change["target_id"]]
    [condition] = [c for c in application["conditions"]
                   if c["condition_id"] == change["condition_id"]]
    if (condition["holds"], application["credit"]) != (change["holds"]["planner"],
                                                       change["credit"]["planner"]):
        raise AssertionError("the held plan does not state what the fixture amends")
    condition.update(holds=change["holds"]["approver"], evidence=change["evidence"])
    application["credit"] = credit or change["credit"]["approver"]
    record["fixture_label"] = PILOT["label"]
    return record


@unittest.skipUnless((REPO_ROOT / PILOT["source_plan"]).is_file(),
                     "the planner pilot's plan is not in this checkout")
class PlannerPilotFixtureTests(unittest.TestCase):
    """The gate 1.3.2 planner pilot's acceptance check 5, on route A.

    LABELLED FIXTURE, NOT PLANNER OUTPUT: the held attempt 05 plan with one
    approver amendment (``tests/fixtures/planner-pilot-t15-approver-amendment.json``):
    T15's Q5 ``inputs-from-authors-code`` set to ``no`` and its credit to
    ``not-creditable``, per Shawn's hold ruling of 2026-10-21. The planner
    wrote no not-creditable application, so this shows the mechanics on the
    real plan's shape, not that a planner writes one. Everything runs in a
    temporary copy; attempt 05 is never written. The gate end is in
    ``test_reproduction_lane.GateTests``
    (``test_the_planner_pilots_amended_t15_is_excluded_by_the_gate``).
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.slug = pilot_plan(amend=False)["plan"]["paper_slug"]
        self.config = root / "run-config.yaml"
        self.config.write_text(json.dumps({
            "run_id": "gate-1-3-2-planner-pilot-fixture", "attempt": 5, "effort": "high",
            "output_root": str(root / "outputs"),
            "agents": {"planner": "p", "executor": "e", "reviewer": "r"},
            "schemas": {"plan": "p", "execution": "e", "review": "r",
                        "comparison_record": "c"},
            "blinding": {"forbidden_substrings": []},
            "papers": [{"slug": self.slug}]}), encoding="utf-8")
        self.dir = root / "outputs" / self.slug / "reproduction" / "attempt-05"
        (self.dir / lane.RECORDS_DIR).mkdir(parents=True)
        self.rulings_file = root / "rulings.json"

    def tearDown(self):
        self.tmp.cleanup()

    def place(self, record: dict) -> None:
        write(self.dir / lane.PLAN_FILE, json.dumps(record))

    def approve(self) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return lane.cmd_approve(argparse.Namespace(
                config=self.config, slug=self.slug, decision="approve",
                approver="fixture", note="labelled fixture, not an approval", force=False))

    def test_the_held_plan_passes_every_mechanical_check(self):
        """The pilot's finding F1, stated mechanically: as the planner wrote
        it, T15's unsupported 'yes' agrees with its credit, so the rule
        checks pass, nothing is excluded, and approval would lock T15
        creditable. Only the approver's check of the evidence caught it."""
        record = pilot_plan(amend=False)
        self.assertEqual(lane.rule_problems(record["plan"], lane.load_lodged_rules()), [])
        self.assertEqual(lane.plan_exclusions(record["plan"]), {})
        self.place(record)
        self.assertEqual(self.approve(), 0)

    def test_the_ruled_condition_without_its_consequence_is_refused(self):
        """The wrong branch on the real plan: 'no' with T15 still creditable."""
        self.place(pilot_plan(credit="creditable"))
        with self.assertRaisesRegex(lane.LaneError, "Q5 on T15: inputs-from-authors-code is "
                                                    "'no', so Q5 makes the target not "
                                                    "creditable, but the plan marks it "
                                                    "'creditable'"):
            self.approve()
        self.assertFalse((self.dir / lane.APPROVAL_FILE).exists())

    def test_the_amended_plan_is_approved_and_bound_to_the_registry(self):
        """Approval's rule re-check, run on the real plan's shape."""
        record = pilot_plan()
        self.assertEqual(lane.plan_exclusions(record["plan"]),
                         {"not creditable under Q5 by the approved plan": {"T15"}})
        self.place(record)
        self.assertEqual(self.approve(), 0)
        approval = json.loads((self.dir / lane.APPROVAL_FILE).read_text())
        self.assertEqual(approval["lodged_rules_sha256"],
                         lane.sha256_file(REPO_ROOT / lane.LODGED_RULES_FILE))
        self.assertEqual(len(approval["locked_target_ids"]), 17)

    def reproduced_attempt(self, record: dict) -> list[str]:
        """The attempt under ``record`` with every locked target EXACT_MATCH
        (a synthetic outcome), eligible and unruled, as AdjudicationTests
        builds one. Returns the locked target ids."""
        self.place(record)
        locked = [t["target_id"] for t in record["plan"]["verification_targets"]]
        plan_sha = lane.sha256_file(self.dir / lane.PLAN_FILE)
        write(self.dir / "comparisons" / "comparison.json", json.dumps({
            "paper_slug": self.slug, "plan_sha256": plan_sha, "verdict": "SUCCESSFUL",
            "targets": [{"target_id": t, "outcome": "EXACT_MATCH"} for t in locked]}))
        records = [semantics_obligation().record()]
        write(self.dir / lane.GATE_FILE, json.dumps({
            "gate_version": lane.GATE_VERSION, "checked_at": "2026-10-21T00:00:00+00:00",
            "verdict": "pass", "plan_sha256": plan_sha, "flags": [],
            "coverage": {"targets_enumerated": len(locked),
                         "targets_reproduced": len(locked), "coverage_fraction": 1.0},
            "coverage_admitted": lane.admitted_coverage(
                "pass", records, [], locked, locked, lane.plan_exclusions(record["plan"])),
            "code_integrity": {"runs": {"credited_runs": ["run-01"],
                                        "runs": {"run-01": {"state": "complete"}}}},
            "issues": records}))
        write(self.dir / lane.AUDIT_FILE, json.dumps({"contaminating": [], "issues": []}))
        execution = {"status": "OK", "paper_slug": self.slug, "verdict": "SUCCESSFUL",
                     "escalations": []}
        review = review_payload(concern_dims=(), paper_slug=self.slug, overall="CONFIRMED",
                                rows=[method_row(t) for t in locked])
        clean = {"clean": True, "receipts": {"valid": True, "problems": []},
                 "blinding": {"contaminating": [], "warnings": []}, "writes_outside_scope": []}
        roles = {"executor": ({**clean, "agent_id": "e1"}, execution),
                 "reviewer": ({**clean, "agent_id": "r1"}, review)}
        write(self.dir / lane.RUN_AUDIT_FILE, json.dumps(lane.attempt_run_audit(
            lane.load_config(self.config), "wf_fixture", self.dir, roles,
            [lane.artefact_state(self.dir)])))
        for name, agent_id, payload in ((lane.EXECUTION_FILE, "e1", execution),
                                        (lane.REVIEW_FILE, "r1", review)):
            write(self.dir / name, json.dumps({"record_version": "1.0",
                                               "run_id": "gate-1-3-2-planner-pilot-fixture",
                                               "workflow_run": "wf_fixture",
                                               "agent_id": agent_id,
                                               "admission": {"eligible": True},
                                               "payload": payload}))
        issues = lane.attempt_issues(self.dir, json.loads(
            (self.dir / lane.GATE_FILE).read_text()))
        self.rulings_file.write_text(json.dumps([
            {"issue": issue_id, "decision": "discharged" if issue["kind"] == "obligation"
             else "admissible", "note": f"fixture: checked ({issue_id})"}
            for issue_id, issue in issues.items()]), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_rule_flags(argparse.Namespace(config=self.config, slug=self.slug,
                                                   approver="fixture",
                                                   rulings=self.rulings_file))
        return locked

    def test_adjudication_excludes_t15_against_a_reproduced_outcome(self):
        """All 17 targets reproduce, every issue is ruled admissible, and the
        derived result still credits 16 of 17: T15 is excluded by the plan,
        and all 17 stay in the denominator. Without the amendment the same
        records credit all 17, which is what holding the plan prevented."""
        locked = self.reproduced_attempt(pilot_plan())
        result = lane.adjudicate(self.dir)
        coverage = result["coverage"]
        self.assertEqual((coverage["targets_enumerated"], coverage["targets_credited"],
                          coverage["excluded_targets"]), (17, 16, ["T15"]))
        rows = {row["target_id"]: row for row in result["targets"]}
        self.assertEqual(len(rows), len(locked))
        self.assertEqual((rows["T15"]["raw_outcome"], rows["T15"]["credit"]),
                         ("EXACT_MATCH", "excluded"))
        self.assertIn("not creditable under Q5 by the approved plan", rows["T15"]["reasons"])
        self.assertEqual(result["verdict"]["ruled"], "SUCCESSFUL")
        self.reproduced_attempt(pilot_plan(amend=False))
        self.assertEqual(lane.adjudicate(self.dir)["coverage"]["targets_credited"], 17)


if __name__ == "__main__":
    unittest.main()
