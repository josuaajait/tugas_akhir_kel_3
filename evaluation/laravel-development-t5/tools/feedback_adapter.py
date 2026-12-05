
"""Experimental revision feedback adapter for T5."""

from collections import Counter
from copy import deepcopy

from audit_feedback_baseline import (
    EVIDENCE,
    load_events,
    sha256
)

from critic_agent.laravel_profile import (
    FEEDBACK_LIMIT,
    build_feedback_laravel
)

from feedback_v2 import (
    normalize_findings,
    require
)

from feedback_budget import (
    CRITICAL_CATEGORIES,
    build_budget_feedback,
    payload_size,
    validate_limit,
    make_payload
)


SCHEMA_VERSION = "feedback-adapter-v1"

LOOP_STATUSES = {
    "RUNNING",
    "LOLOS",
    "BELUM LOLOS",
    "ERROR"
}


def selected_finding_ids(payload, strategy):

    if strategy == "GROUPED":

        return [
            member["id"]
            for group in payload["findings"]
            for member in group["members"]
        ]

    if strategy == "BASELINE_FALLBACK":

        return [
            finding["id"]
            for finding in payload["findings"]
        ]

    raise ValueError(
        f"Unknown feedback strategy: {strategy}"
    )


def assess_payload(
    payload,
    strategy,
    normalized,
    max_groups,
    max_bytes
):

    original_ids = [
        finding["id"]
        for finding in normalized
    ]

    included_ids = selected_finding_ids(
        payload,
        strategy
    )

    included_set = set(included_ids)

    require(
        len(included_ids) == len(included_set),
        "Duplicate selected finding IDs."
    )

    require(
        included_set <= set(original_ids),
        "Unknown selected finding ID."
    )

    omitted_ids = [
        finding_id
        for finding_id in original_ids
        if finding_id not in included_set
    ]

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

    size = payload_size(payload)

    units = len(payload["findings"])

    reasons = []

    if not included_ids:

        reasons.append("EMPTY_FAILURE_FEEDBACK")

    if omitted_critical_ids:

        reasons.append("CRITICAL_FINDINGS_OMITTED")

    if (
        max_bytes is not None
        and size > max_bytes
    ):

        reasons.append("BYTE_BUDGET_EXCEEDED")

    if (
        max_groups is not None
        and units > max_groups
    ):

        reasons.append("UNIT_LIMIT_EXCEEDED")

    return {
        "strategy": strategy,
        "valid": not reasons,
        "rejection_reasons": reasons,
        "payload_bytes": size,
        "feedback_units": units,
        "included_ids": included_ids,
        "omitted_ids": omitted_ids,
        "included_findings": len(included_ids),
        "omitted_findings": len(omitted_ids),
        "omitted_critical_ids": omitted_critical_ids
    }


def build_baseline_fallback(
    findings,
    normalized,
    iteration,
    max_groups,
    max_bytes
):

    attempts = []

    upper_limit = min(
        FEEDBACK_LIMIT,
        len(findings)
    )

    if max_groups is not None:

        upper_limit = min(
            upper_limit,
            max_groups
        )

    for limit in range(
        upper_limit,
        0,
        -1
    ):

        payload = build_feedback_laravel(
            findings,
            iteration,
            limit=limit
        )

        assessment = assess_payload(
            payload,
            "BASELINE_FALLBACK",
            normalized,
            max_groups,
            max_bytes
        )

        assessment["fallback_limit"] = limit

        attempts.append(assessment)

        if assessment["valid"]:

            return payload, assessment, attempts

    return None, None, attempts


def prepare_revision_feedback(
    findings,
    iteration,
    *,
    max_revisions=3,
    loop_status="RUNNING",
    max_groups=None,
    max_bytes=None
):

    require(
        type(max_revisions) is int
        and 0 <= max_revisions <= 3,
        "Invalid maximum revision count."
    )

    require(
        type(iteration) is int
        and 0 <= iteration <= max_revisions,
        "Invalid revision iteration."
    )

    require(
        loop_status in LOOP_STATUSES,
        "Unknown loop status."
    )

    validate_limit(
        max_groups,
        "max_groups"
    )

    validate_limit(
        max_bytes,
        "max_bytes"
    )

    result = {
        "schema_version": SCHEMA_VERSION,
        "status": None,
        "reason": None,
        "strategy": None,
        "iteration": iteration,
        "max_revisions": max_revisions,
        "loop_status": loop_status,
        "max_groups": max_groups,
        "max_bytes": max_bytes,
        "fallback_used": False,
        "payload": None,
        "assessment": None,
        "grouped_assessment": None,
        "grouped_audit": None,
        "fallback_attempts": [],
        "token_budget_verified": False,
        "production_integration": False
    }

    if loop_status != "RUNNING":

        result["status"] = "SKIPPED"
        result["reason"] = "TERMINAL_LOOP_STATUS"

        return result

    if iteration == max_revisions:

        result["status"] = "SKIPPED"
        result["reason"] = "MAX_REVISIONS"

        return result

    normalized = normalize_findings(
        findings
    )

    if not normalized:

        result["status"] = "BLOCKED"
        result["reason"] = "NO_ACTIONABLE_FINDINGS"

        return result

    minimum_grouped_bytes = payload_size(
        make_payload(
            [],
            iteration,
            len(normalized)
        )
    )

    if (
        max_bytes is not None
        and minimum_grouped_bytes > max_bytes
    ):

        result["grouped_assessment"] = {
            "valid": False,
            "rejection_reasons": [
                "GROUPED_ENVELOPE_EXCEEDS_BUDGET"
            ],
            "minimum_payload_bytes": (
                minimum_grouped_bytes
            )
        }

    else:

        grouped = build_budget_feedback(
            findings,
            iteration,
            max_groups=max_groups,
            max_bytes=max_bytes
        )

        payload = grouped["payload"]

        assessment = assess_payload(
            payload,
            "GROUPED",
            normalized,
            max_groups,
            max_bytes
        )

        result["grouped_audit"] = grouped["audit"]

        result["grouped_assessment"] = assessment

        require(
            assessment["included_ids"]
            == grouped["audit"]["included_ids"],
            "Grouped finding mapping mismatch."
        )

        if assessment["valid"]:

            result["status"] = "READY_FOR_PROMPT"
            result["reason"] = "GROUPED_FEEDBACK_VALID"
            result["strategy"] = "GROUPED"
            result["payload"] = payload
            result["assessment"] = assessment

            return result

    payload, assessment, attempts = (
        build_baseline_fallback(
            findings,
            normalized,
            iteration,
            max_groups,
            max_bytes
        )
    )

    result["fallback_attempts"] = attempts

    if payload is not None:

        result["status"] = "READY_FOR_PROMPT"
        result["reason"] = "BASELINE_FALLBACK_VALID"
        result["strategy"] = "BASELINE_FALLBACK"
        result["fallback_used"] = True
        result["payload"] = payload
        result["assessment"] = assessment

        return result

    result["status"] = "BLOCKED"

    result["reason"] = (
        "NO_FEEDBACK_SATISFIES_CONSTRAINTS"
    )

    return result


def development_adapter_check():

    original_hashes = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    events = load_events()

    strategies = {
        "G01": (5, None),
        "G02": (None, 4096),
        "G03": (None, 6144),
        "G04": (None, 8192),
        "G05": (None, "baseline"),
        "G06": (None, None)
    }

    total_evaluations = 0
    total_fallbacks = 0
    total_blocked = 0

    summaries = {}

    print()
    print("=" * 85)
    print("T5 FEEDBACK ADAPTER DEVELOPMENT CHECK")
    print("=" * 85)

    for strategy, options in strategies.items():

        max_groups, budget = options

        statuses = Counter()
        selected_strategies = Counter()

        included = 0
        omitted = 0
        sizes = []

        fallback_events = []

        for event in events:

            max_bytes = (
                payload_size(event["feedback"])
                if budget == "baseline"
                else budget
            )

            findings = event["findings"]

            snapshot = deepcopy(findings)

            result = prepare_revision_feedback(
                findings,
                event["iteration"],
                max_revisions=3,
                max_groups=max_groups,
                max_bytes=max_bytes
            )

            repeated = prepare_revision_feedback(
                findings,
                event["iteration"],
                max_revisions=3,
                max_groups=max_groups,
                max_bytes=max_bytes
            )

            require(
                result == repeated,
                "Adapter output is not deterministic."
            )

            require(
                findings == snapshot,
                "Original findings were modified."
            )

            statuses[result["status"]] += 1

            total_evaluations += 1

            if result["status"] == "BLOCKED":

                total_blocked += 1

                omitted += len(findings)

                require(
                    result["payload"] is None,
                    "Blocked result contains a payload."
                )

                continue

            require(
                result["status"]
                == "READY_FOR_PROMPT",
                "Unexpected adapter status."
            )

            assessment = result["assessment"]

            require(
                assessment["valid"],
                "Invalid feedback accepted."
            )

            require(
                not assessment[
                    "omitted_critical_ids"
                ],
                "Critical findings were omitted."
            )

            require(
                max_bytes is None
                or assessment["payload_bytes"]
                <= max_bytes,
                "Feedback exceeded byte budget."
            )

            require(
                max_groups is None
                or assessment["feedback_units"]
                <= max_groups,
                "Feedback exceeded unit limit."
            )

            selected_strategies[
                result["strategy"]
            ] += 1

            included += assessment[
                "included_findings"
            ]

            omitted += assessment[
                "omitted_findings"
            ]

            sizes.append(
                assessment["payload_bytes"]
            )

            if result["fallback_used"]:

                total_fallbacks += 1

                fallback_events.append(
                    f"{event['resource']}/"
                    f"{event['iteration']}"
                )

        require(
            included + omitted == 108,
            "Incomplete strategy accounting."
        )

        summaries[strategy] = {
            "included": included,
            "omitted": omitted,
            "statuses": dict(statuses),
            "strategies": dict(
                selected_strategies
            ),
            "fallback_events": fallback_events
        }

        print()
        print("Strategy:", strategy)
        print("Statuses:", dict(statuses))

        print(
            "Selected mechanisms:",
            dict(selected_strategies)
        )

        print(
            "Included findings:",
            f"{included}/108"
        )

        print("Omitted findings:", omitted)

        print(
            "Coverage:",
            f"{included / 108 * 100:.2f}%"
        )

        print(
            "Mean payload bytes:",
            (
                f"{sum(sizes) / len(sizes):.1f}"
                if sizes
                else "N/A"
            )
        )

        print(
            "Maximum payload bytes:",
            max(sizes) if sizes else "N/A"
        )

        print(
            "Fallback events:",
            ", ".join(fallback_events)
            or "-"
        )

    require(
        total_evaluations == 60,
        "Unexpected evaluation count."
    )

    require(
        summaries["G05"]["strategies"].get(
            "BASELINE_FALLBACK", 0
        ) == 3,
        "Unexpected G05 fallback count."
    )

    require(
        summaries["G05"]["statuses"].get(
            "READY_FOR_PROMPT", 0
        ) == 10,
        "G05 still contains unusable events."
    )

    require(
        summaries["G06"]["included"] == 108,
        "Unlimited strategy lost findings."
    )

    sample = events[0]["findings"]

    terminal = prepare_revision_feedback(
        sample,
        0,
        loop_status="LOLOS"
    )

    require(
        terminal["status"] == "SKIPPED"
        and terminal["payload"] is None,
        "Terminal status protection failed."
    )

    exhausted = prepare_revision_feedback(
        sample,
        3,
        max_revisions=3
    )

    require(
        exhausted["status"] == "SKIPPED"
        and exhausted["payload"] is None,
        "Revision limit protection failed."
    )

    insufficient = prepare_revision_feedback(
        sample,
        0,
        max_bytes=1
    )

    require(
        insufficient["status"] == "BLOCKED"
        and insufficient["payload"] is None,
        "Insufficient budget protection failed."
    )

    empty = prepare_revision_feedback(
        [],
        0
    )

    require(
        empty["status"] == "BLOCKED"
        and empty["payload"] is None,
        "Empty findings protection failed."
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
    print("=" * 85)
    print("ADAPTER CHECK SUMMARY")
    print("=" * 85)

    print("Feedback events:", len(events))
    print("Strategies:", len(strategies))
    print("Strategy-event evaluations:", total_evaluations)

    print("Fallbacks used:", total_fallbacks)
    print("Blocked replay events:", total_blocked)

    print("G05 fallback recovery: 3/3 PASS")
    print("Terminal status protection: PASS")
    print("Maximum revision protection: PASS")
    print("Insufficient budget protection: PASS")
    print("Empty findings protection: PASS")
    print("Critical finding protection: PASS")
    print("Deterministic output: PASS")
    print("Source integrity: PASS")
    print("Original findings modified: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Token budget verified: NO")
    print("Production integration: NO")
    print("Final strategy selected: NO")
    print("Adapter smoke check: PASS")


if __name__ == "__main__":

    development_adapter_check()
