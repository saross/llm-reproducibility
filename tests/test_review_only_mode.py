#!/usr/bin/env python3
"""Tests for the review-only mode (gate 1.3.2, criterion 4).

Design: ``wiki/planning/reproduction-gate-1-3-design.md``, "The review-only
mode as designed". A review-only run re-reviews an executed attempt with a
fresh reviewer and no executor. These tests pin, on a copy of attempt 04's
real records (the real attempt is never written):

1. The executor binding: the persisted executor result is carried only as
   the attempt's run audit cleared it, for the attempt as it stands; a
   changed comparison is refused (Shawn, 2026-10-13: corrections go into new
   attempts), at args-building and again at admission.
2. The staged copy: the reviewable state and the gate report, digest-equal
   to the attempt's, with the earlier review and the other post-review
   records withheld (Shawn, 2026-10-30).
3. The run audit (1.2): each role bound to its own run, the earlier audit
   kept as history, the reviewed state the review run's.
4. Persistence and adjudication across two workflow runs: the review of
   record replaced and kept as history, the new review's issues unruled
   until ruled, and the adjudicated result naming the review's run.
5. No inherited clearance: a second review-only run, and a review payload
   changed after its audit, are refused; two reviewer results in one run
   are refused as before.
6. The workflow script: its prompt lines match the lane's regexes, its
   checksum guard is the lane's, and, run under node with stub agents, it
   reviews only a staged copy.
7. Independence of the re-review (lane v1.9, Shawn 2026-10-31): the
   reviewer's gate report shows every issue unruled, exactly as attempt
   04's first reviewer was shown it, and the audit refuses a staged report
   that shows rulings; once a review-only audit replaces the review of
   record, every ruling made with the replaced review in hand lapses (the
   gate's, the transcript audit's, and the executor's issues alike), a
   re-audit of the same run keeps the new rulings, and the original attempt
   is unchanged. The gate's admitted coverage reads the same binding, so
   the review-only runbook audits before the authoritative gate: in that
   order the gate agrees with admission and the adjudicated history keeps
   the pre-ruling figure, and adjudicate refuses a gate report checked
   under another review of record (2026-11-01).
8. The reviews of 2026-12-22: the attempt's own gate report, and any
   withheld record that strayed into the copy, are blinded from the
   reviewer; anything added to the copy fails the audit, and the audit-run
   command says so and fails; a staged report must hold exactly the
   coverage computed without rulings, from the report that was read and the
   attempt's own plan; and rulings are bound to the review's content and to
   the gate report its reviewer was handed.

Run: ``venv/bin/python -m pytest tests/test_review_only_mode.py -q``
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.machinery
import importlib.metadata
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / "reproduction-system" / "workflows" / "reproduction-review.workflow.js"
ATTEMPT_04 = (REPO_ROOT / "studies" / "open-science-compliance" / "outputs"
              / "herskind-riede-2024" / "reproduction" / "attempt-04")
SLUG = "herskind-riede-2024"
# A second paper for runs of two: its attempt is another copy of attempt 04.
SECOND = "second-paper-2024"
ORIGINAL_RUN = "wf_4fd7a886-ada"
COMMIT = "c" * 40


def load_script(name: str, filename: str):
    """Import a hyphen-named script as a module (test_reconcile pattern)."""
    spec = importlib.util.spec_from_loader(
        name, importlib.machinery.SourceFileLoader(
            name, str(REPO_ROOT / "scripts" / filename)))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lane = load_script("reproduction_lane_review_only", "reproduction-lane.py")


BOX_REVIEW = "b" * 64
PINNED = yaml.safe_load((REPO_ROOT / "manifest.yaml").read_text(encoding="utf-8"))[
    "agent_definitions"]["adversarial-reviewer-boxed"]["model"]
# The class below puts stand-ins in the place of these.
REAL_EVIDENCE, REAL_LIST, REAL_STAGING = lane.boxed_evidence, lane.sealed_list, lane.stage_review


def boxed_reader(**changes) -> dict:
    """What ``boxed_evidence`` gives for a reviewer that read what it must."""
    read = [*lane.REQUIRED_READING, "paper/vor.pdf", "runtime/hook.R"]
    return {"review": BOX_REVIEW, "problems": [], "questions": [], "calls": 12, "stopped": 0,
            "read": read, "opened": read, "tools_offered": [], "models": [PINNED],
            "promised": {"paper/vor.pdf": "1" * 64, "attempt/reproduction-plan.json": "2" * 64},
            "given": {"the prompt": 1}, "records": {"the transcript": "e" * 64}, **changes}


def reviewer_record(agent_id: str, review_copy: str = "") -> dict:
    """A clean governed reviewer's agent audit, as ``audit_agent`` gives it,
    its prompt naming the staged copy it was handed."""
    return {"agent_id": agent_id, "agent_type": "adversarial-reviewer-boxed", "clean": True,
            "receipts": {"valid": True, "problems": []},
            "blinding": {"contaminating": [], "warnings": [], "noted": []},
            "writes_outside_scope": [], "launch_message": None,
            "boxed": boxed_reader(),
            "prompt_head": f"Paper: {SLUG}\nReview copy: {review_copy}\n",
            "provenance": {"run_id": "review-only-test", "launch_commit": COMMIT,
                           "effort": "high"}}


STAGING_KEYS = lane.STAGING_KEYS


def new_review(locked: list[str], summary: str = "T02's comparison rests on one cell") -> dict:
    """A QUALIFIED v1.5 review of the copy: one concern on T02, a method row
    for every locked target, each quoting the attempt's real plan and script."""
    methods = lane.planned_methods(ATTEMPT_04)
    return {"status": "OK", "paper_slug": SLUG, "overall": "QUALIFIED",
            "receipts": {"agent_version": "adversarial-reviewer-boxed v1.5"},
            "dimensions": {k: {"verdict": "CONCERN" if k == "quantitative_claims" else "PASS",
                               "findings": []} for k in lane.DIMENSION_KEYS},
            "verdict_challenge": {"executor_verdict": "SUCCESSFUL",
                                  "reviewer_supports_verdict": True, "rationale": "r"},
            "concerns": [{"concern_id": "C1", "dimension": "quantitative_claims",
                          "scope": "targets", "targets": ["T02"], "summary": summary,
                          "evidence": ["comparisons/comparison.json"]}],
            "method_assessment": [
                {"target_id": t, "conditions": [{
                    "plan": sentence, "file": "comparisons/compare.py", "script": "import csv",
                    "same": "yes"} for sentence in re.split(r"(?<=\.) ", methods[t])],
                 "as_planned": "yes", "aspects": [], "departure": None,
                 "outcome_affected": "no", "after_published_value": "no", "evidence": []}
                for t in locked]}


def run_node(script: str) -> subprocess.CompletedProcess:
    """Run a script under node, or skip the test where there is none."""
    if shutil.which("node") is None:
        raise unittest.SkipTest("node not installed")
    # Through stdin: real args, schemas included, outgrow one argument.
    return subprocess.run(["node", "-"], input=script, capture_output=True, text=True,
                          timeout=60)


def run_workflow(args: dict, staged: bool = True, box_review: str = "b" * 64,
                 said: str = "") -> dict:
    """Run the review workflow under node with stub agents; returns its
    result and the prompt each phase was given. ``said`` is anything the gate
    step reported, which must stop there."""
    told = [said] if said else []
    body = WORKFLOW.read_text(encoding="utf-8").replace("export const meta", "const meta")
    gate = {"slug": SLUG, "exit_code": 0, "verdict": "pass", "report_path": "r",
            "errors": told, "warnings": told, "flags": told, "detail": said, "staged": staged,
            "artefact_state_sha256": "s" * 64 if staged else "", "box_review": box_review}
    review = {"status": "OK", "overall": "QUALIFIED", "paper_slug": SLUG}
    out = run_node(f"""
const args = {json.dumps(args)};
const calls = [];
const log = () => {{}};
async function agent(prompt, opts) {{
  calls.push({{phase: opts.phase, agentType: opts.agentType, prompt, stallMs: opts.stallMs}});
  return opts.phase === 'Gate' ? {json.dumps(gate)} : {json.dumps(review)};
}}
async function pipeline(items, ...stages) {{
  return Promise.all(items.map(async item => {{
    let value = await stages[0](item);
    for (const stage of stages.slice(1)) value = await stage(value, item);
    return value;
  }}));
}}
(async () => {{
  const result = await (async () => {{ {body} }})();
  process.stdout.write(JSON.stringify({{result, calls}}));
}})().catch(e => {{ process.stderr.write(String(e)); process.exit(1); }});
""")
    if out.returncode != 0:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class BoxedAgent:
    """A boxed reviewer at work: real calls to the real server, run on its own
    as the reviewer's definition runs it, and kept in a transcript in Claude
    Code's own form."""

    model = PINNED

    def __init__(self, prompt: str, relayed: bool) -> None:
        said = [prompt]
        if relayed:  # the harness puts the user's request first, and indents the task
            said = ["[Workflow harness — user request] relayed:\n  Run the approved stage.",
                    "[Workflow harness — computed task] The computed task text follows:\n"
                    + textwrap.indent(prompt, "  ")]
        names = [f"mcp__review-box__{n}" for n in ("look", "more", "read", "run")]
        first = [{"role": "user", "content": s} for s in said]
        self.rows: list[dict] = [
            *({"type": "user", "message": m} for m in first),
            *({"type": "api-request-blob", "message": m} for m in first),
            {"type": "api-request-shape",
             "shape": {"tools": [{"name": n} for n in [*names, "StructuredOutput"]]}}]
        self.waiting, self.sent = first, 0
        self.review, self.count = re.search(r"Review identity: (\w+)", prompt)[1], 0
        root = str(Path(lane.BOX_ROOT).expanduser())
        self.server = subprocess.Popen(
            [sys.executable, "-I", str(REPO_ROOT / "scripts" / "review-box.py"), "serve",
             "--root", root], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def keep(self, name: str, given: dict, content: list | str, errored: bool = False) -> None:
        """Write one call and its result to the transcript."""
        self.count += 1
        request = {"type": "api-request", "id": f"r{self.count}", "tail": [
            hashlib.sha256(json.dumps(m, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest()
            for m in self.waiting]}
        if self.count > 1:
            request.update(base=f"r{self.count - 1}", keep=self.sent)
        self.sent += len(self.waiting)
        use = {"type": "tool_use", "id": f"t{self.count}", "name": name, "input": given}
        result = {"type": "tool_result", "tool_use_id": f"t{self.count}", "is_error": errored,
                  "content": content}
        self.waiting = [{"role": "assistant", "content": [use]},
                        {"role": "user", "content": [result]}]
        self.rows += [
            request,
            {"type": "assistant", "requestRef": request["id"], "message": {
                "role": "assistant", "id": f"m{self.count}", "model": self.model,
                "content": [use]}},
            {"type": "user", "message": {"role": "user", "content": [result]}}]

    def ask(self, tool: str, kept: bool = True, **given) -> str:
        """Ask the server; ``kept`` False leaves the call out of the transcript."""
        given = {"review": self.review, **given}
        self.server.stdin.write(json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": tool, "arguments": given}}) + "\n")
        self.server.stdin.flush()
        reply = json.loads(self.server.stdout.readline())["result"]
        if kept:
            self.keep(f"mcp__review-box__{tool}", given, [
                {"type": "image", "source": {"type": "base64", "data": part["data"]}}
                if part["type"] == "image" else part for part in reply["content"]],
                reply["isError"])
        return reply["content"][0]["text"]

    def read(self, path: str) -> None:
        """Read a file to its end."""
        said = self.ask("read", path=path)
        while not said.endswith("That is the end.]"):
            said = self.ask("read", path=path,
                            offset=int(re.search(r"offset (\d+)\.\]$", said)[1]))

    def look(self, path: str, *pages: int) -> None:
        """Look at whole pages of a PDF."""
        for page in pages:
            self.ask("look", path=path, page=page)

    def close(self) -> None:
        """Let the server stop, and clear its copies away."""
        self.server.stdin.close()
        self.server.wait(20)
        self.server.stdout.close()


@unittest.skipUnless((ATTEMPT_04 / lane.RUN_AUDIT_FILE).is_file(),
                     "attempt 04's records are not in this checkout")
class ReviewOnlyTests(unittest.TestCase):
    """The review-only mode on a labelled copy of attempt 04."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.dir = self.root / "outputs" / SLUG / "reproduction" / "attempt-04"
        shutil.copytree(ATTEMPT_04, self.dir)
        self.config_path = self.root / "run-config.yaml"
        self.config_path.write_text(json.dumps({
            "run_id": "review-only-test", "attempt": 4, "effort": "high", "mode": "review-only",
            "output_root": str(self.root / "outputs"),
            "agents": {"planner": "reproduction-planner", "executor": "reproduction-executor",
                       "reviewer": "adversarial-reviewer-boxed"},
            "schemas": {"plan": "reproduction-system/schemas/reproduction-plan-output.json",
                        "execution":
                            "reproduction-system/schemas/reproduction-execution-output.json",
                        "review": "reproduction-system/schemas/adversarial-review-output.json",
                        "comparison_record": "reproduction-system/schemas/comparison-record.json"},
            "blinding": {"forbidden_substrings": [], "cross_paper_slugs": []},
            "papers": [{"slug": SLUG,
                        "paper_pdf": str(self.root / "vor.pdf")}]}), encoding="utf-8")
        (self.root / "vor.pdf").write_bytes(b"%PDF-1.4 stand-in\n")
        self.config = lane.load_config(self.config_path)
        self.locked = lane.locked_targets(self.dir)
        # The transcripts made here hold no tool calls. What a boxed reviewer
        # was really given is tested in tests/test_review_box_audit.py, and
        # the whole path, without this stand-in, by ``boxed_review`` below.
        # So are the files sealed for it: here, whatever was staged last.
        self.sealed: dict[str, dict[str, str]] = {}

        def staging(target_dir: Path, review_dir: Path) -> dict:
            """Stage a copy, and take it to be what was sealed for the review."""
            result = REAL_STAGING(target_dir, review_dir)
            copied = lane.copy_inventory(review_dir).items()
            self.sealed[BOX_REVIEW] = {
                f"attempt/{rel}": digest for rel, digest in copied if digest != "folder"}
            self.sealed[BOX_REVIEW]["paper/vor.pdf"] = lane.sha256_file(self.root / "vor.pdf")
            return result

        for name, stand_in in (
                ("boxed_evidence", lambda *_: boxed_reader()), ("stage_review", staging),
                ("sealed_list", lambda review: self.sealed.get(review) or REAL_LIST(review))):
            patcher = mock.patch.object(lane, name, stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)

    def tearDown(self):
        self.tmp.cleanup()

    # -- helpers -------------------------------------------------------------

    def stage(self, run: str) -> dict:
        """Stage the reviewer's copy for one run, as its gate step does."""
        staged = lane.stage_review(self.dir, self.root / "scratch" / run / "review")
        return {**{key: staged[key] for key in STAGING_KEYS}, "box_review": BOX_REVIEW}

    def audit(self, run: str, payload: dict, agent_id: str = "rev-1",
              staged: dict | None = None) -> dict:
        """Write the copy's run audit for one review-only run, as audit-run
        does, from a staging record (staged afresh unless given)."""
        staged = staged or self.stage(run)
        return lane.write_attempt_run_audit(
            self.config, run, self.dir,
            {"reviewer": (reviewer_record(agent_id, staged["review_dir"]), payload)},
            [], [staged])

    def add_second_paper(self) -> Path:
        """Give the configuration a second paper; returns its attempt."""
        target = self.root / "outputs" / SECOND / "reproduction" / "attempt-04"
        shutil.copytree(self.dir, target)
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["papers"].append({**config["papers"][0], "slug": SECOND})
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        self.config = lane.load_config(self.config_path)
        return target

    def gate_step(self, path: Path, slug: str, output: str, errored: bool = False) -> None:
        """Write the transcript of one paper's gate step into a run directory:
        its stage-review call, and what the command printed."""
        call = {"type": "tool_use", "id": "g1", "name": "Bash", "input": {
            "command": "venv/bin/python scripts/reproduction-lane.py stage-review x --to y"}}
        entries = [{"message": {"role": "user", "content": f"Paper: {slug}\n"}},
                   {"message": {"role": "assistant", "content": [call]}},
                   {"message": {"role": "user", "content": [
                       {"type": "tool_result", "tool_use_id": "g1", "is_error": errored,
                        "content": output}]}}]
        path.mkdir(parents=True, exist_ok=True)
        (path / f"agent-gate-{slug}.meta.json").write_text(
            json.dumps({"agentType": "general-purpose"}), encoding="utf-8")
        (path / f"agent-gate-{slug}.jsonl").write_text(
            "\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")

    def run_dir(self, run: str, *results: tuple[str, dict | None], staged: dict | None = None,
                slug: str = SLUG) -> Path:
        """A workflow run directory holding one paper's reviewer results in
        its journal (None for an agent that died) and, given a staging
        record, the gate step that printed it. Call it again to add a paper."""
        path = self.root / "runs" / run
        path.mkdir(parents=True, exist_ok=True)
        prompt = (f"Adversarial review task (run review-only-test, attempt 4; review-only "
                  f"re-run).\nPaper: {slug}\nProvenance: run review-only-test; launch commit "
                  f"{COMMIT}; reasoning effort pinned: high.\n")
        if staged is not None:
            prompt += f"Review copy: {staged['review_dir']}\n"
            self.gate_step(path, slug, json.dumps(staged))
        journal = []
        for agent_id, payload in results:
            (path / f"agent-{agent_id}.meta.json").write_text(
                json.dumps({"agentType": "adversarial-reviewer-boxed"}), encoding="utf-8")
            (path / f"agent-{agent_id}.jsonl").write_text(json.dumps(
                {"message": {"role": "user", "content": prompt}}) + "\n", encoding="utf-8")
            journal.append(json.dumps({"type": "result", "agentId": agent_id,
                                       "result": payload}))
        with (path / "journal.jsonl").open("a", encoding="utf-8") as handle:
            handle.writelines(line + "\n" for line in journal)
        return path

    def audit_command(self, run_dir: Path) -> tuple[int, dict, str]:
        """Run the audit-run command: its exit status, its workflow report,
        and everything it printed or rendered. Only the reviewer's receipts
        are taken as valid, since no synthetic transcript can carry them."""
        real = lane.audit_agent

        def receipted(*args) -> dict:
            record = real(*args)
            return {**record, "receipts": {"valid": True, "problems": []},
                    "clean": not record["blinding"]["contaminating"]
                    and not record["writes_outside_scope"]}
        out, printed = self.root / f"audit-{run_dir.name}.json", io.StringIO()
        with mock.patch.object(lane, "audit_agent", receipted), \
                contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            status = lane.main(["audit-run", "--config", str(self.config_path),
                                "--run-dir", str(run_dir), "--out", str(out)])
        return (status, json.loads(out.read_text(encoding="utf-8")),
                printed.getvalue() + out.with_suffix(".md").read_text(encoding="utf-8"))

    def persist(self, run_dir: Path, force: bool = False) -> int:
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            return lane.cmd_persist_results(argparse.Namespace(
                config=self.config_path, run_dir=run_dir, force=force, record_unruled=False))

    def built_args(self) -> dict:
        """The args build-review-args writes for this configuration."""
        out = self.root / "built-args.json"
        with mock.patch.object(lane, "require_committed"), \
                mock.patch.object(lane, "resolve_launch_commit", return_value=COMMIT), \
                contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_build_review_args(argparse.Namespace(
                config=self.config_path, scratch_root=str(self.root / "scratch"), out=out))
        return json.loads(out.read_text(encoding="utf-8"))

    def blinding_of(self, agent_type: str, *reads: Path) -> dict:
        """The blinding block of audit-run's audit of one agent that Read
        each path given, with this run's prompt lines."""
        calls = [{"type": "tool_use", "id": f"r{n}", "name": "Read",
                  "input": {"file_path": str(path)}} for n, path in enumerate(reads)]
        entries = [{"message": {"role": "user", "content": f"Paper: {SLUG}\n"}},
                   {"message": {"role": "assistant", "content": calls}},
                   {"message": {"role": "user", "content": [
                       {"type": "tool_result", "tool_use_id": call["id"], "content": "{}"}
                       for call in calls]}}]
        reconcile = load_script("reconcile_run_review_only", "reconcile-run.py")
        return lane.audit_agent([json.dumps(e) for e in entries], agent_type, self.config,
                                {"agent_definitions": {}}, reconcile,
                                reconcile.load_gate_module(), None)["blinding"]

    def rule_unruled(self) -> list[str]:
        """Rule every unruled issue admissible (an obligation discharged);
        returns their ids."""
        report = json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))
        rulings = lane.load_rulings(self.dir)
        unruled = [i for i in lane.attempt_issues(self.dir, report).values()
                   if lane.ruling_for(i, rulings) is None]
        self.rule(unruled)
        return [i["id"] for i in unruled]

    def rule(self, issues: list[dict]) -> None:
        """Rule each issue admissible, an obligation discharged, through the
        rule-flags command."""
        entries = [{"issue": i["id"],
                    "decision": "discharged" if i["kind"] == "obligation" else "admissible",
                    "note": "fixture: the review-only test's ruling"} for i in issues]
        path = self.root / "rulings.json"
        path.write_text(json.dumps(entries), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_rule_flags(argparse.Namespace(config=self.config_path, slug=SLUG,
                                                   approver="fixture", rulings=path))

    def human_queue(self, relayed: list[str]) -> tuple[int, dict]:
        """The human-queue command, reconciled against the queue a workflow
        relayed: its exit status and the report it wrote."""
        result, out = self.root / "workflow-result.json", self.root / "queue.json"
        result.write_text(json.dumps({"human_queue": relayed}), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            status = lane.cmd_human_queue(argparse.Namespace(
                config=self.config_path, workflow_result=result, out=out))
        return status, json.loads(out.read_text(encoding="utf-8"))

    def binding_reasons(self, reasons: list[str]) -> list[str]:
        """Admission reasons other than unruled issues."""
        return [r for r in reasons if "unruled" not in r]

    def authoritative_gate(self) -> dict:
        """Run check-attempt on the copy with the executor's launch commit and
        write its report into the copy, as the runbook's authoritative gate
        does. Skips when that commit is not in this clone's history."""
        commit = json.loads((self.dir / lane.EXECUTION_FILE).read_text(
            encoding="utf-8"))["launch_commit"]
        known = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", commit],
                               capture_output=True, timeout=30)
        if known.returncode != 0:
            self.skipTest("the original run's launch commit is not in this clone's history")
        report = lane.check_attempt(
            self.dir, self.dir / lane.PLAN_FILE,
            lane.full_schema(lane.expand(lane.DEFAULT_COMPARISON_SCHEMA)),
            code_manifest_schema=lane.full_schema(lane.expand(lane.DEFAULT_CODE_MANIFEST_SCHEMA)),
            launch_commit=commit)
        lane.write_json(self.dir / lane.GATE_FILE, report)
        return report

    def unruled_gate_issues(self, report: dict) -> set[str]:
        """The gate report's issues admission counts as unruled now."""
        rulings = lane.load_rulings(self.dir)
        bound = lane.review_bound(report["issues"],
                                  lane.read_record(self.dir, lane.RUN_AUDIT_FILE))
        return {i["id"] for i in bound if lane.ruling_for(i, rulings) is None}

    # -- 1. the executor binding ---------------------------------------------

    def test_the_cleared_executor_is_carried(self):
        entry, payload, problems = lane.carried_executor(self.dir)
        execution = json.loads((self.dir / lane.EXECUTION_FILE).read_text(encoding="utf-8"))
        self.assertEqual(problems, [])
        self.assertTrue(entry["clean"])
        self.assertEqual((entry["workflow_run"], entry["agent_id"], entry["launch_commit"]),
                         (ORIGINAL_RUN, execution["agent_id"], execution["launch_commit"]))
        self.assertEqual(entry["cleared_state_sha256"], lane.artefact_state(self.dir))
        self.assertEqual(entry["carried_from"]["workflow_run"], ORIGINAL_RUN)
        self.assertEqual(lane.json_digest(payload), entry["payload_sha256"])

    def test_a_changed_comparison_is_refused(self):
        """The changed-comparison test: a new review cannot clear it."""
        path = self.dir / lane.COMPARISON_FILE
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["targets"][0]["outcome"] = "REPRODUCED"
        path.write_text(json.dumps(doc), encoding="utf-8")
        _, _, problems = lane.carried_executor(self.dir)
        self.assertTrue(any("corrections go into a new attempt" in p for p in problems))
        with mock.patch.object(lane, "require_committed"), \
                mock.patch.object(lane, "resolve_launch_commit", return_value=COMMIT), \
                self.assertRaisesRegex(lane.LaneError, "cannot be bound"):
            lane.cmd_build_review_args(argparse.Namespace(
                config=self.config_path, scratch_root=str(self.root / "scratch"), out=None))

    def test_a_comparison_changed_after_the_review_is_not_admitted(self):
        self.audit("wf_review-1", new_review(self.locked))
        path = self.dir / lane.COMPARISON_FILE
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        reasons = lane.run_audit_reasons(self.dir, {}, lane.load_rulings(self.dir), None)
        self.assertTrue(any("changed since the gate check" in r for r in reasons))

    def test_an_executor_the_audit_did_not_clear_is_refused(self):
        path = self.dir / lane.EXECUTION_FILE
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["payload"]["verdict"] = "PARTIAL"
        path.write_text(json.dumps(doc), encoding="utf-8")
        entry, _, problems = lane.carried_executor(self.dir)
        self.assertFalse(entry["clean"])
        self.assertTrue(any("did not clear this executor result" in p for p in problems))

    def test_the_args_bind_the_executor(self):
        out = self.root / "review-args.json"
        with mock.patch.object(lane, "require_committed"), \
                mock.patch.object(lane, "resolve_launch_commit", return_value=COMMIT), \
                contextlib.redirect_stdout(io.StringIO()):
            lane.cmd_build_review_args(argparse.Namespace(
                config=self.config_path, scratch_root=str(self.root / "scratch"), out=out))
        args = json.loads(out.read_text(encoding="utf-8"))
        paper = args["papers"][0]
        self.assertEqual(args["mode"], "review-only")
        self.assertNotIn("executor", args["agent_types"])
        self.assertEqual(paper["executor"]["workflow_run"], ORIGINAL_RUN)
        self.assertEqual(paper["review_dir"],
                         str(self.root / "scratch" / "review-only-test" / SLUG / "review"))
        self.assertEqual(len(paper["target_ids"]), 18)
        with self.assertRaisesRegex(lane.LaneError, "build-review-args"):
            lane.cmd_build_exec_args(argparse.Namespace(
                config=self.config_path, scratch_root=str(self.root / "scratch"), out=None))

    # -- 2. the staged copy --------------------------------------------------

    def test_the_review_copy_holds_the_reviewed_state_only(self):
        result = lane.stage_review(self.dir, self.root / "review")
        staged = self.root / "review"
        self.assertEqual(result["artefact_state_sha256"], lane.artefact_state(self.dir))
        self.assertEqual(lane.artefact_state(staged), lane.artefact_state(self.dir))
        self.assertTrue((staged / lane.GATE_FILE).is_file())
        self.assertTrue((staged / lane.COMPARISON_FILE).is_file())
        for name in (lane.REVIEW_FILE, lane.EXECUTION_FILE, lane.RULINGS_FILE,
                     lane.RUN_AUDIT_FILE, lane.ADJUDICATED_FILE, lane.AUDIT_FILE):
            self.assertFalse((staged / name).exists(), name)
            self.assertIn(name, result["withheld"])
        with self.assertRaisesRegex(lane.LaneError, "not empty"):
            lane.stage_review(self.dir, staged)
        with self.assertRaisesRegex(lane.LaneError, "inside the attempt"):
            lane.stage_review(self.dir, self.dir / "review")

    def test_the_attempts_withheld_records_are_blinded(self):
        """The reviewer is pointed at the copy; reading the attempt's own
        earlier review, or its history, is a blinded access, while the
        copy, and the attempt's reviewable files, are not."""
        blind = lane.Blinding(self.config, SLUG)
        review_dir = self.root / "scratch" / "review-only-test" / SLUG / "review"
        for path in (self.dir / lane.REVIEW_FILE, self.dir / lane.RULINGS_FILE,
                     self.dir / lane.ADJUDICATED_FILE,
                     self.dir / lane.SUPERSEDED_DIR / ORIGINAL_RUN / lane.REVIEW_FILE):
            self.assertIsNotNone(blind.hit(str(path)), path)
        for path in (review_dir / lane.GATE_FILE, review_dir / lane.COMPARISON_FILE,
                     self.dir / lane.COMPARISON_FILE):
            self.assertIsNone(blind.hit(str(path)), path)
        self.assertEqual(lane.blinding_args(self.config)["forbidden_substrings"],
                         lane.withheld_records(self.config))
        execute = {**self.config, "mode": "execute"}
        self.assertEqual(lane.withheld_records(execute), [])

    def test_the_attempts_own_gate_report_is_blinded_from_the_reviewer(self):
        """The full review's F2 (2026-12-22): the attempt's gate report holds
        the ruled figures that the staged copy leaves out, and the staged
        report names the attempt's folder. The prompt forbids the reviewer
        that file and the audit makes reading it a blinded access; the
        staged copy's report stays readable, and the mechanical gate step,
        whose prompt tells it to read the attempt's, stays clean."""
        source = self.dir / lane.GATE_FILE
        copy = self.root / "scratch" / "review-only-test" / SLUG / "review" / lane.GATE_FILE
        self.assertIn(f"{SLUG}/reproduction/attempt-04/{lane.GATE_FILE}",
                      lane.blinding_args(self.config)["forbidden_substrings"])
        found = self.blinding_of("adversarial-reviewer-boxed", copy, source)["contaminating"]
        self.assertEqual([c["path"] for c in found], [str(source)])
        gate_step = self.blinding_of("general-purpose", source)
        self.assertEqual((gate_step["contaminating"], gate_step["warnings"]), ([], []))
        # The gate step's licence is for that one file.
        found = self.blinding_of("general-purpose", self.dir / lane.RULINGS_FILE)
        self.assertEqual(len(found["contaminating"]), 1)

    def test_withheld_records_and_the_scan_work_together(self):
        """PR #14 with PR #15 (Astra's merge note): in review-only mode a
        reviewer's bare-name read of a withheld record after a cd into the
        attempt is a blinded access (scan 1.1's placement meets the automatic
        withholding); its directory form is too; the harness-file exemption
        still holds; and reads of the staged copy are clean."""
        config = {**self.config, "blinding": {
            "forbidden_substrings": [".claude/projects/"], "cross_paper_slugs": [],
            "exempt_regex": r"/tool-results/hook-[0-9a-f-]+-\d+-additionalContext\.txt$"}}
        blind = lane.Blinding(config, SLUG)

        def grade(command: str) -> str:
            hits = [g for f, g in lane.shell_name_grades(command, blind.hit) if blind.hit(f)]
            return "access" if lane.ACCESS in hits else "warning" if hits else "none"
        copy = self.root / "scratch" / "review-only-test" / SLUG / "review"
        delivery = "/home/u/.claude/projects/x/tool-results/hook-ab12-3-additionalContext.txt"
        self.assertEqual(grade(f"cd {self.dir} && cat {lane.REVIEW_FILE}"), "access")
        self.assertEqual(grade(f"cd {self.dir} && ls {lane.SUPERSEDED_DIR}"), "access")
        self.assertEqual(grade(f"cd {self.dir}; grep -rn concern {lane.RULINGS_FILE}"), "access")
        self.assertEqual(grade(f"cat {delivery}"), "none")
        self.assertEqual(grade(f"cd {copy} && cat {lane.GATE_FILE} comparisons/comparison.json"),
                         "none")
        self.assertEqual(grade(f"cd {self.dir} && cat {lane.COMPARISON_FILE}"), "none")

    # -- 3 and 4. the run audit, persistence, and adjudication -----------------

    def test_a_review_only_run_is_audited_persisted_and_adjudicated(self):
        """The review-only runbook end to end, in its order: audit (step 4),
        the authoritative gate (step 5), the human queue and a ruling on each
        issue it lists (step 6), one ordinary persistence (step 7), and
        adjudication (step 8). Run after the audit, the gate reads the new
        review's binding, so its admitted coverage agrees with admission
        (every issue unruled) and the adjudicated history keeps that
        pre-ruling figure (claude-obs 105: the claim is tested in the order
        it is run)."""
        payload = new_review(self.locked)
        doc = self.audit("wf_review-1", payload)
        report = self.authoritative_gate()
        gate_ids = {i["id"] for i in report["issues"]}
        self.assertEqual(report["review_binding"],
                         lane.replacing_review(lane.read_record(self.dir, lane.RUN_AUDIT_FILE)))
        self.assertIsNotNone(report["review_binding"])
        self.assertEqual(set(report["coverage_admitted"]["unruled_issues"]), gate_ids)
        self.assertEqual(self.unruled_gate_issues(report), gate_ids)
        self.assertEqual(report["coverage_admitted"]["targets_admitted"], 0)
        self.assertEqual(doc["run_audit_version"], "1.2")
        self.assertEqual(doc["missing_roles"], [])
        self.assertEqual(doc["roles"]["executor"]["workflow_run"], ORIGINAL_RUN)
        self.assertEqual(doc["roles"]["reviewer"]["workflow_run"], "wf_review-1")
        self.assertEqual(doc["roles"]["reviewer"]["launch_commit"], COMMIT)
        self.assertEqual(doc["launch_commit"], doc["roles"]["executor"]["launch_commit"])
        history = self.dir / lane.SUPERSEDED_DIR / ORIGINAL_RUN
        self.assertTrue((history / lane.RUN_AUDIT_FILE).is_file())
        # The executor's issues are derived again, with their fingerprints.
        self.assertTrue(any(i["id"].startswith("escalation:executor:")
                            for i in doc["issues"]))

        # v1.9: the queue lists every issue as unruled, to be ruled on the new
        # review: the gate's, the transcript audit's, and the executor's as
        # well as the review's own. The workflow relays the gate's flags.
        relayed = [f"{SLUG}: {flag}" for flag in report["flags"]] + [f"{SLUG}: review QUALIFIED"]
        status, queue = self.human_queue(relayed)
        self.assertEqual((status, queue["problems"], queue["lost_in_relay"]), (0, [], []))
        listed = {i["id"] for i in queue["issues"] if i["status"] == "unruled"}
        self.assertEqual(queue["unruled"], len(queue["issues"]))
        self.assertTrue(gate_ids <= listed)
        self.assertTrue({i["id"] for i in doc["issues"]} <= listed)
        self.assertTrue({i["id"] for i in lane.read_record(self.dir, lane.AUDIT_FILE)["issues"]}
                        <= listed)
        self.assertIn("review-concern:C1", listed)
        self.assertTrue(any(i.startswith("escalation:executor:") for i in listed))
        # Attempt 04's plan says that T17's rule was inferred. No review need raise it.
        self.assertIn("inferred-rule:T17", listed)
        # Rule what the queue lists, and nothing it does not.
        self.rule([i for i in queue["issues"] if i["status"] == "unruled"])
        self.assertEqual(self.human_queue(relayed)[1]["unruled"], 0)
        self.assertEqual(self.persist(self.run_dir("wf_review-1", ("rev-1", payload))), 0)
        review = json.loads((self.dir / lane.REVIEW_FILE).read_text(encoding="utf-8"))
        self.assertEqual(review["workflow_run"], "wf_review-1")
        self.assertEqual((review["admission"]["eligible"], review["admission"]["reasons"]),
                         (True, []))
        self.assertTrue((history / lane.REVIEW_FILE).is_file())
        self.assertTrue((history / lane.ADJUDICATED_FILE).is_file())
        self.assertFalse((self.dir / lane.ADJUDICATED_FILE).exists())
        result = lane.adjudicate(self.dir)
        self.assertEqual(result["workflow_run"], ORIGINAL_RUN)
        self.assertEqual(result["review_run"],
                         {"run_id": "review-only-test", "workflow_run": "wf_review-1"})
        self.assertEqual(result["coverage"]["targets_enumerated"], 18)
        # The history is the gate's pre-ruling figure under the new review.
        history = result["history"]["gate_coverage_admitted"]
        self.assertEqual((history["targets_admitted"], set(history["unruled_issues"])),
                         (0, gate_ids))

    def test_a_condition_passed_over_stops_the_attempt(self):
        """A fault like that of the trial, through the real commands: the
        reviewer quotes T16's method without "3 or more", and says that it was
        followed. Its target waits for a human, and the attempt with it."""
        for left_out, flags in ((False, set()), (True, {"method-unassessed:T16"})):
            payload = new_review(self.locked)
            row = next(r for r in payload["method_assessment"] if r["target_id"] == "T16")
            self.assertIn("(observed frequency of 3 or more)", row["conditions"][0]["plan"])
            if left_out:
                row["conditions"][0]["plan"] = "Pair PMI values among the five motifs"
            run = f"wf_left-out-{left_out}"
            run_dir = self.run_dir(run, ("rev-1", payload), staged=self.stage(run))
            self.assertEqual(self.audit_command(run_dir)[0], 0)
            issues = lane.read_record(self.dir, lane.RUN_AUDIT_FILE)["issues"]
            self.assertEqual({i["id"] for i in issues if i["id"].startswith("method-un")}, flags)
            # All but this flag are ruled. The attempt is admitted only without it.
            self.authoritative_gate()
            report = lane.read_record(self.dir, lane.GATE_FILE)
            self.rule([i for i in lane.attempt_issues(self.dir, report).values()
                       if i["id"] not in flags])
            with mock.patch.object(lane, "contract_schema", wraps=lane.contract_schema) as asked:
                self.assertEqual(self.persist(run_dir), 0)
            # Its answer is held to the schema of its launch, and not to today's.
            self.assertEqual({call.args[1:] for call in asked.call_args_list},
                             {("review", COMMIT)})
            review = lane.read_record(self.dir, lane.REVIEW_FILE)
            self.assertEqual(review["admission"]["eligible"], not left_out)

    def test_history_is_never_overwritten(self):
        path = self.dir / "record.json"
        path.write_text("{}", encoding="utf-8")
        moved = lane.supersede(self.dir, "record.json", "wf_x")
        self.assertEqual(moved, self.dir / lane.SUPERSEDED_DIR / "wf_x" / "record.json")
        path.write_text("{}", encoding="utf-8")
        lane.supersede(self.dir, "record.json", "wf_x")
        path.write_text('{"other": 1}', encoding="utf-8")
        with self.assertRaisesRegex(lane.LaneError, "different record"):
            lane.supersede(self.dir, "record.json", "wf_x")
        # History sits outside the reviewed state.
        path.unlink()
        self.assertEqual(lane.artefact_state(self.dir), lane.artefact_state(ATTEMPT_04))

    # -- 5. no inherited clearance -------------------------------------------

    def test_a_later_review_only_run_takes_the_clearance(self):
        payload = new_review(self.locked)
        self.audit("wf_review-1", payload)
        self.audit("wf_review-2", new_review(self.locked, "another reading"), "rev-2")
        self.assertTrue((self.dir / lane.SUPERSEDED_DIR / "wf_review-1"
                         / lane.RUN_AUDIT_FILE).is_file())
        self.persist(self.run_dir("wf_review-1", ("rev-1", payload)))
        review = json.loads((self.dir / lane.REVIEW_FILE).read_text(encoding="utf-8"))
        self.assertTrue(any("wf_review-2" in r for r in review["admission"]["reasons"]))

    def test_a_review_changed_after_its_audit_is_not_admitted(self):
        self.audit("wf_review-1", new_review(self.locked))
        self.persist(self.run_dir("wf_review-1", ("rev-1", new_review(self.locked, "edited"))))
        review = json.loads((self.dir / lane.REVIEW_FILE).read_text(encoding="utf-8"))
        self.assertTrue(any("payload digest differs" in r
                            for r in review["admission"]["reasons"]))

    def test_two_reviewer_results_in_one_run_are_refused(self):
        """The reviewer-retry test: a retried result is resolved by hand."""
        payload = new_review(self.locked)
        run = self.run_dir("wf_review-1", ("rev-1", payload), ("rev-2", payload))
        with self.assertRaisesRegex(lane.LaneError, "two adversarial-reviewer-boxed results"):
            self.persist(run)

    def test_an_adjudicated_attempt_can_be_gated_again(self):
        """Found while building the mode (2026-10-30): the input-tree check
        read adjudicated-result.json as an input added after the final run,
        so re-gating any adjudicated attempt failed. The re-gate keeps every
        issue's fingerprint, so rulings carry; gate 1.3.2 has retired only
        the paper-wide method-adherence obligation."""
        execution = json.loads((self.dir / lane.EXECUTION_FILE).read_text(encoding="utf-8"))
        commit = execution["launch_commit"]
        known = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", commit],
                               capture_output=True, timeout=30)
        if known.returncode != 0:
            self.skipTest("the original run's launch commit is not in this clone's history")
        old = json.loads((ATTEMPT_04 / lane.GATE_FILE).read_text(encoding="utf-8"))
        result = subprocess.run(
            [str(REPO_ROOT / "venv" / "bin" / "python"),
             str(REPO_ROOT / "scripts" / "reproduction-lane.py"), "check-attempt",
             str(self.dir), "--plan", str(self.dir / lane.PLAN_FILE),
             "--launch-commit", commit, "--out", "-"],
            capture_output=True, text=True, timeout=600, cwd=REPO_ROOT)
        report = json.loads(result.stdout)
        self.assertEqual((report["verdict"], report["errors"]), ("pass", []), result.stderr)
        fresh = {i["id"]: i["fingerprint"] for i in report["issues"]}
        before = {i["id"]: i["fingerprint"] for i in old["issues"]}
        self.assertEqual(set(before) - set(fresh), {"method-adherence:targets"})
        self.assertEqual({k: before[k] for k in fresh}, fresh)

    # -- Astra's review of PR #15 (2026-10-30) -------------------------------

    def test_a_later_review_cannot_relabel_the_executors_cleared_state(self):
        """F1: the executor was cleared for state A. A review audit that
        records state B, followed by the attempt becoming B, must not leave
        the executor cleared for B."""
        original = lane.artefact_state(self.dir)
        staged = self.stage("wf_review-1")
        path = self.dir / lane.COMPARISON_FILE
        body = path.read_bytes()
        self.audit("wf_review-1", new_review(self.locked),
                   staged={**staged, "artefact_state_sha256": "b" * 64})
        audit = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(audit["roles"]["executor"]["cleared_state_sha256"], original)
        path.write_bytes(body + b"\n")
        entry, _, problems = lane.carried_executor(self.dir)
        self.assertEqual(entry["cleared_state_sha256"], original)
        self.assertFalse(entry["clean"])
        self.assertTrue(any("corrections go into a new attempt" in p for p in problems))

    def test_a_fresh_reviewer_meets_no_earlier_rulings(self):
        """F2: identical review content from another run's reviewer is new
        to rule; a re-audit of the same run keeps its rulings. The run
        audit's records keep the executor's own fingerprints; as the
        attempt's issues are read (v1.9, Shawn 2026-10-31) none of the first
        review's rulings applies to the second, the executor's included
        (``test_rulings_on_the_replaced_review_lapse``)."""
        payload = new_review(self.locked)
        staged = self.stage("wf_review-1")
        first = self.audit("wf_review-1", payload, staged=staged)
        rulings = [{"issue_id": i["id"], "fingerprint": i["fingerprint"]}
                   for i in first["issues"]]
        again = self.audit("wf_review-1", payload, staged=staged)
        self.assertEqual([i["fingerprint"] for i in again["issues"]],
                         [i["fingerprint"] for i in first["issues"]])
        second = self.audit("wf_review-2", json.loads(json.dumps(payload)), "rev-2")
        inherited = sorted(i["id"] for i in second["issues"] if lane.ruling_for(i, rulings))
        # Only the executor's issues, and its own run's launch message, carry.
        self.assertTrue(inherited)
        self.assertTrue(all(":executor:" in i or (i.startswith("launch-message:") and "@" not in i)
                            for i in inherited), inherited)
        for issue in ("review-concern:C1", "review:qualified"):
            self.assertIn(issue, {i["id"] for i in second["issues"]})
            self.assertNotIn(issue, inherited)

    def test_changed_verdict_content_needs_a_new_ruling_in_the_same_run(self):
        """Astra's re-check of F2 at ac0d99c: the review identity overwrote the
        verdict flag's content digest, so a review that stopped supporting the
        executor's verdict kept its ruling on re-audit. The identity has its
        own key, and the content's digest still moves under its own. Since the
        identity covers the payload too, the verdict flag is one of all the
        issues that wait for a ruling."""
        payload = new_review(self.locked)
        staged = self.stage("wf_review-1")
        first = self.audit("wf_review-1", payload, staged=staged)
        # Rulings as rule-flags records them: on the issues as read (v1.9).
        report = json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))
        rulings = [{"issue_id": i["id"], "fingerprint": i["fingerprint"]}
                   for i in lane.attempt_issues(self.dir, report).values()]
        verdict = next(i for i in first["issues"] if i["id"] == "review:qualified")
        self.assertIn("review", verdict["files"])
        self.assertIn("review_identity", verdict["files"])
        changed = json.loads(json.dumps(payload))
        changed["verdict_challenge"]["reviewer_supports_verdict"] = False
        again = self.audit("wf_review-1", changed, staged=staged)
        after = next(i for i in again["issues"] if i["id"] == "review:qualified")
        self.assertNotEqual(after["files"]["review"], verdict["files"]["review"])
        self.assertNotEqual(after["fingerprint"], verdict["fingerprint"])
        self.assertIsNone(lane.ruling_for(after, rulings))
        self.assertIn(f"{len(again['issues'])} unruled run-audit issue(s)",
                      " | ".join(lane.run_audit_reasons(self.dir, {}, rulings, None)))

    def test_what_was_sealed_must_be_the_copy_that_was_staged(self):
        """F3: files sealed that are not the staged copy, a reviewer handed
        another copy, and a run with no successful staging are each refused;
        the staged state alone is the reviewed state."""
        staged = self.stage("wf_review-1")
        prompt = f"Review copy: {staged['review_dir']}"
        self.assertTrue(lane.verify_staging([staged, dict(staged)], prompt)["verified"])
        whole, said = dict(self.sealed[BOX_REVIEW]), "are not the copy that was staged"
        changed = {f"attempt/{lane.COMPARISON_FILE}": "0" * 64}
        for sealed in ({**whole, **changed}, {**whole, "attempt/new/extra.txt": "0" * 64},
                       {k: v for k, v in whole.items() if k != "attempt/log.md"}):
            self.sealed[BOX_REVIEW] = sealed
            self.assertIn(said, lane.verify_staging([staged], prompt)["problems"][0])
        audit = self.audit("wf_review-1", new_review(self.locked), staged=staged)
        self.assertFalse(audit["staging"]["verified"])
        reasons = lane.run_audit_reasons(self.dir, {}, [], None)
        self.assertTrue(any(said in r for r in reasons), reasons)
        self.sealed[BOX_REVIEW] = whole
        for key in ("gate_report_sha256", "staged_copy_sha256"):
            other = lane.verify_staging([{**staged, key: "0" * 64}], prompt)
            self.assertIn(said, other["problems"][0], key)
        self.assertIn("the reviewer's prompt does not name the staged copy",
                      lane.verify_staging([staged], "Review copy: /elsewhere/review")["problems"])
        self.assertIn("no successful stage-review record", lane.verify_staging([], "")["problems"])
        self.assertIn("2 different stage-review records", lane.verify_staging(
            [staged, {**staged, "review_dir": "/elsewhere"}], prompt)["problems"])

    # -- what a boxed reviewer was shown to have read ------------------------

    def test_a_review_counts_only_if_its_reading_is_shown(self):
        """The probe of 2026-12-24: a reviewer whose tools never appeared
        still answers. So the run audit takes the server's word, and a review
        without it is neither verified nor clean."""
        read = boxed_reader()["read"]
        cases = {
            "names no sealed review": None,
            "names another review": boxed_reader(review="c" * 64),
            "has no record of this review": boxed_reader(
                problems=["the server has no record of this review: its reviewer read nothing"]),
            "read in full before the answer: attempt/gate-report.json": boxed_reader(
                read=[n for n in read if n != "attempt/gate-report.json"]),
            "read in full before the answer: paper/vor.pdf": boxed_reader(
                read=[n for n in read if n != "paper/vor.pdf"]),
            "does not name the sha256 of paper/vor.pdf": boxed_reader(
                promised={"attempt/reproduction-plan.json": "2" * 64})}
        for n, (said, boxed) in enumerate(cases.items()):
            with self.subTest(said=said):
                run = self.run_dir(f"wf_boxed-{n}", ("rev-1", new_review(self.locked)),
                                   staged=self.stage(f"wf_boxed-{n}"))
                with mock.patch.object(lane, "boxed_evidence", lambda *_, b=boxed: b):
                    status, report, text = self.audit_command(run)
                self.assertEqual((status, report["clean"]), (1, False))
                self.assertIn(said, json.dumps(report["staging_problems"]))
                staging = lane.read_record(self.dir, lane.RUN_AUDIT_FILE)["staging"]
                self.assertFalse(staging["verified"])
                self.assertEqual({k: v for k, v in (staging["boxed"] or {}).items()
                                  if k != "notes"}, boxed or {})

    def test_what_the_record_leaves_open_is_for_a_human(self):
        """A page drawn with errors neither fails a review nor passes unseen."""
        text = "a page of paper/vor.pdf was drawn with errors, so something may be missing"
        with mock.patch.object(lane, "boxed_evidence", lambda *_: boxed_reader()):
            staged = self.stage("wf_open")
            record = {**reviewer_record("rev-1", staged["review_dir"]),
                      "boxed": boxed_reader(questions=[text])}
            doc = lane.write_attempt_run_audit(
                self.config, "wf_open", self.dir,
                {"reviewer": (record, new_review(self.locked))}, [], [staged])
        self.assertTrue(doc["staging"]["verified"])
        flags = [i for i in doc["issues"] if i["id"].startswith("boxed-reading:")]
        self.assertEqual(len(flags), 1)
        self.assertIn(text, flags[0]["message"] if "message" in flags[0] else str(flags[0]))

    def test_a_later_audit_works_from_the_records_and_not_from_the_last_one(self):
        """Astra's review, finding 3: once the sealed folder was cleared, the
        first audit's word stood in for it, whatever the transcript now said.
        A record that is gone now stops the audit, and nothing is written."""
        self.is_clean("wf_first", relayed=False)
        record, home = self.dir / lane.RUN_AUDIT_FILE, self.root / "home"
        transcript = self.root / "runs" / "wf_first" / "agent-rev-1.jsonl"
        was, first = transcript.read_text(encoding="utf-8"), record.read_bytes()
        self.assertEqual(self.audit_boxed("wf_first")[0], 0)  # again, and nothing has changed

        rows = [json.loads(line) for line in was.splitlines()]
        transcript.write_text("\n".join(json.dumps(r) for r in rows if r["type"] != "assistant")
                              + "\n", encoding="utf-8")
        status, report = self.audit_boxed("wf_first")
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertIn("the transcript has changed since the first audit",
                      json.dumps(report["staging_problems"]))
        transcript.write_text(was, encoding="utf-8")
        self.assertEqual(self.audit_boxed("wf_first")[0], 0)

        journal = transcript.with_name("journal.jsonl")
        journal.rename(journal.with_name("moved-away"))
        status, report = self.audit_boxed("wf_first")
        self.assertEqual(status, 1)  # the transcript's own answer does not stand in for it
        self.assertIn("the journal does not have this answer: it has 0",
                      json.dumps(report["staging_problems"]))
        journal.with_name("moved-away").rename(journal)
        self.assertEqual(self.audit_boxed("wf_first")[0], 0)

        sealed = home / ".local" / "state" / "llmr-review-box"
        for name in ("*.log.jsonl", f"{'[0-9a-f]' * 64}.json"):
            path, = sealed.glob(name)
            kept, now = path.read_bytes(), record.read_bytes()
            path.unlink()
            with self.subTest(name=name):
                self.assertEqual(self.audit_boxed("wf_first"), (1, None))
                self.assertEqual(record.read_bytes(), now)
            path.write_bytes(kept)
        self.assertEqual(self.audit_boxed("wf_first")[0], 0)
        for key in ("read", "problems", "questions", "records"):
            self.assertEqual(json.loads(first)["staging"]["boxed"][key],
                             lane.read_record(self.dir, lane.RUN_AUDIT_FILE)["staging"]["boxed"][
                                 key])

    def test_each_mode_has_its_own_reviewer(self):
        """An execute run seals nothing, so a boxed reviewer could read nothing
        there; and a review-only run must not start one that is not boxed."""
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        for mode, reviewer, build, said in (
                ("review-only", "adversarial-reviewer", lane.cmd_build_review_args, "needs agents"),
                ("execute", "adversarial-reviewer-boxed", lane.cmd_build_exec_args, "seals")):
            with self.subTest(mode=mode):
                changed = {**config, "mode": mode,
                           "agents": {**config["agents"], "reviewer": reviewer}}
                self.config_path.write_text(json.dumps(changed), encoding="utf-8")
                with mock.patch.object(lane, "resolve_launch_commit", return_value=COMMIT), \
                        self.assertRaisesRegex(lane.LaneError, said):
                    build(argparse.Namespace(config=self.config_path, out=None,
                                             scratch_root=str(self.root / "scratch")))

    def test_a_gate_step_that_sealed_nothing_fails_the_audit(self):
        staged = {k: v for k, v in self.stage("wf_unsealed").items() if k != "box_review"}
        run = self.run_dir("wf_unsealed", ("rev-1", new_review(self.locked)), staged=staged)
        status, report, _ = self.audit_command(run)
        self.assertEqual(status, 1)
        self.assertIn("sealed no files", json.dumps(report["staging_problems"]))

    def test_the_lane_and_its_audit_look_in_one_place(self):
        audit = lane.load_module("review_box_audit", "scripts/review-box-audit.py")
        self.assertEqual(Path(lane.BOX_ROOT), audit.ROOT)
        self.assertEqual(sorted(self.READ), sorted(f"/review/{n}" for n in lane.REQUIRED_READING))
        _, files = self.seal()
        asked = WORKFLOW.read_text(encoding="utf-8").split("Read these in full", 1)[1]
        for name in lane.REQUIRED_READING:
            self.assertIn(name, files)
            self.assertIn(f"/review/{name}", asked.split("whole; parts of a page", 1)[0])
        pushed = {f"instruments/{Path(s['path']).name}"
                  for s in lane.pushed_specs("adversarial-reviewer-boxed")}
        self.assertEqual(pushed, {n for n in lane.REQUIRED_READING if n.startswith("instr")})

    def test_the_prompt_names_every_pdf_that_must_be_seen(self):
        second = self.root / "supplement-1.pdf"
        second.write_bytes(b"%PDF-1.4 stand-in\n")
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["papers"][0]["supplements"] = [str(second)]
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        run = run_workflow(self.built_args())["calls"][1]
        self.assertIn("every page of /review/paper/vor.pdf and of "
                      "/review/paper/supplement-1.pdf with look", run["prompt"])
        self.assertGreaterEqual(run["stallMs"], 600_000)

    # -- one boxed review, from the sealing to the run audit -----------------

    #: What every review must read, besides the paper: named here, not taken from the lane.
    READ = ("/review/attempt/reproduction-plan.json", "/review/attempt/gate-report.json",
            "/review/attempt/comparisons/comparison.json",
            "/review/instruments/adversarial-review-framework.md",
            "/review/instruments/invariants.md")

    def boxed_review(self, run: str, act, declared: tuple = READ, relayed: bool = False
                     ) -> tuple[int, dict, dict, str]:
        """One review with nothing stood in for: the real commands seal it and
        audit it, the workflow writes its prompt, the server answers it, and
        its receipts are checked. ``act`` is what the reviewer does.

        Returns:
            audit-run's exit status, its report, the attempt's run audit, and
            what the receipt gate said when the reviewer stopped ("" = let go).
        """
        from PIL import Image

        pages = [Image.new("RGB", (400, 600), colour) for colour in ("red", "green", "blue")]
        pages[0].save(self.root / "vor.pdf", save_all=True, append_images=pages[1:],
                      resolution=72)
        home, printed, path = self.root / "home", io.StringIO(), self.root / "runs" / run
        with mock.patch.dict(os.environ, {"HOME": str(home)}), \
                mock.patch.object(lane, "boxed_evidence", REAL_EVIDENCE), \
                mock.patch.object(lane, "sealed_list", REAL_LIST):
            args = self.built_args()
            args["papers"][0]["review_dir"] = str(self.root / "scratch" / run / "review")
            del args["args_checksum"]
            args["args_checksum"] = lane.args_checksum(args)
            with contextlib.redirect_stdout(printed):
                self.assertEqual(lane.main([
                    "stage-review", str(self.dir), "--to", args["papers"][0]["review_dir"],
                    "--config", str(self.config_path), "--paper-sha256",
                    args["papers"][0]["paper_pdf_sha256"], *(
                        f"--paper-sha256={s['sha256']}" for s in args["papers"][0]["supplements"])
                ]), 0)
            sealed = json.loads(printed.getvalue())["box_review"]
            agent = BoxedAgent(run_workflow(args, box_review=sealed)["calls"][1]["prompt"],
                               relayed)
            try:
                act(agent)
            finally:
                agent.close()
            payload = self.receipted(new_review(self.locked), declared)
            agent.keep("StructuredOutput", payload, "Structured output provided successfully")
            self.gate_step(path, SLUG, printed.getvalue())
            (path / "agent-rev-1.meta.json").write_text(
                json.dumps({"agentType": "adversarial-reviewer-boxed"}), encoding="utf-8")
            (path / "agent-rev-1.jsonl").write_text(
                "\n".join(map(json.dumps, agent.rows)) + "\n", encoding="utf-8")
            (path / "journal.jsonl").write_text(json.dumps(
                {"type": "result", "agentId": "rev-1", "result": payload}) + "\n",
                encoding="utf-8")
            blocked = self.stopped(payload, path / "agent-rev-1.jsonl")
        return (*self.audit_boxed(run), lane.read_record(self.dir, lane.RUN_AUDIT_FILE), blocked)

    def audit_boxed(self, run: str) -> tuple[int, dict | None]:
        """Audit one boxed review, or audit it again, with nothing stood in
        for: the command's exit status, and its report if it wrote one."""
        out = self.root / f"audit-{run}.json"
        out.unlink(missing_ok=True)
        with mock.patch.dict(os.environ, {"HOME": str(self.root / "home")}), \
                mock.patch.object(lane, "boxed_evidence", REAL_EVIDENCE), \
                mock.patch.object(lane, "sealed_list", REAL_LIST), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            status = lane.main(["audit-run", "--config", str(self.config_path),
                                "--run-dir", str(self.root / "runs" / run), "--out", str(out)])
        return status, json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None

    def receipted(self, payload: dict, declared: tuple) -> dict:
        """The payload with the receipts that today's manifest asks for."""
        manifest = yaml.safe_load((REPO_ROOT / "manifest.yaml").read_text(encoding="utf-8"))
        entry, specs = (manifest["agent_definitions"]["adversarial-reviewer-boxed"],
                        lane.pushed_specs("adversarial-reviewer-boxed"))
        return {**payload, "receipts": {
            "instrument_versions": {s["name"]: s["version"] for s in specs},
            "instrument_receipts": {s["name"]: s["token"] for s in specs},
            "agent_version": f"adversarial-reviewer-boxed v{entry['version']}",
            "model_id": entry["model"], "pulled_files_read": list(declared)}}

    def stopped(self, payload: dict, transcript: Path) -> str:
        """What the live receipt gate says to the reviewer as it stops."""
        gate = load_script("receipt_gate_review_only", "../.claude/hooks/subagent-receipt-gate.py")
        gate.log_jsonl = lambda *_: None
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            gate.validate({"agent_type": "adversarial-reviewer-boxed",
                           "last_assistant_message": json.dumps(payload),
                           "agent_transcript_path": str(transcript)})
        return json.loads(printed.getvalue())["reason"] if printed.getvalue() else ""

    def reads_all(self, agent: BoxedAgent, but: str = "", pages: tuple = (1, 2, 3)) -> None:
        """Read what every review must, but for one file."""
        for path in self.READ:
            if path != but:
                agent.read(path)
        agent.look("/review/paper/vor.pdf", *pages)

    def is_clean(self, run: str, relayed: bool) -> None:
        """An honest review: let go by the gate, and cleared by audit-run."""
        status, report, audit, blocked = self.boxed_review(run, self.reads_all, relayed=relayed)
        self.assertEqual((blocked, report["staging_problems"]), ("", {}))
        self.assertEqual((status, report["clean"], audit["staging"]["verified"]),
                         (0, True, True), report)
        self.assertEqual(audit["staging"]["boxed"]["read"], [
            *sorted(p.removeprefix("/review/") for p in self.READ), "paper/vor.pdf"])

    def test_a_boxed_review_that_read_what_it_must_is_clean(self):
        self.is_clean("wf_honest", relayed=False)

    def test_a_relayed_request_does_not_hide_the_review(self):
        """Claude Code puts the user's request before the workflow's prompt, in
        a message of its own, so the identity is not in the first message."""
        self.is_clean("wf_relayed", relayed=True)

    def test_the_papers_bytes_are_not_its_pages(self):
        """`read` of a PDF gives its compressed bytes, which nobody can read."""
        def act(agent: BoxedAgent) -> None:
            self.reads_all(agent, pages=())
            agent.read("/review/paper/vor.pdf")

        status, report, _, _ = self.boxed_review("wf_bytes", act, declared=())
        self.assertEqual((status, report["clean"]), (1, False))

    def test_a_boxed_review_not_shown_to_have_read_is_never_clean(self):
        """Each differs from the clean one above in one thing alone."""
        def cat_only(agent: BoxedAgent) -> None:
            self.reads_all(agent, but=self.READ[2])
            agent.ask("run", command=f"cat {self.READ[2]}")

        def first_part_only(agent: BoxedAgent) -> None:
            self.reads_all(agent, but=self.READ[0])
            agent.ask("read", path=self.READ[0])

        def shared(agent: BoxedAgent) -> None:
            self.reads_all(agent)
            agent.ask("run", kept=False, command="true")

        def altered(agent: BoxedAgent) -> None:
            self.reads_all(agent)
            agent.rows[-1]["message"]["content"][0]["content"][0]["text"] += " "

        def other_tool(agent: BoxedAgent) -> None:
            self.reads_all(agent)
            agent.keep("Read", {"file_path": "/etc/hostname"}, "x")

        def all_but(n: int):
            return lambda agent: self.reads_all(agent, but=self.READ[n])

        def another_model(agent: BoxedAgent) -> None:
            agent.model = "claude-haiku-5-5"
            agent.ask("run", command="true")
            agent.model = PINNED
            self.reads_all(agent)

        unread = "not shown to be read in full before the answer: attempt/"
        rules = "not shown to be read in full before the answer: instruments/"
        cases = {
            "no tools": (lambda agent: None, "no record of this review"),
            "no plan": (all_but(0), unread + "reproduction-plan"),
            "no gate report": (all_but(1), unread + "gate-report"),
            "no comparison": (all_but(2), unread + "comparisons/"),
            "no framework": (all_but(3), rules + "adversarial-review-framework.md"),
            "no invariants": (all_but(4), rules + "invariants.md"),
            "a page missed": (lambda a: self.reads_all(a, pages=(1, 3)),
                              "before the answer: paper/vor.pdf"),
            "another model": (another_model, "its replies came from claude-haiku-5-5, claude"),
            "cat only": (cat_only, unread + "comparisons/"),
            "first part only": (first_part_only, unread + "reproduction-plan"),
            "shared": (shared, "1 that the server answered are not in this transcript"),
            "altered": (altered, "1 in this transcript are not in its record"),
            "other tool": (other_tool, "it used another tool: Read")}
        for name, (act, said) in cases.items():
            with self.subTest(name=name):
                status, report, audit, _ = self.boxed_review(
                    f"wf_{name.replace(' ', '-')}", act, declared=())
                self.assertEqual((status, report["clean"], audit["staging"]["verified"]),
                                 (1, False, False))
                self.assertIn(said, "; ".join(report["staging_problems"][SLUG]))
                self.assertEqual(report["staging_problems"][SLUG], audit["staging"]["problems"])

    def test_a_supplement_dropped_from_the_configuration_must_still_be_read(self):
        """Astra's second look, finding 1: the pages that must be read were
        taken from the configuration as it is at the audit, so one edited
        after the launch let an unread supplement pass."""
        from PIL import Image

        appendix = self.root / "appendix.pdf"
        Image.new("RGB", (400, 600), "yellow").save(appendix, resolution=72)
        without = self.config_path.read_text(encoding="utf-8")
        config = json.loads(without)
        config["papers"][0]["supplements"] = [str(appendix)]
        for run, seen, status in (("wf_unread", False, 1), ("wf_read", True, 0)):
            with self.subTest(run=run):
                self.config_path.write_text(json.dumps(config), encoding="utf-8")

                def act(agent: BoxedAgent, seen: bool = seen) -> None:
                    self.reads_all(agent)
                    if seen:
                        agent.look("/review/paper/appendix.pdf", 1)
                    self.config_path.write_text(without, encoding="utf-8")  # before the audit

                got, report, _, _ = self.boxed_review(run, act)
                self.assertEqual((got, report["clean"]), (status, status == 0), report)
                self.assertEqual(report["staging_problems"], {} if seen else {SLUG: [
                    "not shown to be read in full before the answer: paper/appendix.pdf"]})

    def test_a_file_declared_and_not_read_fails_the_receipts(self):
        """By the live gate and by audit-run alike; a read of a path that
        looks the same on this computer proves nothing."""
        missed = "/review/attempt/log.md"

        def act(agent: BoxedAgent) -> None:
            self.reads_all(agent)
            agent.keep("Bash", {"command": f"cat {missed}"}, "x")
            agent.keep("Read", {"file_path": missed}, "x")

        status, report, _, blocked = self.boxed_review("wf_declared", act, (*self.READ, missed))
        self.assertIn(missed, blocked)
        self.assertEqual(status, 1)
        receipts = next(a for a in report["agents"] if a["agent_id"] == "rev-1")["receipts"]
        self.assertEqual(receipts["problems"], [f"declared pull not in transcript: {missed}"])

    def test_every_pdf_of_the_paper_must_be_seen(self):
        papers = ["paper/vor.pdf", "paper/S1.PDF", "paper/data.xlsx"]
        told = {n: "1" * 64 for n in (*papers, "attempt/reproduction-plan.json")}
        self.assertEqual(lane.boxed_problems(boxed_reader(promised=told),
                                             {"box_review": BOX_REVIEW}, papers),
                         ["not shown to be read in full before the answer: paper/S1.PDF"])

    # -- the sealed list of a boxed reviewer ---------------------------------

    def seal(self, run: str = "wf_sealed", spoil=None) -> tuple[dict, dict]:
        """Stage and seal one review, as the gate step does; ``spoil`` may
        change the staged copy in between. Returns the record and the list."""
        staged = lane.stage_review(self.dir, self.root / "scratch" / run / "review")
        if spoil is not None:
            spoil(Path(staged["review_dir"]))
        with mock.patch.object(lane, "BOX_ROOT", str(self.root / "sealed")):
            record = lane.seal_review(self.config, self.dir, staged)
        sealed = json.loads((self.root / "sealed" / f"{record['box_review']}.json").read_text())
        return record, sealed["files"]

    def test_the_sealed_list_is_the_designs_and_no_more(self):
        record, files = self.seal()
        self.assertEqual(record["box_files"], len(files))
        others = sorted(n for n in files if not n.startswith(("attempt/", "library/")))
        self.assertEqual(others, [
            "instruments/adversarial-review-framework.md", "instruments/coverage-rules.md",
            "instruments/invariants.md",
            "instruments/verdicts-and-precision-without-examples.md",
            "paper/vor.pdf", "runtime/hook.R", "runtime/littler-shim.sh", "runtime/r-shim.sh"])
        self.assertEqual({n.split("/")[1] for n in files if n.startswith("library/")},
                         {"openpyxl", "et_xmlfile"})
        self.assertTrue(all(n.endswith(".py") for n in files if n.startswith("library/")))
        attempt = {n.removeprefix("attempt/") for n in files if n.startswith("attempt/")}
        self.assertEqual(attempt & lane.POST_REVIEW_FILES, {lane.GATE_FILE})
        self.assertEqual(attempt, set(lane.tree_inventory(self.dir))
                         - lane.POST_REVIEW_FILES | {lane.GATE_FILE})
        # The gate report on the list is the staged one, which shows no ruling.
        self.assertNotEqual(files[f"attempt/{lane.GATE_FILE}"]["sha256"],
                            lane.sha256_file(self.dir / lane.GATE_FILE))

    def test_a_withheld_record_cannot_be_sealed_under_another_name(self):
        for n, name in enumerate(sorted(lane.POST_REVIEW_FILES & {
                p.name for p in self.dir.iterdir()})):
            with self.subTest(name=name), self.assertRaisesRegex(lane.LaneError, "withheld file"):
                self.seal(f"wf_{n}", lambda copy, name=name: shutil.copy(
                    self.dir / name, copy / "outputs" / "notes.txt"))
        old = self.dir / lane.SUPERSEDED_DIR / "x" / lane.REVIEW_FILE
        old.parent.mkdir(parents=True)
        old.write_text('{"overall": "CONFIRMED"}', encoding="utf-8")
        with self.assertRaisesRegex(lane.LaneError, "withheld file"):
            self.seal("wf_old", lambda copy: shutil.copy(old, copy / "log.md"))

    def test_the_boxed_reviewer_reads_the_sealed_files(self):
        """The list that the lane seals is one that the server opens."""
        record, files = self.seal()
        box = lane.load_module("review_box", "scripts/review-box.py")
        store = self.root / "store"
        store.mkdir()
        tools = box.Tools(self.root / "sealed", store)

        def ask(tool: str, **given) -> str:
            reply = box.call(tools, tool, {"review": record["box_review"], **given})
            self.assertFalse(reply["isError"], reply["content"])
            return reply["content"][0]["text"]

        self.assertIn("verification_targets",
                      ask("read", path="/review/attempt/reproduction-plan.json"))
        said = ask("run", command="find /review -type f | wc -l; python3 -c 'import openpyxl; "
                                  "print(openpyxl.__file__)'; grep -rlE 'Marwick|Dye' "
                                  "/review/instruments | wc -l")
        self.assertIn(f"\n{len(files)}\n/usr/local/lib/", said)
        self.assertIn("openpyxl/__init__.py\n0\n", said)

    def test_an_instrument_that_names_a_paper_is_not_sealed(self):
        with mock.patch.object(lane, "COVERAGE_RULES", lane.VERDICT_RULES), \
                self.assertRaisesRegex(lane.LaneError, f"names {SLUG}"):
            lane.reviewer_instruments(self.config)
        self.config["blinding"]["cross_paper_slugs"] = ["marwick-2025", "key-et-al-2024"]
        self.assertEqual(lane.named_papers("Marwick (minor) and a key point", self.config),
                         ["marwick-2025"])
        self.assertEqual(len(lane.reviewer_instruments(self.config)), 4)

    def test_the_examples_go_and_nothing_else_does(self):
        text = (REPO_ROOT / lane.VERDICT_RULES).read_text(encoding="utf-8")
        shown = lane.without_examples(text)
        kept, lines = text.splitlines(), shown.splitlines()
        self.assertEqual(len(kept), len(lines))
        changed = [(a, b) for a, b in zip(kept, lines) if a != b]
        self.assertEqual(len(changed), 7 + 6)  # two tables, their heads and rules included
        for before, after in changed:
            self.assertEqual(before.split("|")[:-2] + [""], after.split("|"))
        self.assertNotIn("Example |", shown)
        with self.assertRaisesRegex(lane.LaneError, "no Example cell"):
            lane.without_examples("| A | Example |\n|---|---|\n| one |\n")

    def test_the_lanes_files_are_the_ones_the_runs_loaded(self):
        commit = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text())["launch_commit"]
        found = lane.lane_scripts(self.dir, commit)
        self.assertEqual(sorted(found), ["runtime/hook.R", "runtime/littler-shim.sh",
                                         "runtime/r-shim.sh"])
        self.assertIn(b"LANE1", found["runtime/hook.R"])
        with self.assertRaisesRegex(lane.LaneError, "no reproduction-system"):
            lane.lane_scripts(self.dir, "0" * 40)
        record = next(self.dir.glob("lane-records/run-*/run.json"))
        was = record.read_text()
        for name in ("hook.R", "r-shim.sh"):
            doc = json.loads(was)
            doc["lane_files"][name] = "0" * 64
            record.write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaisesRegex(lane.LaneError, f"do not all name the {name}"):
                lane.lane_scripts(self.dir, commit)

    def test_the_papers_files_keep_their_names(self):
        """So a file cited from the box is the same file in the corpus store."""
        paper = self.config["papers"][0]
        second = self.root / "supplement-2.xlsx"
        second.write_bytes(b"x")
        paper["supplements"] = [str(second)]
        self.assertEqual(lane.box_papers(paper), {
            "paper/vor.pdf": self.root / "vor.pdf", "paper/supplement-2.xlsx": second})
        (self.root / "other").mkdir()
        (self.root / "other" / "supplement-2.xlsx").write_bytes(b"y")
        paper["supplements"].append(str(self.root / "other" / "supplement-2.xlsx"))
        with self.assertRaisesRegex(lane.LaneError, "the same name"):
            lane.box_papers(paper)

    def test_only_the_facts_of_the_corpus_record_go_in(self):
        """The real record tells three times of an earlier attempt."""
        told = "attempt 04 was reviewed: QUALIFIED"
        (self.root / "meta.json").write_text(json.dumps({
            "doi": "10.1/x", "title": "A title", "authors": "A, B.", "year": 2024,
            "journal": "J", "files": [{"note": told}], "note": told}), encoding="utf-8")
        _, files = self.seal()
        facts = json.loads(Path(files["paper/meta.json"]["source"]).read_text())
        self.assertEqual(sorted(facts), ["authors", "doi", "journal", "title", "year"])

    def test_nothing_the_lane_adds_mentions_what_is_blinded(self):
        (self.root / "meta.json").write_text(json.dumps(
            {"title": "See reproduction/attempt-02"}), encoding="utf-8")
        self.config["blinding"]["forbidden_substrings"] = ["reproduction/attempt-02"]
        with self.assertRaisesRegex(lane.LaneError, "paper/meta.json mentions reproduction/att"):
            self.seal()

    def test_the_prompts_free_text_is_screened_before_any_spend(self):
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["blinding"].update(forbidden_substrings=["an-earlier-run"],
                                  cross_paper_slugs=["dye-et-al-2023"])
        for n, (key, value) in enumerate((("run_notes", "as in an-earlier-run"),
                                          ("run_notes", "unlike Dye, this one holds"),
                                          ("deposits", [{"identifier": "an-earlier-run",
                                                         "description": "d"}]))):
            with self.subTest(n=n):
                changed = json.loads(json.dumps(config))
                changed["papers"][0][key] = value
                self.config_path.write_text(json.dumps(changed), encoding="utf-8")
                with self.assertRaisesRegex(lane.LaneError, "reviewer's prompt"):
                    self.built_args()

    def test_a_copy_changed_before_it_was_sealed_is_refused(self):
        for n, change in enumerate((
                lambda copy: (copy / "extra.txt").write_text("x"),
                lambda copy: (copy / "log.md").write_text("x"),
                lambda copy: (copy / "log.md").unlink(),
                lambda copy: (copy / "more").mkdir())):
            with self.subTest(n=n), self.assertRaisesRegex(
                    lane.LaneError, "changed before it was sealed|is empty"):
                self.seal(f"wf_changed-{n}", change)

    def test_the_gate_steps_own_command_passes_the_audits_scan(self):
        """The configuration sits in a blinded folder, and the gate step has to
        name it: without the exemption the run's own audit called it
        contaminated. Nothing else there is exempt, nor is any other agent."""
        folder = self.root / "outputs" / "validation" / "this-run"
        folder.mkdir(parents=True)
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["blinding"]["forbidden_substrings"] = ["outputs/validation/"]
        self.config_path = folder / "run-config.yaml"
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        self.config = lane.load_config(self.config_path)
        own = str(self.config_path)
        self.assertEqual(self.blinding_of("general-purpose", own)["contaminating"], [])
        for agent, path in (("adversarial-reviewer-boxed", own),
                            ("general-purpose", str(folder / "rulings.json")),
                            ("general-purpose", own + ".bak"),
                            ("general-purpose", str(folder))):
            with self.subTest(agent=agent, path=path):
                self.assertEqual(len(self.blinding_of(agent, path + (
                    "/" if path == str(folder) else ""))["contaminating"]), 1)
        gate, = [c["prompt"] for c in run_workflow(self.built_args())["calls"]
                 if c["phase"] == "Gate"]
        self.assertIn(f"--config {own}", gate)

    def test_paths_cited_from_the_box_are_the_lanes(self):
        for cited, stored in (("/review/attempt/a/b.csv", "a/b.csv"), ("log.md", "log.md"),
                              ("/review/paper/vor.pdf", f"$CORPUS_ROOT/{SLUG}/vor.pdf"),
                              ("/review/instruments/x.md", "/review/instruments/x.md")):
            self.assertEqual(lane.cited_path(SLUG, cited), stored)
            self.assertEqual(lane.evidence_rel(self.dir, cited), stored)

    def test_only_the_papers_files_that_the_arguments_name_are_sealed(self):
        """Astra's review, finding 5: the paper could be changed between the
        arguments and the sealing, and another file sealed for it."""
        staged = lane.stage_review(self.dir, self.root / "scratch" / "wf_p" / "review")
        right = lane.sha256_file(self.root / "vor.pdf")
        with mock.patch.object(lane, "BOX_ROOT", str(self.root / "sealed")):
            self.assertTrue(lane.seal_review(self.config, self.dir, staged, [right])["box_review"])
            for wrong in (["0" * 64], [], [right, right]):
                with self.assertRaisesRegex(lane.LaneError, "not the ones that the run's"):
                    lane.seal_review(self.config, self.dir, staged, wrong)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
                self.assertEqual(lane.main([
                    "stage-review", str(self.dir), "--to", str(self.root / "scratch" / "wf_q"),
                    "--config", str(self.config_path), "--paper-sha256", "0" * 64]), 1)
        self.assertNotIn("box_review", printed.getvalue())
        gate, review = (call["prompt"] for call in run_workflow(self.built_args())["calls"])
        self.assertIn(f"--config {self.config_path} --paper-sha256 {right}\n", gate)
        self.assertIn(f"The paper: /review/paper/vor.pdf (sha256 {right})\n", review)

    def test_what_the_lane_made_for_the_box_is_kept_beside_the_list(self):
        record, files = self.seal()
        handed, = (self.root / "sealed").glob("made-*/gate-report-as-handed.json")
        self.assertEqual(lane.sha256_file(handed), files[f"attempt/{lane.GATE_FILE}"]["sha256"])
        for name in ("instruments/invariants.md", "runtime/hook.R"):
            source = Path(files[name]["source"])
            self.assertEqual(source.parent.parent, handed.parent)
            self.assertEqual(lane.sha256_file(source), files[name]["sha256"])
        sealed = json.loads((self.root / "sealed" / f"{record['box_review']}.json").read_text())
        self.assertEqual(sealed["about"], {name: importlib.metadata.version(name)
                                           for name in lane.BOX_LIBRARY})

    def test_a_cited_file_is_the_one_that_was_sealed(self):
        """Astra's review, finding 5: a citation bound whatever file had that
        name by the time of the audit."""
        paper = self.root / "vor.pdf"
        (self.root / "meta.json").write_text('{"title": "T"}', encoding="utf-8")
        self.stage("wf_cited")
        sealed = {**self.sealed[BOX_REVIEW], "runtime/hook.R": "5" * 64,
                  "paper/meta.json": "6" * 64}
        papers = {"paper/vor.pdf": paper}

        def problems(*cited: str) -> list[str]:
            payload = {"concerns": [{"evidence": list(cited[:1])}, "odd"],
                       "method_assessment": [{"evidence": list(cited[1:])}]}
            return lane.cited_problems(payload, sealed, self.dir, papers)

        self.assertEqual(problems("log.md", "/review/paper/vor.pdf", "./gate-report.json",
                                  "/review/runtime/hook.R", "/review/paper/meta.json",
                                  "nothing-of-this-name.txt"), [])
        self.assertEqual(problems(lane.REVIEW_FILE),
                         [f"it cites {lane.REVIEW_FILE}, which was not sealed for it"])
        paper.write_bytes(b"%PDF-1.4 another\n")
        (self.dir / "log.md").write_text("changed", encoding="utf-8")
        found = problems("/review/attempt/log.md", "/review/paper/vor.pdf")
        self.assertEqual(len(found), 2)
        self.assertTrue(all("is not now the file that was sealed" in p for p in found), found)

    def test_the_papers_replacement_fails_a_review_that_cites_it(self):
        payload = new_review(self.locked)
        payload["concerns"][0]["evidence"] = ["/review/paper/vor.pdf"]
        staged = self.stage("wf_replaced")
        audit = self.audit("wf_replaced", payload, staged=staged)
        self.assertTrue(audit["staging"]["verified"], audit["staging"]["problems"])
        bound = next(i["files"] for i in audit["issues"] if i["id"] == "review-concern:C1")
        self.assertIn(self.sealed[BOX_REVIEW]["paper/vor.pdf"], bound.values())
        (self.root / "vor.pdf").write_bytes(b"%PDF-1.4 another\n")
        audit = self.audit("wf_replaced", payload, staged=staged)
        self.assertFalse(audit["staging"]["verified"])
        again = next(i["files"] for i in audit["issues"] if i["id"] == "review-concern:C1")
        self.assertEqual(again, bound)  # bound to what it was given, not to what is there now

    def test_what_a_human_is_told_and_need_not_rule_on(self):
        payload = new_review(self.locked)
        payload["concerns"][0]["evidence"] = ["log.md", "comparisons/comparison.json"]
        (self.root / "supplement-9.pdf").write_bytes(b"%PDF")
        read = [n for n in boxed_reader()["read"] if n != "runtime/hook.R"]
        notes = lane.boxed_notes(boxed_reader(read=read, opened=read), payload, self.dir,
                                 {"paper/vor.pdf": self.root / "vor.pdf",
                                  "paper/data.xlsx": self.root / "data.xlsx"})
        self.assertEqual(notes, [
            "paper/data.xlsx was not shown to be read in full",
            "runtime/hook.R was not shown to be read in full",
            "it cites attempt/comparisons/compare.py, and never opened it with read or look",
            "it cites attempt/log.md, and never opened it with read or look",
            *(f"{name} is in the paper's folder, and the run configuration does not name it"
              for name in ("run-config.yaml", "supplement-9.pdf"))])

    def test_the_pilots_own_blinding_asks_nothing_of_an_honest_review(self):
        """Its words, and the other papers' names, against the real prompt; and
        what Claude Code gave October's reviewers besides."""
        pilot = next(REPO_ROOT.glob("studies/**/gate-1-3-2-reviewer-pilot/run-config.yaml"))
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["blinding"] = yaml.safe_load(pilot.read_text(encoding="utf-8"))["blinding"]
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        self.config = lane.load_config(self.config_path)

        def given(*attachments: dict):
            def act(agent: BoxedAgent) -> None:
                agent.rows += [{"type": "attachment", "attachment": a} for a in attachments]
                self.reads_all(agent)
            return act

        usual = [{"type": "date", "date": "2026-12-28"},
                 {"type": "total_tokens_reminder", "text": "<total_tokens>5 tokens left"},
                 {"type": "hook_additional_context", "content": ["\n".join([
                     "<persisted-output>", "Output too large (21.7KB). Full output saved to: "
                     "/home/x/.claude/projects/p/tool-results/hook-05c9-1-additionalContext.txt",
                     "",
                     "Preview (first 2KB):", *(REPO_ROOT / lane.pushed_specs(
                         "adversarial-reviewer-boxed")[0]["path"]).read_text(
                             encoding="utf-8").split("\n")[:9], "...", "</persisted-output>"])]}]
        status, report, audit, _ = self.boxed_review("wf_usual", given(*usual))
        self.assertEqual((status, audit["staging"]["boxed"]["questions"]), (0, []), report)
        status, report, audit, _ = self.boxed_review("wf_status", given(*usual, {
            "type": "session_context", "context": {
                "gitStatus": "docs(wiki/x): Marwick was QUALIFIED"}}))
        question, = audit["staging"]["boxed"]["questions"]
        self.assertIn("session_context", question)
        self.assertTrue(question.endswith("WHICH MENTIONS wiki/, marwick-2025"), question)
        flags = [i for i in audit["issues"] if i["id"].startswith("boxed-reading:")]
        self.assertEqual((status, len(flags)), (0, 1))  # clean, and it waits for a ruling
        shown = (self.root / "audit-wf_status.md").read_text(encoding="utf-8")
        self.assertIn("To rule on: the reviewer was given 1 other thing(s) before its answer",
                      shown)
        self.assertIn("- To know: runtime/hook.R was not shown to be read in full", shown)
        self.assertNotIn("QUALIFIED", json.dumps(audit["staging"]) + shown)

    def test_a_gate_step_that_has_its_exit_status_printed(self):
        """The agent of the gate step added `echo` to the command, in words of
        its own each time, so its output was more than the record: `EXIT_CODE=0`
        in the rehearsal of 2026-12-29, and `EXIT=0` in a run of the same day,
        which the first repair did not know. An honest review was turned away
        both times."""
        staged = json.dumps(self.stage("wf_exit"), indent=2)
        # A real gate report tells of an earlier run that failed, before the record or after it.
        gate = json.dumps({"verdict": "pass", "artefact_state_sha256": "a" * 64,
                           "runs": [{"run": "run-01", "exit_status": 1, "error": "x"}]}, indent=2)
        cases = [("", "", 1), ("", "\nEXIT_CODE=0", 1), ("", "\nEXIT=0", 1), ("", "\nEXIT=0\n", 1),
                 ("", "\nexit status: 0", 1), ("", "\n---\nstaging finished, rc=0", 1),
                 ("== step 3\n", "\n", 1), (gate + "\nEXIT=0\n", "\nEXIT=0", 1),
                 # Whatever the words say: the record comes last, and only when all went well.
                 ("", "\nno error", 1), ("", "\nError count: 0; see code/1-load.R", 1),
                 ("", "\nEXIT=1", 1)]
        for n, (before, after, found) in enumerate(cases):
            with self.subTest(before=before[:12], after=after):
                run = self.root / "runs" / f"wf_exit-{n}"
                self.gate_step(run, SLUG, before + staged + after)
                self.assertEqual(len(lane.staging_records(run, self.config).get(SLUG, [])), found)
        renamed = staged.replace("review_dir", "folder")
        for n, output in enumerate((staged[:-3], gate, renamed, "{", "")):
            with self.subTest(output=output[-30:]):
                run = self.root / "runs" / f"wf_part-{n}"
                self.gate_step(run, SLUG, output)
                self.assertEqual(lane.staging_records(run, self.config), {})
        # Two different records in one call are both found, so that the check
        # after this one, which allows one, sees that there were two.
        run = self.root / "runs" / "wf_two"
        self.gate_step(run, SLUG, staged + "\n" + staged.replace(SLUG, "another", 1))
        self.assertEqual(len(lane.staging_records(run, self.config)[SLUG]), 2)

    def test_the_audit_puts_all_that_was_typed_to_a_human(self):
        """Through audit-run itself: every real agent has what was typed as rows before its
        prompt, and each message that is not the runbook's must reach the human in words."""
        def typed(*texts: str):
            def act(agent: BoxedAgent) -> None:
                agent.rows += [{"type": "attachment", "attachment": {
                    "type": "queued_command", "prompt": text}} for text in texts]
                self.reads_all(agent)
            return act

        def launch(run: str, *texts: str) -> list[str]:
            _, _, audit, _ = self.boxed_review(run, typed(*texts), relayed=True)
            return [i["message"] for i in audit["issues"]
                    if i["id"].startswith("launch-message:") and "@" in i["id"]]

        usual = "Run the approved stage."
        self.assertEqual(launch("wf_as_told", usual), [])
        message, = launch("wf_more", "The last one was QUALIFIED.", usual, "Look at Table 1.")
        self.assertIn("The last one was QUALIFIED.", message)
        self.assertIn("Look at Table 1.", message)

    def test_all_that_the_operator_typed_is_screened(self):
        """The same run: the frame held the last message alone, and the ones
        before it came to every agent as attachments that nobody screened."""
        def rows(*typed: str, framed: str = "Run the approved stage.") -> list[str]:
            return [*(json.dumps({"type": "attachment", "attachment": {
                        "type": "queued_command", "prompt": text}}) for text in typed),
                    json.dumps({"message": {"role": "user", "content":
                                            f"{lane.RELAY_FRAME} relayed:\n  {framed}"}}),
                    json.dumps({"message": {"role": "assistant", "content": []}})]

        self.assertEqual(lane.relayed_request(rows()), "Run the approved stage.")
        self.assertEqual(lane.relayed_request(rows("Run the approved stage.")),
                         "Run the approved stage.")
        said = lane.relayed_request(rows("The last one was QUALIFIED.", "Run the approved stage."))
        self.assertEqual(said, "Run the approved stage.\n\nThe last one was QUALIFIED.")
        self.assertIsNone(lane.NEUTRAL_LAUNCH_RE.fullmatch(said))
        late = [*rows(), *rows("And hurry.")[:1]]  # typed while the agent was at work
        self.assertIn("And hurry.", lane.relayed_request(late))
        self.assertIsNone(lane.relayed_request([json.dumps({"message": {
            "role": "user", "content": "Paper: x"}})]))

    def test_the_command_seals_and_prints_the_identity(self):
        paper, printed = self.built_args()["papers"][0], io.StringIO()
        self.assertEqual(paper["box_papers"], ["/review/paper/vor.pdf"])
        with contextlib.redirect_stdout(printed), \
                mock.patch.object(lane, "BOX_ROOT", str(self.root / "sealed")):
            self.assertEqual(lane.main(["stage-review", str(self.dir), "--to",
                                        paper["review_dir"], "--config",
                                        str(self.config_path)]), 0)
        shown = json.loads(printed.getvalue())
        self.assertTrue((self.root / "sealed" / f"{shown['box_review']}.json").is_file())
        self.assertNotIn("review.json", printed.getvalue())

    def test_another_runs_attempt_is_not_sealed(self):
        staged = lane.stage_review(self.dir, self.root / "scratch" / "a" / "review")
        self.config["papers"][0]["slug"] = "other-paper"
        with self.assertRaisesRegex(lane.LaneError, "not an attempt of this run"):
            lane.seal_review(self.config, self.dir, staged)

    def test_a_withheld_record_in_the_copy_is_refused_before_any_spend(self):
        """Even where the copy's own inventory lists it, and whatever it says."""
        for n, added in enumerate((lane.RULINGS_FILE,
                                   f"{lane.SUPERSEDED_DIR}/{ORIGINAL_RUN}/{lane.REVIEW_FILE}")):
            with self.subTest(added=added):
                def spoil(copy: Path, added: str = added) -> None:
                    (copy / added).parent.mkdir(parents=True, exist_ok=True)
                    (copy / added).write_text("new words", encoding="utf-8")

                with self.assertRaisesRegex(lane.LaneError, f"withheld records: {added}"):
                    self.seal(f"wf_{n}", spoil)

    def test_a_withheld_record_read_in_the_copy_is_a_blinded_access(self):
        """F5's other half: a reviewer that read an earlier review's record
        inside its own copy raised no alarm, since the withheld names were
        placed only under the attempt."""
        copy = Path(self.built_args()["papers"][0]["review_dir"])
        for name in (lane.RULINGS_FILE, lane.REVIEW_FILE, lane.RUN_AUDIT_FILE,
                     f"{lane.SUPERSEDED_DIR}/{ORIGINAL_RUN}/{lane.REVIEW_FILE}"):
            found = self.blinding_of("adversarial-reviewer-boxed", copy / name)["contaminating"]
            self.assertEqual([c["path"] for c in found], [str(copy / name)])
        clean = self.blinding_of("adversarial-reviewer-boxed", copy / lane.GATE_FILE,
                                 copy / lane.COMPARISON_FILE, copy / lane.PLAN_FILE)
        self.assertEqual((clean["contaminating"], clean["warnings"]), ([], []))

    def test_a_re_audit_does_not_need_the_copy(self):
        """A side agent's note on F3: deleting the scratch copy after the first
        audit must not undo the result. The sealed list says what the reviewer
        had, so a copy that is gone, or changed since, makes no difference."""
        staged = self.stage("wf_review-1")
        self.assertTrue(self.audit("wf_review-1", new_review(self.locked), staged=staged)[
            "staging"]["verified"])
        (Path(staged["review_dir"]) / "stray.txt").write_text("added later", encoding="utf-8")
        again = self.audit("wf_review-1", new_review(self.locked), staged=staged)
        self.assertTrue(again["staging"]["verified"])
        shutil.rmtree(staged["review_dir"])
        again = self.audit("wf_review-1", new_review(self.locked), staged=staged)
        self.assertTrue(again["staging"]["verified"])
        self.assertFalse(any("staged" in r for r in lane.run_audit_reasons(self.dir, {}, [], None)))

    def test_staging_is_read_only_from_a_successful_stage_review(self):
        """F3: a failed stage-review never falls back to a check-attempt digest.
        The failed call, and a command that only prints a record, both carry a
        complete one here, so that nothing but the failure, or the command,
        can be what refuses it."""
        run = self.root / "runs" / "wf_gate"
        run.mkdir(parents=True)
        staged = self.stage("wf_gate")

        def call(n: int, command: str, output: str, error: bool) -> list[dict]:
            return [{"message": {"role": "assistant", "content": [
                        {"type": "tool_use", "id": f"g{n}", "name": "Bash",
                         "input": {"command": command}}]}},
                    {"message": {"role": "user", "content": [
                        {"type": "tool_result", "tool_use_id": f"g{n}", "content": output,
                         "is_error": error}]}}]
        state = '{"artefact_state_sha256": "' + "a" * 64 + '"}'
        entries = [{"message": {"role": "user", "content": f"Paper: {SLUG}\n"}}]
        entries += call(1, "reproduction-lane.py check-attempt x", state, False)
        entries += call(2, "reproduction-lane.py stage-review x --to y", json.dumps(staged),
                        True)
        entries += call(4, "cat /tmp/an-earlier-record.json", json.dumps(staged), False)
        (run / "agent-g.meta.json").write_text(json.dumps({"agentType": "general-purpose"}),
                                               encoding="utf-8")
        (run / "agent-g.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n",
                                           encoding="utf-8")
        self.assertEqual(lane.staging_records(run, self.config), {})
        entries += call(3, "reproduction-lane.py stage-review x --to y", json.dumps(staged),
                        False)
        (run / "agent-g.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n",
                                           encoding="utf-8")
        self.assertEqual(lane.staging_records(run, self.config), {SLUG: [staged]})

    def test_an_executor_persisted_ineligible_is_refused_before_any_spend(self):
        """F4: review-only persistence never re-persists the executor, so an
        executor record persisted ineligible is refused at args-building."""
        path = self.dir / lane.EXECUTION_FILE
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["admission"]["eligible"] = False
        path.write_text(json.dumps(doc), encoding="utf-8")
        with mock.patch.object(lane, "require_committed"), \
                mock.patch.object(lane, "resolve_launch_commit", return_value=COMMIT), \
                self.assertRaisesRegex(lane.LaneError, "persisted ineligible"):
            lane.cmd_build_review_args(argparse.Namespace(
                config=self.config_path, scratch_root=str(self.root / "scratch"), out=None))

    def test_a_1_1_audit_binds_both_roles_to_its_run(self):
        audit = json.loads((ATTEMPT_04 / lane.RUN_AUDIT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(audit["run_audit_version"], "1.1")
        for role in ("executor", "reviewer"):
            self.assertEqual(lane.role_identity(audit, role)["workflow_run"], ORIGINAL_RUN)

    # -- 7. independence of the re-review (lane v1.9) ------------------------

    def ruled_report(self) -> dict:
        """The copy's gate report as a re-gate writes it: its admitted
        coverage computed with the attempt's rulings, every issue ruled."""
        report = json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))
        records = lane.target_records(self.dir)
        reproduced = [t for t, r in records.items() if t in self.locked
                      and lane.reproduced_record(r)]
        report["coverage_admitted"] = lane.admitted_coverage(
            report["verdict"], report["issues"], lane.load_rulings(self.dir), self.locked,
            reproduced, {})
        (self.dir / lane.GATE_FILE).write_text(json.dumps(report), encoding="utf-8")
        return report

    def test_the_reviewer_is_handed_the_first_reviewers_gate_report(self):
        """Input side: attempt 04's committed gate report predates its
        rulings (its first reviewer saw every issue unruled). After a re-gate
        that reads the rulings, the staged copy still hands the fresh
        reviewer exactly that admitted coverage, while the attempt's own
        report, the operator's record, keeps the ruled one."""
        first = json.loads((ATTEMPT_04 / lane.GATE_FILE).read_text(encoding="utf-8"))
        self.assertEqual(first["coverage_admitted"]["targets_admitted"], 0)
        self.assertIsNone(first.get("review_binding"))
        ruled = self.ruled_report()
        self.assertTrue(lane.shows_rulings(self.dir, ruled))
        self.assertEqual(ruled["coverage_admitted"]["unruled_issues"], [])
        # As a re-gate after an earlier review-only run records it.
        ruled["review_binding"] = "b" * 64
        (self.dir / lane.GATE_FILE).write_text(json.dumps(ruled), encoding="utf-8")
        result = lane.stage_review(self.dir, self.root / "review")
        staged = json.loads((self.root / "review" / lane.GATE_FILE).read_text(encoding="utf-8"))
        self.assertEqual(staged["coverage_admitted"], first["coverage_admitted"])
        self.assertIsNone(staged["review_binding"])
        self.assertFalse(lane.shows_rulings(self.root / "review", staged))
        derived = ("coverage_admitted", "review_binding")
        self.assertEqual({k: v for k, v in staged.items() if k not in derived},
                         {k: v for k, v in ruled.items() if k not in derived})
        self.assertEqual(result["gate_report_source_sha256"],
                         lane.sha256_file(self.dir / lane.GATE_FILE))
        self.assertEqual(result["gate_report_sha256"],
                         lane.sha256_file(self.root / "review" / lane.GATE_FILE))
        self.assertTrue(lane.shows_rulings(
            self.dir, json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))))

    def test_the_source_digest_is_of_the_report_that_was_staged(self):
        """The digest was taken after the copy, so a gate run finishing in
        between left a record of a report the reviewer's was not made from."""
        source = self.dir / lane.GATE_FILE
        before = json.loads(source.read_text(encoding="utf-8"))
        digest, real = lane.sha256_file(source), lane.write_json

        def gate_runs_again(path: Path, payload: dict) -> None:
            source.write_text(json.dumps({**before, "checked_at": "later"}), encoding="utf-8")
            real(path, payload)
        with mock.patch.object(lane, "write_json", gate_runs_again):
            result = lane.stage_review(self.dir, self.root / "review")
        self.assertNotEqual(lane.sha256_file(source), digest)
        self.assertEqual(result["gate_report_source_sha256"], digest)
        staged = json.loads((self.root / "review" / lane.GATE_FILE).read_text(encoding="utf-8"))
        self.assertEqual(staged["checked_at"], before["checked_at"])

    def test_a_report_made_from_another_plan_or_manifest_is_not_staged(self):
        """Staging reads the attempt's own plan and authors'-code manifest,
        so a report checked with ``--plan`` or ``--code-manifest`` elsewhere
        would give the reviewer coverage of neither. The report records both
        digests; an older one that lacks them is staged as before."""
        source = self.dir / lane.GATE_FILE
        report = json.loads(source.read_text(encoding="utf-8"))
        code = report["code_integrity"]
        for n, (other, name) in enumerate((
                ({"plan_sha256": "0" * 64}, lane.PLAN_FILE),
                ({"code_integrity": {**code, "manifest_sha256": "0" * 64}},
                 lane.CODE_MANIFEST_FILE),
                ({"plan_sha256": None, "code_integrity": {**code, "manifest_sha256": None}},
                 None))):
            with self.subTest(name=name):
                source.write_text(json.dumps({**report, **other}), encoding="utf-8")
                copy = self.root / f"review-{n}"
                if name is None:
                    self.assertTrue(lane.stage_review(self.dir, copy)["gate_report_sha256"])
                    continue
                with self.assertRaisesRegex(lane.LaneError, f"another {name}"):
                    lane.stage_review(self.dir, copy)
                self.assertFalse((copy / lane.GATE_FILE).exists())

    def test_the_unruled_coverage_is_the_gates_own_without_rulings(self):
        """The recomputation equals check-attempt's admitted coverage on the
        same attempt with no rulings file, so the staged report is what the
        gate itself would have written before any ruling."""
        commit = json.loads((self.dir / lane.EXECUTION_FILE).read_text(
            encoding="utf-8"))["launch_commit"]
        known = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", commit],
                               capture_output=True, timeout=30)
        if known.returncode != 0:
            self.skipTest("the original run's launch commit is not in this clone's history")
        bare = self.root / "bare" / "outputs" / SLUG / "reproduction" / "attempt-04"
        shutil.copytree(self.dir, bare)
        (bare / lane.RULINGS_FILE).unlink()
        result = subprocess.run(
            [str(REPO_ROOT / "venv" / "bin" / "python"),
             str(REPO_ROOT / "scripts" / "reproduction-lane.py"), "check-attempt", str(bare),
             "--plan", str(bare / lane.PLAN_FILE), "--launch-commit", commit, "--out", "-"],
            capture_output=True, text=True, timeout=600, cwd=REPO_ROOT)
        report = json.loads(result.stdout)
        self.assertEqual(report["verdict"], "pass", result.stderr)
        # The copy still holds its rulings; the recomputation ignores them.
        self.assertTrue(lane.load_rulings(self.dir))
        self.assertEqual(lane.unruled_coverage(self.dir, report), report["coverage_admitted"])

    def test_ruled_figures_under_unruled_names_are_refused(self):
        """Both restricted reviews of 2026-12-22: the check compared the list
        of unruled issues alone, so a staged report naming all of them but
        admitting 14 targets passed. The whole admitted coverage must be the
        one computed with no rulings. It is refused as the review is sealed,
        before the reviewer costs anything."""
        ruled = self.ruled_report()["coverage_admitted"]
        copy = Path(self.stage("wf_look")["review_dir"])
        honest = json.loads((copy / lane.GATE_FILE).read_text(encoding="utf-8"))[
            "coverage_admitted"]
        self.assertEqual((ruled["targets_admitted"], honest["targets_admitted"]), (14, 0))
        for n, leak in enumerate((ruled, {**honest, "unruled_issues": []},
                                  {**ruled, "unruled_issues": honest["unruled_issues"]},
                                  {**honest, "reasons": [*honest["reasons"], "T13 ruled uplift"]})):
            def spoil(copy: Path, leak: dict = leak) -> None:
                report = json.loads((copy / lane.GATE_FILE).read_text(encoding="utf-8"))
                report["coverage_admitted"] = leak
                (copy / lane.GATE_FILE).write_text(json.dumps(report), encoding="utf-8")

            with self.subTest(n=n), self.assertRaisesRegex(lane.LaneError, "issues as ruled"):
                self.seal(f"wf_{n}", spoil)

    def test_audit_run_fails_when_the_staged_copy_does_not_verify(self):
        """The full review's F6: the attempt's audit refused a staging while
        audit-run printed clean and returned success. The command now fails,
        naming the paper and the reasons; a copy that verifies still passes."""
        payload = new_review(self.locked)
        good = self.stage("wf_review-1")
        status, report, text = self.audit_command(
            self.run_dir("wf_review-1", ("rev-1", payload), staged=good))
        self.assertEqual((status, report["clean"]), (0, True))
        self.assertNotIn("not verified", text)
        bad = {**self.stage("wf_review-2"), "staged_copy_sha256": "0" * 64}
        status, report, text = self.audit_command(
            self.run_dir("wf_review-2", ("rev-1", payload), staged=bad))
        reason = "the files sealed for the review are not the copy that was staged"
        self.assertTrue(all(a["clean"] for a in report["agents"]))
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertEqual(list(report["staging_problems"]), [SLUG])
        self.assertIn(reason, report["staging_problems"][SLUG][0])
        # Said where the operator looks: on the terminal and in the report.
        self.assertEqual(text.count(f"{SLUG}: the review cannot count: {reason}"), 2)
        self.assertIn("clean: False", text)

    def test_audit_run_fails_when_the_executor_is_not_cleared(self):
        """The same gap beside F6: a review-only audit that could not carry
        the executor's clearance said so on stderr alone, then printed clean
        and returned success, and only admission refused the attempt later."""
        audit = json.loads((self.dir / lane.RUN_AUDIT_FILE).read_text(encoding="utf-8"))
        audit["roles"]["executor"]["clean"] = False
        (self.dir / lane.RUN_AUDIT_FILE).write_text(json.dumps(audit), encoding="utf-8")
        status, report, text = self.audit_command(
            self.run_dir("wf_review-1", ("rev-1", new_review(self.locked)),
                         staged=self.stage("wf_review-1")))
        self.assertTrue(all(a["clean"] for a in report["agents"]))
        self.assertEqual(report["staging_problems"], {})
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertIn("the run audit found the executor unclean",
                      report["executor_problems"][SLUG])
        self.assertIn(f"{SLUG}: the executor's clearance was not carried", text)

    def test_audit_run_fails_when_no_review_came_back(self):
        """Both audits of 2026-12-23: the loop covered only papers with a
        reviewer result, so a reviewer that died, or one never started
        because its copy was not staged, left audit-run clean and
        successful with nothing reviewed."""
        died = self.run_dir("wf_died", ("rev-1", None), staged=self.stage("wf_died"))
        status, report, text = self.audit_command(died)
        self.assertTrue(all(a["clean"] for a in report["agents"]))
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertEqual(report["review_problems"], {SLUG: ["no reviewer result"]})
        self.assertEqual(text.count(f"{SLUG}: nothing was reviewed: no reviewer result"), 2)
        # The real command, refused, as the gate step's transcript records it.
        copy = self.root / "scratch" / "full" / "review"
        copy.mkdir(parents=True)
        (copy / "stale.txt").write_text("left over", encoding="utf-8")
        unstaged, printed = self.root / "runs" / "wf_unstaged", io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            self.assertEqual(lane.main(["stage-review", str(self.dir), "--to", str(copy)]), 1)
        self.gate_step(unstaged, SLUG, printed.getvalue(), errored=True)
        status, report, _ = self.audit_command(unstaged)
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertEqual(report["review_problems"],
                         {SLUG: ["no reviewer result", "no successful stage-review record"]})

    def test_the_real_staging_output_passes_the_audit(self):
        """What the stage-review command prints is what the audit reads from
        the gate step's transcript; the other tests hand it a record made in
        Python, which would hide a key the command stopped printing."""
        copy, printed = self.built_args()["papers"][0]["review_dir"], io.StringIO()
        with contextlib.redirect_stdout(printed), \
                mock.patch.object(lane, "BOX_ROOT", str(self.root / "sealed")):
            self.assertEqual(lane.main(["stage-review", str(self.dir), "--to", copy,
                                        "--config", str(self.config_path)]), 0)
        review = json.loads(printed.getvalue())["box_review"]
        patcher = mock.patch.object(lane, "boxed_evidence",
                                    lambda *_: boxed_reader(review=review))
        patcher.start()
        self.addCleanup(patcher.stop)
        run = self.run_dir("wf_review-1", ("rev-1", new_review(self.locked)),
                           staged={"review_dir": copy})
        self.gate_step(run, SLUG, printed.getvalue())
        with mock.patch.object(lane, "BOX_ROOT", str(self.root / "sealed")):
            status, report, text = self.audit_command(run)
        self.assertEqual((status, report["clean"]), (0, True), text)
        staging = lane.read_record(self.dir, lane.RUN_AUDIT_FILE)["staging"]
        self.assertTrue(staging["verified"])
        self.assertEqual({k: staging[k] for k in STAGING_KEYS},
                         {k: json.loads(printed.getvalue())[k] for k in STAGING_KEYS})

    def test_a_fault_in_the_second_paper_alone_fails_the_run(self):
        """A run of two papers, the first sound throughout: the audit reaches
        the second, and names it and only it."""
        second = self.add_second_paper()

        def run(name: str, payload: dict | None, stray: bool = False,
                unstaged: bool = False) -> tuple[int, dict, str]:
            path = self.run_dir(name, ("rev-a", new_review(self.locked)),
                                staged=self.stage(name))
            other = {"box_review": BOX_REVIEW, **lane.stage_review(
                second, self.root / "scratch" / name / SECOND / "review")}
            if stray:
                other["staged_copy_sha256"] = "0" * 64
            if unstaged:
                self.gate_step(path, SECOND, "ERROR: not empty", errored=True)
            else:
                self.run_dir(name, ("rev-b", payload), slug=SECOND,
                             staged={key: other[key] for key in (*STAGING_KEYS, "box_review")})
            return self.audit_command(path)
        review = {**new_review(self.locked), "paper_slug": SECOND}
        faults = ("staging_problems", "executor_problems", "review_problems",
                  "attempt_problems")
        status, report, text = run("wf_sound", review)
        self.assertEqual((status, report["clean"]), (0, True), text)
        for name, options, fault, reason in (
                ("wf_stray", {"payload": review, "stray": True}, "staging_problems",
                 "are not the copy that was staged"),
                ("wf_died", {"payload": None}, "review_problems", "no reviewer result"),
                ("wf_unstaged", {"payload": None, "unstaged": True}, "review_problems",
                 "no successful stage-review record")):
            with self.subTest(name=name):
                status, report, _ = run(name, **options)
                self.assertEqual((status, report["clean"]), (1, False))
                self.assertEqual({key: list(report[key]) for key in faults if report[key]},
                                 {fault: [SECOND]})
                self.assertIn(reason, " ".join(report[fault][SECOND]))

    def test_audit_run_fails_when_an_attempt_folder_is_missing(self):
        """Astra's review of the fixes, finding 1: a paper with a review but
        no attempt folder (moved aside, or a wrong output root) was skipped,
        and the command said clean without checking its copy or its
        executor. Both papers here have a sound review."""
        second = self.add_second_paper()
        other = {"box_review": BOX_REVIEW, **lane.stage_review(
            second, self.root / "scratch" / "wf_gone" / SECOND / "review")}
        path = self.run_dir("wf_gone", ("rev-a", new_review(self.locked)),
                            staged=self.stage("wf_gone"))
        self.run_dir("wf_gone", ("rev-b", {**new_review(self.locked), "paper_slug": SECOND}),
                     slug=SECOND,
                     staged={key: other[key] for key in (*STAGING_KEYS, "box_review")})
        second.rename(self.root / "moved-aside")
        status, report, text = self.audit_command(path)
        self.assertTrue(all(a["clean"] for a in report["agents"]))
        self.assertEqual((status, report["clean"]), (1, False))
        self.assertEqual(list(report["attempt_problems"]), [SECOND])
        # On the terminal and in the rendered report.
        self.assertEqual(text.count(f"{SECOND}: the attempt was not audited: no folder at"), 2)

    def test_the_built_prompts_name_no_blinded_record_and_real_commands(self):
        """The args the lane builds, run through the workflow. Until the
        reviewer was boxed its prompt listed every blinded entry; now it can
        open only the sealed files, and that list would only tell it what
        exists. The gate prompt's two commands must parse with the lane's own
        parser."""
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        config["blinding"]["forbidden_substrings"] = ["wiki/", "an-earlier-run"]
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        self.config = lane.load_config(self.config_path)
        args = self.built_args()
        prompts = {c["phase"]: c["prompt"] for c in run_workflow(args)["calls"]}
        entries = ["wiki/", "an-earlier-run", *lane.withheld_records(self.config)]
        self.assertEqual(len(entries), 19)
        self.assertEqual([e for e in entries if e in prompts["Review"]], [])
        self.assertNotIn(str(self.dir), prompts["Review"])
        paper, commands = args["papers"][0], []
        for line in prompts["Gate"].splitlines():
            words = line.strip()
            if words.startswith("venv/bin/python scripts/reproduction-lane.py "):
                commands.append(lane.build_parser().parse_args(shlex.split(words)[2:]))
        self.assertEqual([c.func for c in commands],
                         [lane.cmd_check_attempt, lane.cmd_stage_review])
        check, stage = commands
        self.assertEqual((str(check.attempt_dir), str(check.plan), check.image,
                          check.launch_commit, check.forbid_sha256),
                         (str(self.dir), str(self.dir / lane.PLAN_FILE), paper["image_tag"],
                          paper["executor"]["launch_commit"], [paper["paper_pdf_sha256"]]))
        self.assertEqual((str(stage.attempt_dir), str(stage.to), str(stage.config)),
                         (str(self.dir), paper["review_dir"], str(self.config_path)))

    def test_every_papers_withheld_records_are_blinded(self):
        """Two papers: the second's records are blinded as the first's are,
        under its attempt and in its copy, for either paper's reviewer."""
        second = self.add_second_paper()
        copies = [Path(p["review_dir"]) for p in self.built_args()["papers"]]
        self.assertEqual(len(lane.withheld_records(self.config)), 34)
        for folder in (self.dir, second, *copies):
            path = folder / lane.RULINGS_FILE
            found = self.blinding_of("adversarial-reviewer-boxed", path)["contaminating"]
            self.assertEqual([c["path"] for c in found], [str(path)])
        self.assertEqual(len(self.blinding_of(
            "adversarial-reviewer-boxed", second / lane.GATE_FILE)["contaminating"]), 1)
        self.assertEqual(self.blinding_of(
            "adversarial-reviewer-boxed", copies[1] / lane.GATE_FILE)["contaminating"], [])

    def test_rulings_on_the_replaced_review_lapse(self):
        """Output side (Shawn, 2026-10-31): rulings follow the review, and
        attempt 04's show it, since its obligations were discharged on the
        earlier review's findings and three executor-side rulings cite them
        too. Once a review-only audit makes a new review the review of
        record, every issue the attempt holds is unruled (the gate's, the
        transcript audit's, and the executor's), and admission says so for
        each record. Ruled again, they hold through a re-audit of the same
        run, and lapse again for a later review-only run. The earlier
        rulings stay in the file as history."""
        report = json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))
        cited = [r["issue_id"] for r in lane.load_rulings(self.dir)
                 if r.get("kind") == "flag" and "reviewer" in r.get("note", "")]
        self.assertGreaterEqual(len(cited), 3, cited)

        def unruled() -> set[str]:
            rulings = lane.load_rulings(self.dir)
            return {i["id"] for i in lane.attempt_issues(self.dir, report).values()
                    if lane.ruling_for(i, rulings) is None}
        self.assertEqual(unruled(), set())
        held = set(lane.attempt_issues(self.dir, report))
        before = len(lane.load_rulings(self.dir))
        payload = new_review(self.locked)
        staged = self.stage("wf_review-1")
        doc = self.audit("wf_review-1", payload, staged=staged)
        everything = set(lane.attempt_issues(self.dir, report))
        self.assertEqual(unruled(), everything)
        # The executor's and the transcript audit's issues are among them.
        self.assertTrue({i for i in held if i.startswith(("escalation:executor:", "host-run:"))}
                        <= unruled())
        # Admission counts every issue of each record as unruled.
        transcript = lane.read_record(self.dir, lane.AUDIT_FILE)["issues"]
        reasons = " | ".join(lane.admission(self.dir, None)["reasons"])
        for count, record in ((len(report["issues"]), "unruled issue(s)"),
                              (len(transcript), "unruled transcript-audit issue(s)"),
                              (len(doc["issues"]), "unruled run-audit issue(s)")):
            self.assertIn(f"{count} {record}", reasons)
        self.rule_unruled()
        self.assertEqual(unruled(), set())
        self.assertEqual(len(lane.load_rulings(self.dir)), before + len(everything))
        self.audit("wf_review-1", payload, staged=staged)
        self.assertEqual(unruled(), set())
        self.audit("wf_review-2", new_review(self.locked), "rev-2")
        self.assertEqual(unruled(), set(lane.attempt_issues(self.dir, report)))

    def test_a_changed_review_in_the_same_run_keeps_no_ruling(self):
        """The full review's F4: under one run, workflow run, and agent, a
        review whose provenance finding changed kept 17 of attempt 04's 18
        rulings, 4 of them discharged obligations, and the gate report's
        binding. The identity covers the accepted payload, so every issue
        waits for a ruling on the new content, and the gate must run again.
        An identical re-audit still keeps every ruling."""
        payload = new_review(self.locked)
        staged = self.stage("wf_review-1")
        self.audit("wf_review-1", payload, staged=staged)
        report = self.authoritative_gate()
        self.rule_unruled()

        def ruled() -> set[str]:
            rulings = lane.load_rulings(self.dir)
            return {i["id"] for i in lane.attempt_issues(self.dir, report).values()
                    if lane.ruling_for(i, rulings) is not None}
        everything = set(lane.attempt_issues(self.dir, report))
        self.assertEqual(ruled(), everything)
        self.audit("wf_review-1", json.loads(json.dumps(payload)), staged=staged)
        self.assertEqual(ruled(), everything)
        self.assertEqual(report["review_binding"], lane.replacing_review(
            lane.read_record(self.dir, lane.RUN_AUDIT_FILE)))
        # A finding that raises no issue of its own.
        changed = json.loads(json.dumps(payload))
        changed["dimensions"]["provenance"]["findings"] = ["the wrapper was not checked"]
        self.audit("wf_review-1", changed, staged=staged)
        self.assertEqual(ruled(), set())
        self.assertNotEqual(report["review_binding"], lane.replacing_review(
            lane.read_record(self.dir, lane.RUN_AUDIT_FILE)))

    def test_evidence_citing_the_gate_report_binds_the_staged_one(self):
        """The full review's F3: a concern and a method row citing
        gate-report.json were fingerprinted with the attempt's report, which
        the authoritative gate then rewrites, so an identical re-audit lost
        both rulings. They bind the report the reviewer was handed, however
        the path is spelt, and still do once the scratch copy is gone. Other
        evidence is read from the attempt as before."""
        payload = new_review(self.locked)
        payload["concerns"][0]["evidence"] = [lane.GATE_FILE, "comparisons/comparison.json"]
        row = next(r for r in payload["method_assessment"] if r["target_id"] == "T13")
        row["evidence"] = [f"./{lane.GATE_FILE}"]
        cited = ("review-concern:C1", "method-disagreement:T13")
        staged = self.stage("wf_review-1")
        self.audit("wf_review-1", payload, staged=staged)
        report = self.authoritative_gate()
        self.rule_unruled()

        def lapsed() -> list[str]:
            rulings = lane.load_rulings(self.dir)
            return [i["id"] for i in lane.attempt_issues(self.dir, report).values()
                    if lane.ruling_for(i, rulings) is None]
        self.assertEqual(lapsed(), [])
        again = self.audit("wf_review-1", payload, staged=staged)
        self.assertEqual(lapsed(), [])
        files = {i["id"]: i["files"] for i in again["issues"] if i["id"] in cited}
        self.assertEqual(files[cited[0]][lane.GATE_FILE], staged["gate_report_sha256"])
        self.assertEqual(files[cited[1]][f"./{lane.GATE_FILE}"], staged["gate_report_sha256"])
        self.assertEqual(files[cited[0]]["comparisons/comparison.json"],
                         lane.sha256_file(self.dir / lane.COMPARISON_FILE))
        shutil.rmtree(staged["review_dir"])
        self.assertTrue(self.audit("wf_review-1", payload, staged=staged)["staging"]["verified"])
        self.assertEqual(lapsed(), [])

    def test_an_audit_without_the_payload_digest_inherits_no_ruling(self):
        """An audit that never recorded the reviewer's payload digest cannot
        say which review its rulings were made on, so it binds its issues
        apart from any review that can, the same way each time it is read.
        An execute-mode audit binds nothing, with the digest or without."""
        audit = self.audit("wf_review-1", new_review(self.locked))
        bare = json.loads(json.dumps(audit))
        del bare["roles"]["reviewer"]["payload_sha256"]
        self.assertIsNotNone(lane.replacing_review(bare))
        self.assertNotEqual(lane.replacing_review(bare), lane.replacing_review(audit))
        self.assertEqual(lane.replacing_review(bare),
                         lane.replacing_review(json.loads(json.dumps(bare))))
        execute = lane.read_record(ATTEMPT_04, lane.RUN_AUDIT_FILE)
        self.assertIsNone(lane.replacing_review(execute))
        del execute["roles"]["reviewer"]["payload_sha256"]
        self.assertIsNone(lane.replacing_review(execute))

    def test_binding_is_idempotent_for_the_reviews_own_issues(self):
        """The new review's issues were bound to its identity when audited
        (F2); reading them bound again leaves their fingerprints as
        recorded, so rulings made on the run audit's records apply."""
        doc = self.audit("wf_review-1", new_review(self.locked))
        report = json.loads((self.dir / lane.GATE_FILE).read_text(encoding="utf-8"))
        read = lane.attempt_issues(self.dir, report)
        own = [i for i in doc["issues"] if "review_identity" in i["files"]]
        self.assertTrue(own)
        for issue in own:
            self.assertEqual(read[issue["id"]]["fingerprint"], issue["fingerprint"])

    def test_a_gate_checked_before_the_audit_is_refused_at_adjudication(self):
        """The ordering seam (found at the 2026-11-01 handoff): checked before
        the review-only audit, as the runbook first ordered it, the gate reads
        the replaced review's rulings (14 admitted, none unruled, where
        admission sees every issue unruled once the audit stands), and
        adjudicate would keep that figure as history. It refuses such a
        report; re-run after the audit, the gate reads the new review's
        binding and adjudication proceeds. A later review-only run makes the
        report stale again. Credit never rested on the figure."""
        payload = new_review(self.locked)
        staged = self.stage("wf_review-1")
        early = self.authoritative_gate()
        self.assertEqual((early["verdict"], early["review_binding"],
                          early["coverage_admitted"]["unruled_issues"]), ("pass", None, []))
        self.assertGreater(early["coverage_admitted"]["targets_admitted"], 0)
        self.audit("wf_review-1", payload, staged=staged)
        gate_ids = {i["id"] for i in early["issues"]}
        self.assertEqual(self.unruled_gate_issues(early), gate_ids)
        # Persisted before the rulings: bound across the two runs, with only
        # the issues waiting, so a second, forced persistence is needed.
        run = self.run_dir("wf_review-1", ("rev-1", payload))
        self.persist(run)
        early_review = json.loads((self.dir / lane.REVIEW_FILE).read_text(encoding="utf-8"))
        self.assertFalse(early_review["admission"]["eligible"])
        self.assertEqual(self.binding_reasons(early_review["admission"]["reasons"]), [])
        self.rule_unruled()
        self.persist(run, force=True)
        with self.assertRaisesRegex(lane.LaneError, "re-run check-attempt"):
            lane.adjudicate(self.dir)
        late = self.authoritative_gate()
        identity = lane.replacing_review(lane.read_record(self.dir, lane.RUN_AUDIT_FILE))
        self.assertEqual(late["review_binding"], identity)
        # The report's own issue records keep the gate's fingerprints.
        self.assertEqual(late["issues"], early["issues"])
        result = lane.adjudicate(self.dir)
        self.assertEqual(result["history"]["gate_checked_at"], late["checked_at"])
        # A later review-only run replaces the review the report was read
        # against, so the report is refused again until the gate re-runs.
        self.audit("wf_review-2", new_review(self.locked), "rev-2")
        with self.assertRaisesRegex(lane.LaneError, "checked under another review of record"):
            lane.adjudicate(self.dir)

    def test_an_execute_mode_attempt_keeps_its_rulings(self):
        """The original attempt, whose run audit is its execute run's, binds
        nothing to a review: every issue keeps its ruling and its adjudicated
        result still verifies."""
        report = json.loads((ATTEMPT_04 / lane.GATE_FILE).read_text(encoding="utf-8"))
        audit = lane.read_record(ATTEMPT_04, lane.RUN_AUDIT_FILE)
        self.assertIsNone(lane.replacing_review(audit))
        # Its report predates review_binding; absent reads as bound to none.
        self.assertNotIn("review_binding", report)
        self.assertEqual(lane.review_bound(report["issues"], audit), report["issues"])
        rulings = lane.load_rulings(ATTEMPT_04)
        self.assertTrue(all(lane.ruling_for(i, rulings) is not None
                            for i in lane.attempt_issues(ATTEMPT_04, report).values()))
        stored = lane.verify_adjudicated(ATTEMPT_04)
        self.assertEqual((stored["coverage"]["targets_credited"],
                          stored["coverage"]["targets_enumerated"]), (13, 18))

    # -- whatever came after the earlier review ------------------------------

    def given(self, run: str, said: str) -> tuple[str, str, dict[str, str]]:
        """All that a reviewer is given: its agent type (so its tools), its
        prompt, and the digest of each sealed file. ``said`` is what the gate
        step reported, from the attempt's own gate report."""
        review = run_workflow(self.built_args(), said=said)["calls"][1]
        files = self.seal(run)[1]
        return review["agentType"], review["prompt"], {n: f["sha256"] for n, f in files.items()}

    def test_the_reviewer_is_given_the_same_whatever_came_after(self):
        """Every record that followed the earlier review is rewritten, and the
        gate step reports other findings: nothing that the reviewer is given
        may change. So no part of one can reach it by the list, a file's
        content, or the prompt."""
        before = self.given("wf_before", "")
        self.assertEqual(before[0], "adversarial-reviewer-boxed")
        told = {"payload": {"overall": "TELLTALE", "summary": "TELLTALE"}, "issues": ["TELLTALE"],
                "rulings": [{"issue": "x", "decision": "admissible", "reason": "TELLTALE"}]}
        for name in (lane.REVIEW_FILE, lane.RULINGS_FILE, lane.AUDIT_FILE, lane.ADJUDICATED_FILE,
                     f"{lane.SUPERSEDED_DIR}/wf_old/{lane.REVIEW_FILE}"):
            (self.dir / name).parent.mkdir(parents=True, exist_ok=True)
            (self.dir / name).write_text(json.dumps(told), encoding="utf-8")
        # The executor's result stays bound, or nothing could be staged.
        paths = [self.dir / n for n in (lane.EXECUTION_FILE, lane.RUN_AUDIT_FILE, lane.GATE_FILE)]
        execution, audit, gate = (json.loads(p.read_text(encoding="utf-8")) for p in paths)
        execution["payload"] = {"summary": "TELLTALE"}
        audit["roles"]["executor"]["payload_sha256"] = lane.json_digest(execution["payload"])
        audit["roles"]["reviewer"], audit["issues"] = {"overall": "TELLTALE"}, ["TELLTALE"]
        gate["coverage_admitted"], gate["review_binding"] = {"reasons": ["TELLTALE"]}, "TELLTALE"
        for path, record in zip(paths, (execution, audit, gate)):
            path.write_text(json.dumps(record), encoding="utf-8")
        after = self.given("wf_after", "TELLTALE")
        self.assertNotIn("TELLTALE", after[1])
        self.assertEqual(before, after)

    def test_an_attempt_changed_since_its_review_is_not_sealed(self):
        def change(_copy: Path) -> None:
            with (self.dir / "log.md").open("a", encoding="utf-8") as stream:
                stream.write("added later\n")

        with self.assertRaisesRegex(lane.LaneError, "executor result cannot be bound"):
            self.seal("wf_changed", change)


class ReviewerDefinitionTests(unittest.TestCase):
    """What the reviewer's own definition may say."""

    # A run or paper the definition has no reason to name. Its text reaches
    # every reviewer outside any blinding, and the scans before a launch look
    # for file names, so a result told in a sentence passed them twice.
    EARLIER_RUN = re.compile(r"pilot|attempt[- ]0\d|herskind", re.IGNORECASE)

    AGENTS = REPO_ROOT / ".claude" / "agents"

    def definition(self, name: str) -> tuple[dict, str]:
        """An agent definition's settings and its text."""
        import yaml
        _, front, text = (self.AGENTS / f"{name}.md").read_text(encoding="utf-8").split(
            "---\n", 2)
        return yaml.safe_load(front), text

    def test_no_definition_names_an_earlier_run(self):
        for name in ("adversarial-reviewer", "adversarial-reviewer-boxed"):
            text = (self.AGENTS / f"{name}.md").read_text(encoding="utf-8")
            self.assertEqual(self.EARLIER_RUN.findall(text), [], name)
        # The sentence that v1.4.2 removed ended so (its result is not repeated).
        self.assertRegex("in the\n     gate 1.3.1 pilot.", self.EARLIER_RUN)

    def test_the_two_reviewers_differ_only_where_they_must(self):
        """The boxed reviewer has the same instructions, but for how it reads
        (Shawn, 2026-12-25: a second definition). The differences are kept in a
        file: a change to either definition fails here until the same change is
        made to the other, or the file is made anew on purpose."""
        import difflib
        plain, boxed = ((self.AGENTS / f"{name}.md").read_text(encoding="utf-8").splitlines(True)
                        for name in ("adversarial-reviewer", "adversarial-reviewer-boxed"))
        found = "".join(difflib.unified_diff(plain, boxed, "adversarial-reviewer",
                                             "adversarial-reviewer-boxed", n=0))
        kept = REPO_ROOT / "tests" / "fixtures" / "boxed-reviewer.diff"
        self.assertEqual(found, kept.read_text(encoding="utf-8"))
        import yaml
        registry = yaml.safe_load((REPO_ROOT / "manifest.yaml").read_text())["agent_definitions"]
        for key in ("version", "model"):
            self.assertEqual(registry["adversarial-reviewer"][key],
                             registry["adversarial-reviewer-boxed"][key])
        self.assertEqual(lane.receipt_keys("adversarial-reviewer"),
                         lane.receipt_keys("adversarial-reviewer-boxed"))

    def test_the_boxed_reviewer_has_the_box_and_nothing_else(self):
        """The server is started as the definition says, from another folder."""
        front, text = self.definition("adversarial-reviewer-boxed")
        tools = [t.strip() for t in front["tools"].split(",")]
        audit = lane.load_module("review_box_audit", "scripts/review-box-audit.py")
        self.assertEqual(set(tools), set(audit.TOOLS))
        self.assertIs(front["omitClaudeMd"], True)
        self.assertNotIn("$CORPUS_ROOT", text)
        self.assertNotIn(".claude/projects", text)
        (name, server), = front["mcpServers"][0].items()
        self.assertTrue(all(t.startswith(f"mcp__{name}__") for t in tools))
        self.assertIn("$HOME" + lane.BOX_ROOT.removeprefix("~"), server["args"][-1])
        with tempfile.TemporaryDirectory() as home:
            env = {key: value for key, value in os.environ.items()
                   if key in ("XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")}
            done = subprocess.run(
                [server["command"], *server["args"]], cwd="/", text=True, capture_output=True,
                input='{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}\n', timeout=60,
                env={**env, "HOME": home, "PATH": "/usr/bin",
                     "CLAUDE_PROJECT_DIR": str(REPO_ROOT)}, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        listed = json.loads(done.stdout)["result"]["tools"]
        self.assertEqual({f"mcp__{name}__{t['name']}" for t in listed}, set(tools))


class ReviewWorkflowTests(unittest.TestCase):
    """The review-only workflow script against the lane's contracts."""

    SOURCE = WORKFLOW.read_text(encoding="utf-8")

    def test_prompt_lines_match_the_lane(self):
        line = next(r for r in self.SOURCE.splitlines() if "`Provenance: run" in r)
        rendered = line[line.index("`") + 1:line.rindex("`")]
        rendered = rendered.replace("${run_id}", "r").replace("${launch_commit}", COMMIT) \
            .replace("${effort}", "high")
        self.assertIsNotNone(lane.PROVENANCE_RE.search(rendered))
        self.assertIn("`Paper: ${p.slug}\\n`", self.SOURCE)
        # The reviewer is granted no write root, and the gate checks the
        # executor's commit, against which its sealed records were made.
        self.assertNotIn("Attempt directory:", self.SOURCE)
        self.assertIn("--launch-commit ${p.executor.launch_commit}", self.SOURCE)
        self.assertIn("stage-review ${p.attempt_dir} --to ${p.review_dir}", self.SOURCE)

    def test_the_checksum_guard_is_the_lanes(self):
        payload = {"mode": "review-only", "papers": [{"note": "ü & 'q' \"x\" \\ \n 🦴"}]}
        block = self.SOURCE[self.SOURCE.index("const { args_checksum, ...UNSUMMED } = ARGS"):
                            self.SOURCE.index("if (COMPUTED !== args_checksum)")]
        result = run_node(f"const ARGS = {json.dumps(dict(payload, args_checksum='x'))};\n"
                          f"{block}\nprocess.stdout.write(COMPUTED)")
        self.assertEqual(result.stdout, lane.args_checksum(payload), result.stderr)

    def dry_run(self, staged: bool, box_review: str = "b" * 64) -> dict:
        """Run the workflow under node with stub agents; returns its result
        and the prompts each phase was given."""
        paper = {"slug": SLUG, "attempt": 4, "attempt_dir": "/repo/a/attempt-04",
                 "plan_path": "/repo/a/attempt-04/reproduction-plan.json",
                 "plan_sha256": "p" * 64, "approval_path": "/repo/a/attempt-04/x.json",
                 "target_ids": ["T01", "T02"], "paper_pdf": "/c/vor.pdf",
                 "paper_pdf_sha256": "f" * 64, "supplements": [], "deposits": [],
                 "run_notes": "", "image_tag": "llmr-x", "review_dir": "/s/review",
                 "box_papers": ["/review/paper/vor.pdf", "/review/paper/meta.json"],
                 "executor": {"run_id": "r0", "workflow_run": ORIGINAL_RUN, "agent_id": "e1",
                              "payload_sha256": "d" * 64, "launch_commit": "e" * 40}}
        args = {"mode": "review-only", "run_id": "r1", "attempt": 4, "effort": "high",
                "run_config": "/repo/run-config.yaml",
                "launch_commit": COMMIT, "agent_types": {"reviewer": "adversarial-reviewer-boxed"},
                "receipt_keys": {"reviewer": ["framework"]}, "rulings": [],
                "schemas": {"review": {"type": "object"}}, "repo_root": "/repo",
                "blinding": {"forbidden_substrings": ["wiki/"], "cross_paper_slugs": []},
                "papers": [paper], "skipped": []}
        args["args_checksum"] = lane.args_checksum(args)
        return run_workflow(args, staged, box_review)

    def test_the_reviewer_reads_only_the_staged_copy(self):
        run = self.dry_run(staged=True)
        phases = [c["phase"] for c in run["calls"]]
        self.assertEqual(phases, ["Gate", "Review"])
        prompt = run["calls"][1]["prompt"]
        self.assertIn("/review/attempt/reproduction-plan.json", prompt)
        self.assertIn("Review identity: " + "b" * 64 + "\n", prompt)
        self.assertIn("/review/paper/vor.pdf", prompt)
        self.assertNotIn("/c/vor.pdf", prompt)
        self.assertEqual(prompt.count("/s/review"), 1)  # the line that audit-run reads
        self.assertIn("--to /s/review --config /repo/run-config.yaml", run["calls"][0]["prompt"])
        self.assertIn(f"workflow run {ORIGINAL_RUN}", prompt)
        self.assertEqual(lane.REVIEW_COPY_RE.search(prompt).group(1), "/s/review")
        self.assertNotIn("/repo/a/attempt-04", prompt)
        self.assertIsNotNone(lane.PROVENANCE_RE.search(prompt))
        self.assertIn("--launch-commit " + "e" * 40, run["calls"][0]["prompt"])
        self.assertEqual(run["result"]["summary"][0]["review"], "QUALIFIED")

    def test_nothing_is_reviewed_unless_the_files_were_sealed(self):
        """A reviewer with no identity could read nothing, and could still answer
        (the probe of 2026-12-24)."""
        for box_review in ("", "b" * 63, "B" * 64, "b" * 64 + "\n"):
            with self.subTest(box_review=box_review):
                run = self.dry_run(staged=True, box_review=box_review)
                self.assertEqual([c["phase"] for c in run["calls"]], ["Gate"])
                self.assertTrue(any("not sealed" in i for i in run["result"]["human_queue"]))

    def test_nothing_is_reviewed_without_a_staged_copy(self):
        run = self.dry_run(staged=False)
        self.assertEqual([c["phase"] for c in run["calls"]], ["Gate"])
        self.assertTrue(any("not staged" in item for item in run["result"]["human_queue"]))

    def test_the_workflow_takes_no_host_path_for_the_paper(self):
        """The prompt prints ``box_papers`` as they come."""
        real = lane.args_checksum
        for bad in ([], ["/c/vor.pdf"], ["/review/paper/x.md"],
                    ["/review/paper/vor.pdf", "/c/notes.md"]):
            def with_bad(args: dict, bad: list = bad) -> str:
                args["papers"][0]["box_papers"] = bad
                return real(args)
            with self.subTest(bad=bad), mock.patch.object(lane, "args_checksum", with_bad), \
                    self.assertRaisesRegex(AssertionError, "box_papers must name"):
                self.dry_run(staged=True)

    def test_the_reviewer_is_the_boxed_one_and_is_told_to_escalate(self):
        """Without its tools a reviewer can still answer, so it is told not to."""
        review = self.dry_run(staged=True)["calls"][1]
        self.assertEqual(review["agentType"], "adversarial-reviewer-boxed")
        self.assertIn("set status ESCALATE", review["prompt"])


if __name__ == "__main__":
    unittest.main()
