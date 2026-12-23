# A reviewer that can read only what it is given

Design, draft 2, 2026-12-23. Claude (Opus 5.6), after Astra's review of draft 1 (mail
`20261223T055431.410127Z`). Shawn approved designing this as a separate change, to be settled **before the reviewer-only
pilot**. Nothing here is built.

## Why

In review-only mode a fresh reviewer must meet nothing that came after the review it replaces. Today it may read everything
except a list of forbidden substrings, and an audit afterwards looks for slips. Between 22 and 23 December 2026, four reviews
of PR #17 each found another place the list had missed: the attempt's own gate report, the reviewer's definition, comments in
the lane script, five more files, and the corpus queue. The audit has gaps of its own: a recursive search that prints no file
names, and a Grep path cut short at a number between hyphens.

A forbidden list has to be complete to work. A permitted list only has to be right.

## What the reviewer may read

| Input | Form |
| --- | --- |
| The staged review copy, its gate report included | The folder `stage-review` made, read-only |
| The paper, its declared supplements, and named deposit files | Each file by path and sha256. Never a corpus folder |
| `reproduction-system/runtime/hook.R` | A verified copy placed beside the review copy, matching the run record's `lane_files` digest |
| Its pushed instruments and its output schema | Delivered in the prompt. If the harness saves them to a file, that one file |
| Its own oversized tool results | Only files this agent's own calls produced |

It needs no original attempt, other run, queue, planning note, Git history, or general checkout (Astra's list, mail
`20261222T233603.778179Z`).

## How it is enforced

Draft 1 used a hook to check file reads and rewrite shell commands. Astra's objection decides against it: if the hook does not
run, the ordinary tools still work, and an audit afterwards cannot undo what was seen. So the boundary must be the tool itself.

1. **The reviewer gets one tool, a boxed shell, and no others.** No Read, Grep, Glob, or ordinary Bash. A small local tool server
   runs each command inside `bwrap`: the listed files mounted read-only at stable paths, a minimal runtime, an empty scratch
   folder, no network, and no home folder.
2. **It fails closed.** If the server is missing, broken, or late, the reviewer has no tool, so it can read nothing. The review
   then escalates.
3. **`stage-review` fixes the list before launch.** Every file, with its sha256, goes into one manifest. The server checks each
   file against it before mounting, and refuses to start on a missing file, an extra one, a link, or a changed one.
4. **Long output comes in pages** through the same tool. A path printed in output never grants access.
5. **The server logs each command, what it ran, and how much was delivered.** A claim to have read a file in full is checked
   against that log, not against the command alone.
6. **The audit stays as a backstop,** outside the box.

The forbidden list stays for the other agents (the gate step, planner, and executor), whose needs differ.

## What else this change takes in

- **Staging refuses links** to withheld records or excluded folders, and files that share an identity with one (Astra, finding 3).
- **The copy is mounted read-only,** and compiled output goes to the temporary folder. The `.pyc` exception added in PR #17 then
  goes away (Astra, finding 4).
- **The corpus queue** needs no entry of its own (Astra, finding 2).

## The prompt is an input too

Run notes, deposit descriptions, and other free text go straight into the reviewer's prompt. They are screened for earlier
results before launch, by reading, since a scan for names missed a sentence once already. Each deposit the reviewer needs is tied
to actual bytes, or left out.

## What must be tested first

**With no model:** the server absent, broken, late, or given a wrong manifest, each of which must leave nothing readable; a
planted forbidden file sought by absolute path, relative path, link, wildcard, recursive search, and Python; a useful search; and
a real paper read from start to finish, tables included. **Figures and scanned pages** need a plan, because the native Read tool
showed them as pictures and a shell does not.

**With one small run,** through the usual approval: that an agent started by a workflow gets this tool and no other, and what the
transcript records. That shows it for one version of Claude Code, so it is repeated after an upgrade.

## Costs and risks

- **Size, as a guess:** 250 to 500 lines of code and 300 to 600 of tests, with the fixes after review. Earlier guesses of this
  kind came in at about half the final size.
- **A new version of the reviewer's definition,** since its instructions on blinding change. That is Shawn's decision.
- **An honest review may fail at first,** if it needs something the list leaves out. The refusal tells the reviewer to name what
  it needed under `unable_to_verify`, so the list can be corrected.
- **It does not hide what is inside the copy.** Two records there still name the original location. Naming it is then harmless,
  because it cannot be opened.
- **The harness itself is outside the box.** This confines the reviewer's tools, not Claude Code.
- **It is useful elsewhere.** The unattended review loop needs the same thing at its fourth stage: a whole repository, read-only,
  with tests that can run and nothing else in reach.

## Settled with Astra

- The hook design is dropped in favour of the one boxed tool.
- The execute-mode reviewer should follow the same rule later, on a fresh snapshot, tested separately.
- `unable_to_verify` keeps its meaning. A missing instrument is still a reason to escalate.

## For Shawn

1. Whether to build it, and when. Nothing else waits for it except the pilot.
2. The small test run, with its cost.
3. The new version of the reviewer's definition.
