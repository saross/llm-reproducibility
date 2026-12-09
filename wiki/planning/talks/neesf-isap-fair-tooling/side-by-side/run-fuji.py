#!/usr/bin/env python3
"""Run F-UJI on the objects listed in targets.json and summarise the results.

Purpose
-------
Part of the side-by-side prepared for the NEESF-ISAP talk on FAIR (Findable,
Accessible, Interoperable, Reusable) assessment tooling. It is NOT part of the
registered open-science-compliance study.

F-UJI (https://github.com/pangaea-data-publisher/fuji) is the FAIRsFAIR project's
automated assessment service. It takes the identifier of one deposited object,
harvests metadata from the landing page and registries, and applies rule-based
tests. This script calls a locally running F-UJI server, saves every raw
response, and writes a compact summary.

Each target is assessed more than once (default: twice) so that repeatability
can be reported: an automated tool that harvests live web pages is not
guaranteed to return the same answer twice.

Server used for the talk
------------------------
The published container image `ghcr.io/pangaea-data-publisher/fuji:4.0.1`
(digest sha256:2108f2e2...) exits at start-up because the headless browser its
README requires is not installed in the image. The server was therefore run from
a derived image that adds only the README's own step:

    FROM ghcr.io/pangaea-data-publisher/fuji@sha256:2108f2e2f52fed4cc0f58f22d47644c5\
d015c5c66f3886e2440e216c533e6a9a
    RUN python3 -m playwright install --with-deps chromium

    docker build -t fuji-talk:4.0.1-playwright .
    docker run -d --name fuji-talk -p 127.0.0.1:1071:1071 fuji-talk:4.0.1-playwright

The credentials below are F-UJI's published defaults for a local server
(`fuji_server/config/users.py`); they protect nothing.

Usage
-----
    python3 run-fuji.py                 # assess every target, two runs each
    python3 run-fuji.py --runs 1        # one run each
    python3 run-fuji.py --summarise     # rebuild the summary from saved raw responses

Network use: the script talks only to the local server. The server itself fetches
each object's landing page and queries public registries (DataCite, re3data, and
others) as part of its assessment.
"""

from __future__ import annotations

import argparse
import base64
import json
import time
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
ENDPOINT = "http://127.0.0.1:1071/fuji/api/v1/evaluate"
DEFAULT_USER, DEFAULT_PASSWORD = "marvel", "wonderwoman"  # F-UJI's published local defaults
METRIC_VERSION = "metrics_v0.8"
PRINCIPLES = ["F1", "F2", "F3", "F4", "A1", "A1.1", "A1.2", "I1", "I2", "I3", "R1", "R1.1",
              "R1.2", "R1.3"]


def evaluate(identifier: str) -> bytes:
    """Ask the local F-UJI server to assess one identifier and return the raw response."""
    body = json.dumps({
        "object_identifier": identifier,
        "test_debug": True,
        "use_datacite": True,
        "metric_version": METRIC_VERSION,
    }).encode("utf-8")
    token = base64.b64encode(f"{DEFAULT_USER}:{DEFAULT_PASSWORD}".encode()).decode()
    request = urllib.request.Request(
        ENDPOINT, data=body, method="POST",
        # F-UJI chooses its output format from the Accept header and answers 400 without one.
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "Authorization": f"Basic {token}"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return response.read()


def summarise_run(result: dict[str, Any]) -> dict[str, Any]:
    """Reduce one F-UJI response to its scores per principle and per metric."""
    summary = result["summary"]
    return {
        "software_version": result.get("software_version"),
        "metric_version": result.get("metric_version"),
        "metric_specification": result.get("metric_specification"),
        "started": result.get("start_timestamp"),
        "resolved_url": result.get("resolved_url"),
        "fair_percent": summary["score_percent"]["FAIR"],
        "fair_earned": summary["score_earned"]["FAIR"],
        "fair_total": summary["score_total"]["FAIR"],
        "letter_percent": {k: summary["score_percent"][k] for k in ("F", "A", "I", "R")},
        "principle_earned": {k: summary["score_earned"].get(k) for k in PRINCIPLES},
        "principle_total": {k: summary["score_total"].get(k) for k in PRINCIPLES},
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


def build_summary(targets: list[dict[str, str]]) -> dict[str, Any]:
    """Read every saved raw response and assemble the per-target summary with repeatability."""
    entries = []
    for target in targets:
        runs = []
        for raw_path in sorted(RAW_DIR.glob(f"fuji-{target['id']}-run*.json")):
            runs.append({"file": f"raw/{raw_path.name}",
                         **summarise_run(json.loads(raw_path.read_text(encoding="utf-8")))})
        if not runs:
            continue
        # Repeatability: do all runs agree on every metric's earned score?
        per_metric = [tuple((m["id"], m["earned"]) for m in run["metrics"]) for run in runs]
        differing = sorted({
            metric_id
            for other in per_metric[1:]
            for (metric_id, earned), (_, first) in zip(other, per_metric[0])
            if earned != first
        })
        entries.append({
            **target,
            "runs": runs,
            "repeatable": len(runs) > 1 and not differing,
            "metrics_differing_between_runs": differing,
        })
    return {
        "what": "F-UJI assessments of the objects in targets.json (see run-fuji.py docstring).",
        "metric_version_requested": METRIC_VERSION,
        "targets": entries,
    }


def main() -> None:
    """Assess each target the requested number of times, then write fuji-summary.json."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--runs", type=int, default=2, help="assessments per target (default 2)")
    parser.add_argument("--summarise", action="store_true",
                        help="rebuild the summary from saved raw responses; no assessments")
    args = parser.parse_args()

    targets = json.loads((HERE / "targets.json").read_text(encoding="utf-8"))["targets"]
    RAW_DIR.mkdir(exist_ok=True)
    if not args.summarise:
        # Runs are interleaved (all targets once, then all again) so that the repeat of a
        # target is separated in time from its first assessment.
        for run in range(1, args.runs + 1):
            for target in targets:
                raw_path = RAW_DIR / f"fuji-{target['id']}-run{run}.json"
                started = time.monotonic()
                try:
                    raw = evaluate(target["identifier"])
                except Exception as error:  # noqa: BLE001 - record any failure and carry on
                    print(f"run {run} {target['id']:20} FAILED: {error}", flush=True)
                    continue
                raw_path.write_bytes(raw)
                percent = json.loads(raw)["summary"]["score_percent"]["FAIR"]
                print(f"run {run} {target['id']:20} {percent:6.2f}%  "
                      f"({time.monotonic() - started:.0f} s)", flush=True)

    summary = build_summary(targets)
    (HERE / "fuji-summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for entry in summary["targets"]:
        scores = ", ".join(f"{run['fair_percent']:.2f}%" for run in entry["runs"])
        note = "repeatable" if entry["repeatable"] else (
            "differs: " + ", ".join(entry["metrics_differing_between_runs"])
            if len(entry["runs"]) > 1 else "single run")
        print(f"{entry['id']:20} {scores}  [{note}]")


if __name__ == "__main__":
    main()
