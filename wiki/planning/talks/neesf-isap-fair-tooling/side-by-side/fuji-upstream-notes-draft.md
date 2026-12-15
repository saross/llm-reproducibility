# Issues for F-UJI's maintainers (draft, not posted)

**Status: draft for Shawn's review. Nothing here has been posted or sent.** Four
things met while running F-UJI for the side-by-side on 2026-12-09, rewritten on
2026-12-16 as four issues in the project's own templates. Each block below is the
exact text that would be posted to
<https://github.com/pangaea-data-publisher/fuji/issues>.

Checked on 2026-12-16, before this rewrite:

- The code behind all four is unchanged on F-UJI's `master` (last commit
  `88085ba4`, 2026-11-05). Release 4.0.1 is still the newest.
- A search of the project's issues and pull requests found none of the four
  already reported.
- The start-up failure was reproduced again from the published image. The other
  three rest on the saved responses and logs in `raw/`.
- Two corrections to the 2026-12-09 notes. The README does say in one place that
  the GitHub harvester relies on a token (line 241), while describing the token as
  optional in another (lines 138 to 139). And the response does carry one sign of
  an unread landing page, `"resolved_url": "not defined"`, outside the summary.

## Issue 1

Title: `[Bug]: Published Docker image 4.0.1 exits at start-up (Playwright browser missing)`

~~~~markdown
## Description
The published image `ghcr.io/pangaea-data-publisher/fuji:4.0.1` stops during
start-up because the Chromium browser that Playwright needs is not in the image.
The README lists `playwright install chromium` as an installation step, but the
Dockerfile does not run it.

## Expected Behavior
The container starts and serves the API.

## Actual Behavior
The container exits with code 3:

```
File "/usr/src/app/fuji_server/helper/browser_manager.py", line 24, in init_browser
  cls._browser = await cls._playwright.chromium.launch(headless=True)
playwright._impl._errors.Error: BrowserType.launch: Executable doesn't exist at
/root/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
ERROR:    Application startup failed. Exiting.
```

## Possible Fix
Adding this line to the image was enough for me:

```dockerfile
RUN python3 -m playwright install --with-deps chromium
```

## Steps to reproduce
1. `docker run --rm -p 1071:1071 ghcr.io/pangaea-data-publisher/fuji:4.0.1`

## Your Environment
- Docker on Linux (x86-64), image digest
  `sha256:2108f2e2f52fed4cc0f58f22d47644c5d015c5c66f3886e2440e216c533e6a9a`
- Python 3.13.15, fuji 4.0.1 (both from the image)
~~~~

## Issue 2

Title: `[Bug]: Research-software metrics (metrics_v0.7_software) return HTTP 500 in 3.5.0 and 4.0.1`

~~~~markdown
## Description
Requests with `"metric_version": "metrics_v0.7_software"` fail with an internal
server error. For this metric set `MetricHelper.get_metric_version()` returns the
string `"0.7_software"`, because the conversion to `float` fails, and the code then
compares that string with the number 0.8.

## Expected Behavior
The assessment runs, as it does in release 3.4.0.

## Actual Behavior
HTTP 500. In 4.0.1:

```
File "/usr/src/app/fuji_server/helper/compatibility_helper.py", line 22, in get_metric
  if self.metric_version >= 0.8:
TypeError: '>=' not supported between instances of 'str' and 'float'
```

In 3.5.0 the same error comes from `fuji_server/harvester/metadata_harvester.py`,
line 85.

## Possible Fix
Several evaluators on `master` make the same comparison, so it may be simplest to
have `get_metric_version()` return the numeric part of the version (0.7 here). I
have not tested this.

## Steps to reproduce
1. Start F-UJI 4.0.1 (with Chromium installed) or 3.5.0.
2. POST to `/fuji/api/v1/evaluate`:

```json
{
  "object_identifier": "https://doi.org/10.5281/zenodo.10782943",
  "metric_version": "metrics_v0.7_software",
  "use_datacite": true,
  "test_debug": true
}
```

## Your Environment
- Docker on Linux (x86-64), the published 3.5.0 image, and the published 4.0.1
  image with Chromium added
- fuji 3.5.0 and 4.0.1
~~~~

## Issue 3

Title: `[Bug]: use_github without a configured token returns HTTP 500`

~~~~markdown
## Description
With no GitHub token configured, a request with `"use_github": true` fails with an
internal server error. The harvester uses GitHub's code search, which refuses
anonymous requests, and the exception is not caught.

I saw this in 3.4.0, the latest release in which I could run the research-software
metrics. The code search call and the uncaught exception are also on `master`.

## Expected Behavior
The assessment continues without the code samples and logs a warning, or the
request is refused with a message saying that a token is needed.

## Actual Behavior
HTTP 500, with this in the server log:

```
File "/usr/src/app/fuji_server/harvester/github_harvester.py", line 120, in harvest
github.GithubException.GithubException: 401 {"message": "Requires authentication", ...}
```

## Possible Fix
Catch the exception around the code search. The README could also say that a token
is required: the "GitHub API" section describes it as recommended because of rate
limits, while a later section says the harvester relies on it.

## Steps to reproduce
1. Start F-UJI 3.4.0 with no token in `github.ini`.
2. POST to `/fuji/api/v1/evaluate`:

```json
{
  "object_identifier": "https://github.com/ercrema/diffusionCurve",
  "metric_version": "metrics_v0.7_software",
  "use_datacite": true,
  "use_github": true,
  "test_debug": true
}
```

## Your Environment
- Docker on Linux (x86-64), published image
- Python 3.11.10, fuji 3.4.0 (both from the image)
~~~~

## Issue 4

Title: `[Feature]: Say in the summary when the landing page could not be read`

~~~~markdown
## Detailed Description
When a landing page refuses F-UJI's request, the assessment carries on from
registry metadata and returns a score that looks like any other. It would help if
the `summary` said that the landing page was not read.

For example, the landing page for `https://doi.org/10.5284/1018290` answered HTTP
403 on both of my runs (4.0.1, metrics 0.8). The dataset scored 53.85%. The debug
log says "Metadata checks probably unreliable: landing page URL could not be
determined", and the response has `"resolved_url": "not defined"`, but nothing in
`summary` shows it.

## Context
I was comparing scores across several datasets. A low score caused by a blocked
request says something different from a low score caused by poor metadata, and
someone who sees only the summary cannot tell them apart.

## Possible Implementation
A field in `summary`, for example `landing_page_accessible: false`. The harvester
already records `isLandingPageAccessible`.
~~~~
