
"""Experimental priority selection and feedback byte budgeting."""

from collections import Counter
from copy import deepcopy
import json

from feedback_v2 import (
    CATEGORIES,
    group_findings,
    normalize_findings,
    require
)


SCHEMA_VERSION = "grouped-budget-feedback-v1"

PRIORITY = {
    "format": 0,
    "syntax": 1,
    "structure": 2,
    "dynamic": 3,
    "laravel": 4,
    "pint": 5,
    "other": 6
}

CRITICAL_CATEGORIES = {
    "format",
    "syntax",
    "structure",
    "dynamic"
}


def payload_size(payload):

    return len(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2
        ).encode("utf-8")
    )


def validate_limit(value, name):

    require(
        value is None
        or (
            type(value) is int
            and value > 0
        ),
        f"{name} must be a positive integer or None."
    )


def prioritize_groups(groups):

    ordered = sorted(
        groups,
        key=lambda group: PRIORITY[
            group["category"]
        ]
    )

    critical = [
        group
        for group in ordered
        if group["category"]
        in CRITICAL_CATEGORIES
    ]

    remaining = [
        group
        for group in ordered
        if group["category"]
        not in CRITICAL_CATEGORIES
    ]

    representatives = []
    represented_categories = set()

    for group in remaining:

        category = group["category"]

        if category not in represented_categories:

            representatives.append(group)

            represented_categories.add(category)

    representative_ids = {
        group["group_id"]
        for group in representatives
    }

    additional = [
        group
        for group in remaining
        if group["group_id"]
        not in representative_ids
    ]

    result = (
        critical
        + representatives
        + additional
    )

    require(
        len(result) == len(groups),
        "Priority selection lost groups."
    )

    require(
        {
            group["group_id"]
            for group in result
        }
        == {
            group["group_id"]
            for group in groups
        },
        "Priority group mapping mismatch."
    )

    return result


def render_group(group):

    result = {
        "group_id": group["group_id"],
        "category": group["category"],
        "source": group["source"],
        "instructions": {
            row["id"]: row["text"]
            for row in group["instructions"]
        },
        "evidence": {
            row["id"]: row["text"]
            for row in group["evidence"]
        },
        "members": []
    }

    if group["check"] is not None:

        result["check"] = group["check"]

    if group["documentation"]:

        result["documentation"] = {
            row["id"]: row["text"]
            for row in group["documentation"]
        }

    for member in group["members"]:

        item = {
            "id": member["id"],
            "location": deepcopy(
                member["location"]
            ),
            "instruction_id": (
                member["instruction_id"]
            ),
            "evidence_ids": list(
                member["evidence_ids"]
            )
        }

        if member["documentation_id"] is not None:

            item["documentation_id"] = (
                member["documentation_id"]
            )

        result["members"].append(item)

    return result


def make_payload(groups, iteration, total_findings):

    included = sum(
        group["finding_count"]
        for group in groups
    )

    require(
        included <= total_findings,
        "Included finding count exceeds total."
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "iteration": iteration,
        "status": (
            "FAIL"
            if total_findings
            else "PASS"
        ),
        "total_findings": total_findings,
        "included_findings": included,
        "omitted_findings": (
            total_findings - included
        ),
        "findings": [
            render_group(group)
            for group in groups
        ]
    }


def build_budget_feedback(
    findings,
    iteration,
    *,
    max_groups=None,
    max_bytes=None
):

    require(
        type(iteration) is int
        and iteration >= 0,
        "Invalid feedback iteration."
    )

    validate_limit(
        max_groups,
        "max_groups"
    )

    validate_limit(
        max_bytes,
        "max_bytes"
    )

    normalized = normalize_findings(
        findings
    )

    groups = group_findings(findings)

    ordered = prioritize_groups(groups)

    selected = []
    omitted = []

    empty_payload = make_payload(
        [],
        iteration,
        len(normalized)
    )

    minimum_bytes = payload_size(
        empty_payload
    )

    require(
        max_bytes is None
        or minimum_bytes <= max_bytes,
        "Byte budget is smaller than the feedback envelope."
    )

    for group in ordered:

        reason = None

        if (
            max_groups is not None
            and len(selected) >= max_groups
        ):

            reason = "GROUP_LIMIT"

        else:

            trial = selected + [group]

            trial_payload = make_payload(
                trial,
                iteration,
                len(normalized)
            )

            trial_bytes = payload_size(
                trial_payload
            )

            if (
                max_bytes is not None
                and trial_bytes > max_bytes
            ):

                reason = "BYTE_BUDGET"

        if reason is None:

            selected.append(group)

        else:

            omitted.append({
                "group_id": group["group_id"],
                "category": group["category"],
                "check": group["check"],
                "source_ids": list(
                    group["source_ids"]
                ),
                "finding_count": (
                    group["finding_count"]
                ),
                "reason": reason
            })

    payload = make_payload(
        selected,
        iteration,
        len(normalized)
    )

    size = payload_size(payload)

    included_ids = [
        finding_id
        for group in selected
        for finding_id
        in group["source_ids"]
    ]

    omitted_ids = [
        finding_id
        for group in omitted
        for finding_id
        in group["source_ids"]
    ]

    original_ids = {
        finding["id"]
        for finding in normalized
    }

    require(
        len(included_ids)
        == len(set(included_ids)),
        "Duplicate included finding IDs."
    )

    require(
        len(omitted_ids)
        == len(set(omitted_ids)),
        "Duplicate omitted finding IDs."
    )

    require(
        not set(included_ids).intersection(
            omitted_ids
        ),
        "Included and omitted findings overlap."
    )

    require(
        set(included_ids) | set(omitted_ids)
        == original_ids,
        "Incomplete finding coverage."
    )

    require(
        payload["included_findings"]
        == len(included_ids),
        "Included count mismatch."
    )

    require(
        payload["omitted_findings"]
        == len(omitted_ids),
        "Omitted count mismatch."
    )

    require(
        max_bytes is None
        or size <= max_bytes,
        "Feedback byte budget exceeded."
    )

    require(
        max_groups is None
        or len(selected) <= max_groups,
        "Feedback group limit exceeded."
    )

    included_set = set(included_ids)

    category_coverage = {}

    for category in CATEGORIES:

        rows = [
            finding
            for finding in normalized
            if finding["category"] == category
        ]

        if not rows:

            continue

        count = sum(
            finding["id"] in included_set
            for finding in rows
        )

        category_coverage[category] = {
            "total": len(rows),
            "included": count,
            "omitted": len(rows) - count
        }

    omitted_critical_ids = [
        finding["id"]
        for finding in normalized
        if (
            finding["category"]
            in CRITICAL_CATEGORIES
            and finding["id"]
            not in included_set
        )
    ]

    model_ready = (
        not normalized
        or bool(selected)
    )

    audit = {
        "schema_version": SCHEMA_VERSION,
        "iteration": iteration,
        "max_groups": max_groups,
        "max_bytes": max_bytes,
        "minimum_payload_bytes": minimum_bytes,
        "payload_bytes": size,
        "total_findings": len(normalized),
        "total_groups": len(groups),
        "included_findings": len(included_ids),
        "omitted_findings": len(omitted_ids),
        "included_groups": len(selected),
        "omitted_groups": len(omitted),
        "included_ids": included_ids,
        "omitted_ids": omitted_ids,
        "included_group_ids": [
            group["group_id"]
            for group in selected
        ],
        "omitted_group_details": omitted,
        "omitted_critical_ids": (
            omitted_critical_ids
        ),
        "all_critical_findings_included": (
            not omitted_critical_ids
        ),
        "category_coverage": category_coverage,
        "omission_reasons": dict(
            Counter(
                group["reason"]
                for group in omitted
            )
        ),
        "coverage_percent": (
            round(
                len(included_ids)
                / len(normalized) * 100,
                4
            )
            if normalized
            else 100.0
        ),
        "byte_budget_compliant": (
            max_bytes is None
            or size <= max_bytes
        ),
        "group_limit_compliant": (
            max_groups is None
            or len(selected) <= max_groups
        ),
        "model_ready": model_ready
    }

    return {
        "payload": payload,
        "audit": audit
    }


def development_budget_check():

    from audit_feedback_baseline import (
        EVIDENCE,
        load_events,
        sha256
    )

    original_hashes = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    events = load_events()

    strategies = [
        {
            "id": "G01",
            "name": "Group limit 5",
            "max_groups": 5,
            "max_bytes": None
        },
        {
            "id": "G02",
            "name": "4096 bytes",
            "max_groups": None,
            "max_bytes": 4096
        },
        {
            "id": "G03",
            "name": "6144 bytes",
            "max_groups": None,
            "max_bytes": 6144
        },
        {
            "id": "G04",
            "name": "8192 bytes",
            "max_groups": None,
            "max_bytes": 8192
        },
        {
            "id": "G05",
            "name": "Baseline byte budget",
            "max_groups": None,
            "max_bytes": "baseline"
        },
        {
            "id": "G06",
            "name": "Grouped unlimited",
            "max_groups": None,
            "max_bytes": None
        }
    ]

    baseline_bytes = sum(
        payload_size(event["feedback"])
        for event in events
    )

    require(
        baseline_bytes == 25849,
        "Unexpected baseline payload size."
    )

    summaries = []

    print()
    print("=" * 80)
    print("T5 GROUPED FEEDBACK BUDGET CHECK")
    print("=" * 80)

    for strategy in strategies:

        included = 0
        omitted = 0
        included_groups = 0
        omitted_groups = 0

        dynamic_included = 0
        dynamic_total = 0

        omitted_critical = 0
        empty_failure_events = 0

        sizes = []
        reasons = Counter()

        inventory_result = None

        for event in events:

            findings = event["findings"]

            snapshot = deepcopy(findings)

            max_bytes = strategy["max_bytes"]

            if max_bytes == "baseline":

                max_bytes = payload_size(
                    event["feedback"]
                )

            options = {
                "max_groups": (
                    strategy["max_groups"]
                ),
                "max_bytes": max_bytes
            }

            result = build_budget_feedback(
                findings,
                event["iteration"],
                **options
            )

            repeated = build_budget_feedback(
                findings,
                event["iteration"],
                **options
            )

            require(
                result == repeated,
                "Non-deterministic budget selection."
            )

            require(
                findings == snapshot,
                "Original findings were modified."
            )

            audit = result["audit"]

            require(
                audit["byte_budget_compliant"],
                "Byte budget exceeded."
            )

            require(
                audit["group_limit_compliant"],
                "Group limit exceeded."
            )

            require(
                audit["payload_bytes"]
                == payload_size(result["payload"]),
                "Payload size mismatch."
            )

            included += audit["included_findings"]
            omitted += audit["omitted_findings"]

            included_groups += (
                audit["included_groups"]
            )

            omitted_groups += (
                audit["omitted_groups"]
            )

            dynamic = audit[
                "category_coverage"
            ].get("dynamic", {
                "total": 0,
                "included": 0
            })

            dynamic_total += dynamic["total"]

            dynamic_included += dynamic[
                "included"
            ]

            omitted_critical += len(
                audit["omitted_critical_ids"]
            )

            empty_failure_events += int(
                not audit["model_ready"]
            )

            sizes.append(
                audit["payload_bytes"]
            )

            reasons.update(
                audit["omission_reasons"]
            )

            if (
                event["resource"]
                == "inventory_items"
                and event["iteration"] == 0
            ):

                inventory_result = audit

        require(
            included + omitted == 108,
            "Incomplete strategy coverage."
        )

        require(
            dynamic_total == 14,
            "Unexpected dynamic finding count."
        )

        require(
            included_groups + omitted_groups == 31,
            "Unexpected group count."
        )

        if strategy["id"] == "G06":

            require(
                included == 108
                and omitted == 0
                and dynamic_included == 14,
                "Unlimited grouping lost findings."
            )

        summary = {
            "strategy": strategy["id"],
            "included": included,
            "omitted": omitted,
            "coverage": (
                included / 108 * 100
            ),
            "dynamic_included": dynamic_included,
            "included_groups": included_groups,
            "omitted_groups": omitted_groups,
            "mean_bytes": (
                sum(sizes) / len(sizes)
            ),
            "max_bytes": max(sizes),
            "total_bytes": sum(sizes),
            "payload_growth_percent": (
                (sum(sizes) / baseline_bytes - 1)
                * 100
            ),
            "omitted_critical": omitted_critical,
            "empty_failure_events": (
                empty_failure_events
            )
        }

        summaries.append(summary)

        print()
        print(
            strategy["id"],
            "-",
            strategy["name"]
        )

        print(
            "Included findings:",
            f"{included}/108"
        )

        print(
            "Included groups:",
            f"{included_groups}/31"
        )

        print(
            "Dynamic findings:",
            f"{dynamic_included}/14"
        )

        print(
            "Omitted critical findings:",
            omitted_critical
        )

        print(
            "Mean payload bytes:",
            f"{summary['mean_bytes']:.1f}"
        )

        print(
            "Maximum payload bytes:",
            summary["max_bytes"]
        )

        print(
            "Empty failure events:",
            empty_failure_events
        )

        print(
            "Omission reasons (groups):",
            dict(reasons)
        )

        require(
            inventory_result is not None,
            "Inventory event missing."
        )

        print(
            "Inventory included:",
            f"{inventory_result['included_findings']}/23"
        )

        print(
            "Inventory bytes:",
            inventory_result["payload_bytes"]
        )

        print(
            "Inventory included IDs:",
            ", ".join(
                inventory_result["included_ids"]
            )
        )

        print(
            "Inventory omitted IDs:",
            ", ".join(
                inventory_result["omitted_ids"]
            )
            or "-"
        )

    print()
    print("=" * 96)
    print("STRATEGY COMPARISON")
    print("=" * 96)

    print(
        f"{'ID':<8}"
        f"{'INCLUDED':>10}"
        f"{'OMITTED':>10}"
        f"{'COVERAGE':>12}"
        f"{'DYNAMIC':>10}"
        f"{'AVG BYTES':>12}"
        f"{'MAX BYTES':>12}"
        f"{'GROWTH':>12}"
    )

    print(
        f"{'B01':<8}"
        f"{41:>10}"
        f"{67:>10}"
        f'{37.96:>11.2f}%'
        f'{"14/14":>10}'
        f"{2584.9:>12.1f}"
        f"{4041:>12}"
        f'{"+0.00%":>12}'
    )

    for row in summaries:

        dynamic_label = (
            f"{row['dynamic_included']}/14"
        )

        print(
            f"{row['strategy']:<8}"
            f"{row['included']:>10}"
            f"{row['omitted']:>10}"
            f"{row['coverage']:>11.2f}%"
            f"{dynamic_label:>10}"
            f"{row['mean_bytes']:>12.1f}"
            f"{row['max_bytes']:>12}"
            f"{row['payload_growth_percent']:>+11.2f}%"
        )

    current_hashes = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    require(
        original_hashes == current_hashes,
        "T1 evidence was modified."
    )

    print()
    print("=" * 80)
    print("BUDGET CHECK SUMMARY")
    print("=" * 80)

    print("Feedback events:", len(events))
    print("Strategies tested:", len(strategies))
    print("Strategy-event evaluations: 60")
    print("Deterministic output: PASS")
    print("Finding ID accounting: PASS")
    print("Byte budget compliance: PASS")
    print("Group limit compliance: PASS")
    print("Source integrity: PASS")
    print("Original findings modified: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Token budget verified: NO")
    print("Production integration: NO")
    print("Final strategy selected: NO")
    print("Budget smoke check: PASS")


if __name__ == "__main__":

    development_budget_check()
