# Side-by-side: three record-side tools and this project, on the five pilot papers

Prepared 2026-12-09 for the talk described in `../slide-materials.md`. **This
folder is not part of the registered study.** It uses the five pilot papers only,
which the registration treats as hypothesis-generating. No language model was
called and nothing here cost money.

## What was compared

| Tool | Version or source | How it was applied here |
|---|---|---|
| F-UJI, data metrics | 4.0.1, metric set 0.8 (17 metrics; specification doi:10.5281/zenodo.15045911) | The tool itself, run locally, on each object in `targets.json`, twice |
| F-UJI, research-software metrics | 3.4.0, metric set `metrics_v0.7_software` (17 metrics, 45 points, marked "draft") | The tool itself, run locally, twice, on the five code-bearing objects and on one development repository. No GitHub access token was configured |
| DataCite Metadata Dashboard | Its public completeness service, `https://api.datacite.org/completeness`, with the 59 properties listed in the dashboard's source | The service itself: once per repository account (the dashboard's own unit), and narrowed to each single DOI with a query filter |
| Metadata Game Changers and GREI notebook | The published key of concepts for the three GREI Version 2 use cases (Zenodo record 17316627) | **Our re-calculation using their property lists.** The notebook was not run |
| This project | FAIR instrument version 2.2; adjudicated pilot reference | Read from `studies/open-science-compliance/outputs/validation/e8-v2-rederivation/reference/` |

FAIR is Findable, Accessible, Interoperable, Reusable. GREI is the Generalist
Repository Ecosystem Initiative. A DOI is a Digital Object Identifier.

## Files

- `targets.json`: the nine objects assessed, with the reason each is there. Roles
  come from `corpus/evidence-packs/declared-links.yaml`.
- `run-fuji.py`, `fuji-summary.json`, `fuji-software-summary.json`: the F-UJI
  runs and their summaries, for the data metrics and the research-software
  metrics.
- `dashboard-check.py`, `dashboard-check.json`: the DataCite service's output per
  repository and per DOI, compared with our re-calculation.
- `datacite-measures.py`, `datacite-measures.json`: our re-calculation of the
  dashboard's property list and of the GREI use cases on single records.
- `build-tables.py`, `side-by-side-tables.md`: every table, generated from the
  files above and from the study's reference scores.
- `Dockerfile`: the derived F-UJI image (see below).
- `raw/`: every raw response, 53 files. They are as received, with one
  redaction: wherever F-UJI logged a publisher redirect address for the two
  article DOIs, its `key=` parameter is replaced with `key=REDACTED`. No score
  or other field is affected. The three `.log` files are excerpts of F-UJI's
  server log for requests that ended in a server error.
- `fuji-upstream-notes-draft.md`: four problems met while running F-UJI, drafted
  as issues for its maintainers. Not posted.

## Method notes and limits

**F-UJI.** The published container image for 4.0.1 exits at start-up because the
headless browser its README requires is not installed in it. The `Dockerfile`
adds that one step to the published image and changes nothing else. Requests used
the default data metrics with `use_datacite` on. Each target was assessed twice,
with all nine targets assessed once before any was repeated.

**F-UJI's research-software metrics.** Three things limited this run, and each
is recorded in `raw/`.

- Releases 4.0.1 and 3.5.0 answer any request for this metric set with a server
  error. Their code compares the metric version with the number 0.8, and for
  this set the version is the text "0.7_software". The same comparison is in
  the project's current source. Release 3.4.0 is the latest published image in
  which the set runs, and it was used unmodified.
- In 3.4.0, assessing a GitHub repository through the GitHub interface needs an
  access token. Without one the server stops at a code-search request, which
  GitHub refuses to anonymous callers. No token was configured, because that
  means placing a personal credential in the container and is Shawn's decision.
- Without the GitHub interface the metric set has almost nothing to read. Each
  Zenodo deposit and each article page earned 1 of 45 points, for having a
  persistent metadata record, and the repository address earned none.

So there is no usable F-UJI figure to set beside our code scores yet. A run
with a token would assess the one development repository in the registry, and
would still have nothing to say about code held in a deposit or a supplement.

**F-UJI on an article DOI.** Two papers have no deposit, so the article DOI was
the only identifier available. F-UJI is designed for data objects; a score for an
article DOI describes the article's registry metadata.

**F-UJI and unreachable landing pages.** The Archaeology Data Service landing page
answered F-UJI's request with HTTP 403 on both runs. F-UJI then assessed that
dataset from registry metadata alone and logged "Metadata checks probably
unreliable: landing page URL could not be determined". The warning is in the
debug log of `raw/fuji-dye-upstream-ads-run1.json`, and the score summary does not
carry it. The same response gives `resolved_url` as "not defined", where the other
eight objects have an address.

**DataCite service.** The dashboard reports per account. Narrowing its service to
one DOI with `query=doi:"<doi>"` is our use of it. The service and our
re-calculation agree on every property for all seven records except
`types.resourceType`, which the service counts as populated on the six Zenodo
records where its value is an empty string.

**GREI use cases.** The notebook reports, for a whole repository, the share of
records that carry each concept, and as shipped it selects records by funder. Its
own text says the results "measure completeness with respect to a known
recommendation" and "should not be construed as a measure of metadata quality"
(read from the notebook file on 2026-12-09). For
one record a concept is present or absent, and the share of concepts present is
our own construction. The three use cases have 23, 17, and 16 concepts in the
published key.

**This project's scores.** They are the human-adjudicated reference for the pilot
papers under instrument version 2.2, binary on 15 criteria, for data and for code
separately. They are not a fresh machine run.

**Scales differ.** F-UJI's percentage is weighted points out of 26. Ours is a
count of 15 binary criteria. The percentages are not on a common scale.

**One day, five papers.** Everything was fetched on 2026-12-09. Records and tools
change.

## Reproducing

```bash
# F-UJI server (from this folder)
docker build -t fuji-talk:4.0.1-playwright .
docker run -d --name fuji-talk -p 127.0.0.1:1071:1071 fuji-talk:4.0.1-playwright

python3 run-fuji.py            # about ten minutes; two runs per target
python3 datacite-measures.py   # nine requests to the public DataCite API
python3 dashboard-check.py     # nine requests to the DataCite completeness service
python3 build-tables.py        # writes side-by-side-tables.md

docker rm -f fuji-talk

# Research-software metrics need release 3.4.0 (see the method notes)
docker run -d --name fuji-talk-34 -p 127.0.0.1:1071:1071 \
    ghcr.io/pangaea-data-publisher/fuji:3.4.0
python3 run-fuji.py --metric-set software
python3 build-tables.py
docker rm -f fuji-talk-34
```

Each script also rebuilds its summary from `raw/` without any network request:
`run-fuji.py --summarise` (with `--metric-set software` for the second set),
`datacite-measures.py --offline`, and `dashboard-check.py --offline`.
