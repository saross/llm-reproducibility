# Notes for F-UJI's maintainers (draft, not sent)

**Status: draft for Shawn's review. Nothing here has been posted or sent.** These
are four things met while running F-UJI for the side-by-side on 2026-12-09. Since
the talk will describe them, Shawn may prefer to tell the maintainers first. The
evidence for each is in `raw/` beside this file.

## 1. The published 4.0.1 image exits at start-up

`ghcr.io/pangaea-data-publisher/fuji:4.0.1` (digest
`sha256:2108f2e2f52fed4cc0f58f22d47644c5d015c5c66f3886e2440e216c533e6a9a`) stops
with "Application startup failed" because the headless browser is not in the
image. The image tagged `latest` on the same day (created 2026-11-05) behaved the
same way. Adding the README's own step to the image fixes it:

```dockerfile
RUN python3 -m playwright install --with-deps chromium
```

## 2. The research-software metric set returns a server error in 4.0.1 and 3.5.0

Any request with `"metric_version": "metrics_v0.7_software"` returns HTTP 500
with `TypeError: '>=' not supported between instances of 'str' and 'float'`.

- 4.0.1: `fuji_server/helper/compatibility_helper.py`, line 22,
  `if self.metric_version >= 0.8:`. The same line is in the current source.
- 3.5.0: `fuji_server/harvester/metadata_harvester.py`, line 85,
  `if metric_version >= 0.8:`.

For this metric set the version is the text "0.7_software". Release 3.4.0 has no
such comparison and runs the set. Log excerpts: `raw/fuji-software-error-4-0-1.log`
and `raw/fuji-software-error-3-5-0.log`.

## 3. GitHub harvesting without a token ends in a server error

In 3.4.0, a request with `"use_github": true` and no token configured returns
HTTP 500. The harvester calls GitHub's code search
(`fuji_server/harvester/github_harvester.py`, line 120), which GitHub refuses to
anonymous callers with HTTP 401, and the exception is not caught. The README
describes a token as recommended for rate limits; in practice it is required.
Log excerpt: `raw/fuji-software-error-3-4-0-github.log`.

## 4. A score gives no sign that the landing page could not be read

For `https://doi.org/10.5284/1018290` the landing page answered HTTP 403 on both
runs. F-UJI assessed the dataset from registry metadata alone and logged "Metadata
checks probably unreliable: landing page URL could not be determined". The
summary score (53.85%) carries no flag, so a reader of the score cannot tell it
apart from a full assessment. A field in the summary saying whether the landing
page was reached would cover it. Evidence: `raw/fuji-dye-upstream-ads-run1.json`.
