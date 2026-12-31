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

- Claude Code converts any picture over about 500 kB. The server now keeps under that, by 256 colours. The first way of choosing them changed the colours of small symbols on seven of the 426 pages held here (brown came out maroon,
  and green black, on a map), and nobody was told: found by an audit the same day. Now a picture's own solid colours come first. None moves more than 15 levels of 255 on any page here, and the reviewer is told to ask for a smaller
  part to judge a colour.
- The question about what was typed at the launch showed a human the first 300 characters alone. It shows 4,000, and says when there are more.
- The gate step's agent had the shell print the exit status after the staging record, so the record was not found. The first repair allowed `EXIT_CODE=0`; hours later an agent wrote `EXIT=0`, and an honest review
  was turned away again. Now the record is looked for, whatever is printed around it. `stage-review` prints it last, and only when all went well; `verify_staging` holds it to the sealed list and the prompt, as before.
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
- **B9. Closed on 29 December:** pictures of 256 colours, under the limit, are passed on untouched. Three model runs showed it, six pictures of that kind in each.
- **B10. Four of the 426 pages held here are drawn smaller** to fit, the smallest at 831 by 1,084 pixels. None is in a pilot paper. The reviewer can enlarge a part.
- **B11. A page of A2 size or larger, full of detail, cannot count as read.** Made small enough to send, it is too small to read, and a part never counts as the whole. If it is required, the review is lost after it has been paid for. No paper
  held here has a page over 1,000 points; a supplement might. Look at a new paper's page sizes before a run.
- **B8. It runs only on Linux, with a user session, in a folder that has been trusted.**

## C. Around it, and likelier to matter

- **C1. How often the reviewer notices a fault is not known.** In a trial on 29 December one table of a paper had been copied wrongly, so that it agreed with the reproduction. Three reviews of three compared it with the page unasked, named all
  eight wrong values, and did not support the verdict. The true rate could still be as low as 37%. That was reviewer v1.4.2. v1.5, which has more to do in each review, noticed all eight as well (30 December, one run). Misread figures have not been tried.
- **C6. CHALLENGED and QUALIFIED count areas, and do not weigh them:** one or two areas of concern give QUALIFIED, three or more CHALLENGED. In the trial the same finding gave both. Go by whether the reviewer supports the verdict, and by its
  concerns.
- **C7. It missed a changed method that nobody had admitted.** In a second trial (29 December, one run) the comparison of one target covered 291 pairs where the plan has 32, and that alone made the result. The reviewer had read the plan and the
  script in full, and wrote that the method followed the plan. It did report two harmless departures on other targets. Finding an undeclared departure is left to the reviewer alone (gate 1.3.2). **Since reviewer v1.5 (Shawn, 29 December)** each method
  row must quote every condition of the plan's method beside the line that carries it out, and the lane checks the quotations, and that no number was passed over. On the same copy, the same evening, the
  reviewer named the widened check, the two numbers, and that it was undeclared, and it did so again the next day, on the repaired lane (two runs of two; the true rate could still be as low as 22%). All three reviews by v1.5 also reported
  four harmless departures that are really there, so expect more rulings.
  **What the lane still cannot tell:** whether a quoted line does what the condition asks, and whether a condition without a number was left out. Of the 104 targets planned so far, 24 have no number in their method; there the list rests on the
  reviewer alone, but for its needing more than one condition where the method has several sentences.
- **C8. What three audits of the lists found, and was left open** (30 and 31 December; the rest is repaired). The three real reviews by v1.5 came to no harm by any of them. One row drew a needless remark (below, "not compared"):
  - A number written as a word ("at least two of") is not looked for: 51 in 32 of the 104 methods, and the only numbers in five. The first of those reviews met one, and quoted it unprompted.
  - A report that repeats the plan's words can be quoted as if it showed what was done. The plan itself cannot.
  - `...` can still join two lines of a script that stand within 200 characters of each other, and a chain of them two that are further apart. The reviewer is not told of the 200, so an honest quotation with more left out
    costs a ruling; the flag now names the limit. None of the 221 lines quoted in the three reviews used `...`.
  - A file named with a line number (`compare.R:3`), or a letter that a JSON file writes as a code (`\u00f8`), is not found, and a human is asked.
  - A file name that holds a null character, or begins with `~` and an unknown user, stops the audit. It fails loudly.
  - A departure whose list has the wrong shape is flagged as an unassessed row, without its text. The launch schema prevents such a list.
  - A plan can say what is *not* done ("are not compared"). No line carries that out. A reviewer that agrees and quotes none is told that its list is faulty, so an honest "as planned" row can cost a ruling. No review is lost. Seen once in
    three reviews by v1.5, on a row that needed a ruling anyway. By a rough search of words, 6 of the 141 distinct methods in the plans have such a sentence.
  - The whole method and any small part of it count as two conditions. Honest reviewers do quote across the end of a sentence (10 of 224 quotations), so the lane does not forbid it.
  - An abbreviation before a capital ("vs. Kongemose", "Fig. S2") counts as the end of a sentence, so a method of one sentence that is quoted whole can cost a ruling. None of the planned methods has one.
  - Refused, though honest, and not seen yet: `list(...)` in R, too short once it is cut at its dots; a file named in backticks; and the first part of `100,200,300`, when it is cut after the 200.
  - `persist-plans` and the check of a review's rows still go by today's schema. That matters only when a schema is tightened between a launch and the saving or auditing of its answers.
  - When the schema of the launch cannot be read, today's is used, and nobody is told. That happens if an audit runs in a clone that lacks the launch commit. It is the stricter side, for as long as schemas only get stricter.
- **C9. A credit that the study's own rules forbid can pass, and nobody be asked** (31 December, the pilot). Attempt 04's T17 applies a rule inferred from Table 3 to the deposited data, and invariant 2 does not credit that. October's
  reviewer raised it, and Shawn excluded the target. Reviewer v1.5 had read the invariant in full, quoted the plan's own words that the rule is inferred, and called the row as planned, which it is. The method rows compare the script with
  the plan, and not the plan with the invariants. **Since lane 1.11 the run audit asks** about every credited target whose plan says that its rule was inferred, in the target's own entry or by the condition that the plan
  states of rule Q5, and quotes what the plan states of the inputs. That is 8 of the 104 planned targets. **What is left:** a plan that rests on an inferred rule and says so in neither place.
  In the same review a line that compares numbers was quoted for "visually", and called the same (T01 and T04, not credited): that is C7.
- **C2. The rulings are many.** Attempt 04 needed 19, and all were in its favour (14 admissible, 5 discharged). A review-only run asks for each again, and v1.5 finds more: 28 in the pilot. Five papers could mean
  well over a hundred, by extrapolation.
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

- [x] `manifest.yaml` still gave the lane as 1.9, and the review workflow as 1.1 (done on 30 December).
- The repository runs its whole suite at every commit, one test after another. It takes about two minutes. `tests/test_run_container.py` has to run in one piece: one of its tests looks
  for leftover containers anywhere on the machine.
