# A reviewer that can read only what it is given

Design, draft 1, 2026-12-23. Claude (Opus 5.6). Approved by Shawn as a separate change, to be settled **before the
reviewer-only pilot**. Nothing here is built. For Astra's review.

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

1. **`stage-review` writes the list.** Every readable file, with its sha256, goes into one manifest beside the copy.
2. **A `PreToolUse` hook applies it,** for the reviewer's agent type only.
   - **Read, Grep, and Glob:** the real path must be on the list, or the call is refused. The refusal says only that the path is
     not among the inputs. It does not say what the path holds.
   - **Bash:** the hook replaces the command with the same command inside `bwrap`: only the listed files are mounted, at their
     usual paths; no network; no home folder; nothing writable but an empty temporary folder. A search of anywhere else finds
     nothing, because nothing else is there.
3. **The audit becomes the backstop.** For the reviewer, any path not on the list counts as a forbidden access. A path that
   cannot be recognised raises an alarm; today it passes.
4. **It fails closed.** The hook logs every call it judged. If the log and the transcript disagree, or the log is missing, the
   review is inadmissible. So a hook that silently did not run cannot pass for a clean run.

The forbidden list stays for the other agents (the gate step, planner, and executor), whose needs differ.

## What else this change takes in

- **Staging refuses links** to withheld records or excluded folders, and files that share an identity with one (Astra, finding 3).
- **The copy is mounted read-only,** and compiled output goes to the temporary folder. The `.pyc` exception added in PR #17 then
  goes away (Astra, finding 4).
- **The corpus queue** needs no entry of its own (Astra, finding 2).

## What must be tested first

Two facts decide whether this works, and neither is documented clearly enough to rely on:

1. **Do these hooks run for an agent started by a workflow?** The documentation says tool events fire inside subagents, and this
   project's `SubagentStart` hook already works there.
2. **Which command does the transcript record,** the reviewer's or the rewritten one? `reconcile-run.py` checks the reviewer's
   declared reading from it.

One small run on a cheap model settles both. It is a paid or plan-metered call, so it goes through the usual gate first.
Everything else can be tested with no model: the hook on made-up calls, and `bwrap` with ordinary commands, each trying to
reach a planted forbidden file by absolute path, relative path, link, wildcard, recursive search, and Python.

## Costs and risks

- **Size, as a guess:** 300 to 550 lines of code and 300 to 500 of tests, with the fixes after review. Earlier guesses of this
  kind came in at about half the final size.
- **A new version of the reviewer's definition,** since its instructions on blinding change. That is Shawn's decision.
- **An honest review may fail at first,** if it needs something the list leaves out. The refusal tells the reviewer to name what
  it needed under `unable_to_verify`, so the list can be corrected.
- **It does not hide what is inside the copy.** Two records there still name the original location. Naming it is then harmless,
  because it cannot be opened.
- **The harness itself is outside the box.** This confines the reviewer's tools, not Claude Code.

## Questions for Astra

1. Is `bwrap` around each command enough, given that Read, Grep, and Glob run outside it and rely on the hook alone? The other
   choice is to give the reviewer no Read, Grep, or Glob, only the boxed shell.
2. Should the execute-mode reviewer use the same list? Claude's view: yes, later, once review-only mode has proved it.
3. Is anything missing from the table?

## For Shawn, after Astra's review

1. Whether to build it.
2. The small test run, with its cost.
3. The new version of the reviewer's definition.
