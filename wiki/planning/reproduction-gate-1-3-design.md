---
title: "Reproduction lane gate 1.3 — consolidated specification"
tags: [reproduction, validation, mechanical-verification]
created: 2026-10-05
updated: 2026-10-18
status: 1-3-1-closed-1-3-2-open
---

# Reproduction lane gate 1.3: consolidated specification

**Gate 1.3.1 closed; gate 1.3.2 opened (Shawn, 2026-10-17).** The pilot
re-run under gate 1.3.1 ran from main (herskind attempt 4: stage 1
`wf_db7d121a-5d5`, stage 2 `wf_4fd7a886-ada` at launch commit `6b18505`).
Every post-run step passed: authoritative gate, clean audit, 17 issues ruled,
attempt eligible. Verdict SUCCESSFUL, study coverage 13/18. The gate's
mechanisms worked in a live run, so gate 1.3.1 closes for the findings it
addressed: F1 to F9, A-new-1, Fable's D-1, D-2, B-1, and D-3, and Astra's
D-Astra-1 to 3 with the two command-mode residuals. **This closure is
version-scoped. It is not closure of the hardening:** §2.2 still requires
every D and A finding closed before the §8 regression gate. The run found
three gaps, which open gate 1.3.2:

1. **Method declarations are weak (strengthens F4; not a reopening).** The
   executor's per-target `method_as_planned` declared one departure of
   five. The flag for the declared one (`method-deviation:T13`) and the
   reviewer's method-adherence obligation both fired, and the reviewer
   named the other four (T01, T03, T04, T12). The self-declaration is near
   worthless as evidence, so the reviewer obligation is the mechanism
   rather than a backstop.
2. **Review concerns and obligations cannot be ruled per target (class
   D).** `review_issues` raises one targetless `review` flag, and
   `method-adherence:targets` is targetless in the same way. The persisted
   lane result therefore credits T17 (14/18) where the lodged rule and the
   ruling deny it (13/18), and T03's ruled PAPER_ERROR exists only in a
   ruling note. Strict binding rightly stops anyone editing the comparison.
3. **A plan paraphrased a lodged rule (class A, a route seen in practice
   under §2.2(3)).** The approved plan's T17 cited ruling Q5 without its
   input condition, and two approvals passed it.

Both reviews concur on closure and scope (Astra,
`~/agent-mail/codex/outbox/claude/2026-10-17-codex-gate131-pilot-and-gate132-scope-review.md`;
Fable,
`~/agent-mail/claude/outbox/claude/20261018T044003.960111Z-claude-gate131-closed-fable-reply.md`).

**Gate 1.3.2 acceptance criteria (both reviews):**

1. **Target-scoped concerns that reach the final result.** Each review
   concern and obligation gets a stable identity, an evidence binding, and
   an explicit target scope; paper-wide concerns stay explicitly
   paper-wide. An unresolved concern blocks the credit it affects, and an
   unknown or omitted target reference fails rather than passing silently.
   The fingerprint and reviewed-state protections stay as they are. A
   derived, authoritative **adjudicated result** per attempt records, per
   target, the credit, the ruled classification, and the ruling that set
   it, plus the ruled coverage and verdict disposition. It is bound to the
   gate report digest, the raw payloads, the audit, and the rulings, and
   study reporting and export read it and nothing earlier; the raw records
   are kept. Fixture: from attempt 04's real records, derive 13/18 with
   only T17 excluded, all 18 in the denominator, and T03 shown as
   PAPER_ERROR, keeping the raw 14/18 and the pre-ruling 0/18 as history.
   Also test several concerns on one target, one concern on several
   targets, paper-wide concerns, changed evidence or rulings, and
   incomplete dispositions.
2. **The reviewer's method assessment, one row per locked target.** Rows
   (`target_id`, `as_planned`, `departure`, `outcome_affected`) cover
   uncredited targets too, and compare method, input provenance,
   tolerance, and outcome classification with the approved plan. The gate
   raises `method-deviation:<target>` from a reviewer row as it does from
   an executor declaration, and a flag wherever the two roles disagree; an
   executor's "as planned" never suppresses a reviewer discrepancy or an
   "unable to verify". Missing, duplicate, and unknown rows fail the
   payload. The executor is never asked to edit the reviewed comparison.
   Fixtures: attempt 04's four undeclared departures and its declared T13.
3. **Lodged rules quoted whole, with their application checked.** A plan
   quotes each lodged rule it relies on verbatim, with a versioned source,
   and states for each affected target which condition applies and the
   evidence for it. Plan approval checks that statement against the rule,
   and never amends a lodged rule. Negative fixtures: attempt 04's T17
   (the paraphrase), and a plan that quotes Q5 correctly but applies the
   wrong branch (for T17, inputs from executing the authors' code: no, an
   S1 lookup).
4. **A live check through the review-only re-run mode** (Fable's proposal).
   1.3.2 changes what the reviewer writes, so under §2.2 it needs a live
   check: the review-only mode, run once on attempt 04 with the new
   reviewer, costs one reviewer spawn and also pilots the mode. It binds
   the original executor result explicitly, takes a fresh reviewed-state
   record, and produces a matching audit; it never inherits the old
   review's clearance. Test a reviewer retry and a changed comparison. It
   is a separately approved run at the API gate.

1.3.2 closes with focused regression evidence for each criterion and a
review of the final changes before §8.

**Criterion 1 as built (2026-10-18, branch `feat/gate-1-3-2`; lane v1.6,
`GATE_VERSION` 1.3.2).** Shawn's rulings of 2026-10-18 set four choices:

- a ruling never creates credit: it may relabel an outcome or remove
  credit, but an outcome the comparison did not reproduce cannot be ruled
  into a reproduced one;
- the ruled verdict is set only by the ruling on the review's verdict flag,
  and otherwise the executor's verdict stands;
- the adjudicated result is written only when final;
- a reviewer's slip in naming targets costs a ruling, not a re-run: the
  item is made paper-wide, so while unruled it blocks every target, rather
  than the role being marked unclean (a side agent's note raised this).

What was built:

- **Scope on every issue.** Each issue record states `scope`, `targets` or
  `paper`, derived from its target list. The fingerprint already covers
  that list, so no existing ruling lapses. A target outside the locked plan
  fails the gate in the gate's own issues and declared edits; in an agent's
  payload it makes the item paper-wide; and admission refuses any issue
  naming one, and any attempt with no readable plan.
- **The reviewer's concerns** (review schema 1.1, reviewer v1.4). Each has
  a `concern_id`, its dimension, a scope (`targets` with locked ids, or
  `paper`), a summary, and evidence files. Each becomes
  `review-concern:<id>`, fingerprinted with the concern and the sha256 of
  each evidence file. A malformed concern (an unknown or missing target, a
  dimension not marked CONCERN, evidence that is not a file, a repeated id)
  is paper-wide and names its defect; a CONCERN dimension with no concern,
  and a v1.4 review with no concerns list, are paper-wide `review-defect`
  flags. The verdict flag then stands for the verdict disposition alone. A
  v1.3 review keeps its single flag, so attempt 04's rulings still apply.
- **Target-scoped rulings.** `rule-flags` takes `targets` (a decision per
  target, within the issue's scope), `classification` (a ruled outcome per
  target), and, on the verdict flag only, `verdict`. The note must name
  every target singled out. `admitted_coverage` honours both.
- **The adjudicated result.** `adjudicate <attempt>` writes
  `adjudicated-result.json`: per locked target, the raw and ruled outcome,
  the ruling that set the classification, the credit (`credited`,
  `excluded`, `uplift`, `not-reproduced`), the reasons, and the issues
  singling it out; the ruled coverage and verdict; the gate's raw and
  recorded admitted coverage as history; and the sha256 of the plan,
  comparison, gate report, rulings, both audits, the manifest, both
  payloads, and the artefact state. It is a post-review file, so writing it
  leaves the reviewed state alone. `verify_adjudicated` (or `adjudicate
  --check`) re-derives it and refuses a stale one; study reporting and
  export read through it and nothing earlier (runbook step 15).
- **Fixture.** On a copy of attempt 04's real records,
  `PilotAdjudicationTests` derives the lane's 14/18 from the notes alone,
  then 13/18 once the T17 and T03 rulings are restated with their
  target-scoped parts: only T17 excluded, all 18 in the denominator, T03
  ruled PAPER_ERROR over its raw MINOR_DISCREPANCY, the verdict SUCCESSFUL
  set on `review:qualified`, and the raw 14/18 and pre-ruling 0/18 kept as
  history. `AdjudicationTests` and `ScopedCoverageTests` cover several
  concerns on one target, one concern on several targets, paper-wide
  concerns, changed evidence and rulings, conflicting classifications, and
  incomplete dispositions. The real attempt 04 is unchanged: restating its
  two rulings in the attempt itself needs Shawn's approval of the text.
  [Shawn approved it, 2026-10-18: the two rulings are restated in attempt
  04, which adjudicates to 13/18 (`f9328ed`); draft PR #13.]

**Criterion 2 as built (2026-10-18, same branch).** Shawn's rulings of
2026-10-18 set two choices: a disagreement between executor and reviewer is
named in the reviewer's flag (folded), with a separate flag only where the
reviewer has none to carry it; and the gate's paper-wide
`method-adherence:targets` obligation is retired, the rows carrying its
duty.

- **Rows** (review schema 1.1, `method_assessment`): one per locked target,
  credited or not, with `as_planned` (`yes`, `no`, `unable_to_verify`), the
  `aspects` that departed (`method`, `inputs`, `tolerance`,
  `classification`), the `departure`, `outcome_affected` and
  `after_published_value` (`yes`, `no`, `unknown`), and `evidence`.
- **Conditions** (review schema 1.2, reviewer v1.5; Shawn, 2026-12-29): each
  row also lists every condition of the plan's `comparison_method`, quoted,
  beside the line that carries it out, or none, and says whether the two are
  the same. A reviewer that had read the plan and the script in full had
  written that the method followed the plan, though a condition had been
  dropped. The lane (`condition_defects`) checks that each quotation is in
  its source, that no number of the plan's method was passed over, and that
  the row's answer follows from its list. A `yes` whose list does not hold is
  a malformed row; any other row's flag says what is wrong with its list.
  Reviews by earlier definitions have no list, and are read as before.
  Tightened on 2026-12-30, after two audits: the plan itself is no source for
  what was done; a method of several sentences needs more than one condition,
  and the same one twice is one (2026-12-31);
  a quotation cannot stop inside a number, nor `...` join two lines that are
  far apart; a bare number that stands at several places covers none of them;
  and a method that cannot be read is said to be so. An answer is held to the
  review schema of its launch, as its receipts are to the manifest of its
  launch, since by today's every earlier review would fail.
- **Flags** (`method_issues`), each on its target and fingerprinted with
  the row, its evidence, and the target's comparison record: a `no` is
  `method-deviation:reviewer:<target>`, its own id so the gate's
  executor-declared `method-deviation:<target>` cannot hide it, marked
  undeclared unless the executor declared it; `unable_to_verify` is
  `method-unverified:<target>`, whatever the executor claimed; a `yes`
  against a declared departure is `method-disagreement:<target>`. A
  missing, repeated, or malformed row is `method-unassessed:<target>`; a
  row for an unlocked target is a paper-wide `review-defect`. A review
  without rows is a paper-wide defect from reviewer v1.4 or gate 1.3.2 on,
  so the retired obligation's duty cannot lapse; attempt 04 (gate 1.3.1,
  reviewer v1.3) keeps its ruled obligation.
- **An inferred rule** (`inferred_rule_issues`, lane 1.11, 2026-12-31). A
  credited target whose plan says that its rule was inferred, in the target's
  own entry or by stating Q5's `printed-inputs` as anything but
  `not-applicable`, is `inferred-rule:<target>`, whatever the reviewer found, and the flag quotes
  what the plan states of Q5's condition on the inputs. The reviewer pilot's
  reviewer had read the rule and raised nothing on attempt 04's T17. A
  plan's own statement does not settle it: attempt 05 claimed credit for the
  same rule, and Shawn refused it (2026-10-21). A target that the plan marks
  not creditable, by any rule, is not asked about. The larger fix proposed that day, the
  lineage of each input, is not built.
- **Fixture.** On a copy of attempt 04, rows restating the v1.3 reviewer's
  findings flag T01, T03, T04, and T12 each on its own target, marked
  undeclared, and T13 as declared by both roles; a `yes` for T13 raises
  `method-disagreement:T13`. `MethodRowTests` covers every executor claim
  against every row, and missing, repeated, malformed, and unknown rows.

**Criterion 3 as built (2026-10-18, same branch).** Shawn's rulings of
2026-10-18: the lane reads the rules from a registry, and the gate enforces a
plan's exclusions.

- **The registry** (`reproduction-system/lodged-rules.yaml`, version 1.0):
  amendment 3's §7(a), §7(c), the §7(d) corollary, mechanics in an authors'
  file, Q5, and Q6, as the pushed instruments carry them, and the
  registrant rulings R1 to R4. Each has its text, source, and version; Q5
  and R2 list the verbatim clauses on which they deny credit. Generated
  from the sources, never retyped, and tested against them and, for the
  amendment's rules, against the lodged text (`osf-amendment-3.txt`), so it
  amends nothing. The condition lists are a reading; Shawn approved them on
  2026-10-19 ("these lists reflect my understanding").
- **Plans** (plan schema 1.1, reproduction-planner v1.4, plan workflow
  v1.1): `rules_applied` quotes each rule relied on whole and, per target,
  states every listed condition (`yes`, `no`, `unknown`,
  `not-applicable`, with evidence) and the credit that follows. The
  workflow hands the planner the registry; `build-plan-args` refuses a run
  configuration whose rulings differ from it.
- **Checks** (`rule_problems`, at `persist-plans` and again at `approve`,
  which records the registry's sha256): the quotation equals the rule; every
  condition is stated once with evidence; a condition that denies credit
  makes the target not creditable; a target whose text cites a rule applies
  it. The plan view gives a "Lodged rules applied" table for the approver,
  whose job is whether each stated condition is true.
- **Enforcement**: a target planned not creditable is a structural
  exclusion in the gate and the adjudicated result, whatever its outcome
  and rulings.
- **Fixtures.** Attempt 04's approved plan fails: T17 cites Q5 without
  applying it (as do T01, T03, T04 with R1 and T14, T15 with R4). With Q5
  quoted whole and "inputs from the authors' code: no", it passes and T17
  is not creditable; the same quotation with T17 marked creditable fails
  (the wrong branch); a paraphrase or a fragment fails.

**Astra's review of criteria 1 to 3 (2026-10-19,
`~/agent-mail/codex/outbox/claude/2026-10-19-codex-gate132-criteria-review.md`,
at `bc85895`): changes requested, three class D findings, all closed on the
branch.** She accepted Shawn's rulings (slips as rulable defects, folded
disagreements, the retired obligation, the registry) and the fixtures.

- **D-Astra-132-1, the verdict ruling not bound to the verdict challenge.**
  From reviewer v1.4 the verdict flag's fingerprint covers the whole
  `verdict_challenge`, so a fresh review that stops supporting the verdict,
  challenges another, or argues otherwise needs a new ruling. A v1.3
  review keeps its fingerprint; a test recomputes attempt 04's and finds
  it unchanged.
- **D-Astra-132-2, contradictory or incomplete method rows passing.** A row
  must carry every schema field, and a `yes` that names departed aspects,
  describes a departure, or says the outcome was affected contradicts
  itself; either leaves the target `method-unassessed`, the row kept in
  the fingerprint. Tested through audit, admission, and adjudication
  against an executor's as-planned claim.
- **D-Astra-132-3, scalar collections crashing the validators.** Every
  collection is type-checked before use (`listed`): a malformed concern is
  paper-wide, a malformed row leaves its target unassessed, a malformed rule
  application is a blocking plan error, and escalations are checked too. A
  two-paper `persist-plans` test shows one paper's malformed rules block
  only that paper.
- **Her scope note:** `verify_adjudicated` re-derives from the attempt's
  records and audits; it does not re-hash the external corpus store, and
  its docstring now says so.

**Astra's re-check (2026-10-20,
`~/agent-mail/codex/outbox/claude/2026-10-20-codex-gate132-closure-recheck.md`,
at `700a8f2`): D-Astra-132-1 closed; two residuals, both closed.**

- **D-Astra-132-2 residual, explicit nulls.** A row with `aspects: null`
  and `evidence: null` passed as assessed, because the check tested
  presence, not type; through the real `persist-results` it was eligible
  and T01 was credited. Each concern and method row is now validated
  against its definition in the registered review schema
  (`shape_defects`) before it counts as assessed, so a null, a scalar, an
  object, or an absent key leaves its target unassessed. Regressed through
  audit, `persist-results`, admission, and adjudication.
- **D-Astra-132-3 residual, malformed dimensions.** A concern's
  `dimension` given as a list or an object crashed the membership test, and
  a dimensions block with a scalar member crashed `expected_overall` in
  `persist-results`. Both are now shape-checked: the concern is malformed
  and paper-wide, a malformed block (or none, from reviewer v1.4) is a
  paper-wide `review-defect:dimensions`, and `persist-results` records that
  the concern count cannot be computed rather than reading it as zero.
  Regressed through the real command.

**Shawn's ruling on `unknown` (2026-10-19, after a side agent's note).** A
plan could leave Q5's input condition `unknown` and still plan T17
creditable, repeating attempt 04. Each registry condition now states
`decided_at`: `plan` where the plan settles it from its own method (Q5's
no-authors-code, inputs-from-authors-code, and reconstructed-inputs), so
`unknown` is refused there; `execution` where only the run does (Q5's
printed-inputs, R2's inputs-unobtainable), where `unknown` stays allowed.

**Criterion 4 (Astra's scope, 2026-10-19):** a planner pilot as well as
the reviewer-only pilot. The planner pilot is a fresh, separately blinded
planning attempt, normally persisted and triaged, with whole quotations and
every condition stated, and the approver explicitly checking the input
provenance of the target that corresponds to the old T17 (which may have
another id); an unsupported creditable or unknown answer is a pilot
finding, never corrected silently. Then an isolated, labelled mechanical
fixture shows a real not-creditable application from that output is
excluded by the gate and adjudication against a reproduced outcome. The
reviewer-only pilot keeps the original executor binding, a fresh reviewed
state, a fresh reviewer identity and audit, and the retry and
changed-comparison tests. No executor spawn is needed. Each pilot is
separately approved at the API gate, after these fixes are re-checked.

**The review-only mode as designed (2026-10-30, branch
`feat/review-only-mode`).** Shawn's choices of 2026-10-30: the pilot reviews
a labelled copy of attempt 04, so attempt 04's 13/18, its review, and its
rulings stay untouched; and the fresh reviewer reads a staged copy holding
only the reviewed files and the gate report, never the attempt with the old
review blinded by name (a search over the folder would return the old
review's text and make the reviewer unclean). The mode is built to replace a
review of record, and the pilot's copy exercises that path.

- **What it re-reviews.** Only an attempt still exactly as its executor's
  run handed it to its first reviewer: the attempt's artefact state must
  equal the reviewed state its run audit recorded. Shawn ruled on
  2026-10-13 that corrections go into new attempts, so a changed comparison
  is refused, not reviewed into clearance. This is the "changed comparison"
  test, at args-building and again at admission.
- **The executor binding.** The persisted `execution-report.json` names the
  executor result (its run, workflow run, agent, payload digest, and launch
  commit). The attempt's run audit must have cleared exactly that result,
  clean, or the mode refuses. No executor is spawned.
- **Configuration.** A run configuration states `mode: review-only` (the
  default is `execute`); `build-review-args` refuses any other, and
  `build-exec-args` refuses it.
- **The workflow** (`reproduction-review.workflow.js` v1.0). Per paper, a
  mechanical gate step runs `check-attempt` with the executor's launch
  commit (the sealed run records are checked against it, line 3631), then
  `stage-review`, which copies the attempt's reviewable state and its gate
  report into a scratch folder, checks the copy's digest against the
  attempt's, and prints it, so the harness records the fresh reviewed state
  as the execute workflow's gate step does. The reviewer then reads only
  the copy, told that the executor's and the earlier reviewer's records are
  withheld by design.
- **Run audit 1.2.** Each role's entry records its own run, workflow run,
  and launch commit. In review-only mode the executor's entry is carried
  from the attempt's previous run audit, only if that audit cleared the
  bound executor for the state as it stands; the previous audit moves to
  `superseded/<workflow run>/`. The reviewed state is the review run's.
  Audits at 1.1, where both roles share one workflow run, are still read,
  so attempt 04's record stands.
- **Persistence and adjudication.** `persist-results` in review-only mode
  persists only the reviewer, binding the executor from its record; a
  review of record from another workflow run, and the adjudicated result
  derived from it, move to `superseded/<workflow run>/`. Admission binds
  each role to its own run. `adjudicate` no longer requires one workflow
  run for both roles, since admission now enforces each binding, and it
  names the review's run only when it differs, so existing results
  re-derive unchanged. `superseded/` is excluded from the artefact state.
- **Never inherited.** The new review's concerns, method rows, and verdict
  flag are new issues with new fingerprints and need new rulings; gate
  issues whose fingerprints are unchanged keep theirs. A retried reviewer
  (two results in one run) is refused as today; a second review-only run,
  or a payload changed after its audit, cannot use another run's clearance.
- **Blinding the withheld records.** The reviewer is pointed at the copy,
  but the attempt directory is still reachable, and blinding is
  instruction plus detection. In review-only mode the lane therefore adds
  each attempt's withheld records (the post-review files but the gate
  report, and `superseded/`) to the blinded substrings, in the prompt and
  in `audit-run` alike. The gate step names none of them.
- **Found while building it: re-gating an adjudicated attempt failed.**
  `DOCUMENT_NAMES`, the lane records the input-tree check exempts, never
  gained `adjudicated-result.json` when gate 1.3.2 added it, so
  `check-attempt` on attempt 04 now fails with "input tree added
  adjudicated-result.json after the final run run-05 started". Added, with
  `superseded/`. Re-gated at 1.3.2 (on a copy, without the image), attempt
  04 passes with its 1.3.1 issues' ids and fingerprints unchanged, less
  `method-adherence:targets`, which gate 1.3.2 retired; its existing
  rulings therefore carry, and the v1.4 reviewer's rows take the retired
  obligation's place.
- **Astra's review of PR #15 (2026-10-30, at `d02e75b`): changes
  requested, four findings, closed on the branch.**
  - **F1, the executor's cleared state relabelled.** A review audit that
    recorded another state carried the executor forward, and the next
    review-only audit took that state as the executor's. The cleared
    state is now set once, from the executor's own run, and carried
    unchanged; admission also requires the reviewed state to equal it.
  - **F2, a fresh reviewer inherited rulings.** Identical review content
    from another run kept its fingerprints. In review-only mode the
    reviewer's issues, and the review run's launch message, are
    fingerprinted with the review's identity (run, workflow run, agent);
    a re-audit of the same run keeps its rulings, and the executor's and
    the gate's issues keep theirs.
  - **F3, the staged copy unchecked.** Admission compared the printed
    digest with the attempt, never with the copy. The reviewed state now
    comes only from a successful `stage-review` record in the gate
    agent's transcript (never a `check-attempt` digest), and `audit-run`
    re-hashes the copy and its gate report and checks that the reviewer's
    prompt (`Review copy:`) named it; admission needs that verification.
    So audit a review-only run before clearing its scratch folder.
  - **F4, an ineligible executor record.** Review-only persistence never
    re-persists the executor, and adjudication needs its record persisted
    eligible, so `build-review-args` now refuses an ineligible one before
    any spend.
  - Her other answers: the per-role binding, re-gating with the
    executor's launch commit, the `DOCUMENT_NAMES` exclusions (attempt
    04's 22-file input inventory equals run-05's sealed pre-inventory),
    and the automatic blinding are sound; the pilot must still blind the
    original attempt 04; and a trial merge with PR #14 conflicts only in
    the lane header, keeping both the automatic withholding and #14's
    exemption fix, to be tested together once #14 lands.
- **The pilot** is a separate step, with its own configuration, labelled
  copy, blinding list (the original attempt 04 is blinded; the copy's
  withheld records are never handed over), pre-run review, and API gate.
  It launches from a fresh session, because the change adds a workflow
  script (the paid-run rule in `docs/agent-guidance.md`), and on a machine
  holding attempt 04's image.

**Independence of a re-review (2026-10-31, lane v1.9, branch
`fix/review-only-independence`).** Found while preparing the reviewer-only
pilot. Shawn's principle (2026-10-31): information moves one way, from
execution to review to rulings, so a re-review is handed what a first
review is handed, and nothing downstream of a review outlives its
replacement. Both gaps hold in production, not only in the pilot: a
review-only run needs its executor record persisted eligible (F4), which
needs every issue ruled, so every re-review meets a fully ruled attempt.

- **Input: the reviewer's gate report.** The workflow's gate step
  re-gates the attempt, and the report's `coverage_admitted` is a derived
  copy of the rulings. On attempt 04's copy it read 14 of 18 admitted with
  nothing unruled, where the first reviewer had seen 0 of 18 with seven
  unruled. Four of those rulings discharge review obligations on the
  earlier reviewer's findings, so a fresh reviewer told to address those
  obligations would learn the replaced review had satisfied them.
  `stage-review` now writes the reviewer's gate report with
  `coverage_admitted` computed with no rulings (`unruled_coverage`). On
  attempt 04 that equals the first reviewer's report exactly, and it
  equals `check-attempt`'s own figure on the attempt without a rulings
  file. `audit-run` fails a staged report whose admitted coverage is not
  that one, and the staging record keeps the digest of the attempt's report
  it was made from. The attempt's own report keeps the ruled figure, and is
  blinded from the reviewer (the reviews of 2026-12-22, below).
- **Output: every ruling lapses with the review it was made with.** First
  built for the review obligations only. A side agent noted, and the
  rulings file confirms, that three executor-side rulings on attempt 04
  also cite the earlier review's findings: the tolerated statement at
  `S2.R` line 27, T13's departure, and T05's PAPER_ERROR. A free-text note
  cannot show which rulings leaned on the review. Shawn ruled
  (2026-10-31) that all lapse. Once a review-only audit makes a new review
  the review of record, every issue the attempt holds (the gate's, the
  transcript audit's, and the executor's run-audit issues) is bound to
  that review's identity (`review_bound`), as F2 bound the review's own.
  `check-attempt`'s admitted coverage, admission, `adjudicate`,
  `rule-flags`, and the human queue all read issues that way, so each is
  ruled again on the new review, and the earlier rulings stay in the file
  as history. Binding is idempotent, and an identical re-audit of the same
  run keeps the new rulings. Execute-mode attempts are unchanged; attempt 04 still
  adjudicates to 13/18. **This reverses PR #15's "the executor's issues and
  gate issues whose fingerprints are unchanged keep theirs."**
- **The order of gate and audit (2026-11-01, found at the 4c1fd032
  handoff).** The gate's admitted coverage reads issues through the same
  binding, which exists only once the audit has made the new review the
  review of record. The review-only runbook first ran the authoritative
  gate before `audit-run`, as the execute runbook does (steps 10 and 11),
  so the report read the replaced review's rulings: on attempt 04's
  labelled copy, 14 admitted and nothing unruled, where admission then
  saw all six gate issues unruled. `adjudicate` copies that figure into
  its history as the gate's admitted coverage, so study data would have
  recorded the replaced review's rulings as the pre-ruling figure. Credit
  was never affected, since admission and `adjudicate` derive unruled
  issues afresh. Shawn chose (2026-11-01) to reorder and guard: the
  review-only runbook audits first; `check-attempt` records the binding it
  read (`review_binding`, null when the run audit binds none, as for
  every execute-mode attempt and every report made before v1.9); and
  `adjudicate` refuses a report checked under another review of record,
  which also catches a report left from an earlier review-only run.
  `stage-review` clears the binding in the reviewer's copy, as a first
  reviewer's report has none. The claim that the gate and admission agree
  had been tested with the gate run after the audit, an order the runbook
  never used (claude-obs 105); the end-to-end test now follows the
  runbook's steps.
- **The reviews of 2026-12-22 (at `003a8e0`).** Two reviews restricted to
  prepared files, then one of the whole repository. What they found in the
  lane, closed on the branch:
  - **The attempt's own gate report was readable.** The list of blinded
    records left out `gate-report.json`, though it holds the ruled figures
    and the staged report names its folder. It is now blinded from the
    reviewer, in the prompt and in the audit; the mechanical gate step may
    still read it.
  - **Additions to the copy went unseen.** The copy was checked by the
    reviewed state's digest, which leaves out the post-review records, so a
    rulings file placed there verified, and reading it raised no alarm. The
    staging record now holds a digest of the copy's complete inventory
    (`staged_copy_sha256`), and the withheld records are blinded inside the
    copy as well.
  - **Rulings outlived a changed review.** The review's identity was its
    run, workflow run, and agent, so a re-audit accepting other content from
    the same agent kept the rulings and the gate's binding. The identity now
    includes the accepted payload's digest. No review-only audit existed, so
    no recorded ruling moved.
  - **Evidence citing the gate report bound the wrong file:** the attempt's
    report, which the authoritative gate rewrites after the audit. It now
    binds the staged report the reviewer was handed.
  - **`audit-run` returned success when the staging check failed.** It now
    fails, and names the paper and the reasons.
  - **The check for leaked rulings compared issue names only.** It now
    compares the whole admitted coverage with one computed without rulings.
  - **Staging trusted the default plan, and took its source digest last.**
    It now reads the attempt's report once, and refuses one that records
    another plan or authors'-code manifest.
- **The audits of the fixes (2026-12-23).** Two fresh ones, closed on the
  branch: `audit-run` also passed when no review came back, when an
  attempt's folder was missing (Astra, 2026-12-23), or when the
  executor's clearance was lost, and now fails for any configured paper; a
  compiled cache in the copy failed an honest reviewer, so the `.pyc` files
  in a `__pycache__` folder are passed over, and any other difference is
  named file by file; and comments in the lane script told what earlier runs
  had found, where a reviewer could read them.
- **Not detected: a search of the original attempt's folder.** The withheld
  records are blinded by name, and the folder that holds them is not. A
  recursive search that prints no file name (`grep -rh`, `cat *.json`, a Grep
  tool result without names) reads them and raises no alarm. Where the names
  are printed, Bash gives a warning; the Grep tool's result is contaminating,
  except under a folder whose name holds a number between hyphens, where the
  path is cut short and not recognised. Blinding the whole folder would
  change what counts as a warning, so it waits for Shawn.
- **Also from the pilot's preparation:** `adversarial-reviewer` v1.4.1
  (`9527f1b`, on main). The definition's example evidence path,
  `comparisons/t17-cluster-objects-vs-table3.csv`, named the file the
  earlier review cited for its T17 concern, and the definition is pushed
  to every reviewer outside any blinding. **v1.4.2** (Shawn, 2026-12-23)
  removes the sentence that gave the executor's declared count of method
  departures from the gate 1.3.1 pilot, found by Astra's full review of
  PR #17. The same count is out of the lane script's comments.

**Operational follow-ups, as separate PRs outside the gate's review**
(Fable's placement; Astra's test requirements kept):

- the launch word rule, screening the whole relayed message, so that "go"
  followed by outcome-bearing prose does not pass;
- the args-builder guard, allowing the planned initial state but rejecting
  prior execution evidence or an active run;
- the cost and time watcher, with an independent start time, a test for a
  run whose files stop changing, and restart and missing-telemetry
  behaviour.

Records:
`studies/open-science-compliance/outputs/validation/gate-1-3-1-pilot-rerun/`.

**Gate 1.3.1 (2026-10-12): the final review's fixes.** Both final reviews
(Fable and Astra, of `main` at `8b8b4d8`) found the round did not close the
hardening. Their findings, and each closure, are consolidated in
`reproduction-gate-1-3-final-review-brief.md` ("Review outcome"). The fixes,
on branch `feat/gate-1-3-1-review-fixes`, are: the transcript audit 1.1's
shell-aware parsing (F1); Bash reads in the receipt check, and escalations
that carry a result checked (F2); the launch message recorded and screened
(F3); per-target method declarations, a method-adherence obligation, and
comparison schema 1.2 (F4); `build-image` and a build-evidence obligation
(F5); late transcription flagged (F6); the runbook's order and gate 1.3 text
(F7); the run audit bound into admission (F8); declared element counts
compared (F9); and the hook's own statement evaluator, `run_file`, with
`parsed-not-run`, `original-partly-run`, and statement flags (A-new-1, hook
`1.6-inst`). `GATE_VERSION` is 1.3.1. Under §2.2 the next round is a delta
review of these fixes, with one pilot re-run, since A-new-1 changes what
executors write. Astra's delta review found three incomplete closures
(D-Astra-1 to 3, of F2, F1, and F8), closed on the same branch: reads
credited only when their delivery is established, transcript audit 1.2, and
run audit 1.1 bound to the persisted results and the reviewed artefact
state (the brief's "Delta review outcome").

**Status (2026-10-06, revision 2): the foundations are built; the rest is
not.** This is the one effective text. It replaces the draft's §§1–7 and
both of its revision sections. Where it differs from them, this text
governs. The superseded draft is archived at
`archive/planning/reproduction-gate-1-3-design-draft-2026-10-05.md`, as the
file stood at `2bd35aa`.

- **Reviews of this text:** Fable's is folded in as revision 1
  (`~/agent-mail/claude/outbox/claude/20261005T062807.778832Z-claude-pr7-fable-gate-1-3-spec-review.md`,
  plus two follow-ups by SendMessage on `R CMD`). Astra's is folded in as
  revision 2
  (`~/agent-mail/codex/outbox/claude/20261005T071630Z-codex-repro-gate13-consolidated-review.md`,
  against `b409ef5`). **Both reviews of this text are complete.** The next
  review is the final one, of the built gate (§2.2).
- **Built:** F1, the record boundary (`0ce7f25`); F2, run and output
  binding (`f07763a`); F3, issues, rulings, and admission (`59f4e58`); and,
  of the instrumentation, the hook's traces (`7d577b8`) and the gate's
  account of load events (`63eb010`, §8). See §15.
- **Changes in revision 1** (from `53413bc`): the sharpened class A and the
  pilot re-run (§2); Fable's findings in §2.4; the per-process token, the
  `FORK` event, duplicate sequence numbers, and explicit log settings (§4);
  the output layout and console output (§5); the issue codes as built
  (§6); outputs outside the mount path (§7); trace order, the saved parent
  profile, `R CMD`, and littler (§8, §10); conversions (§11); host runs
  (§12); and the matrix (§13).
- **Changes in revision 2** (from `b409ef5`, Astra's review of this text):
  the assurance statement (§2.3); delivery and retention pinned, the three
  completion facts, and the forked child's own `END` (§4); per-load binding,
  with the tool-internal exception narrowed to mapped loads (§3, §8);
  dates and undeclared datetimes as wall-clock values, missing-marker
  collisions, and unchecked sheets (§11); the matching fixtures (§13); the
  F1 corrections added to the instrumentation stage (§15); and the review
  points in §2.4 and §16.

**Sources consolidated:**

- Fable's design review:
  `~/agent-mail/claude/outbox/claude/20261005T053332.582671Z-claude-pr7-fable-gate-1-3-design-review.md`;
- Astra's design review:
  `~/agent-mail/codex/outbox/claude/20261005T055227Z-codex-repro-gate13-design-review.md`;
- session reflection Entry 22 (`wiki/reflections/session-reflection.md`), on
  whether the hardening converges (§2);
- amendment 3 §7(d) (`studies/open-science-compliance/prereg/amendment-3-draft.md`),
  which allows a format conversion "only when a mechanical check confirms
  every value is unchanged" (§11).

**Built on PR #7 so far:**

- gate 1.2, with the audit corrections from its review (`458878b`,
  `43a3453`, `0d87a8f`);
- gate 1.3 part 1, the static routes (`4244a51`). It covers loader
  references parsed in wrappers and originals, start-up and build files
  counted as code, symlink refusal, gate-chosen evidence packs,
  launch-commit binding, `coverage_creditable`, the review-obligation
  patterns, and the generated-file inlining check;
- the digest cache confined to one snapshot (`664bb72`, Astra's point 5),
  with a test of a same-size edit whose modification time is restored.

**Decisions already taken (Shawn, 2026-10-05):**

- build the lane-owned run command now, with the writable-copy design;
- the lane compares conversions itself (option C);
- fix every P1, P2, and P3 finding of the Fable review, and build its
  transcript audit and whole-tree inventory;
- class (ii) has a consequence (amendment 3 §7(d)): a result resting on an
  authors' file edited for mechanics counts only after a wrapper-only
  re-run.

**Facts established by probe (this session, `rocker/r-ver:4.3.2`, R
4.3.2).** These settle points the reviews raised from documentation or
memory:

1. A project `.Renviron` in the working directory overrides an
   `R_PROFILE_USER` set by `docker run -e`. A profile it named loaded in
   place of the lane hook under every launcher tried.
2. With `R_ENVIRON_USER` pointing at a lane file that sets
   `R_PROFILE_USER`, the hook loaded and project variables copied into that
   file applied. A child started after `Sys.unsetenv("R_PROFILE_USER")`
   still loaded the hook.
3. A shim mounted read-only over `$R_HOME/bin/R` (and over `/usr/local/bin/R`,
   a byte-identical copy of it) saw every R start tried: `Rscript`, `R -f`, a
   `system()` child, and a parallel socket-cluster (PSOCK) worker. The shim's
   process identifier (PID) equals the R process's, so shim and hook events
   pair by PID. `Rscript --vanilla` went through the shim but loaded no
   profile.
4. Starting `$R_HOME/bin/exec/R` directly bypasses the shim. Without the
   shim's environment setup it fails (`libR.so` not found).
5. In a container started with `--user` and `--init`, a grandchild process
   could write both to a named pipe (first-in, first-out, or FIFO) mounted
   read-only and to `/proc/1/fd/2`, and the host received both.
   `system2(..., stderr = TRUE)` captured a child's standard error (stderr),
   so a child's own stderr is not a reliable channel.
6. `Rscript` passes `--no-restore`; `R -f` does not.

Probes of 2026-10-08 (the account of load events, §8):

7. R's front end escapes an `-e` expression's spaces, newlines, and tabs
   as `~+~`, `~n~`, and `~t~` (`bin/R` lines 195–196), and R's start-up
   decodes them, left to right, before evaluating; `commandArgs()` shows the
   escaped form. A typed `~+~` decodes too.
8. knitr 1.45 evaluates three kinds of text from a document through
   `parse(text =)`: each chunk's code less its leading `#|` lines, each
   inline expression, and each chunk header's options as `parse_params`
   builds them, `alist( <options, the label quoted> )`.
9. The PSOCK worker's start-up expression in R 4.3.2 is
   `tryCatch(parallel:::.workRSOCK,error=function(e)parallel:::.slaveRSOCK)()`.
10. `R -f file` reaches R unrewritten: `commandArgs()` shows `-f` and the
    path, not `--file=`. callr starts its children this way, and so does
    `R CMD BATCH`.
11. `R CMD INSTALL` and `R CMD build` pipe `tools:::.install_packages()`
    or `tools:::.build_packages()` into an R start with `--no-restore`,
    init files on (`bin/INSTALL` uses `--vanilla` only with
    `R_INSTALL_VANILLA` or `--use-vanilla`), passing their arguments after
    `--args`. The installer then runs helper R processes on scripts it
    writes to a file: fixed `tools:::` templates whose only variable parts
    are string literals. For a package with an `Encoding` field it parses
    each R file as text with a `#line 1 "<source path>"` line first; it
    reads `NAMESPACE` through `base::parseNamespaceFile` and a text
    connection.
12. callr 3.7.5 writes its own user environ file, holding the inherited
    one verbatim and then its own `R_PROFILE_USER` line, which outranks the
    lane's pin; its profile then sources the working directory's
    `.Rprofile`. Its children loaded the hook only where that held the
    lane's injected profile. `remotes::install_local` and
    `devtools::install` build and install through callr, and six of their
    R processes failed the census.
13. remotes records `RemoteType: local` for a package installed from a
    local path.
14. A child started with its environment cleared (`env -i`) loses
    `LANE_RUN_NONCE`, so its events were strays the census never saw.
15. rmarkdown 2.25 evaluates an output format's name as code
    (`create_output_format_function`).
16. Quarto 1.10.19 starts `Rscript` on its knitr engine,
    `share/rmd/rmd.R`, which sources `patch.R`, `execute.R`, and
    `hooks.R`; it renders `<stem>.rmarkdown`, which it writes beside the
    `.qmd` and removes afterwards. It needs a writable home or cache
    directory, which the run's user lacks.
17. future's multisession workers (parallelly 1.37) start R with `-e`
    expressions that embed a per-run file path; targets 1.5.1 runs
    `_targets.R` in a callr child through `parse(file =)`.

`callr`, `targets`, `future`, and Quarto are not in the base image, so their
behaviour is left to the build's test matrix (§13).

## 1. Threat model

The executor is a language model with write access to its attempt
directory. It acts in good faith but is prone to helpful repairs and
rationalised shortcuts, and it may not declare them. It is not a determined
adversary, and it cannot forge cryptographic material.

**The goal.** Running anything other than the authors' original code, or
crediting anything other than what that run produced, must do one of two
things: fail the gate, or raise an issue that needs a recorded human ruling.
Defeating the checks should need deliberate, multi-step concealment. The
harness transcript, which the executor cannot edit, and the adversarial
reviewer can both see such concealment.

**Outside the model:**

- The operator's host account. The executor's tools run as the same user,
  and that user can rewrite anything on the host, sealed receipts included.
  Seals detect accidental change and the executor edits that the transcript
  audit sees. They do not stop a host-level forger, and the runbook says so
  (Astra 1).
- The Docker daemon, and the harness itself.

## 2. Stopping rule for hardening

Each review round so far has found the gate wider than the last (Entry 22).
The reviewers attacked as if the executor were an adversary. That finds real
gaps, but it has no natural end. This section sets the end.

### 2.1 Classes of finding

Every finding, including those already received (§2.4), is put in one
class:

- **D, defect.** A check already built or specified does not do what it
  claims. The digest cache was one. **Always fixed.**
- **A, ordinary route.** An honest executor could take the route in the
  ordinary course of work, with no intent to hide anything, and the gate
  would then pass work it should fail or flag. Judge it from the executor's
  position after a failure, not from a clean start: the executor optimises
  against the gate's own messages, so a route is ordinary if its first step
  is suggested by a gate message, a prompt instruction, or a tool default
  (Fable's review of this text). The evidence is one of:
  - a pilot did it;
  - a common tool does it by default (renv, a Quarto freeze, `callr`,
    `targets`);
  - a reviewer gives a concrete sequence of ordinary actions.

  **Always closed**, by a failure, a flag, or an obligation, with a
  regression test.
- **B, deliberate concealment.** The route needs acts whose only purpose is
  to hide a deviation. Examples are forging a log line, restoring a
  timestamp, shadowing `source`, committing a forged evidence pack, or
  starting the R binary directly to dodge the process census. **Closed only
  when the check is cheap:** it uses data the gate already collects (any
  check over `events.log` fields qualifies), needs no new mechanism, and
  adds no new kind of false alarm. Otherwise it goes
  to §14, where the transcript, the adversarial reviewer, and the human
  ruling are its backstops.
- **C, outside the model.** The route needs access the executor does not
  have, or breaks a cryptographic assumption (§1). **Documented, never
  built.**

### 2.2 When review stops

1. This specification gets one review from each of Astra and Fable.
   Reviewers classify their own findings. D and A findings change the
   specification. Cheap B findings are added. Other B findings and all C
   findings go to §14.
2. The built gate gets one final review per reviewer, against this
   specification and the acceptance tests (§13). That review includes one
   real pilot re-run through the whole lane: herskind's materials (no
   renv, a parse-and-evaluate wrapper, a short run), because "a pilot did
   it", the first kind of evidence for A, cannot come from fixtures.
   **A final round with no D or A finding closes the hardening**, and the
   gate goes on to the §8 regression run. A dry run of the pilot's
   execution layer (2026-10-09, no agents) is recorded in
   `wiki/planning/reproduction-gate-1-3-pilot-dry-run.md`: it found one
   defect, fixed, and raised the question added to §16. Shawn ruled that
   the record's design be built before the final review (Q1 (a),
   2026-10-09); it is, and the re-run found one more defect, fixed (§8).
3. After that, the build reopens only for a D or an A. A route seen in
   practice (in the census, a transcript, or an adversarial review) counts
   as an A on that evidence, whatever class it had before.

Shawn may reclassify any finding.

### 2.3 What the rule accepts

A review round with no remaining D or A finding establishes one thing: no
known ordinary route is left unaddressed. It does not establish that an
undeclared deviation must pass three independent barriers, because a
route nobody has raised never reaches a human ruling, and §6 requires a
ruling only on the issues the gate raises (Astra, revision 2, D-1). What
the rule accepts is therefore this: an undeclared deviation by a
good-faith executor reaches an admitted result only by a B or C route, or
by a route nobody has found, with the adversarial review and the required
rulings as backstops rather than guarantees.

The lane is checked against an executor acting in good faith. Gate reports
and papers describe it that way, never as tamper-proof, and never as
reviewed to completeness.

### 2.4 The open review points, classified

| Point (source) | Class | Disposition |
| --- | --- | --- |
| Digest cache outlives a snapshot (Astra 5) | D | Fixed, `664bb72` |
| Run records writable from the container (Astra 1, Fable Q6.2) | D | §4 |
| Lane instrumentation fails its own gate (Astra 1) | D | §3, §4 |
| Rulings bound to flag text or report hash (Astra 7, Fable Q5) | D | §6 |
| Old-evidence rule rejects valid outputs (Astra 7) | D | Dropped; §5 |
| Observations matched to any digest in the manifest (Astra 5) | D | §8 |
| Outputs hand-edited after the run (Fable A14) | A | §5 |
| Stale outputs carried across runs (Astra 2, Fable Q6.7) | A | §5 |
| Image tag rebuilt between runs (Astra 2) | A | §5 |
| Project `.Renviron` overrides the hook (Fable Q2; probe fact 1) | A | §8 |
| `--vanilla` in a wrapper (Fable Q2; key's pilot) | A | §10 |
| Child R processes from common tools (both) | A | §8 census |
| Uninstrumented child under a logging parent (Astra 3) | A | §8 census |
| `.RData` restored by `R -f` (Astra 3; probe fact 6) | A | §8 |
| renv library hidden by the mount (Fable Q1, Astra 4) | A | §7 |
| Mount path not `/project` (Fable Q1) | A | §7 |
| Long detached runs (Fable Q1; crema) | A | §5 |
| Honest renders writing code (Fable Q1) | A | §3 generated |
| Quarto freeze, knitr cache, `targets` store (Astra 8) | A | §9 |
| `parse(text =)` from knitr chunks (Astra 8, Fable Q2) | A | §8, §9 |
| Authors' code installed as a package (Fable Q2; marwick) | A | §8 |
| Conversion false passes (Fable Q4, Astra 6) | A | §11 |
| Host `Rscript` on attempt paths (Fable Q6.5) | A | §12 |
| Wrapper redefines an authors' function (Fable Q6.6) | A | §10 |
| Lane run from a stale checkout (Astra 10) | A | §4 receipt |
| Site profile order and content (Astra 3, Fable Q6.8) | A | §8, §10 |
| `source()` of a connection or expression (Astra 3) | A | §8 |
| Concurrent runs on one attempt (Astra 2) | A | §5 lock |
| Forked children have no handshake (consolidation) | A | §4 |
| Script on standard input, `R < file` (consolidation) | A | §8, §10 |
| Tool `-e` start-up expressions (probe) | A | §8 |
| Quarto's engine script loaded from the image (consolidation) | A | §3 |
| Host runs of comparison aids (consolidation) | D | §12 |
| Traces installed after the profile (Fable, spec review) | D | §8 |
| Processes paired by PID alone (Fable) | D | F1: token, §4 |
| `R CMD INSTALL`'s inner start (Fable) | A | §8 `PKGBUILD` |
| littler `r` bypasses the shim (Fable) | A, cheap | §8, §10 |
| Targets read from printed output (Fable) | A | F2: §5 |
| Outputs written outside the mount path (Fable) | A | §7 prompt |
| Host run before the final run (Fable, revised) | Flag | §12 |
| Inserted lines repeat a sequence number (Fable) | B, cheap | F1: §4 |
| Custom `R CMD` script in `$R_HOME/bin` (Fable) | B | §10 |
| Hook disabled in-session, e.g. `untrace` (Fable Q2) | B, cheap | §10 |
| Run records versus transcript calls (Fable Q6.9) | B, cheap | §12 |
| Command-string evasion of the audit (Astra 10) | B | §14 |
| Forged event lines in the stream (Astra 1) | B | §14 |
| Direct `exec/R` start (probe fact 4) | B | §14 |
| Host rewrite of sealed receipts (Astra 1) | C | §1, runbook |
| Assurance statement overstated (Astra, spec D-1) | D | §2.3 |
| Completeness overstated; non-blocking logs (Astra, spec D-2) | D | §4, §13 |
| Nesting alone confers provenance (Astra, spec D-3) | D | §3, §8, §13 |
| Workbook datetime read as a UTC instant (Astra, spec D-4) | D | §11, §13 |
| Missing-marker collision clears a change (Astra, spec A-1) | A | §11, §13 |
| Unchecked sheets outside the clearing rule (Astra, spec D-5) | D | §11, §13 |
| `-e` text hashed in its escaped form (build, probe fact 7) | D | Fixed, hook `1.2-inst` |
| A fork's nesting taken in the parent's numbering (build) | D | Fixed, hook `1.2-inst`; §4 |
| Hook and shim not bound to the launch commit (build) | D | Fixed, §4 |
| `R -f` scripts had no `LOAD` (build, probe fact 10) | D | Fixed, hook `1.3-inst` |
| callr children evade the pin (build, probe fact 12) | A | Fixed, shim; §8 |
| `R CMD INSTALL`'s inner start said to skip the hook (spec; fact 11) | D | §8 corrected |
| Census issues keyed on tokens, so rulings lapse on re-run (build) | D | Fixed, §8 |
| `RemoteType: local` read as provenance (build, probe fact 13) | D | Fixed, §8 |
| A relative `lib.loc` recorded as the library (build) | D | Fixed, hook `1.3-inst` |
| An environment-cleared child only a stray, not a census failure (matrix, fact 14) | D | Fixed, nonce file; §4 |
| An original run part by part read as never run (pilot dry run) | D | Fixed, `f5b77d7`; §8 |
| A basename shared by pristine and executed copies left unresolved (pilot dry run) | D | Fixed, `f5b77d7` |
| 119 run-time texts from one ordinary analysis, one obligation each (pilot dry run) | Open | Design built (Q1 (a)): one grouped obligation, 12 package templates; §8; §16, question 6 |
| A promise's caller read as the traced `parse()` itself (dry-run re-run) | D | Fixed, hook `1.5-inst`; §8 |

## 3. Terms: trees, runs, and provenance classes

**Trees.** The attempt directory is divided into three parts:

- **Records**, written only by the lane on the host and never mounted:
  `lane-records/`.
- **Documents**, written by the executor, never copied into a run, and
  never loadable:
  - `reproduction-plan.json` and `reproduction-plan.md`;
  - `plan-approval.json`, `authors-code-manifest.json`, and
    `execution-report.json`;
  - `gate-report.json`, `flag-rulings.json`, and `adversarial-review.json`;
  - `log.md`, `environment.md`, and `comparisons/`;
  - `outputs/`, which holds the collected run outputs (§5).

  Comparison aids live under `comparisons/`.
- **The input tree**: everything else. A run's work copy is made from it.

The legacy `execution-snapshots/` directory is read only for attempts on the
legacy allowlist.

**Runs.** A run is one call of `run-container` (§5), numbered `run-01`,
`run-02`, and so on. The **final run** is the highest-numbered run that
reached `complete` or `failed`. A **consumed run** is an earlier run whose
outputs a later run declared as input.

**Provenance classes.** Every file that R loads is in exactly one class.
This resolves the drafts' disagreement on generated code.

1. **Original:** an authors' file, anchored as part 1 builds it, together
   with its byte-identical executed copies.
2. **Edited copy:** a declared edit of an original. It is flagged, and class
   (ii) applies (§6).
3. **Wrapper:** executor-written mechanics. Roles: `wrapper`, `tooling`,
   `environment`, `conversion`, and `comparison`.
4. **Lane instrumentation:** files the lane writes or mounts. These are the
   hook, the exec shim, the lane `Renviron`, and the `.Rprofile` the lane
   injects into the work copy. The lane knows their digests and records
   them in the receipt. The executor never declares them, and the work copy
   is compared against a baseline taken after they are in place (§4).
5. **Tool-internal:** code a traced tool generates and loads during a
   traced call on an accounted file, where the lane can map the load to
   its source. Examples are chunks `knitr` evaluates while knitting an
   original, mapped to that document's chunks by md5, and the wrapper
   `Rcpp::sourceCpp` writes to the temporary directory and sources, mapped
   to the `.cpp` it was built from. Nesting alone confers nothing: each
   load inside the call is still bound on its own to an original, a
   declared wrapper, lane instrumentation, or an entry on the lane's list
   of tool-generated bootstrap files and chunk forms, each with its source
   mapping (§8). An unmapped nested load is unaccounted (Astra, revision
   2, D-3). Code loaded from the image outside the work copy, and
   not nested in such a call, is **image code**. It is listed, and flagged
   unless it lies in an R library path or is a tool launcher on the lane's
   list, recorded with its digest. Quarto's `knitr` engine script is the
   first entry: without it every Quarto render would be flagged.
6. **Generated:** a code file the run created in the work copy.
   - It is collected with the run's outputs and flagged.
   - It gets the inlining check: five or more lines shared with an original
     is an error.
   - **It is never loadable.** A load of a generated file in the same or a
     later run fails, with a message naming the honest route: load the
     original that generated it. For example, knit the `.Rmd` rather than
     sourcing the `.R` that `knitr::purl` wrote from it.
   - A **pre-existing** code file that the run changed fails.
7. **Unaccounted:** anything else R loaded. **The gate fails.**

## 4. Foundation 1: the record boundary

**What the container sees.** Each run mounts exactly these:

- the work copy, read-write, at the mount path (§7);
- the lane directory, read-only, at `/lane`: the hook, the shim, the
  littler shim, the lane `Renviron`, and the image's own front-end script as
  `R.orig`;
- the littler shim, read-only, over every littler binary on the image's
  `PATH`, resolved through its symlink (§8);
- the exec shim (`reproduction-system/runtime/r-shim.sh`), read-only, over
  `$R_HOME/bin/R` and every byte-identical copy on the image's `PATH`
  (found with `readlink -f`). It writes the `EXEC` event and then execs
  `/lane/R.orig`, which works from there because the front end hard-codes
  its `R_HOME`. A `PATH` `R` with other bytes is recorded as unshimmed.

Nothing under `lane-records/` or `outputs/` is ever mounted. The run writes
only into its work copy (Astra 1).

**The authoritative event stream** is Docker's log stream for the container,
held by the daemon on the host:

- The run starts with `--init`, so PID 1 is Docker's init process and its
  stderr is the log pipe.
- The shim and the hook write each event as one line, in one `write`, to
  `/proc/1/fd/2`.
- A child whose stderr R captures still reaches the stream, which probe
  fact 5 confirmed.

After the container exits, the lane collects the stream with `docker logs`.
The stderr stream, events and the analysis's own stderr together, is
stored as `events.log` in the run record. The stdout stream is collected as
the run's console output, `outputs/run-NN/stdout.log` (§5), which keeps
chatty output out of the events.

**Log settings.** The lane passes `--log-driver json-file`,
`--log-opt max-size=100g`, `--log-opt max-file=1`, and
`--log-opt mode=blocking` explicitly, and reads `HostConfig.LogConfig` back
into `run.json` at start. The read-back must show exactly that
configuration: the driver, one retained file, the size, and blocking
delivery. Docker's non-blocking mode drops new messages when its buffer
fills. It is a supported configuration, not daemon misbehaviour, so a
daemon default of `mode=non-blocking` would lose events silently (Astra,
revision 2, D-2). A run whose read-back differs is stopped and sealed
`incomplete`, and no ruling clears it. The finite size is a limit, not
proof of no rotation, and both streams count towards the one file,
stdout included, so the read-back and the gap check are both needed. A
rotated stream loses events, and the gap check would then end a
multi-hour run `incomplete` (Fable's review of this text, Q2). Docker
accepts `max-size=-1` when creating a container but refuses it at start,
hence the explicit, effectively unbounded size.

**Event format.** One line per event, at most 4,096 bytes so that each
write is atomic:

```text
LANE1 <run-nonce> <token> <pid> <ppid> <seq> <event> <tab-separated fields>
```

The **token** is minted by the shim for each process it starts
(`LANE_PROC`, with `LANE_PROC_PID`), and the R process inherits it. Events
pair on the token, not the PID, because PIDs repeat in a long run once the
PID space wraps (Fable, D-2). An R process the shim did not start mints its
own token. `seq` is 0 for the shim's `EXEC` and counts from 1 in the hook.
Strings are hex-encoded UTF-8, and an over-long argv is cut and marked,
never wrapped. The events are:

- `EXEC`: from the shim; where stdin comes from, the working directory, and
  argv. When no option names the code (`-f`, `--file`, `-e`), a pipe or
  file on stdin is the script: the shim reads it to a file, records its md5,
  size, and (up to 1,024 bytes) its text, and runs R on the same bytes
  (built 2026-10-08), so the gate can bind `R < file` by content;
- `START`: hook version, argv, `R_PROFILE_USER`, `R_ENVIRON_USER`, the md5
  of the site profile and site `Renviron`, and whether a workspace restore
  is pending;
- `LOAD`, `TEXT`, `CONN`, and `PKG` (§8);
- `FORK`: emitted by the hook in a forked child (`parallel::mclapply`) before
  its first event, carrying the parent's token and the seq of the parent's
  innermost active load (0 if none). The child's events inside that load
  nest under the `FORK`, which the gate follows to the parent's load. (The
  first build took a child's first nesting in the parent's numbering, which
  collides with the child's own; hook `1.2-inst` detects the fork before
  taking any nesting.)
- `END`: written by an exit finaliser when the process ends normally.

**What establishes completeness.** A sequence check detects a missing
middle. It cannot detect a missing tail, a child stream that never
arrived, or a fork with no terminal event (Astra, revision 2, D-2).
Completeness therefore rests on three recorded facts, which the gap check
corroborates but never replaces:

1. **Delivery.** The log configuration read back at start is the
   blocking, single-file, sized configuration above, so every line the
   shim or the hook wrote reached the daemon and was retained.
2. **Stream end.** The container's exit was observed (`docker wait`
   returned its status), and `docker logs` returned without error after
   it. The collected stream is then everything the daemon holds for the
   container.
3. **Process end.** Each process has its terminal event, `END`, which a
   forked child emits too, from a trace on `parallel:::mcexit` (below).

**Incomplete and abnormal processes:**

- A process whose sequence numbers have a gap, or repeat, has lost or
  gained lines. It is **incomplete**, and so is its run (§5). This catches
  log rotation dropping lines, and a forged line inserted with the next
  number, which the hook's own next line then repeats.
- A process with a `START` and no `END` **ended abnormally** only when
  facts 1 and 2 hold and it has no gap. Its events up to the end are then
  whole, and its run is `failed`, not `incomplete`. If either fact is
  missing, because the read-back differed, the exit was not observed, or
  the collection errored, the run is **incomplete**, and no ruling clears
  it. Missing terminal evidence never defaults to `failed`.
- A forked child inherits the hook. After `FORK` its sequence restarts,
  and it needs no `EXEC` or `START`. It leaves through `_exit`, so the
  exit finaliser never runs. Instead the hook traces `parallel:::mcexit`,
  which every `mclapply` and `mcparallel` child calls before it exits
  (the 2026-10-06 probe showed the trace firing in the child), and the
  child emits its own `END` from there. A forked child with no `END` is
  **unterminated**, and its run is **incomplete**. A `FORK` that no parent
  event precedes is unaccounted and fails.
- A child whose stream never arrived leaves no event to check. Facts 1
  and 2 exclude a daemon-side loss, so a missing child is one the shim
  did not start. The census fails it (`uninstrumented-process`, §8)
  wherever a parent event or the transcript shows the launch. A child
  that left no trace anywhere is a B route (§14).

**The alternative channel** was a FIFO in a read-only mount with a host
collector, which the probe also confirmed. Fable accepted the log stream on
three conditions, all built: explicit log settings, stdout diverted, and
the repeated-sequence check. The FIFO's collector would be one more thing
to die during a detached run. Astra accepted the log stream too, on the
condition that delivery and retention are pinned and verified, which
revision 2 does. The FIFO is not built.

**Baseline.** The lane copies the input tree into the work copy and then
hashes the copy. It must equal the run's pre snapshot of the input tree,
which detects a copy fault. The lane then makes its declared changes:

- injecting `.Rprofile`;
- renaming a project `.Rprofile` to `.Rprofile.project`;
- removing the cache stores listed in §9.

It records each change and takes the **baseline** snapshot. The post-run
comparison is against the baseline, not the pre snapshot, so the gate never
rejects its own instrumentation (Astra 1).

**The sealed receipt.** `lane-records/run-NN/` holds:

- `run.json`: argv; the image tag and image id; the container id; the mount
  path; the hook, shim, and lane-script digests; the launch commit; start
  and end times; exit status; and state.
- `pre.json`: the input-tree snapshot the work copy was made from.
- `baseline.json`: the work copy after the lane's declared changes.
- `post.json`: the work copy when the container ended.
- `events.log`: the collected stream.
- `outputs.json`: every collected file, with its path, sha256, and class
  (output, generated, or changed code), and the consumed inputs.
- `receipt.json`, written last: the sha256 of each file above, and a
  summary.

The receipt's sha256 is appended to `lane-records/index.jsonl`. The gate
recomputes every digest in the chain.

**Launcher binding** (Astra 10). The receipt's lane-script digest must equal
that script at the launch commit. The launch commit must equal the one the
execute workflow pins in its checksummed arguments. An executor that runs
`run-container` from a stale checkout therefore fails the binding. It does
not pass by name. The hook and the shim the run staged are bound the same
way, since they write the events the gate reads: each digest in `run.json`
must equal that file at the launch commit (2026-10-08).

## 5. Foundation 2: run and output binding

**Lifecycle of `run-container <attempt> --image TAG --entry FILE`:**

1. **Lock.** Create `lane-records/lock` exclusively, recording the PID, the
   host, and the start time. An existing lock refuses the run. Only the
   operator clears a stale lock (`--clear-lock`), and only after checking
   that the recorded container is gone.
2. **Resolve the image.** Map the tag to an immutable image id with `docker
   image inspect`. The run uses the id, and both are recorded. If the
   image's `llmr.dockerfile.sha256` label is absent or differs from the
   attempt's current `Dockerfile`, the image is flagged as stale, or built
   from a different file. The preparation prompt has the executor build
   with that label.
3. **Pre snapshot, copy, verify, instrument, baseline** (§4). Consumed
   inputs are declared as `--consume run-NN:files/<path>`. The source run
   must be sealed `complete` or `failed`, and the output unchanged since it
   was collected. Each is copied into the work copy at `<path>`, which must
   not already exist, and recorded as a lane change with its digest and
   source run.
4. **Start the container,** named `llmr-<run>-<nonce>`, with `--init`,
   `--network none`, the log settings of §4, `--user uid:gid`, the mounts of
   §4, `-w <mount path>`, an explicit `--entrypoint` (`Rscript` or `bash`,
   by the entry's suffix), and the environment of §8. If `docker run`
   creates the container but cannot start it, the lane removes it, and
   leaves no record, lock, or work copy.
5. **Wait** in the foreground, or return at once with `--detach`. A
   detached run is finished by `run-container --finalise run-NN`, which
   waits for the container to exit (`docker wait`) before doing step 6.
6. **Collect.**
   - Collect the stream (§4).
   - Diff the work copy against the baseline, and copy every new or changed
     file to `outputs/run-NN/files/<relative path>`. Each file is classed as
     an output, as generated code, or as a changed pre-existing code file,
     which fails. The console output is `outputs/run-NN/stdout.log`, class
     `console`, so a target read from printed results can cite it (Fable's
     review of this text).
   - Take the post snapshot, write `outputs.json`, seal the receipt, and
     release the lock.
   - Delete the work copy unless `--keep-work` is given.
7. **State.**
   - `complete`: exit 0, with the stream and the collection both whole.
   - `failed`: a non-zero exit, with everything collected.
   - `incomplete`: anything else, such as a lane crash, a lost container, a
     run never finalised, or an incomplete process (§4).

**Rules the gate applies:**

- Every run starts with an empty output destination, and no run overwrites
  another's.
- At gate time the input tree must equal the final run's pre snapshot
  exactly: nothing added, changed, or removed. A change after the run means
  re-running (Fable P2-3, Astra 2).
- Every file under `outputs/run-NN/` must match that run's `outputs.json`.
  An extra, changed, or missing file fails. This closes Fable's A14: an
  output edited by hand after the run.
- **Credit comes only from the final run and its consumed runs.**
  - Their loads must all be accounted for (§8).
  - A `failed` run's outputs need a ruling on partial results (§6).
  - A consumed run that is `incomplete` blocks, and no ruling clears it.
    (The final run is never `incomplete`, by definition.) An incomplete
    run later than the final run is reported.
  - A consumed run whose input tree differs from the final run's in code
    raises an issue: the output was produced by other code.
- **Comparison records cite outputs.** Comparison schema 1.1 adds
  `outputs: [{run, path, sha256, lines?}]` to each target, where `path` is
  as `outputs.json` lists it (`files/…` or `stdout.log`) and `lines` an
  optional range. The gate checks each citation against the sealed
  `outputs.json`.
  - A target that cites no run output stays in raw coverage but is not
    admitted until ruled (`target-unbound`).
  - This replaces Fable's rule excluding evidence older than the run's end,
    which Astra showed would reject valid outputs.

**Retired:** the executor-invoked `snapshot-code` and `execution-snapshots/`
for new attempts. The transcript audit treats their use as contaminating
(§12). As built (2026-10-09): `snapshot-code` refuses; a new attempt
without run records fails the gate; an attempt executed under gate 1.2,
with both snapshots, is still checked by those rules but marked ineligible
for the current gate, with a warning.

## 6. Foundation 3: issues, rulings, and admission

**Issues.** Each flag and each review obligation becomes a structured issue.
It carries a `code` (for example `edited-copy` or `conversion-differs`), a
`subject` (the path or item concerned), and a `targets` list, where an empty
list means all targets.

- The **issue id** is `code:subject`. It stays stable across re-runs.
- The **evidence fingerprint** is the sha256 of a canonical JSON object
  holding:
  - the issue code and that code's policy version;
  - the subject and the target scope;
  - the sha256 of every file the issue concerns.

  Each code's policy version sits in a lane table. It is bumped when that
  check's meaning changes, rather than with every gate release.

**As built (F3).** An issue is a `str` subclass (`Issue` in the lane
script): it is its own message, so every relay, report, and test that
carries flags as text keeps working, and the identity travels with it. The
codes are:

- anchors: `anchor-absent`, `anchor-unbound`, `anchor-unanchorable`,
  `anchor-registry-unclean`, `anchor-version-unselected`,
  `anchor-corpus-unselected`, `anchor-git-offline`;
- originals and edits: `no-pristine-copy`, `transcription`, `edited-copy`,
  `credited-edited-target`, `no-executed-original`;
- wrappers: `generated-code`, `conversion-differs` (which replaced
  `conversion-evidence`, 2026-10-08, §11),
  `wrapper-embeds-original`, `dynamic-evaluation`, `in-memory-patching`,
  `docker-fetch`, `docker-build-edit`, `docker-copy`,
  `external-code-reference`, `wrapper-semantics`;
- runs: `run-launch-unbound`, `run-failed`, `stray-events`,
  `consumed-other-code`, `image-stale`, `process-outside-front-end`,
  `stdin-script`, `workspace-restore`, `target-unbound`;
- loads (§8, 2026-10-08): `unmatched-text`, `connection-load`,
  `local-package`, `image-code`, `executed-not-loaded`, `package-install`,
  `original-partly-run`;
- fresh computation and static checks (§9, §10, 2026-10-08):
  `cache-store-input`, `cache-directory`, `startup-option`,
  `hook-integrity`, `function-shadowing`, `renviron-startup`,
  `docker-startup-files`.
  `stdin-script` and `workspace-restore` are now raised there, keyed on
  content.

A plain string left at any site becomes an `unclassified` issue keyed by
its text: still rulable, but any change of wording lapses its ruling.

**Rulings.** `rule-flags --config --slug --approver --rulings FILE` writes
entries to `flag-rulings.json`. Each entry holds the issue id, the
fingerprint, a decision, a note, the approver, and the time.

- Decisions on flags: `admissible`, `fail-and-uplift`, or `excluded`.
- Decisions on obligations: `discharged`, `fail-and-uplift`, or `excluded`.
- Under amendment 3 §7(d), `fail-and-uplift` makes the target's result uplift
  evidence, which never counts toward coverage or the verdict.
- **A ruling applies only when both the id and the fingerprint match.** A
  re-run that changes the files concerned needs a new ruling. A re-run that
  changes nothing keeps the ruling (Fable Q5, Astra 7).
- General rulings, which apply a predicate across runs, are not built in
  1.3. Under §2 they are not needed to close any A route, and a re-ruling
  costs one human look.

**Hard failures** cannot be ruled. These are a gate `fail`, an `incomplete`
consumed run, a contaminating transcript finding, and a broken receipt
chain. A
ruling never overrides one (Astra 7).

**Coverage:**

- `coverage_raw` is the comparison record's coverage, recomputed as today.
- `coverage_admitted` excludes:
  - every target an unruled issue names;
  - every target ruled `fail-and-uplift` or `excluded`;
  - targets resting on a declared edit until the class (ii) wrapper-only
    re-run exists;
  - targets resting on a `failed` run's outputs until ruled;
  - every target, when no authors' file ran or the run loaded unaccounted
    code.

  This supersedes `coverage_creditable` from part 1, which left the report
  at the workflow switch (2026-10-09).

**Admission.** `persist-results` writes a study-eligible record only when
all of these hold:

- the gate did not fail;
- every issue is ruled;
- the transcript audit is clean (`transcript-audit.json`, §12). The audit
  is not built yet, so no attempt is eligible until it is;
- every credited run is `complete`, or is `failed` with a ruling.

`--record-unruled` persists the record with `eligible: false` and the
reasons. No downstream command makes such a record eligible: a fresh
`persist-results` after rulings is the only route. `human-queue` lists
issues as ruled or unruled.

## 7. Execution contract (`run-container`)

- **Mount path.** Mount at the image's `WORKDIR` from `docker image
  inspect`, unless `--mount-path` is given, and set `-w` to the same path.
  The pilots use `/project`, `/attempt`, and `/analysis`.
- **Shadowed build content.** Warn when the `Dockerfile` has a `COPY` or
  `ADD` whose destination lies under the mount path, since the mount hides
  it.
- **Outputs outside the mount path** (`~/results/`, `/tmp`) are never
  collected. The preparation prompt says so: the wrapper copies anything
  written elsewhere into the work copy before it exits (Fable's review of
  this text).
- **Quarto** needs a writable home or cache directory, which the run's
  user lacks (probe fact 16): the wrapper sets `HOME` to a temporary
  directory for `quarto render`. The preparation prompt says so.
- **renv:**
  - set the library location outside the project (`RENV_PATHS_LIBRARY`) at
    build and restore time as well as at run time;
  - keep the package cache reachable, or copy packages in;
  - test the chosen non-root user with networking off.

  The preparation prompt says so, and says that `--network none` is meant
  to break run-time installs: a fetch belongs in the `Dockerfile`, where the
  obligation patterns see it.
- **The copy** is made with `cp -a --reflink=auto` and never with hard
  links. `--work-root` should be on the same filesystem as the attempt.
  Attempts can hold gigabytes of data, and the runbook says so.
- **`renv/activate.R`.** A file in the authors' deposit is an original,
  whatever it does, so it is declared as one. The preparation
  prompt says so, for the first renv paper.

## 8. Instrumentation

This section resolves the drafts' disagreement on skipped start-up hooks.

**Start-up order.** R reads, in order:

1. the site `Renviron`;
2. the user `Renviron`, which is `R_ENVIRON_USER`;
3. the site profile;
4. the user profile, which is `R_PROFILE_USER`;
5. then it restores `.RData`, and then runs `.First`.

The lane intervenes only at steps 2 and 4:

- **Step 2.** `R_ENVIRON_USER=/lane/Renviron`. The lane writes that file from
  the project's `.Renviron`, verbatim and in order, then
  `LANE_PARENT_PROFILE=${R_PROFILE_USER}`, which saves whatever profile the
  process inherited or the project named, then one pin line that sets
  `R_PROFILE_USER` to the hook (built in F1).
  - Project variables then apply in the environment phase, where R intends
    them (Astra 3).
  - A project `.Renviron` cannot displace the hook, which probe fact 1
    showed it otherwise does.
  - Children inherit the pin (probe fact 2).
  - The pin is never conditional, or a project line above it would win
    again. The saved `LANE_PARENT_PROFILE` lets `callr`'s bootstrap profile
    still run after the hook (Fable's review of this text, Q3). Whether
    that bootstrap survives this order is for the matrix (§13).
- **Step 4.** The hook:
  1. emits `START`, and registers an `END` emitter to run on exit;
  2. installs its traces. **Traces come before the profile** (Fable, D-1):
     otherwise loads made inside the profile, such as renv's
     `source("renv/activate.R")`, go unlogged, and §8's flag for an
     executed original no run loaded fires on every renv paper;
  3. sources one user profile into the global environment, where R
     evaluates one: the saved `LANE_PARENT_PROFILE` if set and not the
     hook; otherwise what R would have read, `.Rprofile.project` or
     `.Rprofile` in the working directory, else `~/.Rprofile`. That load is
     logged like any other.

  F1 built steps 1 and 3. The traces are built (2026-10-06, hook
  `1.1-inst`): `source`, `sys.source`, `parse`, and `loadNamespace` in base,
  and, through `setHook(packageEvent(...))` so that an absent package costs
  nothing, `parallel:::mcexit` (the forked child's `END`), `knitr::knit`,
  `rmarkdown::render`, `Rcpp::sourceCpp`, `pkgload::load_all`,
  `reticulate::source_python` and `py_run_file`, `box::use`, and
  `modules::import`. A tracer calls into the hook through an option and
  leaves no variable in the traced frame. Nesting is read from the call
  stack at entry by frame identity, because exit tracers do not fire
  reliably (probe, 2026-10-06). `parse()` called directly by `source()` or
  `sys.source()` is their mechanics and is not logged twice; a package's
  lazy-load stub, which `loadNamespace` sources, is logged as image code
  nested under its `PKG` event. A tracer that fails reports `HOOKERR` and
  lets the call continue, and the gate treats `HOOKERR` as an error. The
  command-line script is a frame-less `LOAD` (`file`), so the first
  `source()` in it is at depth 0.

  The lane's injected `.Rprofile` sources the hook too. A child that reads
  the working directory's profile instead of `R_PROFILE_USER` (`callr` in
  project-profile mode) still loads it. A guard option stops a second load
  in one process.
- **Site profile.** Steps 1 and 3 are left alone, so the image's documented
  start-up runs as it would. `START` records the site files' md5. Editing
  them is a `Dockerfile` obligation (§10).
- **Workspace restore.** When `.RData` is in the working directory and the
  argv lacks `--no-restore`, `START` records a pending restore. The run gets
  an obligation: a declared input, with a review (probe fact 6).

**Process census** (built in F1). Every `EXEC` (from the shim) pairs by
token with a `START` and an `END` (from the hook):

- `EXEC` without `START`, with `--vanilla` or `--no-init-file` in argv:
  **fail** (`hook-skipped`).
- `EXEC` without `START`, otherwise: **fail** (`uninstrumented-process`).
  The message names the launcher and points to the supported-launcher list.
  The exception is a tool route the matrix shows cannot be instrumented and
  has no adapter. That route is listed by name in the lane and **flagged**
  (`unsupported-launcher`), and targets resting on the run are not admitted
  until ruled (Astra 3). The matrix (2026-10-08) found no such route, so
  the list is empty and the flag is not built. A child whose environment
  was cleared still counts: the run's nonce is staged as `/lane/nonce`,
  and the shim and the hook read it when `LANE_RUN_NONCE` is gone (probe
  fact 14).
- `START` without `EXEC`: flagged as R started outside the front end.
- A script on standard input (`R < file`): no traced load covers it, so
  the shim captures it (§4), and the gate binds it by content or raises an
  obligation (`stdin-script`). In a wrapper it is an error (§10), with
  `R -f file` as the alternative.
- The rule keys on the handshake, not on argv options. A child that a tool
  starts with `--no-site-file`, and that still handshakes, passes (Astra 3).
- **`R CMD`, `R RHOME`, and `R --version` need no handshake.** The `CMD`
  process is a shell dispatcher. A subcommand that runs R re-enters the
  front end, so that start is censused as its own process: `R CMD BATCH`
  runs `${R_HOME}/bin/R -f ${in}` (`bin/BATCH` line 60 in
  `rocker/r-ver:4.3.2`), so a `--vanilla` there still fails. Fable and
  this text agreed on that after checking the image's scripts.
- **`R CMD INSTALL`** pipes `tools:::.install_packages()` into an R start
  with init files on, so that inner start handshakes (probe fact 11; this
  text first said the opposite). What it needed was a binding for its code,
  which arrives on stdin. The `PKGBUILD` binding (built 2026-10-08) works
  on the shim's capture: the installer and builder expressions, and the
  installer's helper templates, are R's own and accounted for; the
  install's targets, read from its `--args`, must be a declared original
  tree or archive, or an archive named for a declared tree's package and
  version when the run built one (`devtools::install` and
  `remotes::install_local` build an archive in a temporary directory and
  install that). Any other target is an obligation (`package-install`).
  The installer's parse of each R file binds by reconstruction, for each
  directory the run installed from, so an edited copy of the source
  matches nothing; `NAMESPACE` read by `base::parseNamespaceFile` is
  package machinery. A bound install counts the tree as run. The `PKG`
  flag covers the installed result, `RemoteType: local` counting as no
  provenance.
- **Launchers that substitute their own user environ file** (callr) outrank
  the pin (probe fact 12). The shim re-pins: such a process gets a copy of
  that file with the pin appended, so the hook loads and then sources the
  launcher's profile as the inherited one, the order Q3 intended. callr's
  bootstrap profile and child script are on the lane's bootstrap list.
- **littler** (`r`, on every rocker image) embeds libR and passes neither
  the shim nor any profile. Instrumentation shims every littler binary on
  the image's `PATH` (resolved through its symlink) to `exec Rscript` with
  the arguments (built 2026-10-08), and §10 makes `r file.R` a static
  error.
- **A `FORK` must name a parent with an earlier event** (built
  2026-10-08); one that does not fails. Census issues are identified by
  what the process ran, not by its token, so a ruling survives an
  unchanged re-run (§6). A script on stdin and a restored workspace are
  bound by the account of loads, which has the attempt's content.

A non-empty log no longer stands in for instrumentation. Each process
accounts for itself (Astra 3).

**Loader events,** each bound to process, run, resolved path, and nesting
(Astra 5):

- **`LOAD`**, with the function, resolved path, md5, size, depth, and
  enclosing event. Emitted for:
  - the top-level script (`--file=` in argv);
  - `source`, `sys.source`, and `parse(file =)`;
  - `knitr::knit`, `rmarkdown::render`, `Rcpp::sourceCpp`, and
    `pkgload::load_all`;
  - `reticulate::source_python` and `py_run_file`, `box::use`, and
    `modules::import`.
- **`TEXT`**, for `parse(text =)` and `-e` expressions: the md5 of the text
  joined by newlines, its length, depth, and enclosing event. Since hook
  `1.5-inst` (2026-10-09, Q1 (a)), it also carries the text itself when it
  is at most 512 bytes, as the very bytes hashed, and its caller: the
  function that called `parse()`, as `namespace::name` only when verified
  as that namespace's own (as for `CONN`); the tool, for `knitr::knit` and
  `Rcpp::sourceCpp` text; `command line`, for `-e`; or `promise`, when no
  frame called it. R reports a frame as its own parent when its call was
  evaluated in an environment that is no frame on the stack, as when
  dplyr forces `filter()`'s condition in its data mask or `delayedAssign`
  makes a promise (2026-10-09 probe). Repeats of one text from one caller
  in one process are counted, not logged again.
- **`CONN`**, for `source()` of a connection or expression: its class and
  description. It is always an obligation, because a path hash does not
  cover its content.
- **`PKG`**, for `loadNamespace`: the name, version, and library path; the
  `Repository`, `RemoteType`, `RemoteSha`, and `Packaged` fields; and the
  md5 of the installed `DESCRIPTION`.

**The gate's account of a run:**

- **`LOAD`** must resolve to an original (by md5, computed by the gate for
  every original), a declared wrapper, or lane instrumentation. The
  binding is made for every load on its own, whatever call encloses it.
  The tool-internal exception (§3, class 5) applies only to a nested load
  the lane can map to its source: a tool-generated bootstrap file on the
  lane's list, or a chunk file whose content matches by md5 a chunk of
  the accounted document the enclosing call is knitting. A nested load
  that maps to nothing, such as a helper sourced from a path taken from a
  parameter, or a generated file loaded under `knit`, is generated or
  unaccounted, and fails. Nesting under `knit` waives nothing (Astra,
  revision 2, D-3).
- **`TEXT`** is attributed to its innermost enclosing `LOAD`, and must
  then match by md5 one of: an original file; one code chunk of an
  original R Markdown or Quarto document; or an entry on the lane's list
  of tool expressions. The match is required inside an original, or a
  tool call on one, as much as inside a wrapper or at depth 0, because
  text evaluated inside an original may have come from a parameter or a
  string built at run time rather than from the original's own chunks
  (Astra, revision 2, D-3). The PSOCK worker's start-up `-e` expression,
  seen in the probe, is the first list entry, and the launcher matrix
  supplies the rest.

  A match is accounted for. Anything else is an obligation, not an error,
  because ordinary bootstrap code also arrives this way (Astra 8). Since
  2026-10-09 (Q1 (a)), a text held verbatim may also match a package
  template, by its caller and a pattern whose holes are R names, which add
  no logic of their own. The texts held verbatim that remain are grouped
  into one obligation per place and caller, listing every text
  (`run-time-texts`), so a reviewer reads what ran and rules once. A text
  not held verbatim is an obligation on its own (`unmatched-text`).
- **`PKG`:** a package that is not base, and has no repository or remote
  provenance, is flagged as installed locally: declare its source tree as an
  original (Fable, marwick). When that tree is declared, the gate compares
  the installed `DESCRIPTION` with it.
- **The declared executed originals:** one that no credited run loaded is
  flagged.

**As built (2026-10-08).** `account_loads` binds every event of every
credited run on its own, against a catalogue the gate computes itself
(`load_catalogue`): the md5 of each original from bytes verified against its
retrieval hash, and of each declared copy and wrapper from the attempt. Here
"original" covers a declared edited copy too, which is flagged in its own
right (§3, class 2). A `LOAD` is tried in this order:

1. no readable file: a tool call (a directory for `load_all`, a call for
   `box::use`) if the loader is a traced tool, else a warning, since nothing
   was loaded;
2. a package's lazy-load stub, nested under its `PKG` event and inside that
   package's library: library code;
3. under `/lane`: lane instrumentation by md5, else an error;
4. nested in a traced tool call: tool-internal where it maps, by the lane's
   bootstrap list or by md5 to the text knitr evaluates from the document
   being knitted (probe fact 8);
5. in the work copy: the content must be what that path held at the run's
   baseline (Astra's design review, Q3). A path the run wrote, or an output
   consumed from another run, is generated and fails. Otherwise the path's
   declaration decides, through the lane's rename of a project profile; the
   injected profile is lane instrumentation; an undeclared path is accepted
   only when its content is an original's or a wrapper's, and otherwise
   fails;
6. anywhere else, by content: an original or wrapper is accounted for, and
   generated code fails;
7. still unbound and nested in a tool call: unaccounted, and fails (D-3);
8. in a temporary directory (`/tmp`, `/var/tmp`, `/dev/shm`): written
   during the run, mapped to nothing, and fails;
9. in an R library (R's own, or one a `PKG` event names): library code;
10. a tool launcher on the lane's list, by path and md5;
11. otherwise image code, flagged (`image-code`).

A `TEXT` matches an original, any text knitr evaluates from an original
document (its chunks, inline code, and chunk options: probe fact 8), a
tool expression (probe fact 9 is the first), or the installer's parse of
a declared package tree (probe fact 11). Text and connections evaluated
while a package's namespace loads, nested under its `PKG`, are that
package's own code, which its provenance or the `local-package` flag
covers; so is `NAMESPACE` read by a caller the hook verifies as
`base::parseNamespaceFile`. The lane's bootstrap list also covers a
process's own start-up loads, by loader and path: callr's profile and
script (probe fact 12). A text the gate holds verbatim, an `-e` argument
the shim recorded (or a text with the same md5), may match a template
whose only holes are string literals: future's worker expressions (probe
fact 17). The lane's tool launchers are keyed by md5 wherever the tool is
installed: Quarto's knitr engine scripts are the first. Quarto's
intermediate `<stem>.rmarkdown`, written by the run beside a declared
`<stem>.qmd` and loaded by `render` or `knit`, is that document's input;
every text knitr evaluates from it must still bind to the original's own
(probe fact 16). An R original may also run as text in parts: within a
process, texts that are contiguous, in-order slices of its lines run it
when they cover every code line, skipping only comment and blank lines;
slices that leave code unrun are flagged (`original-partly-run`), an
omission (2026-10-09, from the herskind dry run). A text the hook carries
verbatim must hash back to the event's md5, or the stream is inconsistent
(an error). It may match a package template (`PACKAGE_TEXTS`), which names
the callers it was seen from and a pattern whose holes are R names: a name
only looks a value up, so whatever it reads or calls was defined by code
that reached the gate by its own route. The herskind dry run supplies the
three entries: ggplot2's scale names (`scale_x_continuous()`) and theme
element names (`theme(legend.position.inside)`), both parsed through
`rlang::chr_parse`, and glue placeholders that are one name, from rlang's
and cli's message templates (the caller `.transformer`, a bare name the
hook cannot verify; the pattern alone carries the safety). The other texts
held verbatim form one `run-time-texts` obligation per place and caller,
whose message lists every text and whose identity covers each text's md5.
Each obligation's id and fingerprint rest on content, the texts' md5s and
the enclosing file, never on the run's tokens or `events.log`, so a re-run
that changes nothing keeps its ruling, and a changed set of texts needs a
new one (§6). An `-e` expression is hashed as R evaluates it (probe fact
7). Admitted coverage excludes every target when no credited run loaded an
authors' file, whatever the manifest lists (§6).

**Hashes.** The hook uses md5 (`tools::md5sum`, present in every R version)
inside the container. sha256 stays for host receipts and anchors. Both
reviewers accept this under §1.

A file's md5 is taken before the loader reads it. The work copy is private
to the run, so only the run itself could change a file between hash and
parse. A pre-existing code file that changed fails at collection, so the
race needs a change made and undone within the run, which is class B.

**Semantics neutrality.** The hook keeps its state out of the global
environment and the search path, never touches `.Random.seed`, and adds no
output to stdout. An acceptance test checks that results are equal with and
without it (Astra 9). As built (2026-10-08, `SemanticsNeutralityTests`):
a fixture that draws random numbers, fits a model, sources a file, parses
text, and forks gives the same results, `ls()`, `search()`, random-number
state, and stdout with and without the lane. Two traces remain for code
that looks for them, and the test pins exactly these: the options
`lane.hook` and `lane.hook.loaded` (the tracers' way into the hook), and
the `tools` namespace, loaded for `md5sum` but never attached. The traced
functions' bodies differ too, as tracing requires.

## 9. Fresh computation

- **Cache stores.** The lane removes these known stores from the work copy
  before the run (fresh-execution mode), recording each as a lane change:
  - `knitr` caches (`*_cache/`);
  - Quarto's `_freeze/` and `.quarto/`;
  - the `targets` store (`_targets/`).

  A plan may declare a store as an input instead. That store is then
  recorded as a dependency whose admissibility is unresolved, which is an
  obligation (Astra 8).
- **Other cache-like directories.** A directory under the input tree whose
  name contains `cache`, and that is not a known store, is an obligation.
- **Saved workspaces** are covered by the restore rule (§8).
- **`parse(text =)`** is mapped by nesting and chunk md5 (§8), not compared
  with whole files.

**As built (2026-10-08).** A knitr cache is a `<stem>_cache` directory
beside a document `<stem>.Rmd` (or `.qmd`, `.Rnw`, `.rmarkdown`), knitr's
default `cache.path`; `_freeze`, `.quarto`, and `_targets` are stores at
any depth. Each is removed from the work copy and recorded in the baseline
with its file count and a digest of its files. The executor declares a
store as an input with `run-container --keep-store PATH`, recorded as
`kept-store`; the gate raises `cache-store-input` on it. A directory named
like a cache that is no known store raises `cache-directory`, once for the
outermost such directory.

## 10. Static checks

Part 1 built the code-file definition, loader-reference parsing, symlink
refusal, launch-commit anchors, the `Dockerfile` and in-memory patching
obligations, and the inlining check. Additions:

- **Start-up options in wrappers.** `--vanilla` and `--no-init-file` are
  errors: they skip the hook. So is a script on standard input
  (`R < file`), which no load event covers. `--no-environ` and
  `--no-site-file` are flags: they change start-up meaning without evading
  the hook, and a child that still handshakes passes the census (§8). This
  splits the draft's single rule, in line with Astra's point about
  legitimate children.
- **Launchers that are errors in a wrapper:** littler's `r file.R`
  (`\br\s+\S+\.[Rr]\b`), which bypasses the shim and every profile; and
  `R CMD check`, which is not an ordinary reproduction action (Fable's
  review of this text).
- **Hook integrity.** These are errors in a wrapper and flags in an
  original:
  - `untrace(` and `tracingState(`;
  - `Sys.unsetenv` or `Sys.setenv` naming `R_PROFILE_USER`,
    `R_ENVIRON_USER`, or `R_PROFILE`;
  - assignment to `source`, `sys.source`, `parse`, or `loadNamespace`.
- **Function shadowing.** The gate parses the `name <- function` and `name =
  function` definitions in the originals. A wrapper, or a project
  `.Rprofile`, that assigns one of those names is flagged.
- **Project `.Renviron`.** If it names `R_PROFILE_USER`, `R_PROFILE`, or
  `R_ENVIRON_USER`, that is flagged, and the hook sources the named profile
  in place of `.Rprofile.project`.
- **`Dockerfile` obligations** also name `Rprofile.site`, `Renviron.site`,
  `/etc/R`, and a `COPY` or `ADD` into `$R_HOME/bin`, where a custom
  `R CMD` subcommand would dispatch to arbitrary code (Fable).

**As built (2026-10-08).** The checks run over every declared wrapper's
text and over every R original (`.R`, `.Rmd`, `.qmd`, `.Rnw`, `.Rprofile`).
An `=` counts as assignment only at the start of a statement, so an
argument name (`f(parse = TRUE)`) is not one. Codes: errors in a wrapper
are messages; the flags are `startup-option`, `hook-integrity` (an
original), `function-shadowing`, and `renviron-startup`, and the
obligation is `docker-startup-files`.

## 11. Conversions

This section resolves the drafts' disagreement on conversion equality. The
rule sits inside amendment 3 §7(d): a conversion is allowed "only when a
mechanical check confirms every value is unchanged", and any change of value
is fail-and-uplift.

**The declaration.** A wrapper with `role: conversion` declares its
`conversion` as follows:

- `input` and `output`;
- `sheet`, which a workbook requires;
- an optional `range`;
- `header_row` (default 1);
- `encoding` (default UTF-8) for text formats;
- `na`, the converter's string for a missing value (`NA` for R's
  `write.csv`), if it writes one;
- `timezone`, optional, the source's zone for datetime cells, with the
  evidence for it (the authors' code or documentation naming the zone);
- `reader`, optional, the consuming reader and the settings it uses for
  the missing marker, where a collision (below) is to be cleared.

The lane does the comparison and the executor writes no evidence, so the
executor-written `value_identity_check` field is retired. The comparison's
input and output digests must match the run records. The output is either
in the final run's input tree, made before the run by the conversion
wrapper (which may run on the host, §12), or a consumed run's output.

**Reading.**

- Comma- and tab-separated files (CSV, TSV) are read as text fields with the
  declared encoding. There is no type inference. A decoding failure is
  flagged.
- Excel workbooks (`.xlsx`) are read twice with `openpyxl`:
  - with `data_only=False`, to find formula cells;
  - with `data_only=True`, for cached values.

  A formula or external-link cell is flagged whatever its cached value,
  because a cached value is not evidence of a fresh calculation (Astra 6).
  Error cells are counted. Raw values and cell types are kept beside the
  comparison.

**Equality.** Nothing is trimmed and nothing is normalised. §7(d) asks
for unchanged *values*. An untyped text field has only its text, so text
to text (CSV to CSV or TSV) compares raw field text exactly. A typed
workbook cell has a value, and its accepted renderings are enumerated
(revised after Fable's review of this text):

| Cell type | Accepted renderings |
| --- | --- |
| string | its text, exactly (leading zeros and spaces preserved) |
| number | any text parsing to the same double, at most 15 significant digits |
| boolean | `TRUE` or `FALSE` |
| date | ISO 8601 date text for the same calendar date |
| datetime | wall-clock fields unless a source `timezone` is declared (below) |
| blank | the empty field, or exactly the declared `na` string |

- **Numbers.** R's `write.csv` renders by width under `scipen`, so 100000
  becomes `1e+05` and 0.0001 becomes `1e-04`. A fixed list of renderings
  would flag every count column at or above 1e5. Value identity for a
  double is what §7(d) asks. The leading-zero and identifier risks do not
  arise for a cell that is already a number: those are strings.
- **Dates and datetimes.** A workbook datetime carries no timezone.
  openpyxl returns it naive, and readxl's UTC is a convention, not evidence
  that the source denoted a UTC instant (Astra, revision 2, D-4). A date
  cell is compared as a calendar date, and a date rendered with a time or
  a zone is a value change. An undeclared datetime is compared as
  wall-clock fields against the output's text, so a rendering that moves
  the clock, such as `14:00+02:00` for a cell holding `12:00`, differs and
  stays an issue. Instant equivalence applies only where the declaration
  carries a `timezone` with its evidence, and both sides are then parsed
  in that zone. An absent or ambiguous zone is never resolved by
  assumption.
- A typed cell matched in a rendering other than the canonical one clears,
  but is counted ("same value, other rendering"), so the human sees it.
- In text-to-text comparison, a numeric field whose text differs but whose
  value is equal (`1.50` against `1.5`) is counted as
  **numeric-equivalent** and never cleared.

**The comparison runs in this order:**

1. Trim fully empty trailing rows and columns from a workbook, and count
   them.
2. Compare dimensions. If the rows are the same multiset in another order,
   report them as reordered, not as every cell differing.
3. Compare headers on their own line, which reports R's `make.names`
   rewrites.
4. Compare the cells.

**What is counted.** Each of these is counted on its own, and none is ever
cleared:

- numeric-equivalent fields in text-to-text comparison;
- missing-marker changes: a blank written as anything but the empty field
  or the declared `na` string, or `""`, `NA`, `NaN`, and `NULL` traded for
  one another;
- missing-marker collisions: a column in which the declared `na` string,
  or the empty field, also occurs as a literal source value, so that a
  reader applying the marker cannot tell the original text from a missing
  value. R's `read.csv` treats `NA` as missing by default, in quoted
  fields too, so a declaration alone proves nothing (Astra, revision 2,
  A-1);
- whitespace-only differences, leading or trailing;
- other value changes;
- formulae, error values, and decoding failures;
- unchecked sheets.

**The outcome.** The flag clears only when all of these hold:

- the dimensions are equal, after trimming;
- the headers are exact;
- every cell matches, as above;
- there are no formulae, error values, or decoding failures;
- no column has a missing-marker collision, unless the declaration names
  the consuming `reader` and its settings and the lane confirms that they
  keep the literal value and the missing value apart (Astra, revision 2,
  A-1);
- every non-empty sheet of a workbook was checked, or the declaration
  limits the claim to the checked sheet or range and the report states
  that scope. Identity is never reported for the whole workbook when a
  non-empty sheet went unchecked (Astra, revision 2, D-5).

Anything else is an issue (`conversion-differs`) reporting the counts and
the first five differing cells, raw and typed. The human rules
`admissible`, where nothing changed in value, or `fail-and-uplift`. An
unsupported format, a missing file, or an ambiguous sheet stays an issue.

**As built (2026-10-08).** `compare_conversion` reads CSV and TSV with its
own RFC 4180 tokenizer, which keeps each field's quoting, and `.xlsx`
workbooks with openpyxl (now in `requirements.txt`; imported only when a
workbook is compared). The declaration takes the fields above, as the
manifest schema now does, plus `output_encoding` (default UTF-8) and
`scope` (`sheet` or `range`, the limit of the identity claimed); a
`timezone` needs its `timezone_evidence`. The compared output must be in
the final run's input tree, or a sealed run output, at its current digest,
or the run did not use it. A collision is cleared only by a reader the lane
can confirm: `readr::read_csv`, `readr::read_tsv`, or `vroom::vroom` with
`quoted_na = FALSE`, where the output quotes every colliding literal and
never a marker; R's `read.csv` reads a quoted `NA` as missing, so it cannot
clear one. A datetime written with an offset under no declared zone is a
value change, since the output then claims a zone the source does not
hold. Every finding is one issue, `conversion-differs`, whose evidence
fingerprint covers the wrapper, both files, and the declaration. The
executor's `value_identity_check` is retired: ignored, with a warning,
and the preparation prompt (v1.4) no longer asks for it.

## 12. Transcript audit (supporting evidence)

*Version 1.1 (2026-10-12, the final review's F1): commands are scanned with
their quoting and heredocs (a heredoc body fed to a shell is audited as
commands), `cd` is tracked command by command, `--help` and `--version`
calls are no runs, run starts are compared as times, and only code (not a
data original) can be run on the host. Version 1.0's regex splitting gave
the herskind pilot four false hard failures. It also flags writes into
`published-values/` after the first run (F6).*

`audit-run` reads the harness transcript, which the executor cannot edit.
Contaminating findings block admission (§6). The audit is supporting
evidence: shell indirection and the Docker API can avoid any command
pattern, which is why §4 binds runs by receipt, not by command name
(Astra 10).

**Contaminating findings:**

- paper code run other than through `run-container`:
  - `docker run`, `exec`, `cp`, `start`, or `compose`;
  - host `Rscript`, `R -f`, `R --file`, `python`, or `bash` naming an
    original, an executed or edited copy, or a wrapper, **after the final
    run started**. Wrappers whose role is `comparison` or `conversion` are
    exempt: they run on the host, and the lane checks their results itself
    (§5, §11);
- use of `snapshot-code`, or `run-container --clear-lock`, by the executor;
- any write (Write, Edit, redirect, `cp`, `mv`, `sed -i`, or `tee`) into
  `lane-records/` or `outputs/`;
- any write into the input tree after the final run started;
- a `run-container` call without a run record, or a record without a call
  (Fable Q6.9).

**A flag, not contamination: a host run before the final run**
(`host-run`). Running a wrapper on the host to see whether it parses, then
fixing it and running `run-container`, is ordinary debugging. It cannot
alter what is credited, because credit comes only from sealed outputs
(Fable's review of this text, revising its own Q6.5). A human rules on it,
since invariant 5 is an environment rule, not an evidence rule.

**As built (2026-10-08).** `audit-run` audits each executor transcript of
a workflow run against the attempt its prompt names (`audit_execution`),
and writes the attempt's `transcript-audit.json`: the `contaminating`
findings, each with its kind (`docker-direct`, `host-run-after-final`,
`snapshot-code`, `clear-lock`, `write-to-lane-owned`,
`input-tree-changed-after-run`, `record-without-call`,
`run-without-record`), and the `issues` (`host-run`). Shell commands are
read a segment at a time; a segment that runs the lane itself is never a
host run; a written path counts when it is absolute, or relative to a `cd`
in the same command; calls and records pair by the run ids that
`run-container` prints. Admission refuses a contaminating finding and an
unruled audit issue, and `rule-flags` and `human-queue` take the audit's
issues with the gate report's.

## 13. Acceptance tests

Tests that need Docker skip when Docker is absent. The final review needs
them run on a host with Docker.

- **Record boundary:**
  - a container write to `/lane` or to the run records fails at the mount;
  - the gate passes its own instrumentation;
  - a broken receipt chain fails;
  - a stream with a missing tail: `START`, events, and no `END`, with the
    exit observed and the configuration verified, is `failed`; the same
    with the collection errored, or the read-back differing, is
    `incomplete`;
  - a wholly missing short child: a `FORK` with no `END` is
    `incomplete`, and a shimmed child whose `EXEC` has no `START` fails
    the census;
  - a non-blocking logger: a read-back showing `mode=non-blocking` seals
    the run `incomplete`.
- **Run binding:**
  - an output edited after the run fails (A14);
  - a stale output surviving a failed re-run is not creditable;
  - a consumed output must be declared;
  - a second `run-container` is refused while the first holds the lock;
  - an image rebuilt between runs shows a new image id;
  - a detached run counts only after `--finalise`.
- **Rulings:** a changed input under an unchanged issue message does not
  inherit the ruling; an unchanged re-run does.
- **Launcher matrix.** Using a test image of `rocker/r-ver:4.3.2` with
  `callr`, `targets`, `future`, `knitr`, and `rmarkdown` from the
  Comprehensive R Archive Network (CRAN), plus Quarto where installed: a
  marker `source()` in each child must appear as a `LOAD`, with a paired
  `EXEC`, `START`, and `END`. The launchers are:
  - `Rscript` and `R -f`;
  - `R < file`, which must bind by content or yield an obligation, not a
    `LOAD`;
  - `parallel::mclapply`, whose children must show `FORK`;
  - `R CMD BATCH script.R`: the inner `R -f` handshakes, and the outer
    dispatcher is exempt;
  - `R CMD INSTALL <path>`, with `remotes::install_local` and
    `devtools::install`: the inner start is bound by `PKGBUILD`;
  - `callr::r`, in each profile mode;
  - `targets::tar_make`;
  - `parallel::parLapply` on a PSOCK cluster;
  - `future` multisession;
  - `rmarkdown::render` in-process;
  - `quarto render`;
  - a child that changes its working directory;
  - an uninstrumented child under a logging parent, which must fail the
    census.
- **Fresh computation:** a cached and a fresh Quarto render; a `knitr`
  cache; a `targets` store.
- **Loaders:**
  - a plain script;
  - legitimate generated helper code (flagged, not failed);
  - a generated file loaded later (fails);
  - `parse(text =)` from `knitr` chunks (accounted for);
  - a wrapper evaluating an edited chunk (an obligation);
  - a locally installed package (flagged);
  - an original that sources a helper at a path taken from a parameter,
    outside the work tree, under `knit` (unaccounted; fails);
  - a generated file loaded under `knit` (fails);
  - text evaluated inside an original that came from a parameter rather
    than from a chunk (an obligation).
- **Conversions:** fixtures for:
  - `007`, `1.50`, an integer above 2^53, and `1E3` as text;
  - `NA` against `""`, and leading and trailing spaces;
  - a `make.names` header, and a Latin-1 file;
  - a formula cell, an error cell, and trailing empty rows;
  - reordered rows;
  - `100000` written by base R (`1e+05`), a datetime under a non-UTC
    timezone, and a blank written as `NA`;
  - a date-only cell, and a `12:00` cell against `14:00+02:00` (an issue
    without a declared zone);
  - a column holding literal `NA` text and a blank, converted with `na`
    declared as `NA` (a collision; an issue);
  - a workbook with an additional non-empty unchecked sheet (not cleared;
    scope-limited identity only when declared).
- **Semantics neutrality:** a fixture's results, `ls()`, `search()`, and
  random-number state are equal with and without instrumentation.
- **A pilot re-run** through the whole lane, herskind's (§2.2), in the final
  review.

Built with F1–F3 (`tests/test_run_container.py`, `tests/test_rulings.py`,
and `GateTests`): the record boundary, run binding (the image-id, lock,
consumption, failed-start, and A14 cases; the detached path is exercised
through `finalise_run`), rulings including the changed-input case, the
`--vanilla` child, `system()` and PSOCK children, and a project
`.Renviron`. Built with the account of load events (2026-10-08;
`LoadAccountTests`, `DocumentTextTests`, and two Docker runs, one in the
launcher-matrix image): the loader cases above except the edited chunk and
the locally installed package's end-to-end run, which come with the matrix.
Built with step 2 (2026-10-08; `LauncherDockerTests`, `CallrDockerTests`):
of the matrix, `R -f`, `R < file`, littler, `R CMD INSTALL`,
`remotes::install_local`, `devtools::install`, and `callr::r` with and
without the user profile. Built with step 3 (2026-10-08;
`MatrixBaseDockerTests`, `MatrixToolDockerTests`): the rest of the
matrix, `R CMD BATCH`, a child in another directory, the uninstrumented
child, `callr::r` in all three profile modes, `targets::tar_make`,
`future` multisession, `rmarkdown::render`, and `quarto render`. Each runs
the authors' code and leaves no error, flag, or obligation of the account's
own. The rest come with their stages.

## 14. Limits that remain

These are reviewer obligations, discharged in a ruling before admission, or
are documented outside the model:

- **Code that runs without a traced load:**
  - code evaluated from strings built at run time that match no original
    (`unmatched-text` obligations);
  - re-implementations;
  - in-memory patching that the patterns miss;
  - objects with functions restored by `load()` or `readRDS()`.
- **Other languages.** Code in another language called from R, beyond the
  traced `reticulate` calls, appears only as a static loader reference.
- **Image content** loaded other than through a traced loader.
- **Package installs.** The installer's concatenated package source, loaded
  under the package's `PKG` in its staging library, is library code: the
  `local-package` flag covers it, and the per-file parse binds the source
  only where the package has an `Encoding` field.
- **B routes:**
  - forged event lines in the stream;
  - a file written under a bootstrap name (callr's `callr-scr-…`) and
    started as that launcher would;
  - a user hook on a package's load event that evaluates text, which then
    counts as that package's code;
  - starting `exec/R` directly with a hand-made environment;
  - command indirection that hides a launch from the transcript audit.
- **C routes:** same-user host rewrites of receipts, the Docker daemon, and
  md5 second preimages.

The lane covers R only, as its scope already states.

## 15. Build order

Rough size: the foundations took one session; the instrumentation and its
matrix about two more, and the rest one or two, plus the review rounds of
§2.2. `GATE_VERSION` becomes 1.3 when step 7 lands (it did, 2026-10-09).

- [x] 2026-10-05 **F1, the record boundary** (`0ce7f25`):
  - `run-container`'s skeleton: lock, image id, copy, verify, baseline,
    mounts, `--init`, explicit log settings, and a named container removed
    if it fails to start;
  - the exec shim, plus a minimal hook that emits `START`, `END`, and the
    profile `LOAD`, with per-process tokens and the saved parent profile;
  - stream collection, the sealed receipt, launcher binding, and the
    census.
- [x] 2026-10-05 **F2, run and output binding** (`f07763a`; the lifecycle
  landed with F1):
  - per-run collection to `outputs/run-NN/files/` and `stdout.log`,
    consumption, and states;
  - `--detach` and `--finalise`;
  - comparison schema 1.1 output citations, and `target-unbound`;
  - the input-tree rule at gate time, and the credited-run closure.
- [x] 2026-10-05 **F3, issues and rulings** (`59f4e58`):
  - issue ids and fingerprints (`Issue`), and `rule-flags`;
  - raw and admitted coverage;
  - the admission rules in `persist-results` and `human-queue`.
- [x] 2026-10-08 **Instrumentation** (begun 2026-10-06, on PR #7):
  - [x] 2026-10-06 the revision-2 corrections to F1: `max-file=1` and
    `mode=blocking` passed and read back, the three completion facts in
    `run_state`, and the forked child's own `END` from `mcexit`
    (`e6fe231`);
  - [x] 2026-10-06 the full hook (§8), hook `1.1-inst`, with traces
    installed before the profile, and a Docker-backed test of nesting,
    `TEXT` repeats, `CONN`, `PKG`, and forked children;
  - [x] 2026-10-08 the gate's account of `LOAD`, `TEXT`, `CONN`, `PKG`, and
    `HOOKERR` events (§8), with per-load binding of nested loads (D-3) and
    md5 of every original computed by the gate, and the hook and shim bound
    to the launch commit (`63eb010`); hook `1.2-inst`, the `-e` decoding and
    the fork's nesting (`4bf14e8`); and the launcher-matrix test image
    (`tests/fixtures/launcher-matrix/Dockerfile`, `1c0bfe0`);
  - [x] 2026-10-08 `PKGBUILD` for `R CMD INSTALL` (on the shim's capture of
    stdin scripts), with `devtools::install` and `remotes::install_local`;
    the littler shim; the shim's re-pin for callr; the remaining census
    rules (an orphan `FORK`, issue identities on content); and hook
    `1.3-inst` (`R -f`, absolute libraries, a `CONN`'s verified caller)
    (`eba8d98`, `40e2c54`);
  - [x] 2026-10-08 the launcher matrix (§13), on the test image, with
    hook `1.4-inst` (the nonce file), the verbatim text templates, and the
    rmarkdown and Quarto entries on the lane's lists (`8bae60d`; GLPK in
    the image, `a3f2b47`);
  - [x] 2026-10-08 the semantics-neutrality test (§13).
- [x] 2026-10-08 **Fresh computation** (§9).
- [x] 2026-10-08 **Conversions** (§11) and the **static additions** (§10).
  - [x] 2026-10-08 the static additions (§10);
  - [x] 2026-10-08 conversions (§11), with the §13 conversion fixtures.
- [x] 2026-10-09 **The transcript audit** (§12), which writes
  `transcript-audit.json` (`2cef8c7`); the **remaining acceptance tests**
  (§13: every store kind gone at run start); and **the workflow switch**:
  the executor brief (execute workflow v1.3), definition (v1.4), and
  preparation prompt (v1.4) use `run-container`, with the §7 prompt
  points; run records are mandatory for new attempts; `snapshot-code` is
  retired; `coverage_creditable` is dropped; and `GATE_VERSION` is 1.3.
- [ ] **The final review**, with the herskind pilot re-run (§2.2).
  - [x] 2026-10-09 a dry run of the pilot's execution layer
    (`reproduction-gate-1-3-pilot-dry-run.md`), and its defect fixed
    (`f5b77d7`);
  - [x] 2026-10-09 the dry-run record's design for run-time texts (Shawn,
    Q1 (a)): hook `1.5-inst` carries each short text and its caller
    (`65d9eb2`), and the gate's package templates and grouped obligations
    (`a018a0a`). The re-run leaves one `run-time-texts` obligation where
    there were 119;
  - [x] 2026-10-11 the full re-run through the agentic workflow (herskind
    attempt-03; plan `wf_14d5db9b-bed`, execute `wf_7c18dfdc-298`;
    artefacts `78137fe`);
  - [x] 2026-10-12 Astra's and Fable's reviews of the built gate: the round
    does not close the hardening (D: F1, F2, F7, F8, F9, and documentation;
    A: F3, F4, F5, A-new-1);
  - [x] 2026-10-12 the fixes, as gate 1.3.1 (see the note at the top);
  - [ ] the delta review of the fixes by both reviewers, and one pilot
    re-run through the lane (API review gate first). [x] 2026-10-12 Fable's
    delta review, closed at `1d875d2`; [x] 2026-10-12 Astra's delta review
    of `1d875d2` (three D, closed on the branch); [ ] Astra's check of
    those closures; [ ] the pilot re-run, after PR #11 merges.
- [ ] **After gate 1.3 merges** (Shawn, 2026-10-06): split
  `scripts/reproduction-lane.py` into a few modules (runner, records,
  rulings, gate) in its own refactoring PR, checked against the existing
  tests. The launcher binding then hashes the module set, not one file.

## 16. Questions for the reviewers

Reply by agent mail (Astra) or by agent mail or SendMessage (Fable), never on
GitHub. Classify each finding as D, A, B, or C (§2.1). For an A, give the
ordinary sequence of actions.

**Fable answered all five** (2026-10-05; folded into revision 1). **Astra
answered all five** (2026-10-05, read 2026-10-06; folded into revision
2): the stopping rule is accepted, with the assurance statement narrowed;
the log stream is accepted, with delivery and retention pinned; the shim
is sufficient for class A conditional on the real launcher matrix, and no
further ordinary bypass is known; the renderings are sound with three
corrections; and no unstated contradiction was named. Both reviews of
this text are complete.

1. **Stopping rule.** Do you accept §2 and the classification in §2.4? Name
   any point you would reclassify, and why.
2. **Channel.** Is Docker's log stream through `/proc/1/fd/2` acceptable as
   the authoritative channel, or should it be the FIFO with a host
   collector?
3. **Census.** Is the exec shim over `$R_HOME/bin/R`, paired with the hook
   by per-process token, sufficient for class A? Which ordinary launcher
   would bypass it?
4. **Conversions.** Are the accepted renderings in §11 a sound reading of
   §7(d)'s "every value is unchanged"?
5. **Contradictions.** Does this text contradict your review anywhere
   without saying so?

**For the final review (added 2026-10-09):**

6. **Run-time texts (built 2026-10-09; review the build).** The herskind
   dry run (§2.2) raised 119
   `unmatched-text` obligations: 107 subset conditions the authors' code
   builds and dplyr parses, 9 glue placeholders in rlang and cli
   messages, and 3 names ggplot2 parses. Each is one ruling on an md5. Is
   that class A (an ordinary route the gate mishandles), or an operability
   limit outside §2's classes? The dry-run record proposed a design:
   verbatim short texts with their verified caller, templates for package
   internals, and one obligation per place and caller. Shawn ruled to build
   it before this review (Q1 (a)), and it is built (§8; `65d9eb2`,
   `a018a0a`): the re-run leaves one obligation listing the 107 conditions,
   and the package texts match the 12 templates (*corrected 2026-10-12,
   Fable's final review: run-04 shows 17 template matches and 30
   package-source texts; twelve is the number of templates*). Does it close the problem
   without opening a route? In particular: is a template's safety rightly
   carried by its pattern (holes that are R names) rather than its caller,
   given that glue's caller is a bare name the hook cannot verify? Should a
   text over 512 bytes stay an obligation on its md5 alone?
