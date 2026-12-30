# What counts as having been read

The rule for a boxed, review-only review (design: `reviewer-readable-inputs-design.md`). Claude (Opus 5.6) wrote it on 28 December 2026, and GPT
(Astra) attacked it in words before any of it was built, as Shawn asked. `scripts/review-box-audit.py` carries it out, and gives the numbers below.
**The code falls short of it in some places.** They are marked here, and set out in `boxed-reviewer-known-limits.md` with the reason for leaving each.

## What the rule has to show

A review-only review counts only if three things are shown:

- **Read:** Claude Code's records show that each file the reviewer had to read was sent to the model, whole and as sealed, in the request that
  produced its answer.
- **Nothing else:** everything else that it was given is accounted for, and nothing in that told it a result.
- **The answer:** the review that is admitted is the answer that this reviewer gave.

**What it cannot show:** that a model attended to a page, or understood it. Nor does it guard against somebody who edits the records, which are
ordinary files in Shawn's account. The reviewer has no tool that reaches them. It guards against a careless reviewer, against Claude Code doing
something unexpected, and against our own mistakes.

## The rule

### 1. The answer

1. The transcript has **exactly one** accepted `StructuredOutput` call: one with a single recorded result that is not an error. A call with no recorded
   result was not accepted. Rejected calls before it change nothing.
2. The journal has exactly one result for that agent, and it is the same JSON value, types included (`true` is not `1`).
3. Otherwise the review does not count. A missing journal entry is never made good from the transcript.

### 2. Sent to the model before the answer

A result counts only if **both** are so:

1. It answers a call that was made in an earlier reply than the answer's. A reply is every row with the same message id, and begins at its first row, whatever is
   stored in between. (Where the result's own row stands says nothing certain, so it is not asked.)
2. It is in the request that produced the answer. The answer's rows name that request, and Claude Code's record lets its messages be put together
   again. What counts is the content **as sent**, by its fingerprint, not as stored.

If the request cannot be put together again, or a message in it cannot be identified, then what it held is not shown, and does not count. **No
ruling can supply it.** This also settles a conversation that was shortened: a page no longer in front of the reviewer when it answered does not
count. The review session runs with automatic shortening off.

### 3. One review, one reader

1. The prompt names one review identity before the first reply, and it is the one that the gate step sealed.
2. **The server's record and the transcript agree, call for call.** The same tool, arguments, and outcome, and the same blocks in the same order, each
   by sha256. Every row of the server's record is one call in the transcript, and every call that was answered is one row.
3. One addition is allowed: Claude Code's note of where it saved a picture, in its exact form, directly after that picture.
4. Anything left over on either side fails the review, as "an unaccounted call". It does not say why: a second reader, a lost result, and a changed
   one look alike.
5. A call that Claude Code stopped has an error in the transcript and no row. It is listed, and gives nothing.

### 4. What a call gives

Only what the server wrote down as separate facts. **The audit parses no text of an answer.**

| Tool | Facts in the row |
| --- | --- |
| `read` | file, sha256, first and last byte given |
| `look` | file, sha256, page, number of pages, whole or part, large enough to read or not, what the drawing program complained of |
| `run`, `more` | none: a command's output never counts |

The sha256 is worked out at each call from the bytes that are answered from. The server's first row for a review says that every file was copied and
checked.

### 5. A file is read in full

Its kind is fixed when it is sealed. By name, a PDF or a picture. Otherwise **text**, if it is proper UTF-8 with no zero byte; or else **other**.

1. **Text:** the parts leave no gap from the first byte to the last. A part cannot begin inside a character: the server refuses it.
2. **A PDF or a picture:** every page was shown whole, and large enough. Its bytes never count.
3. **Other** (a spreadsheet, an R data file): it cannot be read in full. It may be cited, and not declared as read.
4. A page that was drawn with complaints counts, and needs a ruling on whether anything is missing from it. Asking again gives the same page.

### 6. Which files

1. **Required:** the plan, the gate report, the comparison, every PDF among the paper and its supplements, and **the reviewer's two instruments, from
   their sealed copies**. The paper's files are fixed by sha256 in the run's arguments. Sealing refuses others, before the reviewer costs anything,
   and the audit compares the reviewer's own prompt with the sealed list. Every PDF that the prompt names is required, whatever the run configuration says by the
   time of the audit.
2. **Declared:** each file in `pulled_files_read` must be read in full. (The list is taken from the last answer in the transcript, by the older check of receipts, and not
   yet from the accepted one: limit A1.)
3. **Cited:** a path is looked up in the sealed list and nowhere else, and bound to the sha256 there. If the attempt or the corpus store now holds
   other bytes under that name, that is a problem of the review, and nothing is bound to them.
4. **Said, not failed:** a file of the paper that was not read; the hook, if it was not; a cited file that was never opened with `read` or `look`; a file
   in the paper's folder that the run configuration does not name.

### 7. Nothing else

1. Something else is anything the transcript shows the reviewer was given, other than the server's answers: attachments, text that arrives midway,
   and Claude Code's own refusals.
2. A short list of kinds passes, and each is counted in the record: the date, the model, the environment, and so on. So does the start of the pushed
   instruments, if every line is a line of the sealed ones.
3. **Everything else needs a ruling before the review can count:** one for all of it, with a list. The record gives the kind, size, place, and sha256 of each. The words
   stay out of the record, which is public. What came after the answer told the reviewer nothing before it, and is only counted.
4. All of it, as the transcript's ordinary rows have it (limit A5), is searched for the run's blinded words and the other papers' names, what passes included. A hit needs a ruling. No hit proves nothing.
5. A tool other than the four and the answer, used at all or offered in any request, fails the review. `advisor` may be offered, and not used.
6. Every reply comes from the pinned model, by the transcript's own field. A row that Claude Code wrote itself is not a reply.

### 8. Evidence

1. The first audit after the workflow has finished writes down, once, the sha256 of the sealed list, the server's record, the transcript, and this
   agent's own result in the journal. **Every later audit is held to that.** A difference fails the review.
2. If the sealed list or the server's record is gone, the audit stops and writes nothing. The earlier audit stays on file, neither renewed nor undone. (A lost journal
   still fails the review, and replaces the earlier audit: limit A2.)
3. No earlier verdict stands in for a record. Both fallbacks go.
4. The staged copy is not evidence: the sealed list has the sha256 of each of its files. What the lane made for the box, and the gate report as the
   reviewer met it, are kept with the list.

### 9. What comes out

1. It **counts**, it has **questions** (each for a human's ruling before it can count), or it **does not count**. A failure outranks any question or ruling.
   The reasons are in the human summary too.
2. A review that fails for delivery says nothing about the paper. The reviewer's verdict stays on file, and is not admitted.
3. One function works all this out, once for each transcript. The receipt gate runs before there is a journal, so it can only object.

## Why it is as strict as this

Each strict part was tried on real transcripts first, on 28 December 2026: 6,039 agents' transcripts held on one machine, 509 of them with an answer.

| Fact | Count | Rule |
| --- | --- | --- |
| A result is stored between the rows of one reply | 4,155 of 6,039 | 2.1 |
| All earlier results were in the request behind the accepted answer, as stored | 87 of the 87 that have a record of requests | 2.2 |
| Requests that no reply names (cancelled, or tried again) | 13 of 18,557 | 2.2 |
| Exactly one accepted answer, with one result | 509 of 509 | 1.1 |
| The journal and the accepted answer are the same | 5 of 5, a real review among them | 1.2 |
| The pushed instruments arrived only as a preview of about 2 kB | 4 of 4 reviewers | 6.1 |
| Blinded words in the kinds that pass, and in Git's status or `CLAUDE.md` | 0 of 4, and 4 of 4 | 7.2 to 7.4 |
| Replies after the receipt gate blocked an agent that had answered | 0 of 12 | 9.3 |

**The rehearsal** (29 December 2026, one real review of an attempt that counts for nothing) held to every part of the rule but one. Claude Code had sent on five of nine pages as JPEGs of its own
making, since each was over about 500 kB, so that they no longer matched the record. The server now keeps each picture under 480,000 bytes, and says so when it has reduced the colours. In 75 real pictures none changed up to
491,813 bytes. As drawn before, 101 of the 426 pages of the papers held here were over the limit.

**One reader.** Claude Code's documentation says that a server started by an agent's definition is disconnected "when the last agent using them
finishes". Two reviewers that run at once therefore share one server, and one server never showed one reader. Rule 3.2 does.

**A long review.** Attempt 04's reviewer had 304,804 tokens in front of it when it answered. By default Claude Code shortens a conversation at about
367,000 on such a model. The review session switches that off.

## Left out, and why

- **Building the prompt again at the audit, to compare it.** Its free text (run notes, deposits, rulings) is read by a person before launch, and the
  arguments carry a checksum. No program finds a result that is told in ordinary words.
- **One record of the whole assignment, checked again at admission.** The checksum, the executor's binding, and the receipts cover most of it.
- **An admitted result that becomes unverifiable when a record is later lost.** It would tie study data for ever to files on one machine.
- **A page drawn with complaints as a failure.** The same page would be drawn again, so a person rules on it.
