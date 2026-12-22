# Gate 1.3.2 reviewer-only pilot: API-gate brief and launch checklist

**Prepared:** 2026-10-30 (Claude, Opus 5.5), on zbook, on main after PRs
#14 and #15 merged (`37a3fe7`); the labelled copy is `2a3d577` and the
configuration `5084dd0`. **Status:** not approved and not launched. Shawn
approves at the API gate, from a fresh Claude Code session on amd-tower.
The two decisions found in preparation are settled (see "Settled before
launch"); the launch waits on PR `fix/review-only-independence` (lane
v1.9) merging, after Astra's review.

**Why this run.** Gate 1.3.2 changed what the reviewer writes
(`adversarial-reviewer` v1.4: target-scoped concerns and a method row per
locked target), and the design's §2.2 asks one real run of such a change.
Criterion 4 (Fable's proposal, Astra's scope) makes that run the review-only
mode on attempt 04: one reviewer spawn, binding the original executor
result, a fresh reviewed state, a fresh reviewer identity and audit, and
the retry and changed-comparison tests. It also pilots the mode itself
(lane v1.8, run audit 1.2, `reproduction-review.workflow.js` v1.0).
Configuration: `run-config.yaml` beside this file. The reviewed attempt is
the labelled copy at
`studies/open-science-compliance/pilot-copies/gate-1-3-2-reviewer-pilot/`
(Shawn's choice, 2026-10-30), so the original attempt 04 keeps its 13/18,
its review, and its rulings.

## What runs

| Item | Value |
|---|---|
| Workflow | `reproduction-system/workflows/reproduction-review.workflow.js` v1.0 |
| Paper | herskind-riede-2024, the labelled copy of attempt 04 |
| Bound executor | `wf_4fd7a886-ada`, agent `a23bd74af4155b907`, payload `42455c5d…`, launch commit `6b18505` |
| Agents and models | 1 mechanical gate step (`general-purpose`, `claude-haiku-5-5`, effort low); 1 governed `adversarial-reviewer` v1.4.2, `claude-opus-5-5`, effort high |
| Mode | real-time workflow on the Max plan, priced API-equivalent; not batch |
| Spawns | 2 (no planner, no executor; Docker only for the gate's image check) |
| API requests | about 4 for the gate step and 30 to 45 for the reviewer |
| Estimate | $3.50 to $5.50 API-equivalent; 8 to 15 minutes |
| Tripwires | check progress at $5.50 or 15 minutes; halt at $8.25 or 22.5 minutes |

**Basis.** Attempt 04's own review, in the gate 1.3.1 pilot re-run
(`wf_4fd7a886-ada`, audit `../gate-1-3-1-pilot-rerun/audit-wf_4fd7a886-ada.json`):
the v1.3 reviewer cost $3.3045 over 31 requests and 464.7 seconds (32,396
output tokens, 5.97 million input-side tokens), and its gate step $0.0092
over 4 requests. The v1.4 reviewer reads the same artefacts and writes more:
a method row for each of 18 targets and a scoped concern list. The range
allows 5 to 65 per cent more than the basis. The tripwires follow the
runbook's rule: check at the top of the estimate, halt at 1.5 times it.

## What the preparation checked (2026-10-30, no API cost)

- **The copy.** 339 files, `diff -r` clean against the original, artefact
  state `f549d2f5…` equal to the original's, and `carried_executor` binds
  the cleared executor with no problems.
- **The gate on the copy.** `check-attempt` with the executor's launch
  commit, run on a throwaway copy without the image, passes at gate 1.3.2
  with six issues, every one matched by attempt 04's existing rulings (none
  unruled).
- **The args.** `build-review-args` on the committed tree binds the
  executor above, 18 locked targets, image `llmr-herskind-riede-2024-attempt-04`,
  and receipt keys `pipeline-invariants` and `adversarial-review-framework`;
  it wrote nothing outside its `--out`.
- **The prompts.** Both prompts rendered from those args (workflow run
  under node with stubbed agents): no blinded substring outside the
  blinding instruction. The gate's two commands pass the lane's own scan
  clean.
- **The staging.** `stage-review` of the copy into a scratch folder: 333
  files copied, 6 withheld, state equal. The staged copy holds only
  pre-review records (the approval note dates from plan time, the gate
  report from the original run).

## Settled before launch

1. **The reviewer's own definition pointed at the earlier review's
   evidence.** `.claude/agents/adversarial-reviewer.md` gave, as its
   example of an evidence path, `comparisons/t17-cluster-objects-vs-table3.csv`
   (added in `2ccda2e`, gate 1.3.2 criterion 1): a real file in attempt 04
   and the evidence the earlier review cited for its central concern (T17's
   credit under ruling Q5), pushed to every reviewer outside any blinding.
   The prompt scan could not see it. **Settled:** Shawn chose a v1.4.1 on
   main (2026-10-30); `9527f1b` names `comparisons/comparison.json`
   instead, and its version note names no outcome.
2. **Information downstream of the replaced review.** The gate step
   re-gates the copy, whose rulings file holds Shawn's rulings, so the
   report's `coverage_admitted` read 14 of 18 admitted with nothing unruled
   (the first reviewer saw 0 of 18, with 7 unruled); four of those rulings
   discharge obligations on the earlier reviewer's findings. Every
   production re-review meets the same, since F4 requires a fully ruled
   attempt. And the carried rulings themselves rested on the replaced
   review: besides the four discharges, three executor-side rulings cite
   its findings (line 27's tolerated statement, T13, T05's PAPER_ERROR).
   **Settled:** Shawn ruled (2026-10-31) that information moves one way,
   from execution to review to rulings, and asked for both halves, with
   every ruling lapsing. Lane v1.9 (PR `fix/review-only-independence`): the
   staged gate report shows every issue unruled, as the first reviewer saw
   it, and the audit refuses one that shows rulings; once the review-only
   audit makes the new review the review of record, every issue the copy
   holds is bound to it and is ruled again (design note, "Independence of a
   re-review").
3. **The definition also gave away the count of method departures.** It told
   every reviewer how many departures the executor had declared in the gate
   1.3.1 pilot, and out of how many. That run is attempt 04, and the count is
   what this pilot asks a fresh reviewer to find. Both scans missed it, since
   they look for names and markers and this was a sentence. Astra's full review
   of PR #17 found it (F1, 2026-12-22). **Settled:** Shawn chose a v1.4.2
   (2026-12-23), with the sentence removed from the definition and from a
   comment in the lane script, which a reviewer can read.

## Launch checklist (in a fresh session on amd-tower)

A fresh session loads the reviewer definition from main, and amd-tower holds
attempt 04's image.

1. `git fetch`, then confirm main is level with origin and contains
   `5084dd0` and the merge of PR `fix/review-only-independence` (lane v1.9
   and reviewer v1.4.2); the tracked tree is clean.
2. Confirm the definition and the lane on disk, and the manifest:
   `grep -c "agent definition v1.4.2" .claude/agents/adversarial-reviewer.md`
   (expect 1), `grep -c "Version:\*\* 1.9" scripts/reproduction-lane.py`
   (expect 1), and `venv/bin/python scripts/check-manifest-consistency.py`.
3. Confirm the image: `docker image inspect llmr-herskind-riede-2024-attempt-04`
   succeeds. Without it the gate step fails and nothing is reviewed.
4. Build the args (no API cost):
   `venv/bin/python scripts/reproduction-lane.py build-review-args --config studies/open-science-compliance/outputs/validation/gate-1-3-2-reviewer-pilot/run-config.yaml --scratch-root ~/scratch/llmr-runs --out ~/scratch/llmr-runs/gate-1-3-2-reviewer-pilot-2026-11-args.json`.
   Keep the args file outside the run's scratch folder, so the staging
   folder starts empty. Check the executor binding above, 18 targets, and
   51 blinding entries (34 configured, 17 added by the lane: 9 withheld
   records under the attempt, its own gate report among them, and 8 inside
   the review copy). If a commit moves `HEAD` after this, rebuild.
5. Re-render and scan the prompts, then grep the reviewer's definition
   and its two pushed instruments for the blinding list and attempt 04's
   markers (runbook step 3, both scans). One hit is expected: the gate
   step's prompt names the copy's `gate-report.json`, which only the
   reviewer is forbidden. Then read the definition and the
   two instruments in full for any earlier result stated in prose, which
   no scan finds (item 3 above). The 2026-11-01 scan called v1.4.1 clean,
   and it was not. Read the lane script's comments the same way.
6. API gate: present the table above with the args checksum; Shawn
   approves.
7. Launch: the Workflow tool with `scriptPath` set to the committed workflow
   file and `args` set to the built JSON, unedited, in direct reply to a
   typed approval. The relayed launch message reaches the reviewer:
   Shawn's go-ahead should be exactly `Run the approved stage.`, since the
   launch word rule (an operational follow-up) is not yet built, and the
   audit flags any other message for a ruling.
8. During the run, leave the main checkout alone: the agents run the lane
   script from it.

## After the run (runbook, "Review-only re-run")

In this order, with `CFG` the configuration above and `COPY` the copy's
attempt directory:

1. **Audit, before clearing the scratch folder:** `audit-run --config $CFG
   --run-dir <workflow run dir>`. It verifies the staged copy by re-hashing
   it, and makes the new review the review of record. If the copy does not
   verify, the command fails and names the reasons: keep the scratch folder.
2. **Authoritative gate, after the audit:** `check-attempt $COPY --plan $COPY/reproduction-plan.json --image llmr-herskind-riede-2024-attempt-04 --launch-commit 6b1850554def6a563d82a5409dd821f56b4cb1d4`.
   Its report should show `review_binding` set and every issue unruled
   (0 admitted). Run before the audit, it would read the replaced review's
   rulings, and `adjudicate` would refuse it (lane v1.9, runbook
   "Review-only re-run" step 5).
3. **Human queue** (`human-queue`), then **rulings** (`rule-flags`), drafted
   with their target and verdict parts at ruling time. Every issue is
   unruled after the audit (lane v1.9): about 15 carried from the earlier
   run (the gate's 6, the transcript audit's 2, and about 7 of the
   executor's) plus the new review's. Rule each against the new review;
   restate an earlier decision only where it still holds, with a note
   saying so. Check the transcript before ruling any "possibly a blinded
   read" warning admissible.
4. **Persist** (`persist-results`), then **adjudicate** `$COPY`.
5. **Results** in `results-<date>.md` beside this brief, against the
   acceptance checks below.

## Acceptance

1. **The binding.** The run audit in the copy carries the executor from
   `wf_4fd7a886-ada` unchanged (its cleared state `f549d2f5…`), moves the
   earlier run audit to `superseded/wf_4fd7a886-ada/`, and binds the
   reviewer to this run.
2. **A fresh reviewed state, nothing downstream of the old review.** The
   reviewed state comes from the gate step's `stage-review` record;
   `audit-run` re-hashes the staged copy and its gate report, finds the
   report counting every issue unruled, and checks the reviewer's prompt
   named that copy.
3. **A clean audit.** Receipts valid (`adversarial-reviewer v1.4.2`), no
   contaminating access by either agent, no writes outside scope.
4. **The v1.4 review, live.** One method row per locked target (18), none
   missing, duplicated, or unknown; concerns with scope and targets; a
   verdict challenge. It persists without a schema or row failure.
5. **No inherited clearance or rulings.** Every issue reaches the human
   queue unruled: the new review's concerns, method rows, and verdict flag,
   and every issue carried from the earlier run (the gate's, the transcript
   audit's, and the executor's), whose earlier rulings stay in the file as
   history.
6. **Persistence and adjudication in the copy.** Only the review is
   persisted; the earlier review and adjudicated result move to
   `superseded/wf_4fd7a886-ada/`; the new adjudicated result names this run
   as `review_run` and passes `adjudicate --check`.
7. **The original untouched.** `git status` shows nothing under the
   original attempt 04, and its `adjudicate --check` still reads 13/18.
8. **The retry and changed-comparison tests** (mechanical, no spend, on
   throwaway copies of the post-run copy and run directory): a changed
   `comparisons/comparison.json` is refused by `build-review-args` and at
   admission; a second reviewer result appended to the run's journal is
   refused by `audit-run` and `persist-results`; a review payload changed
   after its audit is refused at admission.

**Findings, not criteria** (compared afterwards, by the orchestrator, with
the earlier review, which stays withheld from the reviewer): does the v1.4
reviewer raise T17's credit under Q5, and target-scope it; does it find the
method departures the v1.3 reviewer found (T01, T03, T04, T12) and the
declared T13; does its verdict challenge support SUCCESSFUL.

## Stop states

- **Receipts invalid** (for example a stale definition): the session loaded
  the wrong reviewer. The pilot is void; rerun from a fresh session, with a
  new API approval.
- **Contaminating access** by either agent: the run is unusable as a
  blinded test; record it, and rule on a rerun.
- **The gate step fails or does not stage** (no image, a changed copy): the
  reviewer does not run and little is spent. Fix the cause, change the
  `run_id` (the staging folder must start empty), rebuild, and take a new
  API approval.
- **Tripwire at 1.5 times the estimate:** halt the workflow; a run stopped
  halfway is used up.

## Known limits of the blinding

- **Recorded paths.** Two reviewable records in the copy name the
  original attempt's location (`plan-approval.json`'s `plan_file`;
  `lane-records/build-01/build.json`'s build context). Following one is a
  contaminating access (checked with the lane's scan); the run notes tell
  the reviewer to resolve such paths against its review copy. Printing
  either with Bash gives a "named in command output" warning, ruled on the
  transcript.
- **The copy's reviewable files are readable.** They are byte-identical to
  the staged copy, so reading them conveys nothing. One file differs: the
  copy's own `gate-report.json` holds the ruled figures, where the staged
  one shows every issue unruled. It is blinded from the reviewer, as are the
  copy's withheld records and the whole original attempt.
- **The blinding instruction names the withheld records**, by design, so
  the reviewer knows what not to open.
- **The lane script is readable**: the gate step runs it. The check of
  2026-10-30 called it free of outcomes, and it was not: five comments told
  what earlier runs had found. They were reworded on 2026-12-23. A few
  technical comments still name the paper's pilot, with no result.
- **The labelled copy's folder is not blinded whole, only its withheld
  records by name.** A search over the folder can print a withheld record's
  text and raise no alarm (runbook, "Known limits"). In this run the gap is
  wider for the Grep tool: the audit cuts a path it returns at the first
  number between hyphens, and `gate-1-3-2-reviewer-pilot` holds one, so
  even a result that names a withheld record is not recognised.
- **Git history and PRs #13 to #15** describe the conclusions; neither is
  path-blinded, as for earlier runs. The audit flags blinded path names in
  command output, and the reviewer is told never to seek earlier reviews.

## Pre-run review

Two spawns in one stage, about ten to fifteen minutes. The handoff of
2026-10-30 asks for a pre-run review before the API gate; this brief covers
its artefacts, finished states, stop states, and verification stack, for
Shawn's explain-back.
