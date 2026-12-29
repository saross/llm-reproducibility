# The boxed reviewer: known limits

Every weakness that is known and left open, on 29 December 2026, for later follow-up. Claude (Opus 5.6) wrote it after GPT (Astra) had looked twice at the evidence check, and
after a fresh Claude agent had asked whether the checks were still in proportion. Shawn asked for the list. It was brought up to date after the rehearsal, the same day. The rule itself is `what-counts-as-read.md`; the design is
`reviewer-readable-inputs-design.md`.

**Where a finding goes.** A finding is fixed before the pilot only if it could happen without anybody altering a record, **and** would then let a bad review through without
asking a person. If it has never been seen in a real transcript and needs more than a few lines, it is written down here instead.

"Seen" is by a count on one machine on 28 December: 509 real agents with an answer, 87 of them with a record of their requests, and 556 agents in all with such a record.
The sizes are guesses, tests left out.

## A. In the evidence check (`scripts/review-box-audit.py`, and the lane around it)

| | The gap | How it could come about | Seen | What would go wrong | A fix would take |
| --- | --- | --- | --- | --- | --- |
| A1 | The receipts (`pulled_files_read`, versions) are checked on the last answer in the transcript, by the hook's own selector, and not on the accepted one | A rejected answer, and then a later or repeated record of it | 0 of 509 have a call after the accepted answer | A false list of files read could pass. The required files are checked apart from it | About 10 lines: one selector for all |
| A2 | If the journal is lost, a new audit replaces a good one with a failed one. The rule's 8.2 holds for the sealed list and the server's record only | A file is moved or cleared | No | It fails loudly. The good audit can be had from Git, if it was committed | 5 to 10 lines |
| A3 | If the first audit's file of fingerprints is lost, the next audit makes a new one | A file is moved, **and** another record has changed as well | No | A changed record would be taken for the first | 10 to 15 lines: a second copy in the attempt |
| A4 | The first audit does not wait for the server to stop | An audit during a run | No | An honest review could fail later, since its record has grown | 10 lines |
| A5 | Of the messages that Claude Code sent, only the results are looked at. Other words in them, and a result that answers no call, are not. Words are searched in the transcript's ordinary rows | Claude Code sends words that it keeps nowhere else | 0 of 556: no line over 40 characters is found only there | **It could matter most:** the reviewer might know an earlier result, and nobody be told | 25 to 60 lines, and care |
| A6 | Some kinds of attachment pass by their name, and what is in them is searched for blinded words and not judged | A date, say, that carries other words | No | As A5 | 30 lines, and the forms from a real boxed review |
| A7 | The file name in Claude Code's note of a saved picture is held to a form, and not searched | Altered records only | No | Nothing likely | 2 lines |
| A8 | A reply with no model named is passed over, if others name the pinned one | Claude Code changes its records | 0 of 87 | A reply by another model could go unnoticed | 2 lines |
| A9 | A record of the tools offered, in a form not known, counts as none offered | The same | 0 of 556 | Little: a tool that was used is still found | 3 lines |
| A10 | Two calls with one identifier count as the first. A call with no result counts as stopped | Altered records, or a stopped agent | 0 of 87 | Little: neither gives any credit | 5 lines |

**Closed on 29 December:** the pages that must be read were taken from the run configuration as it was at the audit. A supplement that was dropped from it after the launch could go
unread. Now every PDF that the prompt named is required.

**Reworded, and not a gap:** the rule asked where a result's own row stands. The code asks which reply made the call, and whether the result was in the request behind the answer, which
is what matters. **Left as it is:** a message that cannot be identified raises a question, and what it held gives no credit.

**Found by the rehearsal, and closed on 29 December.** Without the first two no honest review could have passed:

- Claude Code converts any picture over about 500 kB. The server now keeps under that.
- The gate step's agent had the shell print the exit status after the staging record, so the record was not found. The first repair allowed `EXIT_CODE=0`; hours later an agent wrote `EXIT=0`, and an honest review
  was turned away again. Now the record is looked for, whatever is printed around it, and only word of a failure after it refuses it. `verify_staging` holds it to the sealed list and the prompt, as before.
- Each thing that the reviewer was given asked for its own ruling, seven in all. Now one ruling covers the list, and what came after the answer is left out.
- **Every message typed in the launching session is passed on to every agent of a workflow,** boxed or not. The lane screened the last alone. Now it screens them all.

## B. In what the check can show at all

- **B1. Delivery, and not attention.** It shows that a page was sent to the model, not that a fault on it was noticed.
- **B2. It rests on Claude Code's record of its own requests, which is not documented.** If its form changes, honest reviews fail. The records are kept, so they can be audited again.
- **B3. A missed page has no second try.** The receipt gate blocked 12 agents in October that had answered, and none replied again. The review is lost.
- **B4. The journal and the accepted answer have been compared in 5 agents only,** one of them a real review. They agreed.
- **B5. A spreadsheet, or an R data file, cannot be shown to have been read.** The summary says so for a file of the paper, and nothing more.
- **B6. Run notes, deposits, and rulings go into the prompt as free text.** A person reads them before launch. No program finds a result that is told in ordinary words.
- **B7. One ruling is needed in every review,** for the list of what else it was given: the instructions of other servers are always on it, and so are the operator's rules for auto mode, which name a
  folder that the run blinds.
- **B9. That a picture of 256 colours, under the limit, is passed on untouched is inferred** from the 62 of 75 real pictures under it that were. No model run has shown it for that kind.
- **B10. Five of the 426 pages held here are drawn smaller** to fit, the smallest at 831 by 1,084 pixels. None is in a pilot paper. The reviewer can enlarge a part.
- **B8. It runs only on Linux, with a user session, in a folder that has been trusted.**

## C. Around it, and likelier to matter

- **C1. Nobody has shown that the reviewer notices faults.** Every review on file says QUALIFIED. No trial with a planted fault was found. One is to be planned next (Shawn, 29 December).
- **C2. The rulings are many.** Attempt 04 needed 19, and all were in its favour (14 admissible, 5 discharged). A review-only run asks for each again. Five papers could mean about a
  hundred, by extrapolation.
- **C3. The reviewer of an ordinary run (execute mode) is not boxed.** It has general tools and a list of what is forbidden. In December four reviews each found a hole in that list.
- **C4. Claude Code changes often.** Keep one version from the rehearsal to the end of the pilot.
- **C5. No program searches the attempt's own files for earlier results.** In attempts 03 and 04 seven and six of the files given to a reviewer name something blinded. Those read were
  the attempt's own run name, or a note of what had not been read. None told a result.

## D. Known before, and still open

- Saving a review from a run that was never audited displaces the review of record.
- A listed name such as `wiki` is not recorded when the rule is `wiki/`, and some listed names raise needless warnings.
- `scripts/reconcile-run.py` cuts a Grep path at a number between hyphens. This concerns the agents that are not boxed.
- The planner's definition tells of the earlier pilot. Reword it at its next version.
- `invariants.md` ends with a remark that concerns one paper of the study, without naming it, so no search finds it.
- `verdicts-and-precision.md` names the pilot's papers as examples. The boxed reviewer gets it without them; the planner and the executor do not yet.

- The pilots' `exempt_regex` knows Claude Code's old name for the file in which it saves a long push. The new name has the event and another number in it, so an agent that is not boxed, and reads
  that file as it is told to, would be called contaminated. Correct it in the run configuration before the next run of a planner or an executor.

## E. To do before the pull request

- `manifest.yaml` still gives the lane as 1.9, and the review workflow as 1.1.
- The repository runs its whole suite at every commit, one test after another. It takes about two minutes. `tests/test_run_container.py` has to run in one piece: one of its tests looks
  for leftover containers anywhere on the machine.
