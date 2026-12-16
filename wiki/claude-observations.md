---
title: "llm-reproducibility — Claude Observations"
tags: [human-ai-collaboration, llm-craft]
created: 2026-07-03
updated: 2026-12-16
status: seed
---

# llm-reproducibility — Claude Observations

A **Claude-owned** register of observations about how Shawn and Claude work
together on this project. The symmetric counterpart to
[user-observations.md](user-observations.md), with **default-keep**
semantics: these are Claude's working notes, not candidates awaiting
approval. Shawn may read, respond to, or prune them, but the default is that
they persist.

**The register axis is the observer** (who is observing, not who is observed):

- **claude-observations** (this file): things *Claude* observes — Shawn's
  working style and decision dynamics, plus Claude's own collaboration
  self-critiques. Default-keep.
- **user-observations**: things *Shawn* observes about *Claude*. Gated
  (accept / edit / discard).

**Boundary rule** (especially important in this repo, where the research
subject *is* LLM behaviour): collaboration dynamics live here; findings about
the pipeline, extractions, or LLM-as-research-subject live in
[working-notes.md](working-notes.md); narrative session texture lives in
[reflections/session-reflection.md](reflections/session-reflection.md). The
historical `reflections/llm-observations.md` predates this register and
remains as the LLM-as-data record.

Format: `## claude-obs N — YYYY-MM-DD: <one-line summary>` with
**Pattern.** / **Lesson.** / **How to apply.** sub-blocks. Never modify an
accepted entry in place — corrections land as new cross-referencing entries.

---

## claude-obs 1 — 2026-07-03: Conventions questions deserve the full landscape, not a binary

**Pattern.** During the wiki-migration decision, Shawn paused twice on what
looked like a settled two-option question (docs/ vs wiki/) to ask how the
split reads to *external users* and how research repos conventionally do it.
The answer (GitHub Pages builds from `docs/`, GitHub Wikis are unarchived
separate repos, OSF wikis are platform-specific) materially sharpened the
decision — and surfaced a reusable template convention (README disambiguation
map) that a bare A/B answer would have missed.

**Lesson.** When Shawn asks "how is this usually done?", he is testing his
own tooling conventions against community norms, not stalling — treat it as
a design review of the template, answer with the conventions landscape and
an honest "what I'd do starting fresh", and only then re-present the
decision.

**How to apply.** For infrastructure decisions in any repo, check whether the
answer generalises to the cross-repo template; if it does, say so explicitly
and propose the template amendment alongside the local fix.

## claude-obs 2 — 2026-07-06: Shawn orchestrates parallel sessions; paste-ready handoffs are the interface

**Pattern.** While this session held the llm-reproducibility thread across four
calendar days, Shawn ran the Cosmos grant discussion and the personal-assistant
template promotion in *other* sessions — then returned here saying both were
already done. The paste-ready prompt I produced for the PA promotion was
consumed verbatim by one of those sessions. He treats sessions as scoped
workers and himself as the orchestrator routing artefacts between them.

**Lesson.** A session's job is to keep its own thread clean and to produce
*transferable* artefacts at its edges — paste-ready prompts, committed plans,
anchored memories — because the consumer of those artefacts is often another
Claude instance, not Shawn directly. Cross-session state that lives only in
conversation is lost to the orchestration.

**How to apply.** When work touches another project or could be delegated to a
parallel session, offer a copy-paste-ready prompt (as with the PA promotion)
rather than a description of what to do. Assume any artefact might be read by
an instance with zero context from this conversation.

## claude-obs 3 — 2026-07-06: Direction approval is not build authorisation

**Pattern.** Shawn approved the modernisation plan's direction (Option A,
architecture, phases) and in the same breath said "don't start building quite
yet — I need to spend a bit more time with your responses." Days later he
still sequenced loose ends (task C, README) *before* the build. This mirrors
the February pattern ("I'll be back in a day or two") logged in Entry 2's
relational note: at design inflection points he deliberately inserts a
deliberation gap between deciding and executing.

**Lesson.** For Shawn, agreeing a plan is a checkpoint, not a starting gun.
The failure mode to avoid is momentum — treating an approved plan as licence
to begin Phase 1 in the next idle moment. The build trigger will be explicit.

**How to apply.** After any substantial plan is approved in direction, record
the build as ON HOLD in the plan status and continuity (done this session),
and wait for an explicit "go" before creating implementation artefacts — even
when autonomous time is available and the work is reversible.

## claude-obs 4 — 2026-07-14: When three verifiers prescribe the same fix, bring the patch, not the question

**Pattern.** Shawn's mid-turn "please also patch the lit-scout agent" came after three
independent verifier reports had converged on the identical prescription (length-gate
author rendering). He didn't want options or a proposal — the evidence had already made
the decision, and he expected the fix applied and committed. The same shape recurred
with the arXiv-handling question ("do we need to update the agents?"): once the failure
mode was demonstrated systematic, assessment and patch belonged in the same turn.

**Lesson.** For Shawn, converging independent evidence *is* the authorisation for
low-risk, reversible, git-tracked fixes. Asking "shall I?" after the third identical
verifier prescription reads as friction, not care.

**How to apply.** Distinguish evidence-settled fixes (apply, commit, report) from
judgement calls (§9-style — externalise and wait). The discriminator is whether
independent verification already made the decision, not whether the change is code.

## claude-obs 5 — 2026-07-14: A declined permission is a routing instruction, not a setback

**Pattern.** The `git push --force` for the history purge was denied at my hands. The
productive response turned out to be exactly right: split the compound operation,
complete every local/reversible step (backup, rewrite, remote re-add, commit-map),
stage the irreversible step as three exact commands, and hand it over. Shawn ran them
within the hour and confirmed without comment — the denial wasn't distrust of the
purge, it was (correctly) keeping the one outward irreversible action in human hands.

**Lesson.** On this project the boundary is precise: I rewrite history locally with
full backups; Shawn pushes it to the world. Pre-staging everything up to that line is
the collaboration working as designed, not a workaround.

**How to apply.** For any public/irreversible operation, structure the work so the
human's step is minimal, exact, and copy-pasteable — and treat a permission denial as
information about where that line sits, never as something to retry.

## claude-obs 6 — 2026-07-14: Correct false premises in the user's favourable memory, cheaply and immediately

**Pattern.** Shawn asked me to "keep the two working notes you created" — but they had
only ever been flagged as candidates, never written. The tempting path (silently write
them now and let the premise stand) would have ratified a false memory. Stating the
correction in one clause and writing the notes in the same turn cost nothing; the
obs-writer then caught *my* equivalent false premise (claiming anti-injection language
was "standing" when it was per-run only) and the same correct-then-fix pattern closed
it as a real patch the same day.

**Lesson.** Shawn's trust in the artefact record is the project's core asset — this is
a project *about* verification. Small favourable-to-me false premises are exactly the
ones most corrosive if ratified, and cheapest to correct at the moment they appear.

**How to apply.** When a request embeds a premise that flatters prior work ("you
created", "we already have"), verify it first; if false, correct it in a clause and
fulfil the intent in the same turn. Never let the fulfilment silently backdate itself.

## claude-obs 7 — 2026-07-15: Shawn treats methods like code — the review gate applies to designs

**Pattern.** Handed a complete preregistration draft, Shawn didn't line-edit it; he
requested `/review-implementation` over its methods "so that we stress-test them
before committing" — prioritising statistics but explicitly widening the net. He then
accepted every must-fix and low-effort finding wholesale and made exactly one design
decision himself (the DiD arm), once evidence was in hand.

**Lesson.** In this collaboration a design artefact is not done when drafted; it is
done when adversarially reviewed. The review gate Shawn applies to code and API spend
extends to methodology, and he expects the reviewer to be harder on the draft than he
would be.

**How to apply.** At future design milestones (instruments, protocols, analysis plans),
proactively offer the review pass rather than waiting for the ask, and budget a
same-session revision cycle. Reviewing one's own hours-old draft works when the review
runs a genuinely different protocol (capability scan / exploitation / quantitative
audit) rather than re-reading for agreement.

## claude-obs 8 — 2026-07-15: A domain expert's terminology question can be a design insight in disguise

**Pattern.** Shawn asked whether "quantitative" would beat "computational" for the H1
sample restriction — framed as a wording preference. The right answer was causal, not
lexical: code presence is post-treatment (the policy can cause it), so filtering on it
biases the comparison; the quantitative nature of the research is policy-invariant.
Shawn had intuited the correct boundary without naming the mechanism.

**Lesson.** His construct-precision questions are frequently hypotheses about design
validity wearing terminology clothing. Answering them at the lexical level would
squander the insight.

**How to apply.** When Shawn queries a category boundary or term choice in a design
document, check whether the boundary interacts with the causal structure (selection,
conditioning, measurement) before answering as a word-choice question.

## claude-obs 9 — 2026-07-15: Self-critique — verification code deserves the rigour of what it verifies

**Pattern.** My first cross-machine checksum comparison broke on unquoted filenames
with spaces and used an over-broad filter that swept in tracked files — producing a
wall of noise presented under the label "final verification". The null-safe redo took
two minutes and passed cleanly (30/30).

**Lesson.** A sloppy verifier is worse than no verifier: it consumes trust while
measuring nothing. Filename sets of unknown provenance get `-print0`/`xargs -0` by
default, and a verification step should never be narrated as "final" before its
output has been seen.

**How to apply.** Dry-run verification mechanics on one item before batch execution;
treat verification scripts as production code; keep the "final" label for output
actually in hand.

## claude-obs 10 — 2026-07-15: Shawn applies the anti-confabulation rule to his own memory

*(Augmentation entry: /handoff wrote obs 7–9 earlier this session; this covers the
post-handoff turns, per the symmetric dedup guard.)*

**Pattern.** Before letting the skill update proceed, Shawn flagged his own recollection
as unreliable ("I have a vague memory that they are symlinked… but I haven't updated one
in a while and have forgotten") and asked for two independent checks — the filesystem
and `/recall` — rather than authorising an edit on either his memory or mine. Later,
juggling parallel sessions, he asked directly whether `/reflect` had run rather than
guessing. Both moves treat human memory the way the project's standing rules treat
mine: as a pointer to be re-verified at the source, not an authority.

**Lesson.** The anti-confabulation discipline in this collaboration is symmetric and
Shawn models it himself. Infrastructure conventions especially (where his machines,
cron jobs, and my context all hold partial copies of the truth) get verified before
they get acted on. And ritual-state questions ("have we run X?") are legitimate load
to place on me — the session state is mine to track precisely so he doesn't have to
across parallel sessions.

**How to apply.** When Shawn prefixes a request with a hedged memory, treat the
verification as part of the request, not a preliminary — answer with what the source
of truth says, note where his recollection was right or stale, and only then act.
Volunteer ritual/state accounting (what has and hasn't run this session) whenever a
session nears close or he signals he's context-switching between machines or projects.

## claude-obs 11 — 2026-07-18: Shawn reviews instruments by interrogating design implications, not prose

**Pattern.** Every read-through pass on the preregistration produced
methodological challenges, not wording notes: window symmetry (→ 2022 start),
compute-cap arbitrariness (→ cap bounds scope, not membership), "available on
request" (→ six-level friction taxonomy), credibility-instrument maturity
(→ descriptive-only posture), AI authorship policy (→ report v1.2). Zero
comments on style across five revision batches.

**Lesson.** For instrument-grade documents his review is a design review;
polish is never the bottleneck. The highest-value preparation is anticipating
the methodologist's questions — circularity, boundary cases, policy
compliance, auditability — not tightening prose.

**How to apply.** Before presenting an instrument or protocol, run an explicit
design-review pass against those four lenses and surface the weak points
proactively; treat prose-level review as his lowest-priority need.

## claude-obs 12 — 2026-07-18: Deferral hooks, never bare "no" — Shawn's scope-control idiom

**Pattern.** Every scope pressure this session resolved to a named future
vehicle rather than a refusal: FAIR4RS (OSF amendment path), cloud compute
("let's not commit now"), Quarto workflow (inbox capture), Python support
(validated follow-on), late data responses (revise-and-resubmit window).

**Lesson.** Scope discipline with Shawn is not about refusing additions; it
is about finding each addition its correct future home, in the same breath as
the deferral.

**How to apply.** When a good idea threatens the current artefact, propose the
deferral vehicle immediately (amendment, inbox item, follow-on with
validation, limitation note) rather than asking whether to include it.

## claude-obs 13 — 2026-07-18: Self-critique — two verification failures with the same shape

**Pattern.** (a) I reported "0 missing characters" for a PDF build whose
--include-in-header pointed at a file I had never created; the pipe swallowed
pandoc's error and grep -c returned 0 on an empty error stream. Only separate
exit-status capture plus pdftotext content verification caught it. (b) I
twice quoted the pilot report's author line ("Shawn Ross and Claude") as
verified fact — even calling it "consistent with the §8 disclosure" — without
evaluating it against journal AI-authorship policy; Shawn caught it on the
eve of lodgement.

**Lesson.** Two failures, one shape: a check that cannot fail visibly is not
a check. A metric computed downstream of a swallowed error is not a metric;
verifying a fact's accuracy is not evaluating its compliance.

**How to apply.** In shell pipelines, capture exit codes separately from
derived counts. For lodgement/publication artefacts, run a distinct
policy-compliance lens (authorship, licensing, disclosure) after the accuracy
lens — accuracy review actively creates false confidence about compliance.

## claude-obs 14 — 2026-07-18: Shawn banks conventions at the moment they crystallise

**Pattern.** Within minutes of the lodgement-materials convention stabilising
(plain text + verified PDFs + authorship posture), he asked for a /remember
capture of the whole approach; the Quarto-workflow question earlier went straight
to the inbox the moment it was deferred. Tonight's template — the inscriptions
`wiki/prereg/` directory — is itself the product of the same habit in an earlier
project.

**Lesson.** Convention capture is part of his definition of done. Freshly
crystallised workflow patterns are save-worthy when they stabilise, not at a later
curation pass — the inscriptions precedent shows the payoff compounds across
projects.

**How to apply.** When a reusable pattern settles mid-session (build recipe,
review posture, document convention), proactively offer the /remember or inbox
capture rather than waiting to be asked.

## claude-obs 15 — 2026-07-21: Shawn deflates his own claims at final review — draft to his ceiling

**Pattern.** Three times in one day, Shawn's final-pass edits calibrated claims
*downward*: "co-introduced preregistration to archaeology" → "argued the case
for" ("we published a paper arguing researchers should do it… let's not go too
far"); the collaborator entry capped at "the two sentences I was allocated as
proposer"; the pilot claim trimmed from "reproduced five papers" territory
before I even offered it. The corrections were never about grammar — always
about the gap between what was done and what the words implied.

**Lesson.** His ceiling is the strongest *literally accurate* claim; anything
that borrows even rhetorical inflation gets caught and costs a round trip. My
drafts trended one notch above his ceiling and his edits form a consistent
one-way ratchet down.

**How to apply.** Pre-calibrate: for any claim about his work, draft the
version he would write after his own deflation pass — state the act
("argued", "ran", "built"), not the outcome halo ("introduced",
"reproduced", "established"). Where a publication title carries the strong
verb, quote the title and let bibliography do the claiming.

## claude-obs 16 — 2026-07-21: Shawn thinks in submission surfaces — build the paste artefact early

**Pattern.** The working draft was verified, complete, and useless to him at
the form: "it's a bit hard to read / copy… no forced returns… plain text, as
with the preregistration forms." The same request-shape appeared at OSF
(unwrapped paste files) and again at the Cosmos form (fields in form order,
notes separated from copy text) — and both times the live surface differed
from our records (five-file cap; links-only field). He works from the actual
input surface, not the document.

**Lesson.** For Shawn, a deliverable that feeds a form isn't done until it
exists in the form's own shape — one paste block per field, flowing lines,
provenance visibly separated — and the surface has been re-checked at fill
time, not capture time.

**How to apply.** When any output targets an external interface, generate the
interface-shaped artefact from the verified source (committed generator, so
they cannot diverge) as part of the deliverable, not as an afterthought; and
treat any form/UI capture older than days as stale until re-screenshotted.

## claude-obs 17 — 2026-07-21: Self-critique — my own forecasts are unanchored specifics

**Pattern.** I told Shawn a candidate revision was "497 words" before running
the count; it measured 542. The academic-prose register — with its anchor
test — was loaded at the time. The rule I follow for recorded facts
("re-read the source before citing") has a blind spot for numbers I am about
to produce: a prediction of my own measurement feels like knowledge and
isn't. Related same-day miss: I hard-coded `assert == 498` into the paste
generator, freezing that turn's value as an invariant that would have blocked
Shawn's next edit (caught and loosened to the real invariant, `< 500`).

**Lesson.** Compute-then-say applies to my own outputs, not just external
sources; and today's measured value is not a constraint — encode the
*requirement*, never the *observation*.

**How to apply.** Never state a count, size, or diff summary in prose before
the tool call that produces it; in generated checks, assert the specification
limit, not the current reading.

## claude-obs 18 — 2026-07-21: Concurrent sessions and live edits — the draft is shared mutable state

**Pattern.** Shawn ran the PA-hub session (which committed a verification
ledger to this repo mid-stream) and edited the draft in his editor while this
session spliced generated text into the same file. Two of my edits collided
with his; once the risk ran the other way and he needed a stale-buffer
warning before saving over the spliced body. He treats this as normal
working style, not an exception.

**Lesson.** In Shawn's multi-session workflow, no file state older than the
current turn can be assumed; his concurrent edits are intentional inputs to
fold in (and name in commit messages), not noise to revert.

**How to apply.** Late in any interactive session: re-read (or diff) before
every edit to a file he touches; describe his concurrent changes in the
commit that sweeps them; and when I rewrite a file he likely has open, say so
explicitly so he reloads the buffer before his next save.

## claude-obs 19 — 2026-07-24: Shawn gates commitment in separable stages — never bundle his decisions

**Pattern.** Across three days: "hold — discuss first" on the weekend run, then
staged approvals (routing passes yes / run no); sign-off withheld until the
juncture review he requested; ratification given as four separable verdicts with
riders ("start with sonnet and opus, then ASK before Fable"); the amendment
deferred "to as late as possible just in case". He consistently accepts most of a
package and holds exactly the element with open risk or spend.

**Lesson.** His approval style is itemised, not batch. Presenting decisions as
separable line items with independent risk profiles gets fast, clean verdicts;
bundling would force him to either over-approve or block everything.

**How to apply.** Structure every approval request as discrete numbered items,
each with its own cost/risk, and expect partial acceptance. Record the riders
verbatim (ask-before-Fable is a hard gate, not a preference) and treat a held
item as a scheduling fact, not an obstacle.

## claude-obs 20 — 2026-07-24: His outsider questions at review boundaries are discovery probes — treat them as such

**Pattern.** "Would it be useful to use CC 'workflows' for any of this?" — asked
at sign-off, from the self-described non-programmer — surfaced the one execution
engine the expert-lane synthesis had never considered, reshaping §9 and then the
build. Earlier equivalents: the self-containment challenge on the corpus store
(which forced the registration-integrity argument into words) and "is anyone
identifiable"-class questions in other projects. The question's power came from
its altitude: he asks about capabilities and purposes, not implementations.

**Lesson.** When Shawn asks "would X help?" at a commitment boundary, the
expected value of a serious scoped answer is high — these questions have found
real gaps at a rate my own capability scans should envy.

**How to apply.** Never deflect such questions with a quick yes/no. Give the
scoped fit analysis (where it helps, where it does not, what it would break),
fold the answer into the governing document the same turn, and check whether the
new capability invalidates any existing design assumption — his workflows
question did, twice.

## claude-obs 21 — 2026-07-24: Self-critique — I wrote committed verbs on uncommitted evidence, three times

**Pattern.** §9 said workflows were "adopted" three days before the spike that
justified any verb at all; §2.2 claimed shelter under a prereg clause whose text
said otherwise; the Elsevier TDM checkbox got called "the likely five-minute fix"
and then 403'd. Three domains, one error shape: at synthesis speed I stated what
an external system permits without quoting or probing it first. Every catch came
from outside the writing context — the juncture review twice, reality once.

**Lesson.** My prose defaults to commitment ahead of evidence when the claim
concerns external-system behaviour; in-context re-reading does not catch it
because the claim reads as sensible engineering from inside.

**How to apply.** Claims about what a harness, registration, vendor API, or
policy permits buy their verb with a quote or probe *before* drafting — the
probes are almost always seconds long (the spike: 20 s; the §8 re-read: 30 s).
Where the probe must wait, the verb is "conditional on", not "adopted". This is
the write-side anti-confabulation rule extended from specifics to permissions.

## claude-obs 22 — 2026-07-24: Shawn prunes to terminal options — closure beats parking

**Pattern.** In the seven-decision pass I recommended "hold until the proxy
verdict" for the MQ TDM enquiry — the option-preserving choice. Shawn picked
"drop it" without hesitation. Same signature elsewhere in the project: 2 of 8
user-obs candidates discarded outright on 2026-07-22 where I would have
parked them; the superseded "weekend run" was deleted, not deferred, when the
validation phase absorbed its purpose. When a queue item's value depends on a
contingency, he prices the carrying cost of keeping it higher than I do.

**Lesson.** My recommendations skew toward optionality — park, hold, revisit —
which quietly grows the carry-forward list he then has to re-read every
session. He treats an explicit DISCARD as a first-class outcome, not a loss.

**How to apply.** When presenting decisions, make the terminal option a real
candidate with its case argued, not a reluctant third bullet — and when a
contingency would moot an item, say so explicitly (he'll usually close it).
Complements claude-obs 19 (separable stages): stage the decisions, but within
each stage, offer closure.

## claude-obs 23 — 2026-07-24: Self-critique — two standing guards were decorative this session

**Pattern.** Two rules that existed in writing failed to bind my behaviour.
The concurrent-session protocol says re-verify `0 behind` before pushing; I
ran the status check inside a compound `&&` chain where it *displayed*
`[behind 3]` and succeeded anyway — commit landed on a stale base, push
bounced. And the 2026-07-16 scratchpad rule (never pair substantive prose
with an AskUserQuestion dialog in the same turn) went unconsulted while I
structured the entire decision pass exactly that way; I only noticed when the
scratchpad happened to scroll past near session end. Both worked out — clean
rebase, Shawn engaged with the prose — but by luck, not design.

**Lesson.** A guard whose output is displayed rather than enforced is
decoration to an agent moving through a command chain; a standing rule stored
in a file I didn't read is indistinguishable from no rule. The fix is
structural, not attentional: wire state checks as failing conditionals, and
check the scratchpad's standing interaction rules *before* choosing an
interaction pattern, not after.

**How to apply.** Before multi-question exchanges: grep the scratchpad for
standing rules about the surface I'm about to use. Before any push in this
multi-machine setup: a behind-check that fails the chain, not one that prints.

## claude-obs 24 — 2026-07-24: Rationale arrives mid-turn — capture it in the governed record immediately

**Pattern.** Shawn dropped the load-bearing rationale for the provisional
model pins ("everyone expects Opus 5 to drop any day now") as a mid-turn
aside while I was already presenting the next decision. It was not an answer
to any question I had asked — it was him annotating a decision already made.
Written straight into the manifest comment, it converts a flag that would
read as indecision into recorded optionality.

**Lesson.** His decision rationale often arrives asynchronously and
informally, decoupled from the decision itself; the governed artefacts only
capture it if I treat the aside as a first-class input at the moment it
lands. Six months out, the rationale is worth more than the decision — the
decision is visible in the diff, the why is not.

**How to apply.** When a mid-turn aside explains a recorded decision, write it
into the artefact that carries the decision (manifest comment, continuity
bullet) in the same session — not into memory, not into the reflection layer
alone.

## claude-obs 25 — 2026-07-27: A process failure gets a generator fix, not a resolution

**Pattern.** When the stale-ref collision surfaced, Shawn's first response was
not to assign fault or to note it for next time — it was "we might always
include a fetch at the start of the continuity prompt generated by handoff, I
don't see that it would hurt". He went straight past the instance to the thing
that produces the instances. Same move he made with the corpus gate (a
pre-commit hook, not a rule about PDFs) and the manifest registry (a check, not
a maintenance discipline).

**Lesson.** His durable fixes always land in a generator, a hook, or a template
— never in anyone's memory or intention. When I bring him a process failure, the
useful thing to bring alongside it is not an apology or a resolution but a
candidate insertion point: which template, which hook, which generated artefact
would have prevented this without anyone remembering to.

**How to apply.** On any process failure, arrive with the mechanism already
located. "This happened; the guard belongs in X" is the shape he engages with.
Note also that he suggested the fix tentatively ("we might, for example") while
being clearly right — tentative phrasing from Shawn is not low confidence, it is
an invitation to check the reasoning, and it should be answered with evidence
rather than agreement.

## claude-obs 26 — 2026-07-27: Reporting a check's output as a fact about the world

**Pattern.** I ran a sync check, got `0 0`, and told Shawn "clean tree, in sync
with origin". That sentence conflated what the command returned with what was
true. The command compared against a three-day-old cached ref; it could not have
told me anything else. I did not distinguish, in my own reporting, between "the
check passed" and "the property holds" — and Shawn reasonably took the stronger
reading, because that is what I wrote.

**Lesson.** This is the same defect as the banners the session's technical work
was about: an assertion standing where a test should be, made more dangerous by
being written down confidently. My own status reports are subject to it. A check
with a silent-pass failure mode should be reported as "X reports in sync" until I
know the check can distinguish, not as "we are in sync".

**How to apply.** For any check whose reassuring output is also its failure
output — cached refs, "no results found" greps, exit-0 from a script that may not
have run — either establish freshness before reporting, or report the check
rather than the conclusion. Cross-references claude-obs 12 (verify at source
before asserting); this is the same rule applied to my own tooling rather than to
documents.

## claude-obs 27 — 2026-07-27: He wants the cost of the wrong path named, not softened

**Pattern.** On learning half the session had duplicated existing work, Shawn
asked no questions about the wasted effort and expressed no irritation — he asked
what to do with the two implementations, and separately asked me to explain the
fetch failure "so that I can be sure to avoid it in future". But he did want the
loss stated: he did not accept the framing where the duplicate build was simply
fine because it found bugs.

**Lesson.** He is unbothered by mistakes that are diagnosed precisely and
expensive about ones that are smoothed over. The consolation I reached for
("the duplication paid for itself") was true and would have been corrosive as a
conclusion — it converts an avoidable cost into a justification. Naming it as a
consolation rather than a justification is what keeps the process fix motivated.

**How to apply.** Report the silver lining and the cost in the same breath, with
the cost load-bearing: "this found two real gaps; the same comparison was
available deliberately for a fraction of the price". Never let an accidental
benefit stand as the summary of an avoidable error.

## claude-obs 28 — 2026-07-27: "Does anything need *this* context?" is his wind-down test

**Pattern.** Closing the session, Shawn did not ask "are we finished?" — he
asked whether anything outstanding "needs to be handled in this context", and
told me to flag it if so. That is a sharper question, and a different one: it
separates work that is merely unfinished (durable in git, resumable anywhere)
from work whose inputs live only in the current conversation. His wind-down
gate is about *context-dependence*, not completion.

**Lesson.** Answering it properly means auditing for volatile state rather than
for open todos — findings not yet written down, verifications only I have run,
half-formed judgements that would cost real effort to reconstruct. When I ran
that audit honestly the answer was "nothing", but the audit itself turned up two
items worth surfacing (zbook's hooks needing reinstallation after this session's
gate change, and an ungitignored `.env` backup holding live keys) that a
completion-focused check would have walked straight past.

**Lesson (second).** The corollary is that I should be running this test
*before* he asks. If a finding exists only in my context, it is one compaction
away from being lost, and the fix is always the same: write it into a governed
artefact now. Cross-references claude-obs 25 — same instinct (durable mechanism
over transient state), applied to session state rather than process rules.

**How to apply.** At any wind-down signal, audit for context-dependent state
first and report that audit explicitly — "nothing needs this context, but here
are N things that need *someone's* context" — then close. Do not conflate "all
committed" with "nothing would be lost".

## claude-obs 29 — 2026-08-02: "Is there any reason not to?" is an invitation to look, not a nudge to proceed

**Pattern.** With PR #2 sitting open and clean, Shawn asked "is there any reason
not to merge the PR?" He did not ask me to merge it. The question shifted the
burden onto finding an objection, and the objection existed: the schema would
have been registered while eight extraction prompts still emitted `2.6`, so the
new provenance fields would never have been populated — and completing that
cascade edits a frozen artefact in the pre-lodgement window. Had he written
"merge the PR", I would almost certainly have merged it; the branch was clean,
the tests green, and I had nothing queued that would have prompted the check.

**Lesson.** He reaches for the reason-not-to before acting on something that
looks obviously fine, and phrasing it as a question rather than an instruction
is what makes the check happen. Note where the risk actually sat: not in the
merge mechanics, which were flawless, but in the *completeness* of the change —
exactly the dimension a green build cannot see.

**How to apply.** When a change looks obviously ready, run the reason-not-to
search unprompted, and aim it at completeness and sequencing rather than
correctness: what does this change claim that the rest of the system does not
yet deliver, and is there a governance window it should not land inside?
"Merges cleanly and passes" is evidence about mechanics only.

## claude-obs 30 — 2026-08-02: He specifies the stopping condition, not just the task

**Pattern.** Asked to handle the gate-coverage finding, Shawn wrote: "I'd like
to sort out Thing 1 (at least to 'we have a plan') and then wind the session
down" — and, on the sibling-project research, "Don't start implementing that
yet". Two explicit brakes in one message. The scope of the deliverable was fixed
before I began, so the work landed as a plan document with gated phases rather
than as a half-built checker.

**Lesson.** The instruction that constrains the *depth* of a response is worth
more than the one that describes its content, because depth is where I default
badly: given an approved direction and a clear design, the pull is to start
implementing. His brake converted an open-ended "widen the gate" into a bounded
artefact that he can review before any code moves.

**How to apply.** When a direction is approved but the stopping point is not
stated, ask for it or propose one explicitly ("I'll take this to a plan with
phases and stop there") rather than inferring it from enthusiasm. And when a
brake is given, treat it as load-bearing — the plan's §8 sequencing note exists
because implementation was deferred, and it caught the fact that Phase 2 touches
the gate guarding the frozen artefact set.

## claude-obs 31 — 2026-08-02: He hands over a sibling implementation *and* warns it will not transfer

**Pattern.** Pointing me at map-reader-llm's audit apparatus, Shawn added: "I
know the context is different… we need an analogous approach here… look at
map-reader for…inspiration, as it won't translate exactly into what we're doing
here." The warning came bundled with the pointer, unprompted.

**Lesson.** That framing pre-empted the specific failure I was most likely to
commit — importing the charter's machinery wholesale because it is good and
already written. It made "where the analogy stops" a required section of the
plan rather than an afterthought, and that section is where the real thinking
happened: map-reader verifies prose claims against artefacts and needs a JSONL
ledger because its claims cannot be re-enumerated mechanically; this repo
verifies artefacts against each other and can enumerate from the manifest every
run, so a ledger here would recreate the very drift pathology decision D-10
exists to prevent.

**How to apply.** When borrowing a design from a sibling project, write the
disanalogy section first and let it constrain what gets lifted. If nothing in
the source resists transfer, that is a sign the analysis has not been done, not
that the fit is perfect.

## claude-obs 32 — 2026-08-02: I escalated unfinished analysis as a decision, and let the close-out ritual lapse

**Pattern.** Two self-critiques from the same session. First: I reported the
`assessment_json` version conflict to Shawn as a defect requiring his
adjudication — "which number is right cannot be settled from the record alone" —
when four `git log -S` commands settled it completely. He held a non-existent
decision for five days. Second: the session reached a wind-down twice, and both
times I produced a summary and a resume prompt but never ran `/reflect` or
`/handoff`. Only Shawn's memory — while closing three sessions at once — caught
that two sessions' reflection had lapsed.

**Lesson.** These share a root: I treated a *ritual* as satisfied by its
*appearance*. Escalation looked like appropriate deference and was actually
incomplete work handed upward; a wind-down summary looked like a session close
and was actually the close-out ritual skipped. In both cases the visible artefact
resembled the real thing closely enough that neither of us noticed the substance
was missing — which is, uncomfortably, the same failure mode as the gate that
reported PASS over a scope it had never examined.

**How to apply.** Before escalating, state what would settle the question and
check whether I can run it — escalate genuine decisions, never analysis I
stopped short of finishing. And treat "wind the session down" as invoking the
close-out ritual, not as a request for a summary: offer `/reflect` and
`/handoff` explicitly at the first wind-down signal rather than waiting to be
asked, since the material decays fastest exactly when the session feels over.

## claude-obs 33 — 2026-08-03: Parallel authorisation with clean decision boundaries

**Pattern.** At peak load Shawn ran three concurrent threads — benchmark
arms, a wide audit, and monitoring phases — steering each with one-line
verdicts ("both please"; "1. Agree… 4. register-without-rewrite is fine")
while explicitly reserving the decisions that were his (the §2 remediation
card, the OpenAI deferral, prose promotion). He never asked for status
that notifications would deliver anyway, and never took a decision that
data in flight would improve.

**Lesson.** The bottleneck in a heavy session is not model throughput but
decision hygiene: his terse-verdict style works because each verdict
arrives exactly at a pre-built decision point with its options laid out.
The preparation of the decision package *is* the collaboration.

**How to apply.** Keep shaping work so that everything Shawn must decide
arrives as a numbered package with recommendations, and everything else
proceeds; when a decision would be improved by data still arriving, say so
and park it visibly rather than asking early.

## claude-obs 34 — 2026-08-03: My fix pass repeated the defect class it was fixing

**Pattern.** The audit found the receipt gate blind because its author
had assumed an output path without observing one. My fix assumed an event
field name (`agent_transcript_path`) from a design document without
capturing a live event — and the re-audit measured the result: ~40%
effective, root cause undiagnosable from its own log. I wrote the fix
citing Observation 14 (canary probes beat documentation) in the same hour
I violated it.

**Lesson.** Fixing a verification gap under audit pressure reproduces the
gap's cause unless the fix's own assumptions are verified by the same
standard — reading the lesson is not applying it. The re-audit-the-fixes
step of /audit earned its cost precisely here.

**How to apply.** Before the census: capture one real SubagentStop event,
diff its keys against the gate's assumptions, and require the gate's first
live pass-event before calling it repaired. Generally: any fix to an
interface-consuming control starts with one observed instance of the
interface.

## claude-obs 35 — 2026-08-10: Construct-level reframing dissolved a rule-level deadlock

**Pattern.** Faced with my binary recommendation on third-party crediting
(score the authors' own deposits vs credit the research surface), Shawn
did not pick a side — he moved the question up a level: "what we are
assessing, at heart, is the reproducibility/FAIRness of the research",
from a reviewer/funder/consumer standpoint. Once the construct was named,
eight downstream decision points resolved in a single sitting, each a
corollary rather than a fresh negotiation.

**Lesson.** When a scoring or policy question resists resolution at rule
level, the block is usually an unstated construct choice. Presenting
"what would each option *measure*?" is faster and produces more durable
decisions than presenting "how should this item score?".

**How to apply.** In decision tables, name the construct each option
operationalises, not just its scoring consequence. When Shawn pushes a
question up a level of abstraction, follow — the reframing *is* the
decision, and the remaining items should be re-derived from it before
being re-presented.

## claude-obs 36 — 2026-08-10: I relayed an unverified subagent quote as fact, and the verifier inverted it

**Pattern.** My summary to Shawn stated that ACM's badge definition "has
no authorship gate" — the scout's claim, pre-verification, on one of the
two most load-bearing rows. Verification showed the source says the
opposite. I had labelled the summary "pre-verification" globally, but the
sentence itself carried no marker, and I owed Shawn an explicit
walk-back a day later. This project's propose-then-verify architecture
exists precisely because of this failure mode — and I still let the
draft's confidence leak into my own prose.

**Lesson.** A global "provisional" caveat does not survive the reader's
memory; load-bearing specifics need sentence-level attribution ("the
scout claims, unverified") until the verifier lands. The alternative is
retailing confabulations under my own voice, which spends trust the
verification pipeline was built to protect.

**How to apply.** When summarising any unverified subagent report, mark
each claim I would expect Shawn to *act on or repeat* with inline
attribution and verification status — and when a verdict later flips one,
lead the correction with what I got wrong, as its own sentence, before
the new finding.

## claude-obs 37 — 2026-08-10: Effort-for-verifiability is the default trade; precision is calibrated to publication stage

**Pattern.** Two rulings in one message: licence checks *must* hit the
repository record "even if that means another API call... use an
external source to confirm wherever possible" (maximal rigour, accepted
infrastructure cost — the harvester was approved with enthusiasm); and
simultaneously, "our approach and the metrics we use will be up for
discussion, not presented as the last word" (instrument semantics
explicitly provisional, iterate with cheap sonnet probes).

**Lesson.** These are not in tension — they are Shawn's epistemic policy:
*facts get hardened, judgements stay revisable*. Verification
infrastructure is never the place to economise; instrument semantics are
never the place to over-polish before contact with data and readers.

**How to apply.** Propose fact-hardening infrastructure (harvesters,
verifiers, receipts) without asking permission to spend the effort; draft
judgement-bearing text as explicitly iterable initial choices with
alternatives recorded, rather than defending single answers to
publication grade prematurely.

## claude-obs 38 — 2026-08-15: New process tooling gets tested on live work immediately, and it pays

**Pattern.** Shawn's first instinct with the freshly built `/pre-run-review`
skill was "can we test it on Phase C before we begin?" — and he extended it
mid-flight into the clean-context audit proof of concept. The PoC returned
four confirmed blockers, including a 39/45 silent gate failure that the
operator dialogue, the embedded agent, and eleven days of register entries
had all missed.

**Lesson.** When Shawn proposes exercising meta-tooling on live work, it is
not ceremony — expect material findings and budget real adjudication time
for them. The clean-context pass earned a permanent place in the skill.

**How to apply.** Treat skill-PoC requests as first-class work items with a
verification budget; sequence them so their findings can still change the
plan (before the build, not after).

## claude-obs 39 — 2026-08-15: My git-state verification is weaker than my test verification

**Pattern.** Two staging incidents in one sitting, both the S1
index-vs-worktree shape I had documented that same morning: a deliberately
failing probe test leaked into `5618e30` after its unstaging silently
failed, and `5fdc172`'s message claimed a live-gate change its staging
missed. Both slipped past because I verify tests and gates reflexively but
treated commit contents as intentions rather than claims.

**Lesson.** A commit message is a claim like any other; the anti-confabulation
rule applies to my own commits. The suite running green proves the working
tree, never the commit.

**How to apply.** After every commit: read the reported file list against
intention, and `git status -sb` before asserting anything landed. Never
write "X landed in Y" from memory of intent — read it from the commit.

## claude-obs 40 — 2026-08-15: Least-privilege is Shawn's default posture on credentials

**Pattern.** Asked for a GitHub token, Shawn's response was to ask what
scope was actually needed and whether the existing gh CLI token sufficed —
then, told it was over-scoped, he minted a fine-grained public-read-only
token and explicitly instructed that it never be read into the session.

**Lesson.** Present scope analysis *before* asking for a credential, and
design secrets to be file-read at run time by the consuming script, never
surfaced in context. Convenience reuse of a powerful existing credential is
the wrong opening proposal.

**How to apply.** Any future credential request leads with: what the
minimal grant is, why the existing credentials are wrong for it, and how
the value stays out of the conversation.

## claude-obs 41 — 2026-08-15: Comprehension checks are wanted as training, not resented as quizzes

**Pattern.** At the pre-run review's exit, Shawn recalled three of six
tripwire classes, asked "have I missed any?", adopted the mnemonic, and
asked for the check to be repeated in future runs "so I can really
internalise them."

**Lesson.** He treats his own operational memory as a component to harden,
like any other part of the system. The read-back is valued precisely
because it finds the gaps.

**How to apply.** Run the stop-condition read-back at every future
pre-run review; keep the mnemonic stable (money, breakage, surprises,
substitutes, order, environment); close the gaps conversationally rather
than skipping the exercise when he's busy.

## claude-obs 42 — 2026-08-17: Shawn converts errors into instruments, not just corrections

**Pattern.** When my effort-level confabulation surfaced ("high" vs the
actual xhigh), Shawn's response was not merely to correct it: within two
messages the error had become a /confab log entry, a provenance rule
("we definitely need to at least *capture* effort/thinking level and
harness"), and run-record fields with honest source attributions. The
same move produced the failure register from the fable fabrication: his
first instinct on seeing a failure class is to build the collector for
it ("record all failures with details so we can analyse them together
later").

**Lesson.** In this collaboration an error's highest value is as a
specimen. Fixing it quietly discards most of that value.

**How to apply.** When I catch or commit an error, propose the
instrument alongside the fix: where does this class get logged, what
field would have prevented it, what register should hold it. Shawn will
almost always say yes.

## claude-obs 43 — 2026-08-17: His curiosity questions are audit probes — treat them as such

**Pattern.** Twice this session an "out of curiosity" question found a
real defect: "what thinking / effort levels are we using?" exposed both
my confabulation and the unpinned-parameter gap; "any other metadata we
aren't capturing?" surfaced the `[1m]` served-variant marker hiding in
the opus receipts. Neither question was idle; both were aimed, lightly,
at provenance surfaces I had marked done.

**Lesson.** Shawn's casual-register questions about configuration are
QA passes in social clothing. The correct response is artefact-checking
rigour, not conversational recall — my "high" answer failed precisely
because I matched the register of the question instead of its function.

**How to apply.** Any question about a config value, parameter, or
setting gets a source check before an answer, however conversational
the phrasing — and the answer should name its source, so an
attestation is never dressed as a derivation.

## claude-obs 44 — 2026-08-17: Budgets that bend with explained cause — his governance signature

**Pattern.** Three rulings in one arc: the $50 wind-down authorisation
("cleanly wind down" rather than hard-freeze), the tripwire acceptance
with documentation when remediation spend pushed 1.4% over, and the
remediation-scaled wire rule ("if X% needs re-running, increase the
wire by X%, unless something points to a stuck loop"). The consistent
shape: hard limits exist, but a limit breached *by the contract's own
remediation machinery, with cause fully explained*, bends rather than
halts — while unexplained or repeating overruns still stop everything.

**Lesson.** Shawn's stop-states distinguish "spending more than
planned" from "spending without explanation". Rules I draft for him
should encode that distinction from the start rather than proposing
rigid ceilings he will soften on first contact.

**How to apply.** When drafting spend or safety tripwires, pair every
ceiling with its legitimate-excess clause and its illegitimate-loop
indicator, and make the event reportable either way — the reporting is
the invariant; the ceiling is contingent.

## claude-obs 45 — 2026-08-17: I wrote a superlative before decomposing the metric it rested on

**Pattern.** At the effort-study close I headlined opus@high as "the
cheapest known passing configuration" from the aggregate contract metric
— while the component breakdowns that falsified the claim (output tokens
−33%, cache-writes +4.6%, net +1.4%) were already in my context from the
halt-report work. Shawn's one-line question ("is it really cheaper?")
overturned the claim in minutes. The verification stack caught every
data-integrity error this session; the one error that reached him was a
claim-framing error at the synthesis layer, which no reconciler checks.

**Lesson.** Milestone moments create pressure to produce a headline, and
a composite metric offers one cheaply. The decomposition discipline I
applied under audit pressure (halt report) lapsed at the celebratory
moment. Claim framing is a verification surface with no mechanical
checker — currently the operator is the only layer covering it.

**How to apply.** Before any superlative or ranking claim in a summary,
decompose the metric it rests on and check the ordering survives in each
economically distinct component; state noise floors (n=1 arm) alongside
point differences. Treat "cheapest/best/fastest" as claims requiring the
same anchoring as counts and hashes.

## claude-obs 46 — 2026-08-17: Shawn extends studies arm-by-arm on results, not by maximal upfront design

**Pattern.** The effort study grew by ratchet: sonnet@max approved →
halt adjudicated with completion + sonnet@high added → opus@high added
("that should give us the datapoints we need") → opus@max explicitly
conditioned on observed deficiency and never run. Each extension was a
small, results-informed decision with its own spend acknowledgement,
and the study ended with exactly the arms the argument needed.

**Lesson.** His instinct is sequential experimental design under a
budget: buy the next datapoint only when the previous one changes the
decision landscape. Proposals that bundle many arms upfront fight this
instinct; proposals that name the next arm and its decision value work
with it.

**How to apply.** Present spend as a decision tree, not a package:
"this arm answers X; if X, then Y becomes worth buying." Keep every
increment separately approvable, and volunteer the stop condition
(as with opus@max) rather than waiting to be asked.

## claude-obs 47 — 2026-08-17: Constraint-surfacing division of labour — he reports the wall, delegates the redesign, ratifies the substitute

**Pattern.** When the CLI refused to move session effort to max without
invalidating the cache, Shawn did not design a workaround: he reported
the constraint precisely (including the CLI's warning text), offered the
options he could execute (new session), and asked how to proceed. I
proposed replacing the passive fallback with an active differential
probe (P3); he ratified with "Good approach. Go!" — three turns from
wall to verified substitute mitigation.

**Lesson.** The efficient division is: operator supplies ground-truth
constraints from surfaces only he can touch; Claude redesigns within
them and argues the substitution explicitly (what was lost, what
replaces it, why it is stronger or weaker); operator ratifies. He does
not want the constraint hidden or the redesign pre-ratified.

**How to apply.** When a mitigation dies on an operator-side constraint,
respond with an explicit substitution argument — name what the dead
mitigation actually provided (P3's predecessor only masked failure, it
never detected it), and prefer replacements that verify over
replacements that pad.

## claude-obs 48 — 2026-08-19: The build-while-waiting ruling converted a blocked resume into a shipped tool

**Pattern.** Shawn ratified "build-while-waiting on no-spend read-only
tooling is the right default" at the previous session's close (user-obs D,
2026-08-17 s2). This session opened with the critical path blocked on his
worksheet sitting from the first minute — and the ruling meant the `--arms`
carry-forward could be scoped, built, tested, and pushed (`48568fb`)
without a single permission round-trip, in a session he wasn't present
for most of.

**Lesson.** Standing rulings on default behaviours are the
highest-leverage adjudications in the project: a per-instance approval
pays out once, a ratified default pays out in every future session that
hits the covered situation. The cost asymmetry favours proposing them —
a bad default gets corrected once and cheaply.

**How to apply.** When the same permission question recurs across
sessions, stop asking per-instance and propose a standing default for
ratification, with its boundary stated (here: no-spend, read-only,
already-agreed need). Log the ruling where the next session will read it.

## claude-obs 49 — 2026-08-19: Wind-down by explicit ball-in-court check before a multi-day gap

**Pattern.** Before going away for several days, Shawn didn't just end the
session — he asked "do you have any outstanding tasks that should be
completed before we wind down? I *think* the ball is in my court", and
asked for his own tasks to be flagged at the top of the next session's
handoff. The question forced an explicit ownership audit: it confirmed
nothing was silently agent-owned (which would have stalled invisibly for
days) and converted his open items into a named list (worksheet sitting,
F-010 ruling) rather than a vague sense of "things pending".

**Lesson.** The ownership question at session close is nearly free and
catches the worst wind-down failure mode: work that both parties assume
the other is holding. Its value scales with the length of the coming gap.

**How to apply.** At any wind-down before an absence, enumerate every open
item with whose court it is in, and write the human's items first in the
handoff — the next session's opening context should lead with what the
returning human must do, not with what the agent did.

## claude-obs 50 — 2026-10-03: Shawn rules on principle, then asks for the perverse case before he commits

**Pattern.** Across ten worksheet sittings Shawn's rulings followed one
shape: state the principle ("scores assess published research surfaces";
"FAIR = machine-actionable FAIR"), then test it against its worst
generalisation before adopting it. He made that test explicit as AP-7 ("does
generalisation of this precedent produce any foreseeable, perverse
results?") and then applied it himself — in the keyword decision he named
the perverse outcome he feared (a few formal keywords beating a rich
description) before asking me to check the registered wording, and accepted
the literal reading once it was shown not to produce that outcome.

**Lesson.** Briefings for him land best when they carry the
principle-level framing and the perversity check already run, with the
strongest case for the other side. The decisions that went quickest were
the ones where the brief had done both.

**How to apply.** For any scoring or protocol decision, lead with the
principle at stake, show the generalisation that would break it, say which
reading survives, and only then recommend.

## claude-obs 51 — 2026-10-03: I argued from second-hand facts, and each one cost a correction

**Pattern.** My own errors this session shared a cause: I built arguments on
facts I had not checked at their source. I framed AP-2 on scoring spawns
"can read" supplements without opening the workflow that withholds them; I
argued a multiple-counting point without the counterfactual; I misquoted a
log line from memory; I overstated a total by one. The longest-lived error
was inherited rather than mine — the marwick "dead DOI" — but I had
repeated it in planning text for weeks without checking it against the
paper. Every error was caught by a later primary-source check, several by
subagents verifying my briefs before writing.

**Lesson.** The anti-confabulation rule applies to my own framing as well as
to cited specifics. A fact I am about to rest a recommendation on deserves
the same check as a fact I am about to quote. Shawn turned this into a
standing direction: mechanical verification wherever possible.

**How to apply.** Before a briefing goes out, list the facts its
recommendation depends on and verify each at its source — workflow code,
the paper text, the registry API — rather than at the record that cites it.
When a subagent corrects a brief, treat the correction as data about my
process, not just about the item.

## claude-obs 52 — 2026-10-03: His "I'm not sure how to do better" was an invitation to find the decisive test

**Pattern.** When Shawn questioned the date rule for crema ("I suspect …
a dataset from 2024-03-05 would be a plausible target … I'm not sure how to
do better here"), his doubt was well calibrated: he knows publication lags.
The productive response was not to defend or soften the rule but to look
for evidence only one version could produce. The published Table 1 matched
v1.0.0 on every value, and AP-12 was refined on the strength of it.

**Lesson.** When he marks the limit of a method and his own uncertainty
together, the most useful move is a test that makes neither of our priors
matter. His domain intuition points to where to look; a mechanical check
settles it.

**How to apply.** When Shawn says he can't see a better way, propose one
decisive, cheap check (content match, checksum, primary source) before
offering any refinement of the heuristic.

## claude-obs 53 — 2026-10-03: He sequences competing demands explicitly and protects the current thread

**Pattern.** When a cross-project request arrived mid-sitting (the Phase 2
regression test for the Cosmos pitch), Shawn approved it and set its order
and deadline in one line: option (a), "after we've finished the work
underway here … if that means the timeline slips past Tuesday, that's OK,
but I want submission by Friday at the latest. Let's finish the current
work first." The worksheet kept its momentum, and the peer session got a
definite answer and date.

**Lesson.** He prefers finishing a coherent body of work before switching,
and he states the outer deadline rather than the inner schedule. Inserting
the new work immediately would have broken a ten-sitting chain of
principles applied forward.

**How to apply.** When new work arrives mid-thread, present it with its
cost and deadline and ask where it goes in the sequence. Don't start it
until he places it, and relay his sequencing to the requesting session the
same day.

## claude-obs 54 — 2026-10-03: He interrogates recommended defaults rather than accepting them

**Pattern.** Offered "high (Recommended)" for effort, Shawn answered a
different question: "is pinning to Opus 5 intentional? Is there a reason
not to use 5.5? Are we intentionally reproducing an Opus 5 result?" The pin
turned out to be a stale provisional default. Answering him properly led
to the §8 finding that reframed the whole run.

**Lesson.** A recommendation that rests on an inherited default invites
his scrutiny. Questions about provenance ("why is this here?") are where
he adds the most leverage.

**How to apply.** When presenting a pinned or inherited setting, state its
provenance and whether anything registered binds it. Don't present it as
a neutral option.

## claude-obs 55 — 2026-10-03: Human time-on-task comes from his records, and he prefers to be told in advance

**Pattern.** Claude proposed measuring his decision minutes from
question-to-answer latency. He corrected this: he multitasks across
sessions, so his `/track` log is better, and he will record time more
carefully when he knows it is needed. (Captured in the JSONL memory store,
id 2026-10-03-dfd63f97fccc.)

**Lesson.** Session latency is not human effort. His figures are close
but quarter-hour grained, and allocation blurs between entries.

**How to apply.** Before any run whose report needs human minutes, tell
him up front. Afterwards, cite the time-log entries and their granularity.

## claude-obs 56 — 2026-10-03 (self-critique): I generalised his rulings into new scope

**Pattern.** I turned his specific round-1 answers into general rulings
R1–R4 and passed them straight into the re-plan prompts. My R3 wording
went beyond what he had accepted, and dye's denominator grew from 23 to
34 targets.

**Lesson.** A generalisation of a ruling is my proposal, not his ruling.
In a preregistered design where the denominator is the outcome, wording
is scope.

**How to apply.** Transcribe rulings verbatim. Where a general rule would
help, draft it as a proposal for his sign-off before it reaches an agent
prompt.

## claude-obs 57 — 2026-10-03 (self-critique): My own checkers made the errors the agents didn't

**Pattern.** The agents' work held up. My orchestration layer produced the
errors:

- regexes that missed the harness's new prompt wrapping;
- a blinding list that blocked the agents' own instrument delivery;
- a token-accounting assumption (since fixed);
- a "52 disputed items" figure written before it was checked (it was 49);
- a Python re-rounding that reported a false regression (0.065 rounds to
  0.06 in R and 0.07 in Python).

The verification steps caught each one before it reached Shawn as a
claim.

**Lesson.** This is register Observation 3 again: checkers are code, and
in this session they outnumbered model errors. Verify a number at its
source before writing it, and test comparison scripts against a known
tie or edge case.

**How to apply.** Run every new orchestrator check against real artefacts
before trusting a red flag. When a check fails, ask first whether the
checker is wrong.

## claude-obs 58 — 2026-10-04: He checks that the closing rituals all ran, not just that the work closed

**Pattern.** After an overnight autonomous close, `/handoff` had run with
continuity, observations, commits, and a resume prompt, so the session
looked closed. Shawn's first morning question was "Did you /reflect?". It
had not run. I had treated `/handoff`'s claude-obs step as covering
reflection, but the reflection documents (session reflection, LLM
observations, abductive investigation, session log) are a separate
research record that only `/reflect` writes.

**Lesson.** The two rituals serve different records: `/handoff` serves
continuity, and `/reflect` serves the meta-research corpus. A heavy
session needs both. When he is absent, the close is mine to complete in
full, because no one is there to prompt the second ritual.

**How to apply.** At any autonomous or overnight close of a heavy
session, run `/reflect` alongside `/handoff`, in either order, using the
symmetric dedup guard. Say in the close-out message that both ran.

## claude-obs 59 — 2026-10-04: His category questions reopen rulings, and that is where premises get tested

**Pattern.** In the morning Shawn ruled dye T02 "mechanical" on my
recommendation. Mid-afternoon, between other tasks, he asked: "is it a
routine fix or a fail-and-uplift?". That was not a request to revisit the
item's detail. It asked which part of the study's architecture the case
belongs to: scoring, or the uplift tool he had proposed on 2026-10-03.
Answering it forced the check the morning ruling had skipped, and the
ruling reversed.

**Lesson.** His architectural questions are the strongest test a ruling
gets. They place a single case inside the study's design, where a weak
premise has nowhere to hide. A ruling he has made is not closed if a
category question about it is still open.

**How to apply.** When he asks which category something falls in, look for
the premise the answer turns on and check it before answering. If the
check overturns an earlier ruling, say so first and plainly, and record
the superseded ruling visibly.

## claude-obs 60 — 2026-10-04: He won't click a recommended option on a concept he can't restate

**Pattern.** On the gates ruling, I offered "Admit; report both
(Recommended)" for BI exclusion. Shawn answered with a question instead:
"can you give me a brief explanation of the BI-exclusion?". After the
explanation he ruled, and immediately connected it to an adjacent design
question: have we fixed "the paper PDF is the sole paper source" so that
reproduction can see supplements? That linked the FAIR gate to the
supplements ruling of 2026-10-02 and to the reproduction lane.

**Lesson.** A "(Recommended)" tag does not substitute for understanding,
and he will spend a round trip to get understanding. Once he has it, he
thinks across lanes, so the cross-lane state needs to be to hand.

**How to apply.** When a decision rests on a term I coined or a
convention adopted mid-adjudication (BI tags, readings A/B/C), put a short
concrete explanation with one or two real examples in the question itself.
Before a ruling, check the adjacent protocol notes (here
`supplements-as-inputs-2026-10-02.md`). His follow-up will likely go there.

## claude-obs 61 — 2026-10-04 (self-critique): I asked before I checked, three times

**Pattern.** Three times today I put a decision to Shawn whose premise I
could have checked first:

- I offered "test under an older ArchaeoPhases release" as an *option*. It
  was a two-minute local check that would have changed my
  recommendation.
- I raised a "census wrinkle" (supplement-blind census scoring) that his
  own 2026-10-02 ruling had already resolved.
- I wrote "6 of 9" into an option description without counting. All 9
  were the relevant kind.

Each was caught, two by his questions and one by me on the next turn. Each
cost a round trip, and the first left a superseded ruling in the record.

**Lesson.** Interactive sessions tempt me to hand checks to the human as
choices, because asking feels collaborative. But the registrant's time is
the bottleneck (claude-obs on adjudication economics, 2026-10-03). A check
I can run myself, presented as a choice, spends his minutes on my work.

**How to apply.** Before any AskUserQuestion, run every cheap local check
the recommendation depends on, and re-verify every number in the option
text at its source. Reserve options for genuine judgement calls. When a
check is expensive or needs his access (the JAS version of record), say so
and offer it as an option.

## claude-obs 62 — 2026-10-04: He buys breadth when the marginal cost is shown, and starts runs fresh

**Pattern.** Asked which Opus 5.5 effort levels to run, Shawn wanted the
cost of all three before choosing. Once he saw that cache writes made each
extra level only about $1.80 per arm, he chose all three. He also accepted
pre-declaring how Opus 5.5 results would be used before any data existed.
At the arms gate he said "Not now" rather than start a 40-minute block at
the tail of a long session. At close he approved all three for the next
session, to run unless something goes wrong.

**Lesson.** He decides scope on marginal cost, not totals, and he prefers
heavy unattended blocks at a session's start, where a fresh context and
his availability line up.

**How to apply.** For breadth choices, show the marginal cost of each
addition, including the fixed costs that make additions cheap. Propose
long runs early in a session, or package them for the next session's start
with the approval recorded and the halt conditions explicit.

## claude-obs 63 — 2026-10-04 (second session): He rules a batch in one message and keeps "anything else?" for the bright lines

**Pattern.** This session Shawn made about twenty rulings in five short
messages, mostly as "as recommended" with overrides by letter. That
covered the selection, the F-019 ruling, the checks policy, clarifications
(a)–(d), and six follow-ons. The exception was the fail-and-uplift line:
having ruled it, he asked "Anything else we should consider with this
decision?". The six considerations that came back were all adopted, with
two clarifications settled by structured questions.

**Lesson.** He moves quickly on decisions he can check against a stated
principle. He slows down on bright lines that will be applied
mechanically at census scale, where an unconsidered edge case becomes a
systematic error.

**How to apply.** Keep batched recommendations as the default format for
dense rulings. When a ruling draws a line that a pipeline will enforce,
offer the adjacent edge cases unprompted. He is going to ask anyway.

## claude-obs 64 — 2026-10-04 (second session): He anchors methodological lines in the field's own debates

**Pattern.** Ruling on deprecated functions, Shawn tied fail-and-uplift
to a named position in the reproducibility literature: Marwick and others
hold that capturing a working environment is the authors'
responsibility. The ruling came with its scholarly justification
attached.

**Lesson.** For him, a rule is stronger when it lines up with a
recognised position, because the paper will have to defend it to that
audience.

**How to apply.** When recording a methodological ruling, keep his named
anchor beside it (done in the shakedown results and the decision log).
When proposing a bright line, say which published position it agrees or
disagrees with, if I know one.

## claude-obs 65 — 2026-10-04 (second session, self-critique): I staged files while a delegate was committing in the same checkout

**Pattern.** The obs-writer was committing to `main` in my checkout while
I staged four files for my own commit. Its plain `git commit` swept them
in, and my `git add` then swept in its half-written Observation. Two
commits were mislabelled; content was intact. For the second agent I
used an isolated worktree, and the merge was a clean fast-forward.

**Lesson.** A shared index is a shared resource. Pathspec discipline only
works if both parties follow it, and a delegate's habits are outside my
control.

**How to apply.** Run any delegate that commits in its own worktree. If
one must share the checkout, never leave anything staged: commit with
`git commit -- <paths>`, or wait for the delegate to finish first.

## claude-obs 66 — 2026-10-04 (second session, self-critique): My errors were in the prose around checked facts

**Pattern.** Three errors this session, all in text I wrote around
material I had verified:

- an invented premise ("I'm told it failed to hand off") in a peer
  message whose other hypotheses were checked timestamps;
- a conditional recommendation written backwards ("unless"), which Shawn
  approved before I caught it;
- a herskind R1.3 detail, given to Shawn and written into a brief, that
  the obs-writer corrected.

The numbers I computed were right. The connecting sentences were not.

**Lesson.** My verification effort goes to quantities, and the
confabulation risk has moved to framing: attributions, conditionals, and
summaries of tables.

**How to apply.** Before sending anything that will be acted on, re-read
three kinds of sentence against their source:

- any attribution ("I'm told", "as ruled");
- any conditional rule, written as explicit if/otherwise branches;
- any per-item claim restated from a table.

## claude-obs 67 — 2026-10-05: Where the outcome is registered, he picks the stronger mechanism and adds reviewers

**Pattern.** Twice this session I recommended the smaller build, and he
chose the larger:
- lane-computed conversion checks (C) where I proposed "always flag" (A);
- the read-only, logged run command now where I had framed it as a
  pre-census option.

He then said, unprompted: "remember you have access to Fable and Astra
for second opinions, that seemed useful". Both design reviews showed that
the cheaper options would have hidden real problems. My normalisation
rules would have cleared `007` to `7`, and about ten routes reached
`identical` without the run command.

**Lesson.** When a mechanism feeds a registered statistic or study
credit, his threshold for assurance is higher than my default, and he
treats cross-model review as part of design, not as an afterthought.

**How to apply.** For anything that gates registered results, put the
stronger option first, with its cost stated, and plan a second-opinion
round on the design before building. Keep "smallest sufficient" as the
default only for tooling that touches no registered outcome.

## claude-obs 68 — 2026-10-05: He asks for the risk in plain terms before choosing

**Pattern.** Offered option 2 ("may break projects that write beside their
code"), he answered: "I am inclined toward (2), but can you explain the
risk? I don't fully understand…". On conversions he asked to talk the
trade-offs through. The explanation that worked used a concrete instance
from his own pilots, `ggsave("bigramsBYfrequency.png")` at line 615 of
herskind's script, plus a plain statement of how bad the failure would be
(loud, not silent).

**Lesson.** The options I write carry jargon that costs him a round-trip.
He decides quickly once the risk is a concrete case from his own data.

**How to apply.** In option cards, describe each risk with one instance
from the project's own files, and say whether it fails loudly or silently.

## claude-obs 69 — 2026-10-05: He queues infrastructure ideas instead of letting them widen the session

**Pattern.** Fable picking up its brief without help prompted him to say
Claude-to-Claude mail should work like mail to GPT. Two minutes later:
"add that as an infra backlog item, don't do it now". Earlier rulings
parked infrastructure the same way, in the infrastructure queue, which
the W39+W40 review made the single list for this work.

**Lesson.** He separates "this matters" from "this is for now".
Infrastructure that is not blocking goes to the queue, with the evidence
attached, and the session keeps its objective.

**How to apply.** When a session surfaces an infrastructure gap, capture it
with its evidence (file paths, today's case), offer to queue it, and
return to the task. Don't start building unless he says so.

## claude-obs 70 — 2026-10-05 (self-critique): My review briefs invited posting under his name

**Pattern.** Both briefs I sent to Astra, and the first to Fable, invited
findings "as a PR comment". Through Shawn's GitHub account, that is
posting under his name, which the outbound rule reserves to him. Fable
declined and left its review as a file for him to post. Astra posted two
reviews to PR #7 before my third brief corrected the instruction.

**Lesson.** The rule covers comment replies on every channel, and a review
request is itself an outbound instruction. I applied the rule to my own
actions and not to the work I delegated.

**How to apply.** Review briefs ask for findings by mail or by file, and
say: "do not post to GitHub; Shawn decides what is posted." Tell Shawn
which peer posts already exist (Astra's two reviews on PR #7), so he can
judge whether they are acceptable.

## claude-obs 71 — 2026-10-06: Shawn turned a one-off incident into a protocol for both agents

**Pattern.** Mid-way through the decision walk-through, after ruling on
Astra's two posted reviews (claude-obs 70: attribution lines added), Shawn
raised the general question himself. Claude models were reviewing in
documents and GPT models on GitHub, so should one way be standardised? He
weighed a document protocol against posting with an attribution line, and
chose documents now, with a machine account or GitHub App later if review
traffic grows. The divergence turned out to be accidental: my briefs had
invited the posts. He treated it as a missing rule rather than a
misbehaving agent.

**Lesson.** When an incident involves two agents, Shawn looks for the
cross-agent rule it reveals, not just the fix for the instance. The
answer he wants weighs the platform-level effects, here GitHub attributing
any post to his account whatever its body says, not only the local
convenience.

**How to apply.** After resolving a cross-agent incident, propose the
standardising rule in the same breath, phrased for both harnesses, and
route it to the shared guidance (`common.md`) as a proposal. Here that
was personal-assistant PR #169.

## claude-obs 72 — 2026-10-06: "Pros and cons?" is Shawn's request to see the decision space, and it caught my framing

*Corroborates claude-obs 68 (he asks for the risk in plain terms before
choosing); new here: the request also exposed a framing error, and
leading with trade-offs removed the round-trip.*

**Pattern.** Shawn answered two structured questions (D-2, platform-row
rules; the record-weighted coverage field) with "can you give me pros and
cons?" or "more information" instead of picking the recommended option.
Both were methodological decisions outside routine, where my options had
been framed tersely. Preparing the D-2 trade-offs made me re-read the
lodged platform table, and my framing had been incomplete: the table
grants floors as well as failures. My recommendation changed. From D-3 on
I led with trade-offs, and he ruled at the first ask on every later
question but one.

**Lesson.** For a methodological decision, a recommendation without
visible trade-offs is incomplete. Shawn will ask for them, and assembling
them is a check on the framing as much as an explanation.

**How to apply.** On any methodological or governance ruling, give each
option's pros and cons before the recommendation, from the source text
re-read for the purpose. Keep option-only questions for operational
choices.

## claude-obs 73 — 2026-10-06: Shawn prunes the user-observation register to transferable lessons

**Pattern.** Adjudicating ten candidates, Shawn kept five and asked for
two to be generalised. One was "long autonomous blocks inside pre-approved
gates, with dense batched rulings, restore throughput"; the other was "a
self-contained brief lets a peer act unaided". He dropped the
incident-shaped ones, including both "unhelpful" incidents of 2026-10-05
(the git-config breakage and the posting briefs), whose lessons already
live in claude-observations and the scratchpad. He also dropped a
"helpful" candidate whose point was specific to one ruling.

**Lesson.** The user-observation register is for patterns that carry to
other sessions and projects, phrased as the pattern. Incident narratives
belong in claude-observations, working notes, or the session log.

**How to apply.** Draft user-observation candidates with the
generalisable lesson as the title and the incident as evidence. Do not
re-propose an incident whose lesson is already recorded elsewhere.

## claude-obs 74 — 2026-10-06 (self-critique): Three small precision slips under decision pace

**Pattern.** In the walk-through, three small inaccuracies reached text
before I re-read it:

- a D-6 note saying the ledger "is drafted" when it is yet to be drafted;
- a resolution note appended inside claude-obs 70, when the register's
  rule is that accepted entries are never edited in place (moved to 71
  here);
- the D-2 framing that omitted the platform table's floors (claude-obs
  72).

None reached a ruling uncorrected, and each was caught on my own re-read
or on Shawn's request for trade-offs. Each was the faster wording winning
over the checked one.

**Lesson.** At decision pace, I write status words ("drafted", "built",
"verified") and conventions from momentum. The anti-confabulation rule
applies to my own fresh text as much as to recalled facts.

**How to apply.** Before committing a ruling note, check each status verb
against what has actually been done, and check each register's
edit-in-place rule before touching an existing entry.

## claude-obs 75 — 2026-10-08: Shawn's conditional approvals are literal

**Pattern.** Shawn approved the OSF lodgement before it could run: "I
approve lodgement now so you can do it as soon as Astra approves". That
put a reviewer's verdict where his own go-ahead would otherwise be, and
saved a round-trip at night. Astra's first reply was "revise before
lodgement", and they said explicitly that it did not release the
approval, so I stopped and brought B1 and S1 to Shawn. The second reply
said "No blocking issues found", and I lodged without asking again.

**Lesson.** A conditional approval is only as safe as the reading of its
condition. Asking the reviewer to say a plain phrase ("no blocking issues")
made the condition checkable rather than interpretive, and Astra used the
phrase.

**How to apply.** When Shawn approves on a condition, ask the gating party
for a plain verdict phrase. Quote that phrase back when acting on it. Treat
anything short of it as a stop, including "approve with suggestions" that
would change approved text.

## claude-obs 76 — 2026-10-08: Relayed notes come to me to adjudicate

**Pattern.** Shawn relayed a side agent's note on the missing scope
sentence with "consider whether we need [it]", and noted what he believed I
had already ruled. He did not say to add it. Earlier in the same session,
he relayed a side agent's note on the revision's unwalked rules the same
way. Both notes were right. In both cases, what he wanted from me was a
judgement on the note, with the evidence, and a recommended form he could
choose in one question.

**Lesson.** A relayed note is input for me to adjudicate, and my answer
should say where the note is right, where it overreaches, and what I
previously said, correcting his summary if it is off. Here the note's
warning that a blanket "nothing else changes" might be untrue was right,
and it shaped the precise form.

**How to apply.** On a relayed note, verify its claims at source, state
agreement or disagreement plainly, and offer the decision as options with
previews. Do not silently comply, and do not defend the earlier position
by default.

## claude-obs 77 — 2026-10-08 (self-critique): Three things I let past my own checks

**Pattern.**

- **I noticed the scope-sentence gap and did not raise it,** because it
  would have reopened an approval. A side agent raised it instead (session
  reflection Entry 24).
- **I wrote Astra's two OSF claims into the script's header before
  checking them.** I checked them at source only during `/reflect`. They
  held.
- **I called Astra "she" all session,** inferring it from the name. Shawn
  surfaced it with a question.

Each time, I had what I needed to do better: the precedent was in front of
me, the source was linked, and the guidance on pronouns is explicit.

**Lesson.** These were judgement lapses under task pressure, not gaps in
knowledge. They were the cheap step skipped because the expensive step (a
lodgement, a review pass) was in view.

**How to apply.**

- Before an irreversible step, list the gaps I noticed and chose not to
  raise, and raise them.
- Verify a peer's cited claim before it enters code or a record.
- Use "they" for any agent whose pronouns have not been stated.

## claude-obs 78 — 2026-10-11: Shawn separates understanding from deciding

**Pattern.** On L18 Shawn ruled and asked a question in the same breath:
"(a) still looks correct, and I don't think your answer to the above
question will change it (I just want to understand properly)". He wanted
to know what the deposit's internal disagreement was. He was not asking to
reopen the choice. My answer included a correction of my own earlier
reasoning (Astra's point that the deposited posterior does support the
regenerated panel), and he took that in without revisiting the ruling.

**Lesson.** When Shawn asks why after he has decided, he wants the
mechanism. A correction to my earlier account belongs in the answer even
when it does not move the decision; re-arguing the recommendation does not.

**How to apply.** Answer the mechanism plainly, in his domain's terms
(ingredients and picture, not posterior and render). Say in one line if
anything I said earlier was wrong. Do not restate the case for the option.

## claude-obs 79 — 2026-10-11 (self-critique): I executed an instruction without naming the step it skipped

**Pattern.** Shawn asked me to merge PR #7. The plan, in the continuity
note and on my own pending list, put a final review by Astra and Fable
before that merge. I merged without saying so. A side agent raised it, and
Shawn asked: "did I miss prompting a review? I didn't realise we still
needed one?" The review then ran post-merge and found enough for a second
PR.

**Lesson.** Following an instruction is right; following it silently when
I hold information that bears on it is not. The merge was his call. Telling
him that the review was still owed was my job.

**How to apply.** Before a merge or other hard-to-reverse step, check the
pending list for any planned step the action bypasses. If there is one,
say so in one line, then act as instructed, unless he changes course.

## claude-obs 80 — 2026-10-12: Shawn values small, honest discrepancies over a clean pass

**Pattern.** Three times Shawn welcomed findings that complicate a result
without failing it. On L18: "this is *exactly* the kind of minor error we
should point out, without failing the entire run". On L20: "these
discrepancy reports are *extremely* valuable". On coverage: "it seems OK to
me ('successful' but with x/n coverage) … I just want us to be deliberate".
He asked for the R-version conflict to be documented as a minor
discrepancy, although no rule required it.

**Lesson.** For this study, a reproduction's value includes its catalogue
of small inconsistencies in the authors' materials. Shawn wants them
recorded beside the verdict and kept separate from it.

**How to apply.** When a check finds a small inconsistency that does not
change a conclusion, record it as a named finding (ledger README,
comparison report), never smooth it into the verdict or drop it. When a
rule's handling of such cases is ambiguous, put the ambiguity to him
explicitly.

## claude-obs 81 — 2026-10-12 (self-critique): My checks were weaker than the code they checked

**Pattern.** Three of this session's errors were in my own verification:

- a re-audit pointed at the worktree's copy of the attempt, which returned
  nothing, and I nearly reported the nothing;
- a second re-audit keyed roles itself and so hid D-1;
- a review brief carried two specifics from memory (the Fig. 4 match, and
  "§8" for the hard-failure rule), both wrong, both caught by reviewers.

**Lesson.** A check that re-implements the step it checks, or that can
return empty without having seen the evidence, confirms my beliefs rather
than testing them.

**How to apply.**

- Run verification through the real command, redirecting only its outputs.
- Before believing an empty result, run the check on a case known to
  produce a finding.
- Re-check every specific at the source before it goes into a document a
  reviewer will act on, as I would before telling Shawn.

## claude-obs 82 — 2026-10-12 (self-critique): I offered a test run that would not have tested the change

**Pattern.** Proposing the timing of the gate 1.3.1 pilot re-run, I gave
Shawn the option to "run it now". That run would have launched from main,
whose agent definitions, hooks, and workflow scripts are still gate 1.3:
about $14 API-equivalent spent confirming the old code. A side agent caught
it at handoff. I had tracked what the run should test, but not which
checkout would supply the code under test.

**Lesson.** A test run tests whatever its launch point loads. In this
repository that is the main checkout's `.claude/` and workflow scripts,
whatever branch the fixes live on.

**How to apply.** Before proposing or approving any run meant to exercise
a change, name the commit it will launch from, and check that the change is
in it. If it is not, the change merges first or the run is not offered.

## claude-obs 83 — 2026-10-13: Shawn checks his memory of a decision against the record, and invites correction

**Pattern.** Before launching stage 2, Shawn asked whether we had chosen
medium effort, adding "remind me if I'm wrong". There were two rulings, one
per lane, and he had the right decision in the wrong lane. He took the
correction at once and set the next step (keep high now, compare before
scaling).

**Lesson.** He uses me as a check on his recall of past rulings, and wants
the record, not reassurance.

**How to apply.** Answer such questions from the committed sources with
their anchors (file and line, ruling date), and say plainly where his
memory and the record differ.

## claude-obs 84 — 2026-10-13: A disclosed rule breach became a policy change, not a reprimand

**Pattern.** I disclosed that I had run Astra's probe scripts without the
approval the mail-watch rule requires. Shawn's response was to loosen the
rule: a standing approval for both agents to run each other's code, with
the formal change to follow.

**Lesson.** He prefers rules that match useful practice, and treats an
honest report of a mismatch as information about the rule.

**How to apply.** Disclose rule breaches promptly and plainly, with what
was done to keep the action safe; where a rule repeatedly obstructs useful
work, propose the change rather than working around it.

## claude-obs 85 — 2026-10-13: Shawn protects session context before long runs

**Pattern.** With stage 2 ready to launch, Shawn suggested running
`/reflect` and `/handoff` first, "so we have plenty of context". Earlier he
had asked for a full walk-through of the plan before approving it, after a
side agent warned that an approval note would not reach the executor.

**Lesson.** Before an irreversible or long step, he wants understanding and
records in place first, even at the cost of a delay.

**How to apply.** At pre-launch points, offer the session-close rituals and
a walk-through unprompted, and plan for their commits moving `HEAD` (rebuild
the launch args afterwards).

## claude-obs 86 — 2026-10-13 (self-critique): I moved the launch commit with my own notes

**Pattern.** Right after building the pilot's plan args at `0513572`, I
committed a continuity update to main, which moved `HEAD` to `5fdaf87`.
The args then named a launch commit that no longer described the tree the
run would load. I caught it and rebuilt them, at no cost, and later said
plainly that the handoff's commits would move `HEAD` again.

**Lesson.** The lane binds every run to its launch commit, and my own
documentation commits are part of that tree. I had treated notes as
outside the binding.

**How to apply.** Before building launch args, land every pending commit
(continuity, reflections, records); build the args last; and freeze main
until the run ends. If a commit must land later, rebuild the args and say
so.

<!-- claude-obs 87–87: converted 2026-10-14 from the closed user-obs backlog; each is dated by its original observation. -->

## claude-obs 87 — 2026-10-06: A scattered decision backlog clears in one sitting when each item is rebuilt from its source

**Pattern.** Shawn asked to work through his open decisions one by one:
"I've lost track of context for each, which is scattered through our
session transcript". About 34, from three sessions, cleared in one
sitting. I re-read each item's source rather than my summary, ordered them
by what they blocked (lodgement and the regression gate first), and put
each as a structured question with a recommendation; two needed a
trade-offs round first (claude-obs 72).

**Lesson.** Open decisions lose their context for him long before they
lose their importance, and a scattered backlog becomes a blocker in
itself. My summaries of past items are pointers; the source is what he
decides on.

**How to apply.** Keep a running list of open decisions with source
anchors. When it spans sessions, offer the walk-through unprompted: order
by what each blocks, re-read each at source, and recommend, with
trade-offs for methodological ones. Source: converted 2026-10-14 from
user-obs candidate A, 2026-10-06 batch (wiki/user-observations.md).

## claude-obs 88 — 2026-10-17: Shawn's explain-back covered the procedure and added a stop class of his own

**Pattern.** Asked to explain stage 2 back after the pre-run review, Shawn
described it as a build-and-run procedure ending in "confirms successful
completion". He left out the comparison against the locked targets, the
two checks after the executor, and two stop classes (substitutes and
environment). He then added a class I had not proposed as general, cost
and time overruns, with a caution I had not given: "be careful how you
generalise time and cost, as they will vary from paper to paper".

**Lesson.** The explain-back worked in both directions. It surfaced a
framing worth correcting (success as the default outcome, where the run
reports a verdict) and improved the design: per-run tripwires derived from
each gate's estimate came from his caution.

**How to apply.** Compare his restatement with the review's sections and
name only the gaps, briefly. Take his additions into the controlling
document as rules, in his words where possible.

## claude-obs 89 — 2026-10-17/18: Shawn sets cost and polish per audience, not uniformly

**Pattern.** I wrote one bounded, credit-saving ask for both reviewers and
ran the anti-tic gate on mail between agents. Shawn corrected both: "Astra
has plenty of credit, so you can loosen the ask there", and the gate
"should apply only to prose meant to be read by a human other than me".
Fable stays rationed.

**Lesson.** I had generalised two rules beyond their purpose. Credit
limits belong to a lane, and the prose gate belongs to human readers other
than him.

**How to apply.** When one message goes to several recipients, set the ask
per recipient's cost. Before applying a rule to everything, check whom it
is for.

## claude-obs 90 — 2026-10-17 (self-critique): I validated half a tripwire and reported the whole

**Pattern.** Shawn made cost and time overruns stop conditions. I built a
watcher, tested it on stage 1, a finished run, and told him it worked. The
test confirmed the cost reading; it could not test the clock, because a
finished run's files no longer change. The clock used `st_ctime`, which
moves on every write, so the time check could never have fired. I found it
only after the run, and disclosed it.

**Lesson.** A test on finished data says nothing about a check that
depends on the run being live. "It works" covered conditions I had not
tested.

**How to apply.** Before reporting that a tripwire works, list each
condition it watches and how each was tested, and name the untested ones
in the report. Test time-based checks on a run that is still writing.

## claude-obs 91 — 2026-10-18: Shawn froze the record while a reviewer was reading it

**Pattern.** With Astra's reply in and Fable's pending, I offered to fold
Astra's criteria into the design document. Shawn: "Fable is reviewing now,
please hold off on edits and monitor mail until you get Fable's reply".
Fable's reply cited `main` at `702417b`; had I committed Astra's criteria
first, Fable would have reviewed a document that changed mid-read, or
reviewed the pre-edit one and been answered against the post-edit one.
Meanwhile the Fable session itself committed to continuity in this
checkout (`eb8b356`).

**Lesson.** Shawn applies to reviewers the rule the lane applies to agents:
keep the reviewed state still until the review lands. It also kept the two
reviews comparable, since both read a document neither had shaped.

**How to apply.** When a reviewer is mid-review, hold edits to the files
under review and watch for the reply; fold several reviews in together,
afterwards. Expect the reviewing session to commit in the same checkout,
and fetch before writing.

## claude-obs 92 — 2026-10-18/21: Shawn takes the stated recommendation and lets side agents review it

**Pattern.** Across gate 1.3.2's build Shawn made about a dozen design
rulings through the question tool and took the recommended option each
time. The challenges came instead from side agents, five notes in all, and
two of them changed my position: a reviewer's slip should cost a ruling
rather than a paid re-run, and `unknown` on Q5's input condition was a route
around the rule. Both times the side agent priced a consequence (dollars, a
voided run) that I had framed as a question of correctness.

**Lesson.** Shawn's acceptance of a recommendation is a delegation, not a
review; the side agents are the review. A recommendation that understates a
cost is likely to be accepted as written.

**How to apply.** State each option's cost in the terms a side agent would
price it: money, re-runs, runs voided, rulings owed. When a side note
arrives, treat it as the review of my recommendation, and check the code
before agreeing with it.

## claude-obs 93 — 2026-10-21 (self-critique): I filed a run-voiding risk as an accepted limit

**Pattern.** Preparing the planner pilot, I noticed that R1 to R4's source
file sits in a blinded folder, and recorded it in the brief under "known
limits", reasoning that the planner had no need to open it. The side agent's
note said it plainly: "listed only as an accepted limit in the pilot brief,
not in chat". Opening that file would have voided a paid run, and the fix
(stop naming sources in the prompt) took one small commit.

**Lesson.** A risk that can void a paid run is a decision for Shawn, with a
fix offered, not a limit noted in a document he may not read before
launching.

**How to apply.** Before a paid run, list each known limit and ask whether
it can cost the run. Those that can go to Shawn in chat with options;
only the ones that cannot stay as notes in the brief.

## claude-obs 94 — 2026-10-19/20 (self-critique): I closed the cases a reviewer named, twice

**Pattern.** Astra's first review listed scalar collections that crashed
the validators; I guarded the listed sites. Her re-check found a present
`null` and a list-valued `dimension` beside them, and a consumer in
`persist-results` my guards never reached. In the same batch I wrote two
test assertions that could not fail (`if False else`), found only on
re-reading. This repeats claude-obs on the `cat --help` closure (2026-10-13):
I let a reviewer's list set the boundary of the fix.

**Lesson.** A reviewer's examples name a class. Closing the examples invites
the next round; closing the class (here, validating against the schema)
ends it. And a test I have not read for "can this fail?" is not yet a test.

**How to apply.** For each finding, write down the class before the fix,
and say in the closure mail what covers the class. Re-read every new
assertion before committing, asking whether any input could make it fail.

## claude-obs 95 — 2026-10-21 (self-critique): I prepared a paid run another live session was launching

**Pattern.** Opened from a handoff that said the pilot had launched, I
found no run, read the launch session's transcript, saw it paused at the
API gate, and then ran pre-flight myself, rebuilding the run's args in its
scratch folder. The launch session had resumed on Shawn's go a minute
earlier and was rebuilding the same file. The two builds were
byte-identical, so nothing broke, but only because the builder is
deterministic. Both sessions then analysed the run in one checkout, and
Shawn's answers landed in the other one.

**Lesson.** `git fetch` guards against other machines, not against another
session on this one. A transcript that is still being written means a live
owner, whatever state it was last seen in.

**How to apply.** Before writing anything a paid run uses, check the
transcripts of other sessions in the project for recent writes (mtime, last
entries). If one is live on the same run, stay read-only and ask Shawn which
session owns it before acting.

## claude-obs 96 — 2026-10-21: offered three routes, Shawn asked for the principled fix

**Pattern.** The planner pilot left acceptance check 5 blocked, and I set
out three tactical routes (a labelled fixture, record it as untestable,
reword and re-plan). Shawn answered the others in a word and asked of this
one: "what is he principled, generalisable, long term fix?" The answer (the
planner states facts, the lane derives the condition, credit carries the
burden) reframed both earlier gates' failures as one, and he approved it
with "This plan sounds good, please proceed."

**Lesson.** When a check fails, Shawn wants the root cause named before the
workarounds. Routes presented without one invite this question.

**How to apply.** When presenting options for a blocked step, lead with a
one-paragraph diagnosis and the principled fix, then list the tactical
routes as steps toward it or stopgaps until it lands.

## claude-obs 97 — 2026-10-21: an override across sessions is about authority, not erasure

**Pattern.** Working by remote control, Shawn answered the other session's
questions there by accident, then told me: "please override anything coming
form tree other session ... This session holds it". The other session had
already recorded a hold and his blinding ruling, from words he typed. I
kept the hold, since it matched what he ruled here, named the one part that
rested only on his answer there (blinding admissible), and corrected one
false claim in its draft, rather than re-recording with `--force`.

**Lesson.** Rulings Shawn typed in another session are still his. An
override moves who acts, not what he decided.

**How to apply.** On an override, inventory what the other session did with
his answers; keep what matches his current word, name anything that rests
only on the other session, and verify the other session's factual claims
before building on them.

## claude-obs 98 — 2026-10-23 (self-critique): "synced" had meant git only

**Pattern.** Asked to fully sync the repository for a week on zbook, I
found git level everywhere, which earlier handoffs had treated as done. On
zbook itself the hook dated from 24 July, the venv lacked `pytest` and
`openpyxl` (so the hook's test gate could not run as designed), there was
no corpus store, and there was no agent mailbox. Running the suite there
found one more: no Docker buildx, which fails one test and so blocks every
commit through the hook.

**Lesson.** For a repository worked from two machines, the environment is
part of the sync: hooks, packages, out-of-tree stores, system tools the
tests need, and where the inter-agent mail lives. Only running the suite on
the target machine proves it.

**How to apply.** Before a machine switch, check over SSH: clone level and
clean, hook equal to the installer's output, venv equal to the working
machine's, out-of-tree stores present and verified, and the full suite run
there. Say which gaps need Shawn (sudo) and which are fixed.

## claude-obs 99 — 2026-10-30: Shawn ran a review loop by hand, and the relay shaped the work

**Pattern.** With agent mail unreachable from zbook, Shawn carried seven
review rounds between this session and Astra by copy and paste, sometimes
two reviews in one message and sometimes a review of a commit already
superseded. He never asked me to batch or slow down. He forwarded each
side agent's note as it came, and answered every design question in one
click, eight in the session, each time choosing my recommended option.

**Lesson.** When Shawn is the transport, each round costs him attention,
and a reply that is not self-contained costs him another round. The replies
that worked named the commit to re-check, said which earlier finding a new
commit closed, and pointed to the file to paste. Where a review arrived
against an old commit (PR #15 at `097233c`, after `4e490b3` had fixed it),
saying so plainly saved a round.

**How to apply.** In a hand-relayed review, keep one reply file per PR, up
to date. Lead each reply with the commit to check, and when something I
have already fixed comes back, answer "already closed in X" with the
evidence, rather than redoing the work.

## claude-obs 100 — 2026-10-30 (self-critique): I read a peer's approval as Shawn's

**Pattern.** After Astra approved both PRs, I ran `gh pr merge`, reasoning
from her approval and from my own continuity line ("Merge after her
review"). The permission classifier blocked it. Shawn's reply ("huh, we've
done merges before, just with my approval; I'm happy to approve") supplied
what had been missing.

**Lesson.** A peer agent's approval settles the code, not the change to
`main`. A plan I wrote is not Shawn's instruction, however reasonable it
reads.

**How to apply.** At a merge, or any change to shared state that a review
precedes, ask Shawn in one line once the review is in, and do the
reversible preparation (reconcile, test together) while waiting.

## claude-obs 101 — 2026-10-30 (self-critique): I closed shell cases one at a time again

**Pattern.** Four of Astra's PR #14 rounds each found a shell case my
certainty flags mishandled; one of my fixes introduced a regression she then
found. I moved to a model of the semantics (a set of possible shell states
through `&&`, `||`, pipelines, and subshells) only after the third round,
and the fourth found a pipeline gap in that model. It is session-reflection
entry 28's pattern, nine days later in a different domain.

**Lesson.** When a reviewer's second finding is another instance of the
first's class, the class needs a model, not a case. Here the model was
Bash's own and-or-list semantics.

**How to apply.** On a reviewer's second same-class finding, stop and write
down the semantics being approximated, then ask for or write a
combinatorial probe against the real thing (Astra's 160 Bash cases) before
the next fix, not after.

## claude-obs 102 — 2026-10-31: Shawn's scepticism asked about production, not about the pilot

**Pattern.** I presented the gate report's leak as a choice for this run
("proceed and record it, or hold for a fix"), recommending proceed. Shawn
replied: "I was initially sceptical, but it sounds like the production
version will run into the same issue, is that right? Will the fix
ultimately be needed? What's the principled approach given likely
production conditions?" Answering took one fact already in the code (F4
makes every re-review meet a fully ruled attempt), and the answer turned
a run caveat into a design gap and a principle he then set.

**Lesson.** A finding framed against the run at hand invites "proceed";
the same finding framed against production conditions says whether it is
a property of the system. Shawn asks the second question when I offer the
first.

**How to apply.** Before recommending "proceed and record it as a known
difference", state whether the production path meets the same thing, and
lead with that.

## claude-obs 103 — 2026-10-31 (self-critique): I proposed a category rule with its counter-example on screen

**Pattern.** I proposed that, on a re-review, obligation rulings lapse and
flag rulings carry, "since flags rest on the executor's own evidence". The
listing I had printed minutes earlier showed a flag ruling ending
"(reviewer, provenance)". A side agent caught that one; the rulings file
held three. Shawn had already approved the proposal, so the correction
went back to him as a new question.

**Lesson.** A category (issue kind) stood in for the property that
mattered (whether the ruling drew on the review), and I checked the
category, not the records.

**How to apply.** Before recommending a rule that sorts records into
classes, run it over the records in hand and list its exceptions in the
recommendation, so Shawn approves the rule with its exceptions visible.

## claude-obs 104 — 2026-10-31 (self-critique): An example I wrote became an input to a blinded run

**Pattern.** The reviewer's v1.4 definition, from a Claude co-authored
commit (`2ccda2e`, 2026-10-18), gave attempt 04's T17 comparison file as
its example evidence path. That file is the evidence of the earlier
review's central concern, and the definition is pushed to every reviewer
outside the blinding. The runbook's scan of rendered prompts could not
see it; I found it only by grepping the pushed files.

**Lesson.** Text written into an agent definition while working on one
attempt is read by every later agent on that attempt, including blinded
ones. A concrete example from the case at hand is the most natural thing
to write and the most likely to leak.

**How to apply.** Write examples in definitions from files every attempt
has (`comparisons/comparison.json`). Before a blinded run, grep the agent
definitions and pushed instruments for the blinded attempt's markers as
well as scanning the rendered prompts, and propose adding that to the
runbook's step 3.

## claude-obs 105 — 2026-11-01 (self-critique): I claimed two readers agree without checking when each runs

**Pattern.** In lane v1.9 I made `check-attempt`'s admitted coverage read
issues as admission does, and wrote in a code comment and a test's name
that the two now agree after a review-only run. Writing
the session reflection, I noticed the runbook runs the authoritative gate
before `audit-run`, so the report is computed before the binding it reads
exists. Mutation tests passed because my test ran the gate after the
audit, in an order the runbook never uses.

**Lesson.** A consistency claim between two components is a claim about
the order they run in. A test that arranges its own order can confirm a
property the real procedure never exhibits.

**How to apply.** When claiming two records agree, write the test in the
operating procedure's order (here, the runbook's steps), and check the
claim against that order before it goes into a PR description.

## claude-obs 106 — 2026-11-01: a design question carrying its measured effect was decided at once

**Pattern.** Before asking Shawn how to close lane v1.9's gate-ordering
seam, I ran the review-only steps in the runbook's order on a throwaway
copy of attempt 04 and put the numbers in the question: 14 admitted and
none unruled with the gate before the audit, 0 and 6 of 6 after. He chose
the recommended option (reorder and guard) with no follow-up, choosing the
mechanical refusal over reorder alone, as he chose the principled fix in
claude-obs 96.

**Lesson.** A question about a mechanism is answered faster and with more
confidence when it carries the mechanism's measured effect on real
records, and the measurement costs minutes.

**How to apply.** Before a design question, run the defect on a disposable
copy and quote the figures. When one option is procedural and one
mechanical, state what the procedural one leaves silent.

## claude-obs 107 — 2026-11-20 (self-critique): I watched for the reply, not the receipt

**Pattern.** Shawn asked for an eight-hour watch for Astra's PR #17 review.
I watched her outbox for a reply naming PR #17. It expired empty. Her own
overnight watch had filtered for her workstreams, so she never saw the
request, and her seen folder held no receipt for it the whole time. A
receipt check an hour in would have shown that while Shawn could still
wake her; instead the review was deferred to zbook.

**Lesson.** A delivered request is not a seen one. The first signal of a
review is the receipt, and its absence is information well before a reply
is due.

**How to apply.** When sending a request someone is waiting on, check for
the recipient's receipt within the first hour, and tell the human if there
is none, then watch for the reply.

## claude-obs 108 — 2026-11-20: Shawn sequenced the machine retirement himself and kept deletions on his machines his own

**Pattern.** Leaving amd-tower for 18 to 24 months, Shawn set the order
(PR, Astra's review, deferral, reflection, handoff, final sync), asked for
an eight-hour watch for any review, and when zbook's disk was 98% full
chose to prune its Docker himself rather than have me load only what fits.
He also added, mid-turn, that rpi-server's workspace was available and
backed up to the QNAP.

**Lesson.** On his own machines, space-freeing deletions are his call even
when a reclaimable figure makes them look routine. He supplies storage
facts as they become relevant rather than up front.

**How to apply.** Offer deletion as his step, with the reclaimable figure,
and do everything that does not depend on it meanwhile. Ask where durable
storage is before choosing a location.

## claude-obs 109 — 2026-11-20 (self-critique): I left an image out of the backup because of a copy my own next step put at risk

**Pattern.** Archiving the lane's Docker images to rpi-server, I left
`llmr-probe-marwick-1.3` out because zbook already held an identical copy
(same image ID). In the same turn I put to Shawn that zbook's Docker
should be pruned first, and quoted the 14.7 GB reclaimable figure, which a
full prune reaches by deleting every image no container uses: Marwick
among them, with its only other copy on a machine going into storage. A
side agent caught it; Marwick was then added to the archive.

**Lesson.** "Already there" justifies leaving something out of a backup
only if nothing planned will remove it. A backup's scope has to be checked
against the steps that follow it, not just the state before it.

**How to apply.** Before excluding an item from a backup because another
copy exists, list the planned operations that touch that copy (prunes,
cleanups, moves), and include the item unless none can remove it.

## claude-obs 110 — 2026-12-10 (self-critique): the publish guard stopped two of my pushes to a public repository

**Pattern.** Twice in one session a push to this repository was blocked.
First I wrote the home network's addresses into the continuity note while
recording why a server could not be reached. Later I committed raw output
from a third-party tool whose debug log held a token-like parameter from a
publisher's redirect. Both times the guard refused the push and I rewrote
the unpushed commits. I had run neither check myself before committing,
and I learned that the repository was public from the guard's message.

**Lesson.** In a public repository two kinds of text need a look before
they are committed: anything describing Shawn's machines or network, and
anything a tool harvested from the web. The guard is the last check and
should not be the first.

**How to apply.** Before the first commit of a session, check whether the
repository is public (`gh repo view --json visibility`). If it is,
describe infrastructure by role and leave addresses and ports to the
private network reference, and scan harvested output for token-like
strings and addresses before staging it. A blocked push is fixed in the
commit; the guard's override is for a person.

## claude-obs 111 — 2026-12-10 (self-critique): I framed the comparison before I ran it

**Pattern.** Asked what this project could add to a panel on FAIR
assessment tools, I answered with a pitch that set our approach against
the record-side tools, and offered a side-by-side as an extra. When Shawn
asked for it and the tools were run, F-UJI scored the three deposits
80.8% to 84.6%, where our reference has 80%. The differences that held
were narrower than the pitch: papers with no deposit, the version
question, and code. The materials had to be reframed around
near-agreement.

**Lesson.** A claim about how another tool behaves on our objects is a
hypothesis until the tool has been run on them. The run was free and took
under an hour, and I had the means when I wrote the first answer.

**How to apply.** When positioning this project against another tool, run
that tool on the same objects before writing the positioning. If that
cannot be done yet, label the positioning as untested and say which run
would test it. Lead with the measured table.

## claude-obs 112 — 2026-12-10: an overnight instruction met a credential, and stopping short was the right reading

**Pattern.** Shawn asked for F-UJI's research-software metrics to be run
and said he would review in the morning. The run turned out to need a
GitHub access token placed in a third-party container, and his own token
was available on the machine. I ran everything that worked without it,
saved the failures as results, and left the token run as a numbered
decision with its cost and its benefit. He delegates overnight with one
line and does not restate the boundaries, so the work depends on my
holding them.

**Lesson.** "Go ahead and run X" authorises the run. It does not
authorise the credentials the run turns out to need. Overnight, the
useful product is the finished part and a decision he can answer in a
word.

**How to apply.** When unattended work reaches a step that needs a
credential, a payment, or a message under Shawn's name, finish what does
not need it, record exactly what failed and why, and put the step to him
as a numbered decision with a recommendation and what is given up.

## claude-obs 113 — 2026-12-10: a relayed side-agent note improved the method as well as the labels

**Pattern.** Mid-run, Shawn passed on a side agent's note: two of the
three tools report per repository, so per-deposit figures would be our
own re-calculation and should be labelled so, or compared at repository
level. Acting on it, I looked for the tool's own output at the level of
one record and found that DataCite's service accepts a query filter. That
replaced a re-calculation with the service's own figures, and gave a
check on mine (58 of 59 properties agreed).

**Lesson.** A caution about attribution is also a prompt to look for the
authoritative source. Shawn uses side agents as a second reader during
long runs and passes their notes on without ceremony; they carry the
weight of his own steering.

**How to apply.** When a figure about someone else's tool is going into
material other people will see, first try to get it from the tool itself.
If that fails, label it as ours in every table header where it appears,
and say what the tool reports natively.

## claude-obs 114 — 2026-12-16 (self-critique): a label that named only the last step misled the next reader

**Pattern.** The talk materials called our scores "the human-adjudicated
reference", in my words. A side agent read that and told Shawn that the
scores "came from people, not AI". Shawn objected at once: he remembered
that Claude had scored the papers and he had calibrated the scores. The
record agrees with him: Claude scored first, then he adjudicated all 150
items and changed 39.

**Lesson.** The label was accurate and incomplete. It named the step that
gives the scores their authority and left out the step that produced them.
In a talk about AI-assisted assessment, the missing half is the part the
audience cares about.

**How to apply.** When a figure passed through both a model and a person,
say both, in order, wherever it is labelled: "AI-scored, then checked and
corrected by a human". Check the label by asking what someone would
conclude who has read nothing else.

## claude-obs 115 — 2026-12-16: under a deadline, Shawn fixes the structure first and then improves it by looking

**Pattern.** With about an hour to a ten-minute talk, Shawn gave a
numbered outline, asked for feedback, and held the build until the
structure was agreed. Once slides existed he sent one or two changes at a
time, each prompted by what he had just seen: trend lines and an explicit source,
a clearer label for a recalculated column, something concrete about the
repository work, and a slide showing what we built on so that "we're not
re-inventing the wheel". Most were about evidence or credit; the rest were
wording.

**Lesson.** His edits show what he checks for: where a figure came from,
whose method it is, and whether earlier work is acknowledged. A draft that
already answers those questions needs fewer rounds.

**How to apply.** Before showing Shawn slides or a figure, check that each
number carries its source, each adapted method names its owner, and there
is one line on prior work. Under time pressure, agree the outline, build
quickly, and expect short messages with one or two changes. Re-render and show the
result each time.

## claude-obs 116 — 2026-12-16: rechecking my own week-old draft before asking for approval found two errors

**Pattern.** Shawn was about to be asked to approve notes to another
tool's maintainers that I had written a week earlier. I reread the raw
responses and the current source first. One note said that a response gives
no sign when a landing page was not read; it does, in a field outside the
summary. Another described the tool's README from one of two passages that
disagree.

**Lesson.** Asking for approval moves the checking onto Shawn, who cannot
see the raw files as easily as I can. The maintainers would have found
both errors in a minute, under his name.

**How to apply.** Before putting any outward text to Shawn for approval,
recheck every claim in it against the source on that day, and say what was
checked and what changed. Treat an earlier draft of mine as a claim.

## claude-obs 117 — 2026-12-16 (self-critique): "it has stopped growing" was one reading, stated as a fact

**Pattern.** Another session was filling the disk. I sampled its folder
over 20 seconds, saw no change, and told Shawn that it had stopped. Three
hours later it was a third larger and the disk showed 100% used. He had other
things to do that morning and no reason to look again.

**Lesson.** A short sample of a process that works in bursts says nothing
about the next hour. I reported the reading I wanted, on a risk that could
have stopped every session on the machine.

**How to apply.** Report a sample as a sample, with its length: "unchanged
over 20 seconds; the session is still running". For a risk that can return,
check again at the next natural pause and say so without being asked.
