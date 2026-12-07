
"""Experimental deterministic feedback grouping for T5."""

from collections import Counter
from copy import deepcopy
import json
import re


SCHEMA_VERSION = "grouped-feedback-v1"

LARAVEL_TOKEN_RULES = {
    "LV-G05",
    "LV-V01", "LV-V02", "LV-V03",
    "LV-V04", "LV-V05",
    "LV-I01", "LV-I02",
    "LV-E01", "LV-E02", "LV-E03",
    "LV-R01", "LV-R02", "LV-R03"
}

CATEGORIES = (
    "format",
    "syntax",
    "structure",
    "dynamic",
    "laravel",
    "pint",
    "other"
)


def require(condition, message):

    if not condition:

        raise ValueError(message)


def classify_category(finding):

    source = finding["source"]
    check = finding["check"]

    if source == "format":

        return "format"

    if check in ("LV-S01", "syntax"):

        return "syntax"

    if check in {
        "LV-S02", "LV-S03", "LV-S04",
        "LV-S05", "LV-S06", "LV-S07"
    }:

        return "structure"

    if source == "static":

        return "structure"

    if source == "dynamic":

        return "dynamic"

    if source == "laravel":

        if check == "LV-G01":

            return "pint"

        if check in LARAVEL_TOKEN_RULES:

            return "laravel"

    return "other"


def normalize_findings(findings):

    require(
        isinstance(findings, list),
        "Findings must be a list."
    )

    normalized = []
    seen_ids = set()

    for finding in findings:

        require(
            isinstance(finding, dict),
            "Finding must be an object."
        )

        finding_id = finding.get("id")
        source = finding.get("source")
        check = finding.get("check")

        require(
            isinstance(finding_id, str)
            and bool(finding_id.strip()),
            "Finding ID is missing or invalid."
        )

        require(
            finding_id not in seen_ids,
            f"Duplicate finding ID: {finding_id}"
        )

        require(
            isinstance(source, str)
            and bool(source.strip()),
            f"Invalid source: {finding_id}"
        )

        require(
            check is None
            or isinstance(check, str),
            f"Invalid check: {finding_id}"
        )

        location = finding.get("location", {})

        require(
            isinstance(location, dict),
            f"Invalid location: {finding_id}"
        )

        explanation = finding.get("explanation")
        evidence = finding.get("evidence", "")
        documentation = finding.get("documentation")

        require(
            isinstance(explanation, str)
            and bool(explanation.strip()),
            f"Invalid explanation: {finding_id}"
        )

        require(
            isinstance(evidence, str),
            f"Invalid evidence: {finding_id}"
        )

        require(
            documentation is None
            or isinstance(documentation, str),
            f"Invalid documentation: {finding_id}"
        )

        seen_ids.add(finding_id)

        row = {
            "id": finding_id,
            "source": source,
            "check": check,
            "location": deepcopy(location),
            "explanation": explanation,
            "evidence": evidence,
            "documentation": documentation
        }

        row["category"] = classify_category(row)

        normalized.append(row)

    return normalized


def parameterized_dynamic_pattern(finding):

    if finding["category"] != "dynamic":

        return None

    method = finding["location"].get("method")

    if not isinstance(method, str) or not method:

        return None

    header, separator, body = (
        finding["evidence"].partition("\n")
    )

    if not separator or not body.strip():

        return None

    match = re.fullmatch(
        r'(?P<test>.+::test_[A-Za-z0-9_]+)'
        r' with data set "(?P<dataset>[^"]+)"',
        header
    )

    if match is None:

        return None

    return {
        "method": method,
        "test": match.group("test"),
        "dataset": match.group("dataset"),
        "header": header + separator,
        "body": body
    }


def grouping_key(finding):

    category = finding["category"]

    if category == "dynamic":

        pattern = parameterized_dynamic_pattern(
            finding
        )

        if pattern is not None:

            return (
                "dynamic_parameterized",
                finding["source"],
                finding["check"],
                pattern["method"],
                pattern["test"],
                pattern["body"]
            )

    if category == "laravel":

        return (
            "laravel_rule",
            finding["check"],
            finding["explanation"],
            finding["documentation"]
        )

    if category == "pint":

        controller = finding["location"].get("class")
        fixer = finding["location"].get("pint_rule")

        if (
            isinstance(controller, str)
            and controller
            and isinstance(fixer, str)
            and fixer
            and finding["evidence"].strip()
        ):

            return (
                "pint_shared_diff",
                controller,
                finding["evidence"],
                finding["documentation"]
            )

    return (
        "individual",
        finding["id"]
    )


def evidence_parts(finding):

    pattern = parameterized_dynamic_pattern(
        finding
    )

    if pattern is not None:

        return [
            pattern["header"],
            pattern["body"]
        ]

    if finding["evidence"]:

        return [finding["evidence"]]

    return []


def register_unique(pool, value, prefix):

    if value is None:

        return None

    for entry in pool:

        if entry["text"] == value:

            return entry["id"]

    entry_id = f"{prefix}-{len(pool) + 1:02d}"

    pool.append({
        "id": entry_id,
        "text": value
    })

    return entry_id


def create_group(finding, key, position):

    return {
        "group_id": f"FG-{position:02d}",
        "category": finding["category"],
        "source": finding["source"],
        "check": finding["check"],
        "grouping_type": key[0],
        "finding_count": 0,
        "source_ids": [],
        "instructions": [],
        "evidence": [],
        "documentation": [],
        "members": []
    }


def append_finding(group, finding):

    instruction_id = register_unique(
        group["instructions"],
        finding["explanation"],
        "I"
    )

    evidence_ids = [
        register_unique(
            group["evidence"],
            part,
            "E"
        )
        for part in evidence_parts(finding)
    ]

    documentation_id = register_unique(
        group["documentation"],
        finding["documentation"],
        "D"
    )

    member = {
        "id": finding["id"],
        "location": deepcopy(
            finding["location"]
        ),
        "instruction_id": instruction_id,
        "evidence_ids": evidence_ids,
        "documentation_id": documentation_id
    }

    group["members"].append(member)

    group["source_ids"].append(
        finding["id"]
    )

    group["finding_count"] += 1


def expand_groups(groups):

    expanded = []

    for group in groups:

        instructions = {
            row["id"]: row["text"]
            for row in group["instructions"]
        }

        evidence = {
            row["id"]: row["text"]
            for row in group["evidence"]
        }

        documentation = {
            row["id"]: row["text"]
            for row in group["documentation"]
        }

        for member in group["members"]:

            doc_id = member["documentation_id"]

            expanded.append({
                "id": member["id"],
                "source": group["source"],
                "check": group["check"],
                "category": group["category"],
                "location": deepcopy(
                    member["location"]
                ),
                "explanation": instructions[
                    member["instruction_id"]
                ],
                "evidence": "".join(
                    evidence[evidence_id]
                    for evidence_id
                    in member["evidence_ids"]
                ),
                "documentation": (
                    documentation[doc_id]
                    if doc_id is not None
                    else None
                )
            })

    return expanded


def validate_grouping(normalized, groups):

    original = {
        row["id"]: row
        for row in normalized
    }

    expanded = expand_groups(groups)

    recovered = {
        row["id"]: row
        for row in expanded
    }

    require(
        len(expanded)
        == len(recovered)
        == len(normalized),
        "Finding count changed during grouping."
    )

    require(
        recovered == original,
        "Grouped findings cannot be reconstructed."
    )

    group_ids = [
        group["group_id"]
        for group in groups
    ]

    require(
        len(group_ids) == len(set(group_ids)),
        "Duplicate group IDs."
    )

    for group in groups:

        member_ids = [
            member["id"]
            for member in group["members"]
        ]

        require(
            group["source_ids"] == member_ids,
            "Source ID mapping mismatch."
        )

        require(
            group["finding_count"]
            == len(member_ids),
            "Group member count mismatch."
        )

        require(
            len(member_ids) > 0,
            "Empty feedback group."
        )


def group_findings(findings):

    normalized = normalize_findings(findings)

    groups = {}

    for finding in normalized:

        key = grouping_key(finding)

        if key not in groups:

            groups[key] = create_group(
                finding,
                key,
                len(groups) + 1
            )

        append_finding(
            groups[key],
            finding
        )

    result = list(groups.values())

    validate_grouping(
        normalized,
        result
    )

    return result


def serialized_size(value):

    return len(
        json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":")
        ).encode("utf-8")
    )


def grouping_statistics(findings, groups):

    normalized = normalize_findings(findings)

    validate_grouping(
        normalized,
        groups
    )

    finding_count = len(normalized)
    group_count = len(groups)

    categories = Counter(
        row["category"]
        for row in normalized
    )

    grouped_categories = Counter(
        group["category"]
        for group in groups
    )

    original_evidence_bytes = sum(
        len(row["evidence"].encode("utf-8"))
        for row in normalized
    )

    grouped_evidence_bytes = sum(
        len(entry["text"].encode("utf-8"))
        for group in groups
        for entry in group["evidence"]
    )

    evidence_saved = (
        original_evidence_bytes
        - grouped_evidence_bytes
    )

    require(
        evidence_saved >= 0,
        "Evidence deduplication increased text size."
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "finding_count": finding_count,
        "group_count": group_count,
        "represented_findings": sum(
            group["finding_count"]
            for group in groups
        ),
        "group_reduction_percent": round(
            (
                1 - group_count / finding_count
            ) * 100,
            2
        ) if finding_count else 0.0,
        "finding_categories": dict(categories),
        "group_categories": dict(grouped_categories),
        "original_evidence_bytes": (
            original_evidence_bytes
        ),
        "grouped_evidence_bytes": (
            grouped_evidence_bytes
        ),
        "evidence_bytes_saved": evidence_saved,
        "evidence_reduction_percent": round(
            evidence_saved
            / original_evidence_bytes * 100,
            2
        ) if original_evidence_bytes else 0.0,
        "normalized_json_bytes": serialized_size(
            normalized
        ),
        "grouped_json_bytes": serialized_size(
            groups
        )
    }


def development_smoke_check():

    from audit_feedback_baseline import load_events

    events = load_events()

    total_findings = 0
    total_groups = 0

    original_evidence_bytes = 0
    grouped_evidence_bytes = 0

    inventory_groups = None

    print()
    print("=" * 75)
    print("T5 GROUPED FEEDBACK DEVELOPMENT CHECK")
    print("=" * 75)

    for event in events:

        findings = event["findings"]

        original = deepcopy(findings)

        groups = group_findings(findings)

        repeated = group_findings(findings)

        require(
            groups == repeated,
            "Non-deterministic grouping output."
        )

        require(
            findings == original,
            "Original findings were modified."
        )

        stats = grouping_statistics(
            findings,
            groups
        )

        require(
            stats["represented_findings"]
            == len(findings),
            "Finding representation is incomplete."
        )

        total_findings += stats["finding_count"]
        total_groups += stats["group_count"]

        original_evidence_bytes += (
            stats["original_evidence_bytes"]
        )

        grouped_evidence_bytes += (
            stats["grouped_evidence_bytes"]
        )

        print(
            f"{event['resource']}/"
            f"{event['iteration']}: "
            f"findings={stats['finding_count']}, "
            f"groups={stats['group_count']}, "
            f"represented="
            f"{stats['represented_findings']}, "
            f"evidence_saved="
            f"{stats['evidence_bytes_saved']} bytes"
        )

        if (
            event["resource"] == "inventory_items"
            and event["iteration"] == 0
        ):

            inventory_groups = groups

    require(
        total_findings == 108,
        "Unexpected T1 finding count."
    )

    require(
        inventory_groups is not None,
        "Inventory grouping evidence is missing."
    )

    require(
        len(inventory_groups) == 6,
        "Unexpected Inventory group count."
    )

    require(
        sum(
            group["finding_count"]
            for group in inventory_groups
        ) == 23,
        "Incomplete Inventory finding coverage."
    )

    print()
    print("INVENTORY GROUP DETAILS")

    for group in inventory_groups:

        print(
            f"{group['group_id']}: "
            f"category={group['category']}, "
            f"check={group['check']}, "
            f"type={group['grouping_type']}, "
            f"count={group['finding_count']}, "
            f"ids={', '.join(group['source_ids'])}"
        )

    print()
    print("=" * 75)
    print("GROUPING SUMMARY")
    print("=" * 75)

    print("Feedback events:", len(events))
    print("Original findings:", total_findings)
    print("Grouped findings:", total_groups)
    print("Represented findings:", total_findings)
    print("Lost findings: 0")

    print(
        "Group reduction:",
        f"{(1 - total_groups / total_findings) * 100:.2f}%"
    )

    print(
        "Original evidence bytes:",
        original_evidence_bytes
    )

    print(
        "Grouped evidence bytes:",
        grouped_evidence_bytes
    )

    print(
        "Evidence bytes saved:",
        original_evidence_bytes
        - grouped_evidence_bytes
    )

    print(
        "Evidence reduction:",
        (
            f"{(1 - grouped_evidence_bytes / original_evidence_bytes) * 100:.2f}%"
            if original_evidence_bytes
            else "0.00%"
        )
    )

    print("Deterministic output: PASS")
    print("Finding reconstruction: PASS")
    print("Original findings modified: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Feedback budget applied: NO")
    print("Production integration: NO")
    print("Grouping smoke check: PASS")


if __name__ == "__main__":

    development_smoke_check()
