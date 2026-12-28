#!/usr/bin/env python3
"""Apply two record-side completeness measures to individual DataCite records.

Purpose
-------
Part of the side-by-side prepared for the NEESF-ISAP talk on FAIR (Findable,
Accessible, Interoperable, Reusable) assessment tooling. It is NOT part of the
registered open-science-compliance study.

Two of the tools discussed at that session report at the level of a whole
repository account, not a single record:

* the DataCite Metadata Dashboard (https://metadata.datacite.org), which reports
  the share of an account's DOIs in which each metadata property is populated;
* the Metadata Game Changers and GREI (Generalist Repository Ecosystem
  Initiative) completeness notebook, which reports the share of a repository's
  records that carry each "concept" in three use cases (Text, Identifiers,
  Connections).

Neither can be pointed at one DOI as shipped. This script therefore REPLICATES
their published field lists on single records: for one record a property is
either present (non-empty) or absent, and a score is the share of listed
properties present. The figures are this script's, not either tool's output.

Field lists
-----------
* Dashboard: the `present` field list in the dashboard's front-end source
  (github.com/datacite/puli, `src/constants.ts`), read 2026-12-09, including its
  `isHighImpact` flags. Names are mapped from the dashboard's index names
  (snake_case) to the REST API's attribute names (camelCase).
* GREI V2 use cases: the concept-to-path key "GREI V2 Use Cases for DataCite -
  Radar Plot Keys" (Zenodo record 17316627), read 2026-12-09.

Usage
-----
    python3 datacite-measures.py            # fetch, save raw records, write the summary
    python3 datacite-measures.py --offline  # recompute from the saved raw records

Network use: one GET per DataCite DOI in `targets.json` to the public DataCite
REST API (api.datacite.org), spaced one second apart. No credentials are sent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
API = "https://api.datacite.org/dois/{doi}?affiliation=true&publisher=true"
USER_AGENT = "fair-side-by-side/1.0 (research script)"

# DataCite's "unknown information" codes. A mandatory property filled with one of
# these is schema-valid but says nothing, so it is counted as absent here.
NULL_CODES = {":unac", ":unal", ":unap", ":unas", ":unav", ":unkn", ":none", ":null", ":tba",
              ":etal"}

# --- Dashboard field list -------------------------------------------------------------------
# (label, path, high_impact). A path is a dot-separated walk through the record's attributes;
# lists are traversed, and the property is present if any reached value is non-empty.
_PERSON_FIELDS = [
    ("", False),
    ("name", False),
    ("givenName", False),
    ("familyName", False),
    ("nameType", False),
    ("nameIdentifiers", True),
    ("nameIdentifiers.nameIdentifierScheme", False),
    ("affiliation", False),
    ("affiliation.affiliationIdentifier", True),
    ("affiliation.affiliationIdentifierScheme", False),
]


def _person(prefix: str) -> list[tuple[str, str, bool]]:
    """Expand the shared creator/contributor sub-property list for one prefix."""
    rows = []
    for suffix, high in _PERSON_FIELDS:
        path = f"{prefix}.{suffix}" if suffix else prefix
        rows.append((path, path, high))
    return rows


DASHBOARD_FIELDS: list[tuple[str, str, bool]] = (
    _person("creators")
    + _person("contributors")
    + [
        ("contributors.contributorType", "contributors.contributorType", False),
        ("relatedIdentifiers", "relatedIdentifiers", True),
        ("relatedIdentifiers.relationType", "relatedIdentifiers.relationType", False),
        ("relatedIdentifiers.relatedIdentifierType", "relatedIdentifiers.relatedIdentifierType",
         False),
        ("relatedIdentifiers.resourceTypeGeneral", "relatedIdentifiers.resourceTypeGeneral",
         False),
        ("fundingReferences", "fundingReferences", True),
        ("fundingReferences.funderName", "fundingReferences.funderName", False),
        ("fundingReferences.funderIdentifier", "fundingReferences.funderIdentifier", True),
        ("fundingReferences.funderIdentifierType", "fundingReferences.funderIdentifierType",
         False),
        ("fundingReferences.awardNumber", "fundingReferences.awardNumber", False),
        ("fundingReferences.awardUri", "fundingReferences.awardUri", False),
        ("fundingReferences.awardTitle", "fundingReferences.awardTitle", False),
        ("publisher", "publisher", False),
        ("publisher.publisherIdentifier", "publisher.publisherIdentifier", True),
        ("publisher.publisherIdentifierScheme", "publisher.publisherIdentifierScheme", False),
        ("types.resourceTypeGeneral", "types.resourceTypeGeneral", False),
        ("types.resourceType", "types.resourceType", False),
        ("subjects", "subjects", False),
        ("subjects.subjectScheme", "subjects.subjectScheme", False),
        ("subjects.valueUri", "subjects.valueUri", False),
        ("descriptions", "descriptions", True),
        ("descriptions.descriptionType", "descriptions.descriptionType", False),
        ("titles", "titles", False),
        ("titles.titleType", "titles.titleType", False),
        ("rightsList", "rightsList", True),
        ("rightsList.rightsUri", "rightsList.rightsUri", False),
        ("rightsList.rightsIdentifierScheme", "rightsList.rightsIdentifierScheme", False),
        ("rightsList.rightsIdentifier", "rightsList.rightsIdentifier", False),
        ("dates", "dates", True),
        ("dates.dateType", "dates.dateType", False),
        ("dates.dateInformation", "dates.dateInformation", False),
        ("publicationYear", "publicationYear", False),
        ("identifiers", "identifiers", False),
        ("language", "language", False),
        ("sizes", "sizes", False),
        ("formats", "formats", False),
        ("version", "version", False),
        ("geoLocations", "geoLocations", False),
        ("relatedItems", "relatedItems", False),
    ]
)

# --- GREI V2 use cases ----------------------------------------------------------------------
# Each concept lists one or more alternative paths; the concept is present if any is non-empty.
# A path ending in "[key=value].field" selects list items whose `key` equals `value`.
_RELATION_TYPES = [
    "IsCitedBy", "Cites", "IsSupplementTo", "IsSupplementedBy", "IsPartOf", "HasPart",
    "IsNewVersionOf", "IsPreviousVersionOf", "HasVersion", "IsVersionOf", "IsIdenticalTo",
    "IsCollectedBy",
]

GREI_USE_CASES: dict[str, list[tuple[str, list[str]]]] = {
    "text": [
        ("DOI", ["doi"]),
        ("Identifier", ["identifiers.identifier"]),
        ("Title", ["titles.title"]),
        ("Publisher name", ["publisher.name", "publisher"]),
        ("Publication year", ["publicationYear"]),
        ("Abstract", ["descriptions[descriptionType=Abstract].description"]),
        ("Description type", ["descriptions.descriptionType"]),
        ("Creator name", ["creators.name"]),
        ("Creator given name", ["creators.givenName"]),
        ("Creator family name", ["creators.familyName"]),
        ("Creator name type", ["creators.nameType"]),
        ("Creator affiliation", ["creators.affiliation"]),
        ("Creator affiliation name", ["creators.affiliation.name"]),
        ("Subject", ["subjects.subject"]),
        ("Subject scheme", ["subjects.subjectScheme"]),
        ("Date issued", ["dates[dateType=Issued].date"]),
        ("Date type", ["dates.dateType"]),
        ("Resource type", ["types.resourceType"]),
        ("Resource type general", ["types.resourceTypeGeneral"]),
        ("Version", ["version"]),
        ("Rights", ["rightsList.rights"]),
        ("Funder name", ["fundingReferences.funderName"]),
        ("Award title", ["fundingReferences.awardTitle"]),
    ],
    "identifiers": [
        ("Creator identifier", ["creators.nameIdentifiers.nameIdentifier"]),
        ("Creator identifier scheme", ["creators.nameIdentifiers.nameIdentifierScheme"]),
        ("Creator identifier scheme URI", ["creators.nameIdentifiers.schemeUri",
                                           "creators.nameIdentifiers.schemeURI"]),
        ("Affiliation identifier", ["creators.affiliation.affiliationIdentifier",
                                    "creators.affiliationIdentifier"]),
        ("Affiliation identifier scheme", ["creators.affiliation.affiliationIdentifierScheme",
                                           "creators.affiliationIdentifierScheme"]),
        ("Affiliation scheme URI", ["creators.affiliation.schemeUri",
                                    "creators.affiliation.schemeURI", "creators.schemeUri",
                                    "creators.schemeURI"]),
        ("Subject scheme URI", ["subjects.schemeUri", "subjects.schemeURI"]),
        ("Subject value URI", ["subjects.valueUri", "subjects.valueURI"]),
        ("Rights URI", ["rightsList.rightsUri"]),
        ("Rights identifier", ["rightsList.rightsIdentifier"]),
        ("Rights identifier scheme", ["rightsList.rightsIdentifierScheme"]),
        ("Rights scheme URI", ["rightsList.schemeUri", "rightsList.schemeURI"]),
        ("Funder identifier", ["fundingReferences.funderIdentifier"]),
        ("Funder identifier type", ["fundingReferences.funderIdentifierType"]),
        ("Funder scheme URI", ["fundingReferences.schemeUri", "fundingReferences.schemeURI"]),
        ("Award number", ["fundingReferences.awardNumber"]),
        ("Award URI", ["fundingReferences.awardUri", "fundingReferences.awardURI"]),
    ],
    "connections": [
        ("Related identifier", ["relatedIdentifiers.relatedIdentifier"]),
        ("Related identifier type", ["relatedIdentifiers.relatedIdentifierType"]),
        ("Relation type", ["relatedIdentifiers.relationType"]),
        ("Related resource type", ["relatedIdentifiers.resourceTypeGeneral"]),
    ]
    + [(f"Relation: {r}", [f"relatedIdentifiers[relationType={r}].relatedIdentifier"])
       for r in _RELATION_TYPES],
}


def _non_empty(value: Any) -> bool:
    """Return True if a value carries information (not empty and not a DataCite null code)."""
    if value is None:
        return False
    if isinstance(value, str):
        text = value.strip()
        return bool(text) and text.lower() not in NULL_CODES
    if isinstance(value, (list, tuple)):
        return any(_non_empty(item) for item in value)
    if isinstance(value, dict):
        return any(_non_empty(item) for item in value.values())
    return True


def _walk(node: Any, steps: list[str]) -> list[Any]:
    """Collect every value reached by following `steps` from `node`, traversing lists."""
    if not steps:
        return [node]
    if isinstance(node, list):
        found: list[Any] = []
        for item in node:
            found.extend(_walk(item, steps))
        return found
    if not isinstance(node, dict):
        return []
    step, rest = steps[0], steps[1:]
    if "[" in step:
        # Filtered step, e.g. "descriptions[descriptionType=Abstract]".
        key, condition = step[:-1].split("[", 1)
        field, wanted = condition.split("=", 1)
        items = node.get(key) or []
        if isinstance(items, dict):
            items = [items]
        matching = [item for item in items
                    if isinstance(item, dict) and str(item.get(field, "")) == wanted]
        return _walk(matching, rest)
    if step not in node:
        return []
    return _walk(node[step], rest)


def present(attributes: dict[str, Any], path: str) -> bool:
    """Report whether a dotted path reaches at least one informative value in a record."""
    return any(_non_empty(value) for value in _walk(attributes, path.split(".")))


def fetch(doi: str) -> bytes:
    """Fetch one DOI's record from the public DataCite REST API and return the raw bytes."""
    request = urllib.request.Request(
        API.format(doi=doi),
        headers={"Accept": "application/vnd.api+json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def measure(record: dict[str, Any]) -> dict[str, Any]:
    """Compute both replicated measures, and a few plain facts, for one DataCite record."""
    attributes = record["data"]["attributes"]
    dashboard = {label: present(attributes, path) for label, path, _ in DASHBOARD_FIELDS}
    high_impact = [label for label, _, high in DASHBOARD_FIELDS if high]
    grei: dict[str, Any] = {}
    for use_case, concepts in GREI_USE_CASES.items():
        hits = {name: any(present(attributes, path) for path in paths)
                for name, paths in concepts}
        grei[use_case] = {
            "present": sum(hits.values()),
            "listed": len(hits),
            "share": round(sum(hits.values()) / len(hits), 3),
            "absent_concepts": [name for name, hit in hits.items() if not hit],
        }
    grei_present = sum(block["present"] for block in grei.values())
    grei_listed = sum(block["listed"] for block in grei.values())
    descriptions = attributes.get("descriptions") or []
    description_text = " ".join(str(item.get("description") or "") for item in descriptions)
    return {
        "doi": attributes.get("doi"),
        "client_id": record["data"].get("relationships", {}).get("client", {})
        .get("data", {}).get("id"),
        "title": (attributes.get("titles") or [{}])[0].get("title"),
        "version": attributes.get("version"),
        "publication_year": attributes.get("publicationYear"),
        "registered": attributes.get("registered"),
        "updated": attributes.get("updated"),
        "schema_version": attributes.get("schemaVersion"),
        "facts": {
            "creators": len(attributes.get("creators") or []),
            "subjects": [item.get("subject") for item in attributes.get("subjects") or []],
            "description_characters": len(description_text.strip()),
            "rights": [item.get("rightsIdentifier") or item.get("rights")
                       for item in attributes.get("rightsList") or []],
            "related_identifiers": len(attributes.get("relatedIdentifiers") or []),
            "relation_types": sorted({str(item.get("relationType"))
                                      for item in attributes.get("relatedIdentifiers") or []}),
            "funding_references": len(attributes.get("fundingReferences") or []),
        },
        "dashboard_fields": {
            "present": sum(dashboard.values()),
            "listed": len(dashboard),
            "share": round(sum(dashboard.values()) / len(dashboard), 3),
            "high_impact_present": sum(dashboard[label] for label in high_impact),
            "high_impact_listed": len(high_impact),
            "high_impact_absent": [label for label in high_impact if not dashboard[label]],
            "absent": [label for label, hit in dashboard.items() if not hit],
        },
        "grei_v2_use_cases": grei,
        "grei_v2_total": {
            "present": grei_present,
            "listed": grei_listed,
            "share": round(grei_present / grei_listed, 3),
        },
    }


def main() -> None:
    """Fetch (or reload) each DataCite record named in targets.json and write the summary."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--offline", action="store_true",
                        help="recompute from saved raw records without any network request")
    args = parser.parse_args()

    targets = json.loads((HERE / "targets.json").read_text(encoding="utf-8"))["targets"]
    RAW_DIR.mkdir(exist_ok=True)
    results: list[dict[str, Any]] = []
    for target in targets:
        doi = target["identifier"].removeprefix("https://doi.org/")
        raw_path = RAW_DIR / f"datacite-{target['id']}.json"
        error_path = RAW_DIR / f"datacite-{target['id']}-error.json"
        if not args.offline:
            try:
                raw_path.write_bytes(fetch(doi))
            except urllib.error.HTTPError as error:
                # A Crossref DOI (a journal article) has no DataCite record: that is a result,
                # so the status is saved beside the raw records for offline rebuilds.
                error_path.write_text(json.dumps({"doi": doi, "http_status": error.code}) + "\n",
                                      encoding="utf-8")
            time.sleep(1)
        if not raw_path.exists():
            status = (json.loads(error_path.read_text(encoding="utf-8"))["http_status"]
                      if error_path.exists() else None)
            results.append({"id": target["id"], "paper": target["paper"], "doi": doi,
                            "kind": target["kind"], "datacite_record": False,
                            "http_status": status})
            continue
        raw = raw_path.read_bytes()
        entry = {"id": target["id"], "paper": target["paper"], "kind": target["kind"],
                 "datacite_record": True, "raw_sha256": hashlib.sha256(raw).hexdigest()}
        entry.update(measure(json.loads(raw)))
        results.append(entry)

    summary = {
        "what": "Replicated record-level completeness measures (see this script's docstring). "
                "Not the output of the DataCite dashboard or the GREI notebook, which report "
                "per repository.",
        "dashboard_fields_listed": len(DASHBOARD_FIELDS),
        "grei_v2_concepts_listed": {name: len(concepts)
                                    for name, concepts in GREI_USE_CASES.items()},
        "results": results,
    }
    out_path = HERE / "datacite-measures.json"
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for entry in results:
        if not entry["datacite_record"]:
            print(f"{entry['id']:20} no DataCite record")
            continue
        dash, grei = entry["dashboard_fields"], entry["grei_v2_use_cases"]
        print(f"{entry['id']:20} dashboard {dash['present']}/{dash['listed']} "
              f"(high impact {dash['high_impact_present']}/{dash['high_impact_listed']})  "
              + "  ".join(f"{name} {block['present']}/{block['listed']}"
                          for name, block in grei.items()))


if __name__ == "__main__":
    main()
