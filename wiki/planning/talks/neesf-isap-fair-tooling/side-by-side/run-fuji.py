#!/usr/bin/env python3
"""Run F-UJI on the objects listed in targets.json and summarise the results.

Purpose
-------
Part of the side-by-side prepared for the NEESF-ISAP talk on FAIR (Findable,
Accessible, Interoperable, Reusable) assessment tooling. It is NOT part of the
registered open-science-compliance study.

F-UJI (https://github.com/pangaea-data-publisher/fuji) is the FAIRsFAIR project's
automated assessment service. It takes the identifier of one object, harvests
metadata from the landing page and registries, and applies rule-based tests.
This script calls a locally running F-UJI server, saves every raw response, and
writes a compact summary.

Each target is assessed more than once (default: twice) so that repeatability
can be reported: an automated tool that harvests live web pages is not
guaranteed to return the same answer twice.

Two metric sets, two servers
----------------------------
`--metric-set data` (the default) uses F-UJI's data metrics, version 0.8, on
release 4.0.1. The published container image for 4.0.1
(`ghcr.io/pangaea-data-publisher/fuji:4.0.1`, digest sha256:2108f2e2...) exits at
start-up because the headless browser its README requires is not installed in
it. The server was therefore run from the derived image in this folder's
`Dockerfile`, which adds only that step:

    docker build -t fuji-talk:4.0.1-playwright .
    docker run -d --name fuji-talk -p 127.0.0.1:1071:1071 fuji-talk:4.0.1-playwright

`--metric-set software` uses F-UJI's research-software metrics
(`metrics_v0.7_software`, 17 metrics, marked "draft" by its authors). Releases
4.0.1 and 3.5.0 answer every request for this metric set with an internal server
error: their code compares the metric version with the number 0.8, and for this
set the version is the text "0.7_software" (`TypeError: '>=' not supported
between instances of 'str' and 'float'`). Release 3.4.0 is the latest published
image in which the set runs, so it was used unmodified:

    docker run -d --name fuji-talk-34 -p 127.0.0.1:1071:1071 \\
        ghcr.io/pangaea-data-publisher/fuji:3.4.0

In 3.4.0, assessing a GitHub repository through the GitHub interface
(`use_github`) needs a GitHub access token in the server's configuration. Without
one, the server stops with an internal error at a code-search request, which
GitHub refuses to anonymous callers (HTTP 401). No token was configured for the
talk's runs, so the failed attempt is recorded as a result and the same
repository is also assessed without the GitHub interface.

The credentials below are F-UJI's published defaults for a local server
(`fuji_server/config/users.py`); they protect nothing.

Usage
-----
    python3 run-fuji.py                        # data metrics, two runs per target
    python3 run-fuji.py --metric-set software  # research-software metrics
    python3 run-fuji.py --summarise            # rebuild a summary from saved raw responses

Network use: the script talks only to the local server. The server itself fetches
each object's landing page and queries public registries as part of its
assessment.
"""

from __future__ import annotations

import argparse
import base64
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
ENDPOINT = "http://127.0.0.1:1071/fuji/api/v1/evaluate"
DEFAULT_USER, DEFAULT_PASSWORD = "marvel", "wonderwoman"  # F-UJI's published local defaults
LETTERS = ("F", "A", "I", "R")

# Per metric set: the metric file F-UJI is asked for, the prefix of the raw response files,
# and the summary file written.
METRIC_SETS: dict[str, dict[str, str]] = {
    "data": {"metric_version": "metrics_v0.8", "prefix": "fuji",
             "summary": "fuji-summary.json"},
    "software": {"metric_version": "metrics_v0.7_software", "prefix": "fuji-software",
                 "summary": "fuji-software-summary.json"},
}


def select_targets(config: dict[str, Any], metric_set: str) -> list[dict[str, Any]]:
    """Return the targets a metric set applies to.

    The data metrics run on every entry of `targets`. The software metrics run on the
    entries flagged `"software": true` and on the `software_only_targets` (code
    repositories that are not deposits, so the data tooling never sees them).
    """
    if metric_set == "data":
        return list(config["targets"])
    flagged = [target for target in config["targets"] if target.get("software")]
    return flagged + list(config.get("software_only_targets", []))


def evaluate(identifier: str, metric_version: str, use_github: bool | None) -> tuple[int, bytes]:
    """Ask the local F-UJI server to assess one identifier.

    Returns the HTTP status and the raw response body. A server error is returned,
    not raised, because a failure to assess is itself a result worth saving.
    """
    body: dict[str, Any] = {
        "object_identifier": identifier,
        "test_debug": True,
        "use_datacite": True,
        "metric_version": metric_version,
    }
    if use_github is not None:
        body["use_github"] = use_github
    token = base64.b64encode(f"{DEFAULT_USER}:{DEFAULT_PASSWORD}".encode()).decode()
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
        # F-UJI chooses its output format from the Accept header and answers 400 without one.
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "Authorization": f"Basic {token}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def summarise_run(result: dict[str, Any]) -> dict[str, Any]:
    """Reduce one saved response to its scores per principle and per metric."""
    if "summary" not in result:
        # A saved failure: the server answered with an error instead of an assessment.
        return {"failed": True, "http_status": result.get("http_status"),
                "error": result.get("error_body")}
    summary = result["summary"]
    principles = [key for key in summary["score_total"] if key not in (*LETTERS, "FAIR")]
    return {
        "failed": False,
        "software_version": result.get("software_version"),
        "metric_version": result.get("metric_version"),
        "metric_specification": result.get("metric_specification"),
        "started": result.get("start_timestamp"),
        "resolved_url": result.get("resolved_url"),
        "fair_percent": summary["score_percent"]["FAIR"],
        "fair_earned": summary["score_earned"]["FAIR"],
        "fair_total": summary["score_total"]["FAIR"],
        "letter_percent": {k: summary["score_percent"][k] for k in LETTERS
                           if k in summary["score_percent"]},
        "principle_earned": {k: summary["score_earned"].get(k) for k in principles},
        "principle_total": {k: summary["score_total"].get(k) for k in principles},
        "metrics": [
            {
                "id": metric["metric_identifier"],
                "name": metric["metric_name"],
                "earned": metric["score"]["earned"],
                "total": metric["score"]["total"],
                "maturity": metric.get("maturity"),
                "status": metric.get("test_status"),
            }
            for metric in result["results"]
        ],
    }


def build_summary(targets: list[dict[str, Any]], metric_set: str) -> dict[str, Any]:
    """Read every saved raw response and assemble the per-target summary with repeatability."""
    settings = METRIC_SETS[metric_set]
    entries = []
    for target in targets:
        runs = []
        for raw_path in sorted(RAW_DIR.glob(f"{settings['prefix']}-{target['id']}-run*.json")):
            runs.append({"file": f"raw/{raw_path.name}",
                         **summarise_run(json.loads(raw_path.read_text(encoding="utf-8")))})
        if not runs:
            continue
        completed = [run for run in runs if not run["failed"]]
        # Repeatability: do all completed runs agree on every metric's earned score?
        per_metric = [tuple((m["id"], m["earned"]) for m in run["metrics"]) for run in completed]
        differing = sorted({
            metric_id
            for other in per_metric[1:]
            for (metric_id, earned), (_, first) in zip(other, per_metric[0])
            if earned != first
        })
        entries.append({
            **target,
            "runs": runs,
            "all_runs_failed": not completed,
            "repeatable": len(completed) > 1 and len(completed) == len(runs) and not differing,
            "metrics_differing_between_runs": differing,
        })
    return {
        "what": f"F-UJI assessments, {metric_set} metric set (see run-fuji.py docstring).",
        "metric_version_requested": settings["metric_version"],
        "targets": entries,
    }


def main() -> None:
    """Assess each target the requested number of times, then write the summary file."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--metric-set", choices=sorted(METRIC_SETS), default="data",
                        help="which F-UJI metric set to run (default: data)")
    parser.add_argument("--runs", type=int, default=2, help="assessments per target (default 2)")
    parser.add_argument("--summarise", action="store_true",
                        help="rebuild the summary from saved raw responses; no assessments")
    args = parser.parse_args()

    settings = METRIC_SETS[args.metric_set]
    config = json.loads((HERE / "targets.json").read_text(encoding="utf-8"))
    targets = select_targets(config, args.metric_set)
    RAW_DIR.mkdir(exist_ok=True)
    if not args.summarise:
        # Runs are interleaved (all targets once, then all again) so that the repeat of a
        # target is separated in time from its first assessment.
        for run in range(1, args.runs + 1):
            for target in targets:
                raw_path = RAW_DIR / f"{settings['prefix']}-{target['id']}-run{run}.json"
                started = time.monotonic()
                # Only the software metric set states the GitHub option; the data runs leave
                # it at the server's default, as they did when first made.
                use_github = (target.get("use_github", False)
                              if args.metric_set == "software" else None)
                status, raw = evaluate(target["identifier"], settings["metric_version"],
                                       use_github)
                elapsed = time.monotonic() - started
                if status != 200:
                    raw_path.write_text(json.dumps({
                        "http_status": status,
                        "error_body": raw.decode("utf-8", errors="replace"),
                        "request": {"object_identifier": target["identifier"],
                                    "metric_version": settings["metric_version"],
                                    "use_github": use_github},
                    }, indent=2) + "\n", encoding="utf-8")
                    print(f"run {run} {target['id']:26} HTTP {status} ({elapsed:.0f} s)",
                          flush=True)
                    continue
                raw_path.write_bytes(raw)
                percent = json.loads(raw)["summary"]["score_percent"]["FAIR"]
                print(f"run {run} {target['id']:26} {percent:6.2f}%  ({elapsed:.0f} s)",
                      flush=True)

    summary = build_summary(targets, args.metric_set)
    (HERE / settings["summary"]).write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for entry in summary["targets"]:
        scores = ", ".join("failed" if run["failed"] else f"{run['fair_percent']:.2f}%"
                           for run in entry["runs"])
        if entry["all_runs_failed"]:
            note = "no assessment returned"
        elif entry["repeatable"]:
            note = "repeatable"
        elif len(entry["runs"]) > 1:
            differing = ", ".join(entry["metrics_differing_between_runs"])
            note = "differs: " + (differing or "a run failed")
        else:
            note = "single run"
        print(f"{entry['id']:26} {scores}  [{note}]")


if __name__ == "__main__":
    main()
