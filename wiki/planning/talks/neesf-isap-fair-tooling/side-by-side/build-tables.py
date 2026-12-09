#!/usr/bin/env python3
"""Assemble the side-by-side tables from the three tools' outputs and the study's reference.

Purpose
-------
Part of the side-by-side prepared for the NEESF-ISAP talk on FAIR (Findable,
Accessible, Interoperable, Reusable) assessment tooling. It is NOT part of the
registered open-science-compliance study.

Every number in `side-by-side-tables.md` is written by this script from files, so
that no figure in the talk is typed by hand:

* `fuji-summary.json`       F-UJI assessments, data metrics (run-fuji.py)
* `fuji-software-summary.json`  F-UJI assessments, research-software metrics
* `dashboard-check.json`    DataCite completeness service output (dashboard-check.py)
* `datacite-measures.json`  our re-calculation of the GREI use cases (datacite-measures.py)
* the study's adjudicated pilot reference scores, read from
  `studies/open-science-compliance/outputs/validation/e8-v2-rederivation/reference/`

Usage
-----
    python3 build-tables.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
REFERENCE = (REPO / "studies/open-science-compliance/outputs/validation/e8-v2-rederivation"
             / "reference")
PAPERS = ["crema-et-al-2024", "herskind-riede-2024", "marwick-2025", "dye-et-al-2023",
          "key-et-al-2024"]
# The object each paper offers a record-side tool: the scored deposit where one exists,
# otherwise the article DOI (there is nothing else to point the tool at).
HEADLINE_TARGET = {"crema-et-al-2024": "crema-v1-0-0", "herskind-riede-2024": "herskind-v2",
                   "marwick-2025": "marwick-v1-3", "dye-et-al-2023": "dye-article",
                   "key-et-al-2024": "key-article"}
VERSION_PAIRS = [("crema-et-al-2024", "crema-concept", "crema-v1-0-0"),
                 ("herskind-riede-2024", "herskind-v1-cited", "herskind-v2"),
                 ("marwick-2025", "marwick-concept", "marwick-v1-3")]
HIGH_IMPACT = ["creators.nameIdentifiers", "creators.affiliation.affiliationIdentifier",
               "contributors.nameIdentifiers", "contributors.affiliation.affiliationIdentifier",
               "relatedIdentifiers", "fundingReferences", "fundingReferences.funderIdentifier",
               "publisher.publisherIdentifier", "descriptions", "rightsList", "dates"]
OUR_PRINCIPLES = ["F1", "F2", "F3", "F4", "A1", "A1.1", "A1.2", "A2", "I1", "I2", "I3", "R1",
                  "R1.1", "R1.2", "R1.3"]
CONTEXT_FIELDS = [("subjects", "Subject keywords"), ("descriptions", "Description"),
                  ("rightsList", "Rights or licence"), ("relatedIdentifiers", "Related "
                  "identifiers"), ("creators.nameIdentifiers", "Creator identifiers"),
                  ("creators.affiliation.affiliationIdentifier", "Affiliation identifiers"),
                  ("fundingReferences", "Funding references"),
                  ("publisher.publisherIdentifier", "Publisher identifier")]


def load(name: str) -> dict[str, Any]:
    """Read one JSON file from this folder."""
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def principle_label(key: str) -> str:
    """Turn a reference key such as 'A1_1_open_free_protocol' into 'A1.1'."""
    parts = key.split("_")
    return parts[0] + (f".{parts[1]}" if len(parts) > 1 and parts[1].isdigit() else "")


def reference_scores(slug: str) -> dict[str, dict[str, int]]:
    """Return the adjudicated reference's binary scores per artefact type and sub-principle."""
    assessment = json.loads((REFERENCE / f"{slug}.json").read_text(encoding="utf-8"))[
        "fair_assessment"]
    scores: dict[str, dict[str, int]] = {}
    for artefact in ("data_fair", "code_fair"):
        items: dict[str, int] = {}
        for group in ("findable", "accessible", "interoperable", "reusable"):
            for key, value in assessment[artefact][group].items():
                if isinstance(value, dict):
                    items[principle_label(key)] = int(value["present"])
        scores[artefact] = items
    return scores


def fuji_cell(entry: dict[str, Any] | None) -> str:
    """Format a target's F-UJI overall score across its runs."""
    if entry is None:
        return "not run"
    percents = sorted({run["fair_percent"] for run in entry["runs"]})
    earned = entry["runs"][0]
    text = " / ".join(f"{p:.1f}%" for p in percents)
    if len(percents) == 1:
        text += f" ({earned['fair_earned']:g} of {earned['fair_total']:g})"
    return text


def main() -> None:
    """Write side-by-side-tables.md from the saved tool outputs."""
    fuji = {entry["id"]: entry for entry in load("fuji-summary.json")["targets"]}
    dashboard = load("dashboard-check.json")
    service = {row["id"]: row for row in dashboard["per_doi"]}
    measures = {row["id"]: row for row in load("datacite-measures.json")["results"]}
    targets = {t["id"]: t for t in load("targets.json")["targets"]}
    lines: list[str] = [
        "# Side-by-side tables (generated)",
        "",
        "Written by `build-tables.py` from the saved tool outputs in this folder. Do not edit",
        "by hand; re-run the script. Method and caveats are in `README.md`.",
        "",
    ]

    def service_cells(target_id: str) -> tuple[str, str]:
        """Return the DataCite service's populated count and its high-impact count."""
        row = service.get(target_id)
        if row is None:
            return "no DataCite record", "n/a"
        absent = set(row["service_absent"])
        high = sum(name not in absent for name in HIGH_IMPACT)
        return f"{row['service_populated']} of {row['fields']}", f"{high} of {len(HIGH_IMPACT)}"

    def grei_cell(target_id: str) -> str:
        """Return our re-calculated GREI use-case shares for one record."""
        row = measures.get(target_id)
        if row is None or not row["datacite_record"]:
            return "no DataCite record"
        cases = row["grei_v2_use_cases"]
        return ", ".join(f"{name} {cases[name]['present']}/{cases[name]['listed']}"
                         for name in ("text", "identifiers", "connections"))

    # --- Table 1: headline ---------------------------------------------------------------
    lines += ["## Table 1. One row per pilot paper", "",
              "| Paper | Object given to the record-side tools | F-UJI | DataCite service: "
              "fields populated (high-impact) | GREI use cases, our re-calculation | "
              "Ours: data | Ours: code |",
              "|---|---|---|---|---|---|---|"]
    for slug in PAPERS:
        target_id = HEADLINE_TARGET[slug]
        ours = reference_scores(slug)
        populated, high = service_cells(target_id)
        datacite_cell = populated if high == "n/a" else f"{populated} ({high})"
        lines.append(
            f"| {slug} | {targets[target_id]['kind']} | {fuji_cell(fuji.get(target_id))} | "
            f"{datacite_cell} | {grei_cell(target_id)} | "
            f"{sum(ours['data_fair'].values())} of 15 | {sum(ours['code_fair'].values())} of 15 |")
    lines.append("")

    # --- Table 2: which version? ---------------------------------------------------------
    lines += ["## Table 2. The identifier the paper cites against the version we score", "",
              "| Paper | Identifier | F-UJI | DataCite service: fields populated | "
              "GREI total, our re-calculation | Description length (characters) |",
              "|---|---|---|---|---|---|"]
    for slug, cited, scored in VERSION_PAIRS:
        for label, target_id in (("as cited", cited), ("scored version", scored)):
            row = measures[target_id]
            total = row["grei_v2_total"]
            lines.append(
                f"| {slug} | {row['doi']} ({label}; record version "
                f"{row['version'] or 'not stated'}) | {fuji_cell(fuji.get(target_id))} | "
                f"{service_cells(target_id)[0]} | {total['present']} of {total['listed']} | "
                f"{row['facts']['description_characters']} |")
    lines.append("")

    # --- Table 3: per-principle crosswalk --------------------------------------------------
    lines += ["## Table 3. Principle by principle, for the three deposits", "",
              "F-UJI's figure is points earned of points available on its tests for that "
              "principle (first run). Ours is the adjudicated reference, binary, for data "
              "then code. F-UJI has no test for A2.", ""]
    header = "| Principle |"
    rule = "|---|"
    for slug, _, scored in VERSION_PAIRS:
        header += f" {slug}: F-UJI | ours (data, code) |"
        rule += "---|---|"
    lines += [header, rule]
    for principle in OUR_PRINCIPLES:
        row_text = f"| {principle} |"
        for slug, _, scored in VERSION_PAIRS:
            ours = reference_scores(slug)
            run = fuji[scored]["runs"][0] if scored in fuji else None
            if run is None or run["principle_total"].get(principle) is None:
                fuji_text = "no test"
            else:
                fuji_text = (f"{run['principle_earned'][principle]:g} of "
                             f"{run['principle_total'][principle]:g}")
            row_text += (f" {fuji_text} | {ours['data_fair'][principle]}, "
                         f"{ours['code_fair'][principle]} |")
        lines.append(row_text)
    lines.append("")

    # --- Table 4: F-UJI repeatability -----------------------------------------------------
    lines += ["## Table 4. F-UJI on every target, each run", "",
              "| Target | Identifier | Runs (overall score) | Same on every metric? | "
              "Metrics that differed |", "|---|---|---|---|---|"]
    for target_id, target in targets.items():
        entry = fuji.get(target_id)
        if entry is None:
            lines.append(f"| {target_id} | {target['identifier']} | not run | n/a | n/a |")
            continue
        runs = ", ".join(f"{run['fair_percent']:.2f}%" for run in entry["runs"])
        differing = ", ".join(entry["metrics_differing_between_runs"]) or "none"
        lines.append(f"| {target_id} | {target['identifier']} | {runs} | "
                     f"{'yes' if entry['repeatable'] else 'no'} | {differing} |")
    lines.append("")

    # --- Table 5: research-software metrics ------------------------------------------------
    software_path = HERE / "fuji-software-summary.json"
    if software_path.exists():
        software = load("fuji-software-summary.json")["targets"]
        lines += ["## Table 5. F-UJI's research-software metrics beside our code scores", "",
                  "F-UJI release 3.4.0, metric set `metrics_v0.7_software` (45 points), two runs "
                  "per target, no GitHub access token configured. Releases 4.0.1 and 3.5.0 "
                  "return a server error for this metric set. Our code score is the adjudicated "
                  "reference, of 15.", "",
                  "| Paper | Object given to F-UJI | F-UJI research-software metrics | "
                  "Metrics with any points | Ours: code |", "|---|---|---|---|---|"]
        for entry in software:
            completed = [run for run in entry["runs"] if not run["failed"]]
            if completed:
                run = completed[0]
                percents = sorted({r["fair_percent"] for r in completed})
                score = (f"{run['fair_earned']:g} of {run['fair_total']:g} ("
                         + " / ".join(f"{p:.1f}%" for p in percents) + ")")
                earned = ", ".join(f"{m['id']} ({m['earned']:g} of {m['total']:g})"
                                   for m in run["metrics"] if m["earned"]) or "none"
            else:
                statuses = sorted({str(r["http_status"]) for r in entry["runs"]})
                score = "no assessment: server error (HTTP " + ", ".join(statuses) + ")"
                earned = "n/a"
            if entry["id"] in HEADLINE_TARGET.values():
                ours = f"{sum(reference_scores(entry['paper'])['code_fair'].values())} of 15"
            else:
                ours = "n/a (we score the deposit)"
            lines.append(f"| {entry['paper']} | {entry['kind']} | {score} | {earned} | {ours} |")
        lines.append("")

    # --- Table 6: repository-level context ------------------------------------------------
    lines += ["## Table 6. The dashboard's own unit: whole repositories", "",
              "Share of each repository account's DOIs in which the property is populated, "
              "from the DataCite completeness service.", ""]
    accounts = list(dashboard["repositories"].items())
    lines += ["| Property | " + " | ".join(
        f"{client} ({block['dois']:,} DOIs)" for client, block in accounts) + " |",
        "|---|" + "---|" * len(accounts)]
    for field, label in CONTEXT_FIELDS:
        lines.append(f"| {label} | " + " | ".join(
            f"{block['percent_populated'][field]:.2f}%" for _, block in accounts) + " |")
    lines.append("")

    (HERE / "side-by-side-tables.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
