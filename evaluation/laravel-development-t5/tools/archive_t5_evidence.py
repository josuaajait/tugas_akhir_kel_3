
"""Archive reproducible offline T5 research evidence."""

import sys

sys.dont_write_bytecode = True

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import csv
import hashlib
import io
import json

from audit_feedback_baseline import (
    ROOT,
    EVIDENCE,
    load_events,
    require,
    sha256
)

from feedback_v2 import (
    group_findings,
    grouping_statistics,
    normalize_findings
)

from feedback_budget import payload_size

from revision_prompt_v2 import (
    STRATEGIES,
    collect_prompt_inputs,
    prepare_experimental_prompt,
    text_sha256
)

from verify_historical_compatibility import (
    BASELINE,
    git,
    git_text,
    load_baseline_tree,
    verify_protected_sources,
    verify_engine
)

from critic_agent.laravel_profile import (
    build_feedback_laravel,
    revision_prompt_laravel
)


SCHEMA_VERSION = "t5-offline-evidence-v1"

OUTPUT = (
    ROOT
    / "evaluation"
    / "laravel-development-t5"
    / "evidence"
)

BASELINE_STRATEGIES = {
    "B01": 5,
    "B02": 10,
    "B03": 15,
    "B04": 20,
    "B05": None
}

EXPECTED_BASELINE = {
    "B01": (41, 25849, 4041),
    "B02": (72, 44535, 7570),
    "B03": (95, 68440, 11256),
    "B04": (105, 80712, 14884),
    "B05": (108, 85873, 17255)
}

EXPECTED_GROUPED = {
    "G01": (102, 64022, 113336, 16447, 0),
    "G02": (51, 30799, 80113, 9186, 0),
    "G03": (73, 44458, 93772, 11291, 0),
    "G04": (80, 53718, 103032, 12762, 0),
    "G05": (31, 22145, 69281, 9186, 3),
    "G06": (108, 66231, 115545, 18656, 0)
}

TOOL_FILES = (
    "audit_feedback_baseline.py",
    "verify_feedback_delivery.py",
    "feedback_v2.py",
    "feedback_budget.py",
    "feedback_adapter.py",
    "revision_prompt_v2.py",
    "verify_historical_compatibility.py",
    "test_feedback_v2.py",
    "test_feedback_budget.py",
    "test_feedback_adapter.py",
    "test_revision_prompt_v2.py",
    "archive_t5_evidence.py"
)


def sha256_bytes(content):

    return hashlib.sha256(content).hexdigest()


def json_bytes(data):

    return (
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            sort_keys=True
        ) + "\n"
    ).encode("utf-8")


def event_identity(event):

    return {
        "resource": event["resource"],
        "iteration": event["iteration"]
    }


def finding_accounting(findings, included_ids):

    normalized = normalize_findings(findings)

    selected = set(included_ids)

    original_ids = {
        finding["id"]
        for finding in normalized
    }

    require(
        len(included_ids) == len(selected),
        "Duplicate included finding IDs."
    )

    require(
        selected <= original_ids,
        "Unknown included finding ID."
    )

    omitted_ids = [
        finding["id"]
        for finding in normalized
        if finding["id"] not in selected
    ]

    dynamic_total = sum(
        row["category"] == "dynamic"
        for row in normalized
    )

    dynamic_included = sum(
        row["category"] == "dynamic"
        and row["id"] in selected
        for row in normalized
    )

    return {
        "total_findings": len(normalized),
        "included_findings": len(included_ids),
        "omitted_findings": len(omitted_ids),
        "included_ids": included_ids,
        "omitted_ids": omitted_ids,
        "dynamic_total": dynamic_total,
        "dynamic_included": dynamic_included
    }


def summarize_strategy(
    strategy,
    rows,
    configuration,
    baseline_feedback_bytes,
    baseline_prompt_bytes
):

    total = sum(
        row["total_findings"]
        for row in rows
    )

    included = sum(
        row["included_findings"]
        for row in rows
    )

    omitted = sum(
        row["omitted_findings"]
        for row in rows
    )

    feedback_sizes = [
        row["feedback_bytes"]
        for row in rows
    ]

    prompt_sizes = [
        row["prompt_bytes"]
        for row in rows
    ]

    dynamic_total = sum(
        row["dynamic_total"]
        for row in rows
    )

    dynamic_included = sum(
        row["dynamic_included"]
        for row in rows
    )

    require(
        total == 108,
        "Unexpected total finding count."
    )

    require(
        included + omitted == total,
        "Incomplete finding accounting."
    )

    require(
        dynamic_total == 14,
        "Unexpected dynamic finding count."
    )

    return {
        "strategy": strategy,
        "configuration": configuration,
        "feedback_events": len(rows),
        "total_findings": total,
        "included_findings": included,
        "omitted_findings": omitted,
        "coverage_percent": round(
            included / total * 100,
            4
        ),
        "dynamic_total": dynamic_total,
        "dynamic_included": dynamic_included,
        "total_feedback_bytes": sum(feedback_sizes),
        "mean_feedback_bytes": round(
            sum(feedback_sizes) / len(rows),
            1
        ),
        "max_feedback_bytes": max(feedback_sizes),
        "total_prompt_bytes": sum(prompt_sizes),
        "mean_prompt_bytes": round(
            sum(prompt_sizes) / len(rows),
            1
        ),
        "max_prompt_bytes": max(prompt_sizes),
        "feedback_growth_percent": round(
            (
                sum(feedback_sizes)
                / baseline_feedback_bytes - 1
            ) * 100,
            4
        ),
        "prompt_growth_percent": round(
            (
                sum(prompt_sizes)
                / baseline_prompt_bytes - 1
            ) * 100,
            4
        ),
        "fallback_events": sum(
            row["fallback_used"]
            for row in rows
        ),
        "new_model_calls": 0,
        "token_budget_verified": False,
        "revision_effectiveness_verified": False
    }


def archive_baseline(
    inputs,
    baseline_feedback_bytes,
    baseline_prompt_bytes
):

    summaries = []
    details = []

    for strategy, limit in BASELINE_STRATEGIES.items():

        rows = []

        for item in inputs:

            event = item["event"]
            findings = event["findings"]

            effective_limit = (
                len(findings)
                if limit is None
                else limit
            )

            feedback = build_feedback_laravel(
                findings,
                event["iteration"],
                limit=effective_limit
            )

            prompt = revision_prompt_laravel(
                item["spec"],
                item["previous"],
                feedback
            )

            if strategy == "B01":

                require(
                    feedback == event["feedback"],
                    "Historical feedback mismatch."
                )

                require(
                    prompt == item["baseline_prompt"],
                    "Historical prompt mismatch."
                )

            included_ids = [
                row["id"]
                for row in feedback["findings"]
            ]

            row = {
                **event_identity(event),
                **finding_accounting(
                    findings,
                    included_ids
                ),
                "strategy": strategy,
                "feedback_bytes": payload_size(
                    feedback
                ),
                "prompt_bytes": len(
                    prompt.encode("utf-8")
                ),
                "prompt_sha256": text_sha256(
                    prompt
                ),
                "fallback_used": False,
                "historical_prompt": (
                    strategy == "B01"
                )
            }

            rows.append(row)

        summary = summarize_strategy(
            strategy,
            rows,
            {"finding_limit": limit},
            baseline_feedback_bytes,
            baseline_prompt_bytes
        )

        actual = (
            summary["included_findings"],
            summary["total_feedback_bytes"],
            summary["max_feedback_bytes"]
        )

        require(
            actual == EXPECTED_BASELINE[strategy],
            f"Baseline regression mismatch: {strategy}"
        )

        summaries.append(summary)
        details.extend(rows)

    return {
        "schema_version": SCHEMA_VERSION,
        "historical_strategy": "B01",
        "counterfactual_strategies": [
            "B02", "B03", "B04", "B05"
        ],
        "summaries": summaries,
        "events": details
    }


def archive_grouping(events):

    rows = []

    for event in events:

        findings = event["findings"]

        groups = group_findings(findings)

        statistics = grouping_statistics(
            findings,
            groups
        )

        rows.append({
            **event_identity(event),
            **statistics,
            "groups": [
                {
                    "group_id": group["group_id"],
                    "category": group["category"],
                    "check": group["check"],
                    "grouping_type": (
                        group["grouping_type"]
                    ),
                    "finding_count": (
                        group["finding_count"]
                    ),
                    "source_ids": (
                        group["source_ids"]
                    )
                }
                for group in groups
            ]
        })

    total_findings = sum(
        row["finding_count"]
        for row in rows
    )

    total_groups = sum(
        row["group_count"]
        for row in rows
    )

    represented = sum(
        row["represented_findings"]
        for row in rows
    )

    original_bytes = sum(
        row["original_evidence_bytes"]
        for row in rows
    )

    grouped_bytes = sum(
        row["grouped_evidence_bytes"]
        for row in rows
    )

    require(
        (total_findings, total_groups, represented)
        == (108, 31, 108),
        "Grouping regression mismatch."
    )

    require(
        (original_bytes, grouped_bytes)
        == (36668, 13063),
        "Evidence size regression mismatch."
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "total_findings": total_findings,
        "total_groups": total_groups,
        "represented_findings": represented,
        "lost_findings": total_findings - represented,
        "group_reduction_percent": round(
            (1 - total_groups / total_findings) * 100,
            4
        ),
        "original_evidence_bytes": original_bytes,
        "grouped_evidence_bytes": grouped_bytes,
        "evidence_bytes_saved": (
            original_bytes - grouped_bytes
        ),
        "evidence_reduction_percent": round(
            (1 - grouped_bytes / original_bytes) * 100,
            4
        ),
        "events": rows
    }


def archive_grouped_strategies(
    inputs,
    baseline_feedback_bytes,
    baseline_prompt_bytes
):

    summaries = []
    details = []

    for strategy, configuration in STRATEGIES.items():

        max_groups, budget = configuration

        rows = []

        for item in inputs:

            event = item["event"]

            max_bytes = (
                payload_size(event["feedback"])
                if budget == "baseline"
                else budget
            )

            result = prepare_experimental_prompt(
                item["spec"],
                item["previous"],
                event["findings"],
                event["iteration"],
                max_groups=max_groups,
                max_bytes=max_bytes
            )

            require(
                result["status"] == "READY_FOR_PROMPT",
                f"Blocked replay event: {strategy}"
            )

            feedback = result["feedback"]

            assessment = feedback["assessment"]

            require(
                assessment["valid"],
                "Invalid feedback assessment."
            )

            require(
                not assessment["omitted_critical_ids"],
                "Critical findings omitted."
            )

            require(
                max_bytes is None
                or result["payload_bytes"] <= max_bytes,
                "Feedback byte budget exceeded."
            )

            require(
                max_groups is None
                or assessment["feedback_units"] <= max_groups,
                "Feedback unit limit exceeded."
            )

            require(
                text_sha256(result["prompt"])
                == result["prompt_sha256"],
                "Prompt fingerprint mismatch."
            )

            if feedback["fallback_used"]:

                require(
                    result["prompt"]
                    == item["baseline_prompt"],
                    "Historical fallback prompt mismatch."
                )

            row = {
                **event_identity(event),
                **finding_accounting(
                    event["findings"],
                    assessment["included_ids"]
                ),
                "strategy": strategy,
                "selected_mechanism": result["strategy"],
                "max_groups": max_groups,
                "max_bytes": max_bytes,
                "feedback_units": (
                    assessment["feedback_units"]
                ),
                "feedback_bytes": result["payload_bytes"],
                "prompt_bytes": result["prompt_bytes"],
                "prompt_sha256": result["prompt_sha256"],
                "fallback_used": (
                    feedback["fallback_used"]
                ),
                "grouped_assessment": (
                    feedback["grouped_assessment"]
                ),
                "fallback_attempts": (
                    feedback["fallback_attempts"]
                ),
                "omitted_critical_ids": (
                    assessment["omitted_critical_ids"]
                ),
                "grouped_before_fallback": (
                    feedback["grouped_audit"]
                )
            }

            rows.append(row)

        summary = summarize_strategy(
            strategy,
            rows,
            {
                "max_groups": max_groups,
                "max_bytes": budget
            },
            baseline_feedback_bytes,
            baseline_prompt_bytes
        )

        actual = (
            summary["included_findings"],
            summary["total_feedback_bytes"],
            summary["total_prompt_bytes"],
            summary["max_prompt_bytes"],
            summary["fallback_events"]
        )

        require(
            actual == EXPECTED_GROUPED[strategy],
            f"Grouped regression mismatch: {strategy}"
        )

        require(
            summary["dynamic_included"] == 14,
            f"Dynamic coverage changed: {strategy}"
        )

        summaries.append(summary)
        details.extend(rows)

    require(
        len(details) == 60,
        "Unexpected grouped strategy-event count."
    )

    require(
        sum(row["fallback_used"] for row in details)
        == 3,
        "Unexpected fallback count."
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "strategy_selected": False,
        "summaries": summaries,
        "events": details
    }


def archive_prompt_comparison(
    baseline,
    grouped
):

    rows = []

    for source in (baseline, grouped):

        for row in source["events"]:

            rows.append({
                "strategy": row["strategy"],
                "resource": row["resource"],
                "iteration": row["iteration"],
                "feedback_bytes": row["feedback_bytes"],
                "prompt_bytes": row["prompt_bytes"],
                "prompt_sha256": row["prompt_sha256"],
                "fallback_used": row["fallback_used"]
            })

    require(
        len(rows) == 110,
        "Unexpected prompt comparison count."
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "historical_prompts": 10,
        "counterfactual_baseline_prompts": 40,
        "experimental_grouped_strategy_prompts": 60,
        "grouped_mechanism_prompts": 57,
        "historical_fallback_prompts": 3,
        "prompt_records": len(rows),
        "new_model_calls": 0,
        "token_budget_verified": False,
        "events": rows
    }


def archive_regression_results():

    # Recorded from the actual terminal output
    # supplied by the operator after LF restoration.
    # These tests are not executed by this archiver.

    suites = [
        {
            "suite": "test_feedback_v2.py",
            "passed": 15,
            "total": 15,
            "duration_seconds": 0.046
        },
        {
            "suite": "test_feedback_budget.py",
            "passed": 13,
            "total": 13,
            "duration_seconds": 0.076
        },
        {
            "suite": "test_feedback_adapter.py",
            "passed": 13,
            "total": 13,
            "duration_seconds": 0.072
        },
        {
            "suite": "test_revision_prompt_v2.py",
            "passed": 12,
            "total": 12,
            "duration_seconds": 0.121
        }
    ]

    total = sum(
        row["total"]
        for row in suites
    )

    passed = sum(
        row["passed"]
        for row in suites
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "source": "operator_supplied_terminal_output",
        "phase": "post_baseline_byte_restoration",
        "scope": "T5 experimental tooling only",
        "tests_executed_by_archiver": False,
        "full_repository_regression": False,
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": total - passed,
        "total_duration_seconds": round(
            sum(
                row["duration_seconds"]
                for row in suites
            ),
            3
        ),
        "suites": suites
    }


def archive_compatibility(source_hashes):

    require(
        git_text("branch", "--show-current")
        == "johannes-t5-feedback",
        "Unexpected active branch."
    )

    require(
        git_text("rev-parse", "HEAD")
        == BASELINE,
        "Unexpected HEAD commit."
    )

    require(
        not git(
            "diff",
            "--cached",
            "--name-only",
            "-z"
        ),
        "Staging area is not empty."
    )

    baseline = load_baseline_tree()

    verified = verify_protected_sources(
        baseline
    )

    engine = verify_engine(baseline)

    tools_dir = Path(__file__).resolve().parent

    tool_hashes = {}

    for filename in TOOL_FILES:

        path = tools_dir / filename

        require(
            path.is_file(),
            f"Required T5 tool missing: {filename}"
        )

        tool_hashes[
            path.relative_to(ROOT).as_posix()
        ] = sha256(path)

    for path, expected in source_hashes.items():

        require(
            sha256(path) == expected,
            f"Historical source modified: {path}"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "baseline_commit": BASELINE,
        "branch": git_text(
            "branch",
            "--show-current"
        ),
        "protected_files": len(verified),
        "byte_identical_files": len(verified),
        "protected_file_counts": dict(
            Counter(
                name.split("/", 1)[0]
                for name in verified
            )
        ),
        "engine": engine,
        "tool_source_sha256": tool_hashes,
        "historical_source_sha256": {
            path.relative_to(ROOT).as_posix(): value
            for path, value in sorted(
                source_hashes.items(),
                key=lambda pair: str(pair[0])
            )
        },
        "historical_source_integrity": "PASS",
        "historical_final_package_verified": False,
        "production_integration": False,
        "candidate_execution": False,
        "new_model_calls": 0
    }


def csv_bytes(summaries):

    columns = [
        "strategy",
        "feedback_events",
        "total_findings",
        "included_findings",
        "omitted_findings",
        "coverage_percent",
        "dynamic_included",
        "dynamic_total",
        "mean_feedback_bytes",
        "max_feedback_bytes",
        "mean_prompt_bytes",
        "max_prompt_bytes",
        "feedback_growth_percent",
        "prompt_growth_percent",
        "fallback_events"
    ]

    buffer = io.StringIO(newline="")

    writer = csv.DictWriter(
        buffer,
        fieldnames=columns,
        extrasaction="ignore",
        lineterminator="\n"
    )

    writer.writeheader()
    writer.writerows(summaries)

    return buffer.getvalue().encode("utf-8")


def write_evidence(files):

    manifest = {
        filename: sha256_bytes(content)
        for filename, content in sorted(
            files.items()
        )
    }

    files = {
        **files,
        "SHA256SUMS.json": json_bytes(manifest)
    }

    if OUTPUT.exists():

        actual_names = {
            path.name
            for path in OUTPUT.iterdir()
        }

        require(
            actual_names == set(files),
            "Existing evidence inventory differs."
        )

        for filename, content in files.items():

            path = OUTPUT / filename

            require(
                path.is_file()
                and not path.is_symlink()
                and path.read_bytes() == content,
                f"Existing evidence differs: {filename}"
            )

        print("Existing evidence identical: PASS")
        print("Existing evidence overwritten: NO")

    else:

        with TemporaryDirectory(
            prefix=".t5-evidence-",
            dir=OUTPUT.parent
        ) as temporary:

            staging = Path(temporary) / "evidence"

            staging.mkdir()

            for filename, content in files.items():

                path = staging / filename

                path.write_bytes(content)

                require(
                    path.read_bytes() == content,
                    f"Evidence write failed: {filename}"
                )

            require(
                not OUTPUT.exists(),
                "Evidence destination already exists."
            )

            staging.rename(OUTPUT)

        print("Evidence archive created: PASS")

    for filename, expected in manifest.items():

        require(
            sha256(OUTPUT / filename) == expected,
            f"Evidence checksum mismatch: {filename}"
        )

    print("Evidence files:", len(files))
    print("Verified evidence checksums:", len(manifest))

    return manifest


def main():

    events = load_events()

    require(
        len(events) == 10,
        "Unexpected feedback event count."
    )

    inputs, source_hashes = (
        collect_prompt_inputs(events)
    )

    baseline_feedback_bytes = sum(
        payload_size(event["feedback"])
        for event in events
    )

    baseline_prompt_bytes = sum(
        item["baseline_prompt_bytes"]
        for item in inputs
    )

    require(
        baseline_feedback_bytes == 25849,
        "Historical feedback byte count changed."
    )

    require(
        baseline_prompt_bytes == 67903,
        "Historical prompt byte count changed."
    )

    baseline = archive_baseline(
        inputs,
        baseline_feedback_bytes,
        baseline_prompt_bytes
    )

    grouping = archive_grouping(events)

    grouped = archive_grouped_strategies(
        inputs,
        baseline_feedback_bytes,
        baseline_prompt_bytes
    )

    prompts = archive_prompt_comparison(
        baseline,
        grouped
    )

    regression = archive_regression_results()

    compatibility = archive_compatibility(
        source_hashes
    )

    summaries = (
        baseline["summaries"]
        + grouped["summaries"]
    )

    files = {
        "baseline-comparison.json": (
            json_bytes(baseline)
        ),
        "grouping-summary.json": (
            json_bytes(grouping)
        ),
        "strategy-comparison.json": (
            json_bytes(grouped)
        ),
        "strategy-comparison.csv": (
            csv_bytes(summaries)
        ),
        "prompt-comparison.json": (
            json_bytes(prompts)
        ),
        "regression-results.json": (
            json_bytes(regression)
        ),
        "compatibility-report.json": (
            json_bytes(compatibility)
        )
    }

    print()
    print("=" * 85)
    print("T5 OFFLINE EVIDENCE ARCHIVE")
    print("=" * 85)

    manifest = write_evidence(files)

    for filename, checksum in manifest.items():

        print()
        print(filename)
        print("  SHA256:", checksum)

    print()
    print("=" * 85)
    print("STRATEGY COMPARISON")
    print("=" * 85)

    for row in summaries:

        print(
            f"{row['strategy']:<4} | "
            f"Findings: {row['included_findings']:>3}/108 | "
            f"Coverage: {row['coverage_percent']:>7.2f}% | "
            f"Mean prompt: {row['mean_prompt_bytes']:>8.1f} bytes"
        )

    print()
    print("=" * 85)
    print("ARCHIVE SUMMARY")
    print("=" * 85)

    print("Feedback events:", len(events))
    print("Baseline strategies: 5")
    print("Grouped strategies: 6")
    print("Baseline strategy-event records: 50")
    print("Grouped strategy-event records: 60")
    print("Total prompt records: 110")
    print("Original findings: 108")
    print("Grouped findings: 31")
    print("Grouping finding loss: 0")
    print("Fallback recovery: 3/3")
    print("Recorded T5 regression: 53/53")
    print("Regression executed by archiver: NO")
    print("Historical compatibility: PASS")
    print("Historical source integrity: PASS")
    print("Evidence checksum verification: PASS")
    print("Final strategy selected: NO")
    print("Token budget verified: NO")
    print("Revision effectiveness verified: NO")
    print("Production integration: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Output directory:", OUTPUT)
    print("T5 evidence archive: PASS")


if __name__ == "__main__":

    main()