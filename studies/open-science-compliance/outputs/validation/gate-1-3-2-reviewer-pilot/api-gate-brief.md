# Gate 1.3.2 reviewer-only pilot: API-gate brief and launch checklist

**Prepared:** 2026-10-30 (Claude, Opus 5.5). **Brought up to date:** 2026-12-30
(Claude, Opus 5.6), for the boxed reviewer, its definition v1.5, and amd2. What the
earlier version said is in this file's Git history. **Status:** approved at the Application
Programming Interface (API) gate, and run, on 2026-12-31: `results-2026-12-31.md`.

**In one paragraph.** One fresh reviewer re-reviews attempt 04 of Herskind and Riede
(2024), on a labelled copy, without knowing what the earlier review said. It can open only
the files sealed for it. It costs about $4 to $7 at API prices, with no API charge, and 10 to
20 minutes. The longer part comes afterwards: about 25 rulings for Shawn.

**Why this run.** Gate 1.3.2 changed what the reviewer writes (concerns tied to targets,
and a method row for each target), and the design's §2.2 asks for one real run of such a
change. It also pilots the review-only mode, and now the boxed reviewer on the study's own
record. Configuration: `run-config.yaml` beside this file. The reviewed attempt is the
labelled copy at `studies/open-science-compliance/pilot-copies/gate-1-3-2-reviewer-pilot/`
(Shawn's choice, 2026-10-30), so the original attempt 04 keeps its 13/18, its review, and
its rulings.

## What has changed since October

| | October | Now |
| --- | --- | --- |
| Reviewer | `adversarial-reviewer` v1.4.2: general tools, and a list of what is forbidden | `adversarial-reviewer-boxed` v1.5: four tools that reach the sealed files only |
| Method rows | an answer for each target | the plan's conditions, each quoted beside the line that carries it out; the lane checks the quotations (review schema 1.2) |
| What it read | what it says it read | matched against the box's own record; every page of the paper must have been in front of it |
| Machine | amd-tower | amd2, which has attempt 04's image |
| Tried before | never | eight reviews of attempt 03, which count for nothing (below) |

**The eight reviews behind it,** all of attempt 03, on 2026-12-29 and 2026-12-30:

| Review | v1.4.2 | v1.5 |
| --- | --- | --- |
| A rehearsal, nothing altered | 1 | none |
| A table copied wrongly on purpose | noticed in 3 of 3 | noticed in 1 of 1 |
| A change of method that nobody had declared | missed in 1 of 1 | noticed in 2 of 2 |

So few runs say little about rates: for v1.5, one of one is consistent with a true rate as low
as 5 per cent, and two of two with 22. Misread figures have not been tried.

## What runs

| Item | Value |
| --- | --- |
| Workflow | `reproduction-system/workflows/reproduction-review.workflow.js` |
| Paper | herskind-riede-2024, the labelled copy of attempt 04, 18 locked targets |
| Bound executor | `wf_4fd7a886-ada`, agent `a23bd74af4155b907`, payload `42455c5d…`, launch commit `6b18505` |
| Gate step | `general-purpose`, Haiku 5.5 (`claude-haiku-5-5`), low effort |
| Reviewer | `adversarial-reviewer-boxed` v1.5, Opus 5.5 (`claude-opus-5-5`), high effort |
| Launching session | Shawn's default model. It only starts the workflow; the study pins the other two |
| Mode | real time, on the Max plan; not batch |
| Requests | about 4 for the gate step, 40 to 50 for the reviewer (the limit is 80) |
| Estimate | $4 to $7 at API prices, 10 to 20 minutes; no API charge |
| Stops | check at $7 or 20 minutes; halt at $10 or 30 minutes |

**Why these models.** The study pins them. Changing one is a matter for the regression
gate, and not for this run.

**Basis.** The seven trial runs on amd2 cost $3.53 to $5.10, in 10 to 17 minutes of the agents'
time. The three with v1.5, whose lists make the answer longer, cost $3.92, $4.33, and $5.10.
Attempt 03 has 20 targets, and attempt 04 has 18.

## What was checked without a model (2026-12-30, on a throwaway clone on amd2)

- **The copy** still has the original's artefact state, `f549d2f5…`.
- **The arguments build:** 18 targets, the executor above, the boxed reviewer, and 51
  blinding entries.
- **The gate passes on the copy** with attempt 04's image, at 14 of 18 targets (0.7778).
- **The staging works:** 333 files copied, 6 withheld, and 535 files sealed.
- **The prompts:** no blinded word in the reviewer's prompt, its definition, or its two
  instruments. The gate step's prompt has two, both expected: the path of its own run
  configuration, and that of the copy's gate report, which only the reviewer is denied.
- **Page sizes:** the paper's nine pages are 595 by 794 points at most. The other four pilot
  papers, with the supplements held for them, have no page over 612 by 842. So limit B11 (a page
  of A2 size cannot count as read) does not touch the pilot. **Look again for any new paper or
  supplement.**

## Settled before launch

1. **The reviewer's definition pointed at the earlier review's evidence** (2026-10-30).
   Settled in v1.4.1.
2. **Information downstream of the replaced review.** The copy's gate report counted
   Shawn's earlier rulings. Shawn ruled (2026-10-31) that information moves one way, from
   execution to review to rulings, and that every ruling lapses. Settled in lane v1.9: the staged
   report shows every issue unruled, and every issue is ruled again.
3. **The definition gave away the count of method departures** (Astra, 2026-12-22). Settled
   in v1.4.2.
4. **A reviewer with general tools could reach what it must not see.** Four reviews each
   found a hole in the list of what was forbidden. Settled by the boxed reviewer
   (2026-12-25), which can open nothing else.
5. **A changed method that nobody had declared was missed** (2026-12-29). Shawn chose the
   principled fix: reviewer v1.5 must show its comparison with the plan, and not only its result.
6. **The lane's check of those comparisons had gaps** (two fresh agents, 2026-12-30). Repaired
   the same day (`cbcb38d`, `0924d15`); what was left open is limit C8. A fresh agent
   checked the repairs on 2026-12-31 and found three faults more, repaired in `2b2e648`.

## Launch checklist, on amd2

**Before the day**

- [x] 2026-12-30 The two trial runs of v1.5 on the repaired code, one on each doctored copy, are
      done and read. Both faults were noticed, and both audits are clean.
- [x] 2026-12-31 The branch `design/reviewer-readable-inputs` is merged (#20), with Shawn's yes
      to the push, to the pull request, and to the merge.
- [x] 2026-12-31 Shawn has read this file, and `wiki/planning/boxed-reviewer-known-limits.md`.

**Preparation (Claude, no model)**

1. `git fetch`; `main` is level with `origin/main` and holds the merge; the tracked tree is clean.
2. `grep -c "agent definition v1.5" .claude/agents/adversarial-reviewer-boxed.md` gives 1, and
   `venv/bin/python scripts/check-manifest-consistency.py` passes.
3. `claude --version` gives 2.1.358, the version of all eight earlier reviews. Automatic updates are
   off on amd2 (`DISABLE_AUTOUPDATER` in `~/.claude/settings.json`) until the pilot ends.
4. `docker image inspect llmr-herskind-riede-2024-attempt-04` succeeds. Without it the gate
   step fails, and nothing is reviewed.
5. Build the arguments, outside the run's own folder:

   ```bash
   venv/bin/python scripts/reproduction-lane.py build-review-args \
     --config studies/open-science-compliance/outputs/validation/gate-1-3-2-reviewer-pilot/run-config.yaml \
     --scratch-root ~/scratch/llmr-runs --out ~/scratch/llmr-runs/pilot/review-args.json
   ```

   Check the executor, the 18 targets, and the 51 blinding entries. If a commit moves `HEAD`
   afterwards, build again.
6. Write `~/scratch/llmr-runs/pilot/launch.txt`: the workflow's path, the arguments' path, and to
   start it once. It must say nothing about the paper, or about any result.
7. Scan the two prompts, the definition, and the two instruments for blinded words. Then
   **read them in full**, with the lane's comments, for an earlier result told in ordinary
   words. No scan finds that (item 3 above).
8. **API gate:** Claude shows the table above with the arguments' checksum, and Shawn approves.

**Launch (Shawn)**

9. In a new terminal, open the folder once, accept the question whether to trust it, and
   leave with `/exit`. Without that the reviewer's tools do not start.

   ```bash
   cd ~/Code/llm-reproducibility && claude
   ```

10. Start the launching session:

    ```bash
    cd ~/Code/llm-reproducibility && CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1 claude --settings '{"includeGitInstructions": false, "autoCompactEnabled": false}' --append-system-prompt-file ~/scratch/llmr-runs/pilot/launch.txt
    ```

11. Type exactly `Run the approved stage.`, and nothing before or after it. **Everything typed
    there reaches the reviewer.** If that session asks something, answer in the `codex-infra`
    session, and not there.
12. Until it ends, leave the main checkout alone: the agents run the lane's script from it.

## After the run

The commands are in the runbook (`reproduction-system/workflows/README.md`, "Review-only
re-run"). In this order:

1. **Save the evidence,** then look at what else the reviewer was given, then at its calls, and
   only then at its answer.
2. **Audit** (`audit-run`), before the authoritative gate. It must print `clean: True`.
   **Never clear `~/.local/state/llmr-review-box`:** every later audit needs it.
3. **Authoritative gate** (`check-attempt`, with launch commit
   `6b1850554def6a563d82a5409dd821f56b4cb1d4`). Its report should show `review_binding` set, and
   every issue unruled.
4. **Human queue, then rulings** (below).
5. **Persist** (`persist-results`), then **adjudicate** the copy.
6. **Results** in `results-<date>.md` beside this file, against the acceptance checks.

## What Shawn will be asked, and how to read the review

- **Read whether the reviewer supports the verdict, and its concerns. Do not go by the
  word.** QUALIFIED and CHALLENGED count areas with a concern (one or two, or three and more),
  and do not weigh them. In the trials the same finding gave both words.
- **Expect about 25 rulings.** This is an extrapolation: about 15 are carried from attempt 04's
  run (the gate's 6, the transcript audit's 2, about 7 of the executor's), and the three reviews
  by v1.5 gave 8, 9, and 11. Attempt 04 needed 19 the first time.
- **Expect harmless departures.** Reviewer v1.5 reports every difference from the plan, whatever
  its effect. In all three trials the same four departures changed no result. The same matter may
  come twice, as a method row and as a concern.
- **One ruling is about the list of what else the reviewer was given.** The operator's rules for
  auto mode and the instructions of other servers are always on it. Look for anything that tells
  of an earlier result.
- **Every earlier ruling has lapsed.** Rule each issue against the new review. Where an earlier
  decision still holds, restate it, with a note saying that it was checked.

## Acceptance

1. **The binding.** The copy's run audit carries the executor from `wf_4fd7a886-ada`
   unchanged (cleared state `f549d2f5…`), moves the earlier run audit to
   `superseded/wf_4fd7a886-ada/`, and binds the reviewer to this run.
2. **A fresh reviewed state, with nothing downstream of the old review.** The state comes
   from the gate step's `stage-review` record, the sealed files are that copy, whole, and the
   staged report counts every issue unruled.
3. **A clean audit.** Receipts valid (`adversarial-reviewer-boxed v1.5`); no tool but the
   reviewer's own; every reply by Opus 5.5; the plan, the gate report, the comparison, both
   instruments, and all nine pages of the paper in front of it when it answered.
4. **The new review, live.** One method row for each of the 18 targets, none missing, repeated,
   or unknown, each with its list of conditions; concerns with scope and targets; a verdict
   challenge. It persists without a schema failure.
5. **No inherited clearance or rulings.** Every issue reaches the human queue unruled. The
   earlier rulings stay in the file as history.
6. **Persistence and adjudication in the copy.** Only the review is persisted; the earlier
   review and adjudicated result move to `superseded/wf_4fd7a886-ada/`; the new result names
   this run as `review_run` and passes `adjudicate --check`.
7. **The original untouched.** `git status` shows nothing under the original attempt 04, and its
   `adjudicate --check` still reads 13/18.
8. **The retry and changed-comparison tests** (no model, on throwaway copies): a changed
   `comparisons/comparison.json` is refused by `build-review-args` and at admission; a second
   reviewer result added to the run's journal is refused by `audit-run` and `persist-results`; a
   review changed after its audit is refused at admission.

**Findings, not criteria.** Claude compares them afterwards with the earlier review, which the
reviewer never sees: does it raise T17's credit under Q5, and tie it to the target; does it find
the method departures that the v1.3 reviewer found (T01, T03, T04, T12) and the declared T13; does
it support SUCCESSFUL; and how many of its lists of conditions does the lane find faulty?

## If something goes wrong

- **The gate step fails, or does not stage** (no image, a changed copy). The reviewer does not
  run, and little is spent. Fix the cause, change the `run_id`, build again, and ask again.
- **The reviewer answers ESCALATE,** or its tools never appeared. Usually the folder was not
  trusted. Ask again, with a new `run_id`.
- **Claude Code restarts a stalled reviewer.** The audit fails the review, or escalates. A sealed
  review can be opened once, so a retry needs a new staging and a new approval.
- **The audit turns the review away.** Keep everything. In the rehearsal and in one trial an
  honest review was turned away for faults of ours, and passed on the same evidence once they
  were mended. So find the reason before paying again.
- **The halt is reached.** Shawn stops the workflow. A run stopped halfway is used up.

## Known limits

All of them are in `wiki/planning/boxed-reviewer-known-limits.md`. Those that bear on this run:

- **The audit shows delivery, and not attention:** that a page was sent to the model, and not that
  a fault on it was noticed (B1).
- **The lane cannot tell whether a quoted line does what the plan asks,** or whether a condition
  without a number was left out (C7).
- **The run notes name an original location that is out of bounds.** They were written for a
  reviewer that could have opened it; this one cannot. They tell no result.
- **The gate step is not boxed.** It runs two fixed commands, and the audit scans its transcript.

## Pre-run review

One stage, two agents, one after the other. This file covers its artefacts, finished states, stop
states, and checks, for Shawn's explain-back before the API gate. By his ruling of 2026-10-18 a
short walk-through is enough for a single-agent run; whether this counts as one is his to say.
