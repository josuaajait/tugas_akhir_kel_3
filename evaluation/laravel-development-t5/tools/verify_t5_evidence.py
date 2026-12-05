
"""Verify archived T5 evidence without regenerating it."""

from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import re


ROOT = Path(__file__).resolve().parents[3]

EVIDENCE = (
    ROOT
    / "evaluation"
    / "laravel-development-t5"
    / "evidence"
)

EXPECTED_HASHES = {
    "baseline-comparison.json":
        "db828de8ab4e8897ff94ff56b6b76a7a55284b64a2ad14a4da53e423b998e4b4",
    "compatibility-report.json":
        "a1549baa1714492828b4e0be8be7fa42e77ac83dd12a2ccdb48659c1e9a24b4b",
    "grouping-summary.json":
        "a2b44f359ff3a0744ca5a5c2f7621b3c9816dd66c14c4b84b780160d0ae47f41",
    "prompt-comparison.json":
        "7425cf08c9486c2fa87b109d89031001d7ec82ddd6c65b72e61748b007262934",
    "regression-results.json":
        "eb994c87c75e29067df774f5ab06bbce3f917b6566ce2d2a510fee29fbf6406e",
    "strategy-comparison.csv":
        "f9c20ced4e2f24968d49fdb95c10fafed24a8fbfe6173277af0118cee5ae432e",
    "strategy-comparison.json":
        "47cd84748b7c547c6981a65066bb9eeb71a34e6ccac8d6877784d49a92db37df"
}

EXPECTED_ENGINE = (
    "6d59c79f918a369dfcacbfddacb5f1d5dc"
    "975c46ec1b134daf57e69e9e12926d"
)

# Included findings, total feedback bytes,
# total prompt bytes, fallback count.
EXPECTED_STRATEGIES = {
    "B01": (41, 25849, 67903, 0),
    "B02": (72, 44535, 86589, 0),
    "B03": (95, 68440, 110494, 0),
    "B04": (105, 80712, 122766, 0),
    "B05": (108, 85873, 127927, 0),
    "G01": (102, 64022, 113336, 0),
    "G02": (51, 30799, 80113, 0),
    "G03": (73, 44458, 93772, 0),
    "G04": (80, 53718, 103032, 0),
    "G05": (31, 22145, 69281, 3),
    "G06": (108, 66231, 115545, 0)
}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def load_json(filename):

    return json.loads(
        (EVIDENCE / filename).read_text(
            encoding="utf-8"
        )
    )


def event_key(row):

    return (
        row["resource"],
        row["iteration"]
    )


def strategy_event_key(row):

    return (
        row["strategy"],
        row["resource"],
        row["iteration"]
    )


def verify_manifest():

    expected_files = (
        set(EXPECTED_HASHES)
        | {"SHA256SUMS.json"}
    )

    actual_files = {
        path.name
        for path in EVIDENCE.iterdir()
    }

    require(
        actual_files == expected_files,
        "Evidence file inventory mismatch."
    )

    manifest = load_json("SHA256SUMS.json")

    require(
        manifest == EXPECTED_HASHES,
        "Evidence manifest differs from archived values."
    )

    for filename, expected in manifest.items():

        path = EVIDENCE / filename

        require(
            path.is_file()
            and not path.is_symlink(),
            f"Invalid evidence file: {filename}"
        )

        require(
            sha256(path) == expected,
            f"Checksum mismatch: {filename}"
        )

        print(f"  PASS: {filename}")

    return len(manifest)


def verify_grouping():

    data = load_json(
        "grouping-summary.json"
    )

    require(
        data["total_findings"] == 108,
        "Unexpected original finding count."
    )

    require(
        data["total_groups"] == 31,
        "Unexpected group count."
    )

    require(
        data["represented_findings"] == 108
        and data["lost_findings"] == 0,
        "Grouping coverage mismatch."
    )

    require(
        data["original_evidence_bytes"] == 36668
        and data["grouped_evidence_bytes"] == 13063
        and data["evidence_bytes_saved"] == 23605,
        "Grouping evidence byte mismatch."
    )

    events = {}

    total_groups = 0
    total_findings = 0

    for event in data["events"]:

        key = event_key(event)

        require(
            key not in events,
            "Duplicate grouping event."
        )

        ids = []
        dynamic_ids = []

        group_ids = set()

        for group in event["groups"]:

            group_id = group["group_id"]

            require(
                group_id not in group_ids,
                "Duplicate group ID."
            )

            group_ids.add(group_id)

            members = group["source_ids"]

            require(
                len(members)
                == group["finding_count"],
                "Group member count mismatch."
            )

            ids.extend(members)

            if group["category"] == "dynamic":

                dynamic_ids.extend(members)

        require(
            len(ids) == len(set(ids)),
            "Duplicate finding within an event."
        )

        require(
            len(ids) == event["finding_count"],
            "Event finding count mismatch."
        )

        require(
            len(group_ids) == event["group_count"],
            "Event group count mismatch."
        )

        events[key] = {
            "ids": set(ids),
            "dynamic_ids": set(dynamic_ids)
        }

        total_groups += len(group_ids)
        total_findings += len(ids)

    require(
        len(events) == 10,
        "Unexpected feedback event count."
    )

    require(
        total_groups == 31
        and total_findings == 108,
        "Grouping aggregate mismatch."
    )

    require(
        sum(
            len(event["dynamic_ids"])
            for event in events.values()
        ) == 14,
        "Dynamic finding count mismatch."
    )

    return events


def verify_strategies(events):

    baseline = load_json(
        "baseline-comparison.json"
    )

    grouped = load_json(
        "strategy-comparison.json"
    )

    require(
        grouped["strategy_selected"] is False,
        "Unexpected final strategy selection."
    )

    summaries = (
        baseline["summaries"]
        + grouped["summaries"]
    )

    rows = (
        baseline["events"]
        + grouped["events"]
    )

    require(
        len(baseline["events"]) == 50
        and len(grouped["events"]) == 60,
        "Unexpected strategy-event inventory."
    )

    summary_map = {
        row["strategy"]: row
        for row in summaries
    }

    require(
        len(summaries) == 11
        and set(summary_map)
        == set(EXPECTED_STRATEGIES),
        "Strategy summary inventory mismatch."
    )

    row_map = {}

    for row in rows:

        key = strategy_event_key(row)

        require(
            key not in row_map,
            "Duplicate strategy-event record."
        )

        row_map[key] = row

        event = events[event_key(row)]

        included = row["included_ids"]
        omitted = row["omitted_ids"]

        require(
            len(included) == len(set(included))
            and len(omitted) == len(set(omitted)),
            "Duplicate included or omitted ID."
        )

        require(
            not set(included) & set(omitted),
            "Included and omitted IDs overlap."
        )

        require(
            set(included) | set(omitted)
            == event["ids"],
            "Incomplete finding accounting."
        )

        require(
            row["included_findings"] == len(included)
            and row["omitted_findings"] == len(omitted)
            and row["total_findings"] == len(event["ids"]),
            "Finding count mismatch."
        )

        require(
            row["dynamic_included"]
            == len(
                set(included)
                & event["dynamic_ids"]
            ),
            "Dynamic coverage mismatch."
        )

        require(
            row["dynamic_total"]
            == len(event["dynamic_ids"]),
            "Dynamic total mismatch."
        )

        require(
            re.fullmatch(
                r"[0-9a-f]{64}",
                row["prompt_sha256"]
            ) is not None,
            "Invalid prompt fingerprint."
        )

        if row["strategy"].startswith("G"):

            require(
                not row["omitted_critical_ids"],
                "Critical finding omitted."
            )

            budget = row["max_bytes"]

            require(
                budget is None
                or row["feedback_bytes"] <= budget,
                "Feedback byte budget exceeded."
            )

            limit = row["max_groups"]

            require(
                limit is None
                or row["feedback_units"] <= limit,
                "Feedback unit limit exceeded."
            )

    require(
        len(row_map) == 110,
        "Unexpected total record count."
    )

    for strategy, expected in (
        EXPECTED_STRATEGIES.items()
    ):

        selected = [
            row
            for row in rows
            if row["strategy"] == strategy
        ]

        require(
            len(selected) == 10
            and {
                event_key(row)
                for row in selected
            } == set(events),
            f"Event inventory mismatch: {strategy}"
        )

        included = sum(
            row["included_findings"]
            for row in selected
        )

        feedback_bytes = sum(
            row["feedback_bytes"]
            for row in selected
        )

        prompt_bytes = sum(
            row["prompt_bytes"]
            for row in selected
        )

        fallback_count = sum(
            row["fallback_used"]
            for row in selected
        )

        actual = (
            included,
            feedback_bytes,
            prompt_bytes,
            fallback_count
        )

        require(
            actual == expected,
            f"Archived metrics mismatch: {strategy}"
        )

        summary = summary_map[strategy]

        computed = {
            "included_findings": included,
            "omitted_findings": 108 - included,
            "total_findings": 108,
            "feedback_events": 10,
            "total_feedback_bytes": feedback_bytes,
            "total_prompt_bytes": prompt_bytes,
            "mean_feedback_bytes": feedback_bytes / 10,
            "mean_prompt_bytes": prompt_bytes / 10,
            "max_feedback_bytes": max(
                row["feedback_bytes"]
                for row in selected
            ),
            "max_prompt_bytes": max(
                row["prompt_bytes"]
                for row in selected
            ),
            "coverage_percent": round(
                included / 108 * 100,
                4
            ),
            "dynamic_included": sum(
                row["dynamic_included"]
                for row in selected
            ),
            "fallback_events": fallback_count
        }

        for field, value in computed.items():

            require(
                summary[field] == value,
                f"Summary mismatch: {strategy}/{field}"
            )

        require(
            summary["dynamic_included"] == 14,
            f"Dynamic coverage lost: {strategy}"
        )

        print(
            f"  PASS: {strategy} "
            f"({included}/108 findings)"
        )

    fallback_events = set()

    for row in rows:

        if not row["fallback_used"]:

            continue

        key = event_key(row)

        fallback_events.add((
            row["strategy"],
            *key
        ))

        historical = row_map[
            ("B01", *key)
        ]

        require(
            row["prompt_sha256"]
            == historical["prompt_sha256"]
            and row["prompt_bytes"]
            == historical["prompt_bytes"]
            and row["feedback_bytes"]
            == historical["feedback_bytes"]
            and row["included_ids"]
            == historical["included_ids"],
            "Historical fallback mismatch."
        )

    require(
        fallback_events == {
            ("G05", "books", 1),
            ("G05", "books", 2),
            ("G05", "notes", 2)
        },
        "Unexpected fallback event inventory."
    )

    return summary_map, row_map


def verify_prompt_records(row_map):

    prompts = load_json(
        "prompt-comparison.json"
    )

    require(
        prompts["prompt_records"] == 110
        and len(prompts["events"]) == 110,
        "Prompt inventory mismatch."
    )

    keys = set()

    fields = (
        "feedback_bytes",
        "prompt_bytes",
        "prompt_sha256",
        "fallback_used"
    )

    for row in prompts["events"]:

        key = strategy_event_key(row)

        require(
            key not in keys,
            "Duplicate prompt record."
        )

        keys.add(key)

        original = row_map[key]

        for field in fields:

            require(
                row[field] == original[field],
                f"Prompt record mismatch: {key}/{field}"
            )

    require(
        keys == set(row_map),
        "Incomplete prompt record coverage."
    )

    require(
        prompts["historical_prompts"] == 10
        and prompts["counterfactual_baseline_prompts"] == 40
        and prompts["grouped_mechanism_prompts"] == 57
        and prompts["historical_fallback_prompts"] == 3,
        "Prompt classification mismatch."
    )

    require(
        prompts["new_model_calls"] == 0
        and prompts["token_budget_verified"] is False,
        "Unexpected model execution claim."
    )

    return len(keys)


def verify_csv(summary_map):

    with (EVIDENCE / "strategy-comparison.csv").open(
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        rows = list(reader)

    require(
        len(rows) == 11,
        "CSV strategy count mismatch."
    )

    strategies = set()

    for row in rows:

        strategy = row["strategy"]

        require(
            strategy not in strategies,
            "Duplicate CSV strategy."
        )

        strategies.add(strategy)

        expected = summary_map[strategy]

        for field, value in row.items():

            if field == "strategy":

                continue

            require(
                float(value) == float(expected[field]),
                f"CSV mismatch: {strategy}/{field}"
            )

    require(
        strategies == set(summary_map),
        "CSV strategy inventory mismatch."
    )


def verify_regression():

    report = load_json(
        "regression-results.json"
    )

    expected = {
        "test_feedback_v2.py": 15,
        "test_feedback_budget.py": 13,
        "test_feedback_adapter.py": 13,
        "test_revision_prompt_v2.py": 12
    }

    actual = {}

    for suite in report["suites"]:

        require(
            suite["passed"] == suite["total"],
            "Recorded regression contains failures."
        )

        require(
            suite["suite"] not in actual,
            "Duplicate regression suite."
        )

        actual[suite["suite"]] = suite["passed"]

    require(
        actual == expected,
        "Recorded regression suite mismatch."
    )

    require(
        report["total_tests"] == 53
        and report["passed_tests"] == 53
        and report["failed_tests"] == 0,
        "Recorded regression total mismatch."
    )

    require(
        report["source"]
        == "operator_supplied_terminal_output",
        "Unexpected regression source."
    )

    require(
        report["tests_executed_by_archiver"] is False
        and report["full_repository_regression"] is False,
        "Regression scope mismatch."
    )


def verify_source_index(index):

    for filename, expected in index.items():

        path = ROOT / filename

        require(
            path.resolve().is_relative_to(ROOT),
            f"Unsafe source path: {filename}"
        )

        require(
            path.is_file()
            and not path.is_symlink(),
            f"Missing source file: {filename}"
        )

        require(
            sha256(path) == expected,
            f"Source fingerprint mismatch: {filename}"
        )

    return len(index)


def verify_compatibility():

    report = load_json(
        "compatibility-report.json"
    )

    require(
        report["baseline_commit"]
        == "94a439e5bffd256f838ed575fd027c30edf8473f",
        "Unexpected baseline commit."
    )

    require(
        report["protected_files"] == 114
        and report["byte_identical_files"] == 114,
        "Protected source count mismatch."
    )

    require(
        report["protected_file_counts"] == {
            "critic_agent": 46,
            "harness": 33,
            "tests": 35
        },
        "Protected folder counts mismatch."
    )

    engine = report["engine"]

    require(
        engine["file_count"] == 45
        and engine["baseline_digest"] == EXPECTED_ENGINE
        and engine["current_digest"] == EXPECTED_ENGINE,
        "Engine fingerprint mismatch."
    )

    hashes = {
        path.relative_to(ROOT).as_posix(): sha256(path)
        for path in sorted(
            (ROOT / "critic_agent").glob("*.py")
        )
    }

    serialized = json.dumps(
        hashes,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    current_engine = hashlib.sha256(
        serialized
    ).hexdigest()

    require(
        len(hashes) == 45
        and current_engine == EXPECTED_ENGINE,
        "Current engine differs from archived fingerprint."
    )

    tool_count = verify_source_index(
        report["tool_source_sha256"]
    )

    historical_count = verify_source_index(
        report["historical_source_sha256"]
    )

    require(
        report["production_integration"] is False
        and report["candidate_execution"] is False
        and report["new_model_calls"] == 0
        and report["historical_final_package_verified"]
        is False,
        "Unexpected compatibility claim."
    )

    return tool_count, historical_count


def main():

    print("=" * 75)
    print("T5 ARCHIVED EVIDENCE VERIFICATION")
    print("=" * 75)

    print()
    print("EVIDENCE CHECKSUMS")

    checksum_count = verify_manifest()

    print()
    print("GROUPING VERIFICATION")

    events = verify_grouping()

    print("Grouping accounting: PASS")

    print()
    print("STRATEGY VERIFICATION")

    summaries, row_map = verify_strategies(
        events
    )

    prompt_count = verify_prompt_records(
        row_map
    )

    verify_csv(summaries)

    verify_regression()

    tool_count, historical_count = (
        verify_compatibility()
    )

    print()
    print("=" * 75)
    print("EVIDENCE VERIFICATION SUMMARY")
    print("=" * 75)

    print("Evidence files: 8")
    print("Verified checksums:", checksum_count)
    print("Feedback events:", len(events))
    print("Verified strategies:", len(summaries))
    print("Strategy-event records:", len(row_map))
    print("Prompt records:", prompt_count)
    print("Original findings: 108")
    print("Feedback groups: 31")
    print("Lost findings during grouping: 0")
    print("Fallback events verified: 3")
    print("Recorded regression tests: 53/53")
    print("Verified tool sources:", tool_count)
    print("Verified historical sources:", historical_count)

    print("Manifest integrity: PASS")
    print("Finding accounting: PASS")
    print("Strategy metrics: PASS")
    print("Dynamic finding coverage: PASS")
    print("Feedback budget compliance: PASS")
    print("Cross-file prompt records: PASS")
    print("CSV and JSON consistency: PASS")
    print("Recorded regression consistency: PASS")
    print("Current engine fingerprint: PASS")
    print("Source fingerprint integrity: PASS")

    print("Evidence rewritten: NO")
    print("Regression tests executed: NO")
    print("Prompts regenerated: NO")
    print("Independent model evaluation: NO")
    print("New model calls: 0")
    print("Final strategy selected: NO")
    print("Production integration: NO")
    print("T5 evidence verification: PASS")


if __name__ == "__main__":

    try:

        main()

    except (OSError, ValueError, KeyError) as error:

        raise SystemExit(
            f"Evidence verification failed: {error}"
        ) from None
