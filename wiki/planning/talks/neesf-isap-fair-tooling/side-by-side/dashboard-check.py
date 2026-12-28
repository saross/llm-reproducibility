#!/usr/bin/env python3
"""Query the service behind the DataCite Metadata Dashboard, per repository and per DOI.

Purpose
-------
Part of the side-by-side prepared for the NEESF-ISAP talk on FAIR (Findable,
Accessible, Interoperable, Reusable) assessment tooling. It is NOT part of the
registered open-science-compliance study.

The DataCite Metadata Dashboard (https://metadata.datacite.org) shows, for a
member, consortium, or repository account, the share of its DOIs in which each
metadata property is populated. Its figures come from a public completeness
service (https://api.datacite.org/completeness; source: github.com/datacite/
pekingese). The dashboard has no per-DOI view, but the service accepts a `query`
filter, so it can be narrowed to one DOI. This script does two things:

1. Repository level (the tool as designed): the populated share of every
   dashboard field for each repository account that holds one of our targets.
2. DOI level (the service narrowed to one record): which fields the service
   counts as populated for each target, compared field by field with this
   folder's own re-calculation (`datacite-measures.json`).

The comparison in (2) is a check on the re-calculation and shows where "populated"
as the service counts it differs from "carries information" as we count it.

Usage
-----
    python3 dashboard-check.py            # query the service, save raw responses, compare
    python3 dashboard-check.py --offline  # rebuild the comparison from saved responses

Network use: one GET per repository account and one per DataCite DOI in
`datacite-measures.json`, to the public DataCite completeness service, spaced one
second apart. No credentials are sent.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
SERVICE = "https://api.datacite.org/completeness"
USER_AGENT = "fair-side-by-side/1.0 (research script)"

# The service's index names for the dashboard fields (github.com/datacite/puli,
# `src/constants.ts`, read 2026-12-09), each paired with the REST API attribute
# path that `datacite-measures.py` uses for the same property.
_PERSON = ["", "name", "givenName", "familyName", "nameType", "nameIdentifiers",
           "nameIdentifiers.nameIdentifierScheme", "affiliation",
           "affiliation.affiliationIdentifier", "affiliation.affiliationIdentifierScheme"]
_RENAMES = {"related_identifiers": "relatedIdentifiers", "funding_references":
            "fundingReferences", "publisher_obj": "publisher", "rights_list": "rightsList",
            "publication_year": "publicationYear", "version_info": "version",
            "geo_locations": "geoLocations", "related_items": "relatedItems"}

SERVICE_FIELDS: list[str] = (
    [f"creators.{s}" if s else "creators" for s in _PERSON]
    + [f"contributors.{s}" if s else "contributors" for s in _PERSON]
    + ["contributors.contributorType",
       "related_identifiers", "related_identifiers.relationType",
       "related_identifiers.relatedIdentifierType", "related_identifiers.resourceTypeGeneral",
       "funding_references", "funding_references.funderName",
       "funding_references.funderIdentifier", "funding_references.funderIdentifierType",
       "funding_references.awardNumber", "funding_references.awardUri",
       "funding_references.awardTitle",
       "publisher_obj", "publisher_obj.publisherIdentifier",
       "publisher_obj.publisherIdentifierScheme",
       "types.resourceTypeGeneral", "types.resourceType",
       "subjects", "subjects.subjectScheme", "subjects.valueUri",
       "descriptions", "descriptions.descriptionType",
       "titles", "titles.titleType",
       "rights_list", "rights_list.rightsUri", "rights_list.rightsIdentifierScheme",
       "rights_list.rightsIdentifier",
       "dates", "dates.dateType", "dates.dateInformation",
       "publication_year", "identifiers", "language", "sizes", "formats", "version_info",
       "geo_locations", "related_items"]
)


def rest_name(service_field: str) -> str:
    """Translate a service index name into the REST attribute path used in our measures."""
    head, _, tail = service_field.partition(".")
    head = _RENAMES.get(head, head)
    return f"{head}.{tail}" if tail else head


def query_service(client_id: str, doi: str | None = None) -> bytes:
    """Fetch populated counts for every dashboard field, for one account or one DOI in it."""
    parameters = {"client_id": client_id, "present": ",".join(SERVICE_FIELDS)}
    if doi:
        parameters["query"] = f'doi:"{doi}"'
    url = f"{SERVICE}?{urllib.parse.urlencode(parameters)}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def load_or_fetch(path: Path, offline: bool, client_id: str, doi: str | None = None) -> dict:
    """Return a saved service response, fetching and saving it first unless offline."""
    if not offline:
        path.write_bytes(query_service(client_id, doi))
        time.sleep(1)
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    """Query the service per account and per DOI, then compare with our re-calculation."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--offline", action="store_true",
                        help="rebuild the comparison from saved responses; no network request")
    args = parser.parse_args()

    measures = json.loads((HERE / "datacite-measures.json").read_text(encoding="utf-8"))
    records = [entry for entry in measures["results"] if entry["datacite_record"]]
    high_impact = set()
    # The high-impact flags live in datacite-measures.py; recover them from its output shape.
    for entry in records:
        high_impact.update(entry["dashboard_fields"]["high_impact_absent"])
    RAW_DIR.mkdir(exist_ok=True)

    # 1. Repository level: the dashboard as designed.
    repositories: dict[str, Any] = {}
    for client_id in sorted({entry["client_id"] for entry in records}):
        raw = load_or_fetch(RAW_DIR / f"dashboard-repository-{client_id.replace('.', '-')}.json",
                            args.offline, client_id)
        fields = {row["field"]: row for row in raw["present"]}
        any_row = next(iter(fields.values()))
        repositories[client_id] = {
            "dois": any_row["count"] + any_row["absent_count"],
            "percent_populated": {rest_name(name): round(fields[name]["percent"], 2)
                                  for name in SERVICE_FIELDS if name in fields},
        }

    # 2. DOI level: the service narrowed to one record, against our re-calculation.
    per_doi = []
    for entry in records:
        raw = load_or_fetch(RAW_DIR / f"dashboard-doi-{entry['id']}.json", args.offline,
                            entry["client_id"], entry["doi"])
        fields = {row["field"]: row for row in raw["present"]}
        matched = {row["count"] + row["absent_count"] for row in fields.values()}
        service_present = {rest_name(name): fields[name]["count"] == 1
                           for name in SERVICE_FIELDS if name in fields}
        ours_absent = set(entry["dashboard_fields"]["absent"])
        ours_present = {name: name not in ours_absent for name in service_present}
        disagreements = sorted(name for name in service_present
                               if service_present[name] != ours_present[name])
        per_doi.append({
            "id": entry["id"],
            "doi": entry["doi"],
            "records_matched_by_query": sorted(matched),
            "service_populated": sum(service_present.values()),
            "fields": len(service_present),
            "our_recalculation_present": sum(ours_present.values()),
            "populated_for_service_but_empty_for_us": [
                name for name in disagreements if service_present[name]],
            "present_for_us_but_not_for_service": [
                name for name in disagreements if not service_present[name]],
            "service_absent": sorted(name for name, hit in service_present.items() if not hit),
        })

    summary = {
        "what": "Output of the public completeness service behind the DataCite Metadata "
                "Dashboard: per repository account (the dashboard's own unit) and narrowed "
                "to single DOIs, compared with this folder's re-calculation.",
        "service": SERVICE,
        "fields_queried": len(SERVICE_FIELDS),
        "repositories": repositories,
        "per_doi": per_doi,
    }
    (HERE / "dashboard-check.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for client_id, block in repositories.items():
        shares = block["percent_populated"]
        print(f"{client_id}: {block['dois']:,} DOIs | subjects {shares['subjects']}% | "
              f"descriptions {shares['descriptions']}% | rights {shares['rightsList']}% | "
              f"creator identifiers {shares['creators.nameIdentifiers']}% | "
              f"funding {shares['fundingReferences']}%")
    for row in per_doi:
        print(f"{row['id']:20} service {row['service_populated']}/{row['fields']} "
              f"ours {row['our_recalculation_present']}/{row['fields']} "
              f"matched={row['records_matched_by_query']} "
              f"service-only={row['populated_for_service_but_empty_for_us']} "
              f"ours-only={row['present_for_us_but_not_for_service']}")


if __name__ == "__main__":
    main()
