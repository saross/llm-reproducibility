---
title: "NEESF-ISAP talk on FAIR assessment tooling — slide materials"
tags: [talks, fair, planning]
created: 2026-12-09
updated: 2026-12-16
status: done
---

# NEESF-ISAP talk on FAIR assessment tooling — slide materials

**Closed 2026-12-16, the day of the talk.** This file is the source material; the
slides themselves are not in this repository. What was settled that day:

- Decision 2 (F-UJI's maintainers) and decision 3 (the token re-run) are deferred
  by Shawn. Decision 1 (sharing beforehand) lapsed with the talk.
- Section 8 stays as drafted. The answer about the Research Data Australia rubric
  arrived: it took design choices, and no text or code, from this project's FAIR
  instrument. Everything that depends on reading a paper stayed behind.
- "Our" scores in section 4 are Claude's pilot scores after Shawn adjudicated all
  150 items and changed 39 (`manifest.yaml`, `pilot_fair_assessments_v2`). The
  slides labelled them "AI-scored, then checked and corrected by a human".

## Review guide for Shawn

Written 2026-12-09, after the overnight run of F-UJI's research-software metrics.

**Read first (about five minutes).**

- Section 4.1 and findings 1, 2, and 8 in section 4.2. The result is more modest
  than the pitch we started with: where a deposit exists, F-UJI and our reference
  nearly agree. Check that section 2 now says what you want the talk to say.
- Section 7, the ask to the panel. Check the wording, and whether the second,
  smaller ask should stay.
- Section 8, the principles. It is a draft waiting on the other agent's answer.

**Decisions needed.**

1. **Send the side-by-side to the other three presenters before the session?**
   Recommended: yes. It reports on their tools, and they can correct a misuse
   before it is on a slide. You give up some time and the chance to present it
   fresh.
2. **Tell F-UJI's maintainers about the four problems we met?** Recommended: yes,
   before the talk, and before decision 1's sharing, since the shared folder
   mentions them. `side-by-side/fuji-upstream-notes-draft.md` holds four GitHub
   issues in F-UJI's own template, rechecked against its current source on
   2026-12-16 and not posted. Posting needs your approval of the wording. You
   give up a few minutes.
3. **Re-run F-UJI's research-software metrics with a GitHub access token?**
   Recommended: only if code will feature in the talk. It needs a token with no
   permissions, created by you, placed in the local container. It would produce a
   figure for one development repository and still nothing for code held in a
   deposit or a supplement (finding 8). Skipping it costs that one figure.
4. **Confirm the two tool identifications** in section 1.

**Optional reading.** `side-by-side/README.md` for the method and its limits, and
`side-by-side/side-by-side-tables.md` for every table.

**Left on zbook.** Three F-UJI container images, about 2.5 GB in all, kept in case
a re-run is wanted. No container is running. To remove them:

```bash
docker rmi fuji-talk:4.0.1-playwright \
    ghcr.io/pangaea-data-publisher/fuji:4.0.1 \
    ghcr.io/pangaea-data-publisher/fuji:3.4.0
```

## 1. Purpose and status

Source material for Shawn's presentation to the National Earth and Environmental
Science Facilities Forum's Information Standards Advisory Panel (NEESF-ISAP) on
tooling for assessing Findable, Accessible, Interoperable, Reusable (FAIR) data.
The other presentations in the session cover F-UJI, the DataCite Metadata
Dashboard, and the Metadata Game Changers completeness tool.

- **Status:** draft for Shawn's review, prepared 2026-12-09. These are materials
  to build slides from. The talk's date and length are not recorded here yet.
- **Scope:** nothing here belongs to the registered study. The side-by-side uses
  the five pilot papers only, which the registration already treats as
  hypothesis-generating and excludes from confirmatory tests.
- **Two identifications to confirm.** "DataCite Metadata Quality Tool" is taken to
  be the DataCite Metadata Dashboard (<https://metadata.datacite.org>). "Metadata
  Game Changers Metadata Completeness Tool" is taken to be the notebook announced
  with the Generalist Repository Ecosystem Initiative (GREI) in January 2026.
- **Evidence:** every figure in section 4 is generated from saved tool output in
  `side-by-side/`. Figures elsewhere carry the path of the file they come from.

## 2. The argument in one paragraph

The three other tools start from a deposited record and ask how well it is
described. Our approach starts from a published paper and asks whether everything
the research needed can be found, retrieved, and re-run, and it reports how far
its own scores can be trusted. For people who run facility repositories, that is
the view from the consumer's side of their records. The two views answer different
questions about the same objects. On the pilot papers they broadly agree wherever
a deposit exists. The differences lie elsewhere. A record-side tool cannot see
what was never deposited or which version a paper used, and it scores a deposit
that mixes data and code as one object.

## 3. Four tools, four questions

| Tool | Starts from | Asks | Unit it reports on |
|---|---|---|---|
| F-UJI | The identifier of one deposited object | Do the object and its metadata pass rule-based tests derived from the FAIR principles? | One object |
| DataCite Metadata Dashboard | A member, consortium, or repository account | In what share of the account's DOIs is each metadata property populated? | A whole account |
| Metadata Game Changers and GREI notebook | A repository's DataCite records | How complete are the records against the properties GREI recommends, grouped into use cases? | A whole repository |
| This project | A published paper | Can the data and code behind its results be found, retrieved, and reused? Data and code are scored separately. | One paper's inputs |

## 4. Side-by-side on the five pilot papers

Run on 2026-12-09. Each record-side tool was given whatever a paper offers it:
the deposit where one exists, and the article DOI where none does. All tables are
in `side-by-side/side-by-side-tables.md`, generated from saved tool output. The
method and its limits are in `side-by-side/README.md`.

### 4.1 One row per paper

| Paper | What the record-side tools were given | F-UJI 4.0.1 | DataCite service: properties populated (high-impact) | GREI use cases: our re-calculation using their property lists | This project: data | This project: code |
|---|---|---|---|---|---|---|
| Crema et al. 2024 | deposit, scored version | 84.6% (22 of 26) | 24 of 59 (4 of 11) | text 17/23, identifiers 4/17, connections 6/16 | 12 of 15 | 12 of 15 |
| Herskind and Riede 2024 | deposit, scored version | 80.8% (21 of 26) | 22 of 59 (4 of 11) | text 14/23, identifiers 6/17, connections 4/16 | 12 of 15 | 12 of 15 |
| Marwick 2025 | deposit, scored version | 84.6% (22 of 26) | 24 of 59 (4 of 11) | text 17/23, identifiers 4/17, connections 6/16 | 12 of 15 | 12 of 15 |
| Dye et al. 2023 | article DOI, no deposit exists | 50.0% (13 of 26) | no DataCite record | no DataCite record | 6 of 15 | 8 of 15 |
| Key et al. 2024 | article DOI, no deposit exists | 50.0% (13 of 26) | no DataCite record | no DataCite record | 1 of 15 | 8 of 15 |

F-UJI's percentage is weighted points out of 26. Ours counts 15 binary criteria
and comes from the human-adjudicated reference. The two are not on one scale. The
F-UJI column uses its data metrics. Its research-software metrics gave no usable
counterpart to our code column (finding 8).

### 4.2 What the comparison shows

1. **Where a deposit exists, the totals land close together.** F-UJI gives the
   three Zenodo deposits 80.8% to 84.6%. Our reference gives each of them 12 of
   15 for data and 12 of 15 for code, which is 80%. The routes differ. F-UJI
   credits version and supplement links as qualified references, and a generic
   metadata schema as a community standard. We do not credit the first for data
   or the second for code, and we score the persistence of metadata, which
   F-UJI's current metric set does not test.
2. **Two of the five papers give a record-side tool nothing to assess.** Their
   data and code sit in journal supplements, on a personal server, or nowhere.
   Given the article DOI, F-UJI returns 50.0% for both, with full marks for
   interoperability, because it is scoring the article's registry metadata. Our
   reference separates the two papers' data at 6 of 15 and 1 of 15. In the
   second, 10 of 13 datasets are deposited nowhere. DataCite holds no record for
   either.
3. **The tools agree about what is missing from the records.** All three deposits
   lack subject keywords and one has no description. F-UJI fails its "core
   descriptive metadata" test on all three, DataCite's service reports subjects
   absent on all three, and our reference scores rich metadata at zero on all
   three. The credit differs. F-UJI still awards half marks, and it gives the
   record with no description the same mark as the other two. Across Zenodo as a
   whole the service finds subject keywords on 62.93% of 14.5 million DOIs, so
   these records are ordinary.
4. **None of the record-side tools can say which version a paper used.** One
   paper cites a concept DOI that now resolves to version 2.0.0. F-UJI scores
   that record and the version 1.0.0 record identically. DataCite's service
   finds more properties populated on the later one (29 of 59 against 24), which
   gained a funding reference and a longer description. Matching deposited
   outputs to the published values is what identifies version 1.0.0 as the one
   behind the paper.
5. **A score depends on what the tool could reach.** One paper builds on a
   third-party dataset in the Archaeology Data Service. It is the only record in
   the set with subject keywords, and its description runs to 2,192 characters.
   F-UJI gives it full marks for descriptive metadata and 53.8% overall, barely
   above the article pages. The archive's landing page refused F-UJI's request
   on both runs, so the tests that need the landing page scored zero. F-UJI's
   log says "Metadata checks probably unreliable", and the summary that holds
   the score carries no such flag. The one other sign is a field elsewhere in
   the response that gives the resolved address as "not defined". On our
   re-calculation of the GREI concepts this record also has the fewest present
   (19 of 56, against 24 to 31 for the Zenodo records), because it has no
   related identifiers and few identifier schemes. That recommendation is
   written for generalist repositories, which this archive is not.
6. **"Populated" is not always "informative".** DataCite's service counts
   `resourceType` as populated on the six Zenodo records where its value is an
   empty string. That was the only difference from our own re-calculation
   across 59 properties and seven records. One record holds the creator's whole
   name in the family-name field.
7. **F-UJI repeated itself exactly.** Each of the nine targets was assessed
   twice, and every metric matched. What a rule-based tool leaves open is
   agreement with a careful human reading, which is what a reference set tests.
8. **F-UJI's research-software metrics gave no usable counterpart to our code
   scores.** The metric set is marked "draft" by its authors. Releases 4.0.1 and
   3.5.0 return a server error for it, so release 3.4.0 was used. Its tests read
   a code repository through GitHub and need an access token to do that, and
   none was configured. Without it, each Zenodo deposit holding a paper's code
   earned 1 of 45 points, for having a persistent metadata record, and each
   article page earned the same. Our reference scores that code at 12 of 15 in
   the three deposits and 8 of 15 in the two supplements. In this run the tool
   read nothing from inside a deposit, so code that is archived, versioned, and
   licensed scored the same as no code at all (generated Table 5).

### 4.3 Which version did the tool assess?

| Paper | Identifier | F-UJI 4.0.1 | DataCite service: properties populated | GREI concepts present: our re-calculation | Description length (characters) |
|---|---|---|---|---|---|
| Crema et al. 2024 | 10.5281/zenodo.10782942 (as cited; record version v2.0.0) | 84.6% (22 of 26) | 29 of 59 | 31 of 56 | 423 |
| Crema et al. 2024 | 10.5281/zenodo.10782943 (scored version; record version v1.0.0) | 84.6% (22 of 26) | 24 of 59 | 27 of 56 | 274 |
| Herskind and Riede 2024 | 10.5281/zenodo.10623550 (as cited; record version not stated) | 80.8% (21 of 26) | 22 of 59 | 24 of 56 | 0 |
| Herskind and Riede 2024 | 10.5281/zenodo.10801706 (scored version; record version not stated) | 80.8% (21 of 26) | 22 of 59 | 24 of 56 | 0 |
| Marwick 2025 | 10.5281/zenodo.14897252 (as cited; record version 1.3) | 84.6% (22 of 26) | 23 of 59 | 26 of 56 | 254 |
| Marwick 2025 | 10.5281/zenodo.15603267 (scored version; record version 1.3) | 84.6% (22 of 26) | 24 of 59 | 27 of 56 | 254 |

### 4.4 Limits to state on the slide

- Five papers, one day. Records and tools change.
- The DataCite figures per deposit come from DataCite's own service, narrowed to
  one DOI. The dashboard itself reports per repository.
- The GREI figures are **our re-calculation using their property lists**. The
  notebook reports whole repositories and was not run.
- The F-UJI percentages use its data metrics on release 4.0.1. Its
  research-software metrics ran only on release 3.4.0 and without GitHub access,
  so those figures describe a limit of the tool run and say nothing about the
  papers' code.
- Our scores are the human-adjudicated reference. The selected machine
  configuration agreed with that reference on 0.929 of items.
- Giving F-UJI an article DOI is outside its intended use. It was the only
  identifier those two papers offer.

## 5. What our approach adds

1. **What a record cannot show.**
   - *What was never deposited.* One pilot paper needs 13 datasets, and 10 of
     them are deposited nowhere (`protocol/instruments/fair-instrument.md`,
     clarification 6). A tool that is given the deposit sees only the deposit.
   - *Which version was used.* One paper cites a concept Digital Object
     Identifier (DOI), which resolves to the latest version. Matching deposited
     outputs against the values printed in the paper selects version 1.0.0. A
     rule based on dates alone would have chosen version 2.0.0, which never
     produced the published numbers (same file, clarification 5).
   - *How the artefact is served.* One paper's model and code exist only as text
     inside a supplement in Portable Document Format (PDF), so using them means
     reconstructing them (same file, clarification 1).
   - *Third-party data.* A precisely cited, well-archived third-party input earns
     full credit, and who deposited each input is recorded without affecting the
     score (same file, "The research surface"). For a facility, this is a measure
     of how its data fares once researchers cite it.
2. **Presence is not substance.**
   - DataCite's mandatory properties can be filled with "unknown" codes and still
     validate (`outputs/validation/platform-rows-2026-08-15/verification-note.md`,
     line 124).
   - Zenodo pre-fills a Creative Commons Attribution licence, and 246 of the 298
     newest records sampled on 2026-08-15 (82.6%) carried that default (same
     file, line 244).
   - In the side-by-side, F-UJI's licence test passed all three deposits on that
     licence value, and passed the archive dataset on a link to its terms of
     use. The test checks that licence information is present.
   - DataCite's service counted a property holding an empty string as populated
     (section 4.2, finding 6).
   - The reverse also holds. On the metadata-richness criterion, a simple rule
     over the DataCite record matched the human reference on 10 of 10 pilot
     items, against 4 of 10 for the language model, which had not been shown the
     description and keyword fields. All ten reference answers were fails, so
     the test shows only that the rule can give the zeros
     (`outputs/validation/f2-rule-hybrid-2026-10-04/report.md`).
3. **A way to test the assessor.**
   - Five papers give 150 scored items. Each model configuration scored every
     item three times, against a human-adjudicated reference, with thresholds of
     0.90 for stability and agreement declared in advance.
   - Before the instrument was clarified, no model reached 0.90 stability
     (0.81 to 0.87). Afterwards two of three reached 0.95
     (`outputs/validation/benchmark-2026-08-17/benchmark-summary.md`). Most of
     the disagreement came from ambiguity in the rubric.
   - The selected configuration repeats itself on 0.953 of items and agrees with
     the reference on 0.929. Agreement is 0.887 when nine items are included
     whose reference answer needed a ruling outside the written instrument
     (`outputs/validation/opus-5-5-arms-2026-10/results-2026-10-04.md`).
   - Fifteen scorings cost $8.70 as recorded, plus about $1.20 for the checking
     pass, which is 60 to 70 cents a paper (same file).
   - The registered next step is twelve census papers scored by hand, blind to
     the machine scores, with agreement and Cohen's kappa reported per criterion.
4. **Whether FAIR scores predict reuse.** Scores are paired with reproduction in
   containers. In the pilot four of five papers reproduced fully and the fifth
   partially, blocked by data access alone, and reproduction found two errors in
   a published table (`reports/pilot-findings-report.md`, section 5). The
   registered study tests the relationship at scale. That census has not run.

All paths in this section are relative to `studies/open-science-compliance/`.

## 6. Where we do not compete

- **Scale.** The record-side tools are free and fast across a whole repository.
  Ours audits individual papers and needs a human-adjudicated reference behind it.
- **Evidence so far.** Five archaeology papers from one journal, with analyses in
  R only.
- **Dependence.** Our harvested evidence comes from the same registries the other
  tools read (DataCite, Zenodo, Crossref, GitHub).
- **Question asked.** None of the record-side tools claims to measure
  reproducibility. The GREI notebook's own text says its results "measure
  completeness with respect to a known recommendation" and "should not be
  construed as a measure of metadata quality" (read from the notebook file on
  2026-12-09).

## 7. The ask to the panel

**The ask.** Would each facility write, and keep current, one row saying what a
deposit in its repository guarantees by construction?

Our instrument separates two kinds of evidence. The first is what the paper and
the record themselves show. The second is what a platform enforces on everything
it holds, which can be relied on only where the first is silent. The second kind
lives in a closed table in the instrument (`fair-instrument.md`, "Platform
entitlement table"). It currently has rows for DataCite-registered DOIs, Zenodo,
the Comprehensive R Archive Network (CRAN), three archaeology repositories,
GitHub and GitLab, and publisher supplements. Each row was verified at the
service that grants the entitlement, on a stated date.

What a row contains:

| Part of the row | Example from the existing table |
|---|---|
| What is guaranteed for every deposit | The Archaeology Data Service enforces a mandatory, validated metadata template at ingest, so its deposits meet a community standard by construction |
| What is not guaranteed | CRAN issues no persistent identifier, and its persistence rests on "will not normally be removed" |
| Defaults that look like decisions | Zenodo pre-fills a licence, so a licence value there is not evidence that the depositor chose one |
| What happens on withdrawal | Zenodo states that it keeps a tombstone page and the metadata; DataCite's retraction workflow puts a DOI in a state its public interface does not return |
| Certification, as context only | CoreTrustSeal status and its expiry date, never used as a score |
| Where and when it was verified | The granting service's own documentation, with the date checked |

Why a facility might want to supply its row:

- An assessor can then credit every record from that facility with what its
  ingest enforces, without needing each record to restate it.
- The row states plainly what the facility does not guarantee, which is the part
  users most often assume.
- It is a short, checkable statement of repository policy that any assessment
  tool could reuse, including the three others presented in this session.

We would add the rows to the table by dated amendment, with the facility named as
the verifying source, and publish the table for reuse.

**A second, smaller ask.** A facility that wants to know whether any FAIR tool's
scores can be trusted could have two people score a few dozen of its own records
by hand and keep the rulings. That reference set is what made it possible to
measure our own assessor, and it would work for any of the tools in this session.

## 8. Principles that carry over to record-side assessment

*Draft. Shawn is asking the agent that built the Research Data Australia rubric
which approaches it adapted from this project; its answer should be reconciled
with this list.*

1. **State the unit and the denominator.** We score everything needed to reproduce
   a paper's results and count completeness against what the research needed. For
   a record, the equivalent is to say what the record is being assessed for
   (discovery, access, citation, reuse) and to count against that use. The GREI
   use cases already work this way.
2. **Rules give the zeros; judgement confirms the ones.** Absence can be decided
   mechanically. Adequacy cannot, since a description field can be populated with
   a sentence that only cites the paper, or a property with an empty string. A
   presence check can settle every fail cheaply and pass the rest to a reader,
   human or model.
3. **Separate what the record shows from what the platform guarantees.** Keep a
   dated table of what each contributing repository enforces, verified at that
   repository, and infer from it only where the record is silent. An aggregator
   that harvests from many contributors could hold one row per contributor.
4. **Score the state of the object and record responsibility beside it.** Whether
   an input is the author's or a third party's is recorded and does not change
   the score. Rights problems are coded as findings. A value that is a platform
   default is scored as it stands and flagged as a default. This keeps the score
   from being read as blame, and it tells a repository which gaps are its own to
   close.
5. **Keep each criterion simple and carry the nuance beside it.** Criteria are
   binary and strict, a continuous completeness figure sits next to them, and
   unlike things are never summed. Data and code get separate scores with no
   composite, and "not applicable" is distinct from "fail".
6. **Treat the rubric as a versioned instrument with recorded rulings.** The
   instrument is frozen by registration and changed only by dated amendment. Each
   interpretive ruling is written down with the case that forced it and checked
   for perverse results when generalised. Departures from other tools' readings
   are declared in the text. F-UJI's versioned metric files follow the same
   instinct. The rulings are the part most tools do not publish.
7. **Measure the assessor before trusting it.** Report repeatability, agreement
   with an adjudicated reference, thresholds set in advance, and the direction of
   errors, and derive the statistics twice by independent routes. Where
   independent scorers split, fix the rubric first. This applies to rule-based
   tools as much as to language models. F-UJI repeated itself exactly in the
   side-by-side, which settles repeatability and leaves agreement with a human
   reading as the open question.
8. **Make each score traceable, and pin the thing scored.** Every score carries
   the evidence it rests on and a checksum of the harvested record. The version
   scored is named. An assessor missing an input reports that and stops, where
   F-UJI in the side-by-side returned a score for a dataset whose landing page
   it could not read. Records change after registration, so an assessment
   without a snapshot cannot be checked later.
9. **Tie the score to an outcome.** We test whether FAIR scores predict successful
   reproduction. A facility holds the equivalent evidence in its own logs and
   citations, and could test whether a higher score on any tool predicts more
   discovery, access, or reuse.

## 9. A possible slide sequence

1. Four tools, four questions (the table in section 3).
2. The side-by-side (section 4.1), with its limits (section 4.4) on the slide.
3. Where a deposit exists we mostly agree (section 4.2, findings 1 and 3).
4. What a record cannot show, namely what was never deposited, which version was
   used, and code as a thing of its own (findings 2, 4, and 8, with the examples
   in section 5, point 1).
5. Presence is not substance (section 5, point 2, and findings 5 and 6).
6. Testing the assessor (section 5, point 3, and finding 7).
7. Do the scores predict reuse? (section 5, point 4).
8. Where we do not compete (section 6).
9. The ask (section 7).
10. Principles that travel (section 8, the three or four that suit the audience).

## 10. To confirm before the talk

- [ ] The two tool identifications in section 1.
- [x] 2026-12-16 The talk's date and length: 16 December 2026, 10 minutes.
- [x] 2026-12-09 The statement in section 6 about the GREI notebook, checked
  against the notebook file itself and now quoted.
- [x] 2026-12-09 F-UJI's research-software metrics run as far as they go without
  a GitHub access token (finding 8).
- [ ] Whether to send the side-by-side to the presenters of the other three tools
  before the session (review guide, decision 1).
- [ ] Whether to send the notes for F-UJI's maintainers (review guide, decision 2).
- [ ] Whether to re-run the research-software metrics with a GitHub access token
  (review guide, decision 3).
- [x] 2026-12-16 Reconcile section 8 with the answer from the agent that built the
  Research Data Australia rubric: closed without a rewrite (note at the top).

## 11. Sources

Side-by-side evidence: `side-by-side/` beside this file.

Project files, relative to `studies/open-science-compliance/`:

- `protocol/instruments/fair-instrument.md` (instrument version 2.2, frozen by
  Open Science Framework registration, DOI 10.17605/OSF.IO/DQNHG)
- `outputs/validation/e8-v2-rederivation/` (adjudicated pilot reference and the
  log of rulings)
- `outputs/validation/benchmark-2026-08-17/benchmark-summary.md`
- `outputs/validation/opus-5-5-arms-2026-10/results-2026-10-04.md`
- `outputs/validation/f2-rule-hybrid-2026-10-04/report.md`
- `outputs/validation/platform-rows-2026-08-15/verification-note.md`
- `reports/pilot-findings-report.md`

External:

- F-UJI: <https://github.com/pangaea-data-publisher/fuji>; Devaraju and Huber
  2021, doi:10.1016/j.patter.2021.100370. Data metrics 0.8,
  doi:10.5281/zenodo.15045911. Research-software metrics as cited by release
  3.4.0, doi:10.5281/zenodo.6461229
- DataCite Metadata Dashboard: <https://metadata.datacite.org>; documentation at
  <https://support.datacite.org/docs/datacite-metadata-dashboard>; source at
  <https://github.com/datacite/puli> and <https://github.com/datacite/pekingese>
- Metadata Game Changers and GREI: "From Recommendation to Action: A New Tool for
  Measuring Metadata Completeness", doi:10.59350/geygd-ama47; use-case key at
  <https://zenodo.org/records/17316627>
- Candela, Mangione, and Pavone 2024, "The FAIR Assessment Conundrum",
  doi:10.5334/dsj-2024-033
