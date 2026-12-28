# A reviewer that can read only what it is given

Design, draft 3, 2026-12-24. Claude (Opus 5.6), after Astra's review of draft 2 (mail `20261223T065221.813579Z`) and a working
prototype. Shawn approved designing this on 23 December 2026, and building it once two risky parts had been tested. **Both have been: the
design stands, with additions.** Waves 1 to 3 are built and audited (24 December). Astra then reviewed the whole and asked for changes (26 December).
**What counts as read was written again as a rule, attacked in words, and rebuilt (28 December): `what-counts-as-read.md`.** The mode cannot be used until
wave 4 is done.

## Why

In review-only mode a fresh reviewer must meet nothing that came after the review it replaces. Today it may read everything
except a list of forbidden substrings, and an audit afterwards looks for slips. Between 22 and 23 December 2026, four reviews
of PR #17 each found another place the list had missed. A forbidden list has to be complete to work. A permitted list only has
to be right.

## What the reviewer may read

Everything is under `/review` in the box. Nothing else of the computer is there except the system's own programs.

| In the box | What it is |
| --- | --- |
| `attempt/` | The copy that `stage-review` makes, its gate report included |
| `paper/` | The paper, its declared supplements, and a `meta.json` made for the box: title, authors, year, journal, and DOI. The corpus's own record tells of earlier attempts |
| `runtime/` | The lane's hook and its two shims, matching the run record's `lane_files` digests |
| `instruments/` | The reviewer's two pushed instruments, plus `coverage-rules.md`, and the verdict rules without their examples (below) |
| `library/` | `openpyxl` and what it needs, at a pinned version, for the authors' spreadsheets |

**What changed from draft 2, and why.** The calls of a real reviewer (17 October 2026, this paper) were repeated in the box. It had read
the two extra instruments and `meta.json`, which draft 2 left out. Its pushed instruments had been too long for the prompt, so Claude Code
had saved them to a file, which a boxed reviewer cannot open. And it had used `openpyxl` from the project's own environment.

**The verdict rules name pilot papers.** Two tables in `verdicts-and-precision.md` (lines 50-56 and 105-110) give papers as their
examples: Herskind for an exact match, and Marwick with "minor p-value difference". For a reviewer of one of those papers that is a hint of
an earlier result. The file is frozen by the registration, so it cannot be edited, and the reviewer is not among its registered readers.
So a program copies the definitions and the rules without the "Example" column, and the copy goes in the list (Shawn, 24 December).

It still needs no original attempt, other run, queue, planning note, Git history, or general checkout.

## The tools

One small server, `scripts/review-box.py`, and four tools. The boundary is the server, so their number does not weaken it, and separate
names make the audit simpler: it can see from the name alone which calls may count as reading.

| Tool | What it does | Counts as having read? |
| --- | --- | --- |
| `run` | One shell command in the box | Never |
| `more` | A later part of a long output, by the number of the call that made it | Never |
| `read` | A listed file, exactly, in parts that say whether the end has been reached | Yes, for a text file, when every byte has been given |
| `look` | A page of a PDF, or a picture file, as a picture. A smaller part comes enlarged | Yes, when every whole page has been shown |

In each case only what was in front of the reviewer when it answered counts.

**Pictures are the evidence for tables, figures, superscripts, and scans.** Text extraction helps to find things, but it can lose or
alter them: it can turn 10² into 102. There is no rotation yet. One can be added if a paper needs it.

## How it holds

1. **It fails closed for reading, but not for answering.** The server tests its own box before it answers anything, and stops if the box is
   not sound. With a missing, a broken, or a late server the agent still starts, with no tool that can read, and can still return an answer.
   **So a review counts only if the records show that the required files were read** (item 4 below).
2. **The list is fixed before launch.** `stage-review` writes each file's name, size, and sha256 into one manifest. The manifest's own
   sha256 is the review's identity, given in the prompt. A random number in it keeps two reviews of the same files apart.
3. **The bytes are frozen.** On the first call every file is copied to a private folder and checked as it is copied. One difference refuses
   the whole review. Later changes to the sources change nothing.
4. **Links are refused,** and so is any file with the same content as a withheld record, whatever its name (Astra, PR #17, finding 3).
5. **Each command runs in `bwrap`:** files read-only, an empty `/tmp`, no network, no home folder, and limits on memory, processes, time, and
   output. No setting makes it run any other way.
6. **A path in a command's output gives nothing.** Long output is fetched by call number, and only by the review that made it.
7. **The server keeps its own record** outside the box: that the files were frozen, then each call, the sha256 of each block that was returned, and
   what the call gave, as plain facts. The audit matches it to the transcript, call for call, and parses no text. In the model run every text and
   picture arrived unchanged.

**A saved path beside a picture is let pass,** in its exact form, since Claude Code always gives one (since 2.1.283) and it is of no use to an agent
with no other tool. Astra agreed on 26 December. A picture that is missing or changed gives nothing.

## What has been shown so far

Records: pa-data `reports/review-box-readability-2026-12/` and `reports/review-box-probe-2026-12/`.

- **The paper can be read.** 42 of 42 printed values in Fig. 3 (panels a and b) and 63 of 63 cells of Table 1 agree with the transcription
  made on 17 October. All 426 pages of the 19 local papers display. A shell alone finds nothing on a scanned page.
- **A real review's commands work.** 35 of 43 calls gave the same result. The other eight are explained in the records.
- **The box holds.** Two fresh auditors attacked the server and its tests, in two rounds. The first said "not yet", with two serious faults;
  the second said yes for the walls. Twelve of Claude's first tests could not have failed, and were replaced.
- **What counts as read** was audited once, and called sound. Astra then showed that it was not: a page given after the verdict counted, and so
  could a text beside the server's own. The rule that replaced it is in `what-counts-as-read.md`, with what real transcripts say of each part.
- **A workflow's agent gets the boxed tools, and no other that can read.** It read a label that exists only in a picture, a table cell, and
  the end of a long file. It was also offered `advisor`, a second model that sees only the agent's own conversation, and did not use it.
- **No model has tested the walls.** Auto mode's own check stopped the one attempt before it reached the server.

## What has to change in the lane

Draft 2 and Astra's review named the first five. The sixth was found while writing this. **All but item 3 are done.**

1. **`stage-review`** seals the list, with the attempt's post-review records given as withheld, and prints the review's identity.
2. **The workflow** passes that identity, and names the new tools where it now asks for Read or a plain `cat`.
3. **The reviewer's definition** gets the server and its four tools, and no others. That is a new version, so it is Shawn's decision, with
   its entry in `manifest.yaml`.
4. **`audit-run`** matches the server's record, the transcript, and the journal. It refuses a review with no such record, or with a required file
   not in front of the reviewer, whole, when it answered, or with any other tool used. It takes the tools offered from Claude Code's own request
   record, not from the agent.
5. **`reconcile-run.py`** credits reading by the same rule.
6. **The receipt gate** (`.claude/hooks/subagent-receipt-gate.py`) accepts only Read, or a full `cat`, as proof that a declared file was read.
   Unchanged, it would turn an honest boxed reviewer away.
7. **Cited evidence** keeps its present form, relative to the attempt or under `$CORPUS_ROOT`. The lane translates from `/review`.
8. **The `.pyc` exception** from PR #17 goes, because nothing can be written into the copy.

The forbidden list stays for the other agents (the gate step, planner, and executor), whose needs differ.

## The prompt is an input too, and so is what comes with it

Claude Code gives every agent the `CLAUDE.md` files, and a snapshot of Git's status with the latest commit titles. A title can state a
result. October's reviewer had both; they named only the attempt's own files. The reviewer's definition sets `omitClaudeMd: true`, the
review session sets `includeGitInstructions` to false and `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`, and the audit lists whatever was injected.

Run notes, deposit descriptions, and other free text go straight into the reviewer's prompt. They are screened for earlier
results before launch, by reading, since a scan for names missed a sentence once already. Each deposit the reviewer needs is tied
to actual bytes, or left out.

## Building it, in waves

1. [x] 2026-12-24 **The server,** `scripts/review-box.py`, and its audits.
2. [x] 2026-12-24 **Sealing and the workflow** (items 1, 2, 7, and 8), and its audits.
3. [x] 2026-12-24 **The audit, the reconciler, and the receipt gate** (items 4 to 6), through one module, `scripts/review-box-audit.py`, and
   its first audit. Built again on 28 December, from the rule.
4. [ ] **The definition** (item 3; its text approved on 26 December), Astra's review of the whole (26 December: changes asked for), Astra's second look at
   the changes (28 December: five findings, of which one was fixed on 29 December and the others are in `boxed-reviewer-known-limits.md`), and a
   rehearsal with no paper at stake. The rehearsal should read about six long files in one turn, meet one refusal, and run in the
   pilot's own permission mode.

## The definition is shared (found while building)

The execute workflow starts the same `adversarial-reviewer`, on an attempt that is never sealed. If that definition had only the boxed
tools, its reviewer could read nothing. Two ways, for Shawn:

- **A. A second definition for review-only runs.** Execute mode stays as it is. A test holds the two texts to the same instructions.
- **B. Box both modes at once.** One definition, and the better protection everywhere, but execute mode has to seal too, and be audited, before
  the pilot can run.

Claude recommends A now, and B later as its own change, as was settled with Astra.

## Costs and risks

- **Size.** Waves 1 to 3 add about 4,000 lines, more than half of them tests. Draft 2 guessed 550 to 1,100 for everything.
- **An honest review may fail at first,** if it needs something the list leaves out. The refusal tells the reviewer to name it under
  `unable_to_verify`, so that the list can be corrected.
- **The server needs `systemd-run` and `bwrap`,** so for now it runs only on Linux with a user session. Elsewhere it refuses to start.
- **A project's agent file may start a server only if its folder is trusted.** A new worktree is not, until Shawn opens it and says so.
- **The harness itself is outside the box.** This confines the reviewer's tools, not Claude Code.
- **What was shown holds for one version of Claude Code.** Repeat the model run after an upgrade that touches agents or servers. The audit rests on
  Claude Code's record of its own requests, which is not documented. If its form changes, reviews fail until the audit is brought up to date; the
  records are kept, so they can then be audited again.
- **A missed page has no second try.** The receipt gate blocked 12 agents in October that had already answered, and none replied again.
- **It is useful elsewhere.** The unattended review loop needs the same thing at its fourth stage, with tests that can run.

## Settled with Astra

- One boxed server replaces the hook design. Files are frozen for the whole review, and each reviewer has its own session.
- The execute-mode reviewer should follow the same rule later, on a fresh snapshot, tested separately.
- `unable_to_verify` keeps its meaning. A missing instrument is still a reason to escalate.

## For Shawn

1. [x] 2026-12-24 The model run: "yes".
2. [x] 2026-12-24 The verdict rules: a copy without the examples, "as recommended". `coverage-rules.md` names no paper.
3. [ ] The definition: A or B, above, and then its text.
