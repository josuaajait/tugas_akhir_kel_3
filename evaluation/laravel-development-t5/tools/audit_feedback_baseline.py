
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys


ROOT = Path(__file__).resolve().parents[3]

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from critic_agent.laravel_profile import (
    FEEDBACK_LIMIT,
    build_feedback_laravel
)


EVIDENCE = ROOT / "evaluation" / "laravel-development-t1"

RESOURCES = (
    "products",
    "books",
    "inventory_items",
    "notes"
)

LIMITS = (5, 10, 15, 20, None)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_verified_json(path, checksums):
    key = path.relative_to(EVIDENCE).as_posix()

    require(
        key in checksums,
        f"Missing checksum: {key}"
    )

    require(
        sha256(path) == checksums[key],
        f"Checksum mismatch: {key}"
    )

    return load_json(path)


def feedback_size(feedback):
    return len(
        json.dumps(
            feedback,
            ensure_ascii=False,
            indent=2
        ).encode("utf-8")
    )


def category(finding):
    if finding["source"] == "dynamic":
        return "dynamic"

    return finding.get("check", finding["source"])


def load_events():
    checksums = load_json(EVIDENCE / "SHA256SUMS.json")

    require(
        isinstance(checksums, dict),
        "Unexpected checksum manifest format."
    )

    events = []
    evaluated = 0
    reused = 0
    terminal_findings = 0

    for resource in RESOURCES:
        folder = EVIDENCE / resource

        history = load_verified_json(
            folder / "history.json",
            checksums
        )

        attempts = history["attempts"]

        for index, archived in enumerate(attempts):
            iteration = archived["iteration"]

            require(
                iteration == index,
                f"Invalid iteration: {resource}"
            )

            attempt = folder / "attempts" / str(iteration)

            result = load_verified_json(
                attempt / "result.json",
                checksums
            )

            require(
                result == archived,
                f"History mismatch: {resource}/{iteration}"
            )

            feedback_path = attempt / "feedback.json"

            if "reused_from" in result:
                reused += 1

                require(
                    not feedback_path.exists(),
                    "Unexpected feedback for reused attempt."
                )

                continue

            evaluated += 1

            if not feedback_path.exists():
                require(
                    index == len(attempts) - 1,
                    "Missing feedback before next attempt."
                )

                terminal_findings += len(
                    result["findings"]
                )

                continue

            require(
                index < len(attempts) - 1,
                "Unexpected terminal feedback."
            )

            feedback = load_verified_json(
                feedback_path,
                checksums
            )

            findings = result["findings"]

            ids = [finding["id"] for finding in findings]

            require(
                len(ids) == len(set(ids)),
                f"Duplicate finding IDs: {resource}/{iteration}"
            )

            baseline = build_feedback_laravel(
                findings,
                iteration,
                limit=FEEDBACK_LIMIT
            )

            require(
                baseline == feedback,
                f"Baseline replay mismatch: {resource}/{iteration}"
            )

            events.append({
                "resource": resource,
                "iteration": iteration,
                "findings": findings,
                "feedback": feedback
            })

    require(evaluated == 12, "Unexpected evaluated attempts.")
    require(reused == 2, "Unexpected reused attempts.")
    require(len(events) == 10, "Unexpected feedback events.")
    require(terminal_findings == 3, "Unexpected terminal findings.")

    print("T1 evidence integrity: PASS")
    print("Baseline feedback reproduction: PASS")
    print("Evaluated attempts:", evaluated)
    print("Reused attempts excluded:", reused)
    print("Terminal findings excluded:", terminal_findings)

    return events


def evaluate_limit(events, limit):
    included = 0
    omitted = 0
    sizes = []

    included_categories = Counter()
    omitted_categories = Counter()

    details = []

    for event in events:
        findings = event["findings"]

        effective_limit = (
            len(findings) if limit is None else limit
        )

        feedback = build_feedback_laravel(
            findings,
            event["iteration"],
            limit=effective_limit
        )

        selected_ids = {
            finding["id"]
            for finding in feedback["findings"]
        }

        available_ids = {
            finding["id"]
            for finding in findings
        }

        require(
            selected_ids <= available_ids,
            "Unknown selected finding."
        )

        require(
            len(selected_ids) == len(feedback["findings"]),
            "Duplicate selected finding."
        )

        selected = [
            finding for finding in findings
            if finding["id"] in selected_ids
        ]

        excluded = [
            finding for finding in findings
            if finding["id"] not in selected_ids
        ]

        included += len(selected)
        omitted += len(excluded)

        included_categories.update(
            category(finding)
            for finding in selected
        )

        omitted_categories.update(
            category(finding)
            for finding in excluded
        )

        size = feedback_size(feedback)

        sizes.append(size)

        details.append({
            "resource": event["resource"],
            "iteration": event["iteration"],
            "total": len(findings),
            "included": len(selected),
            "omitted": len(excluded),
            "bytes": size
        })

    total = included + omitted

    return {
        "limit": limit,
        "total": total,
        "included": included,
        "omitted": omitted,
        "coverage": included / total * 100,
        "mean_bytes": sum(sizes) / len(sizes),
        "max_bytes": max(sizes),
        "total_bytes": sum(sizes),
        "included_categories": included_categories,
        "omitted_categories": omitted_categories,
        "details": details
    }


def print_results(results):
    baseline = results[0]

    print()
    print("=" * 85)
    print("T5 FEEDBACK LIMIT COMPARISON")
    print("=" * 85)

    print(
        f"{'LIMIT':<10}"
        f"{'TOTAL':>8}"
        f"{'INCLUDED':>10}"
        f"{'OMITTED':>10}"
        f"{'COVERAGE':>12}"
        f"{'AVG BYTES':>12}"
        f"{'MAX BYTES':>12}"
    )

    for result in results:
        label = (
            "ALL"
            if result["limit"] is None
            else str(result["limit"])
        )

        print(
            f"{label:<10}"
            f"{result['total']:>8}"
            f"{result['included']:>10}"
            f"{result['omitted']:>10}"
            f"{result['coverage']:>11.2f}%"
            f"{result['mean_bytes']:>12.1f}"
            f"{result['max_bytes']:>12}"
        )

    print()
    print("PAYLOAD GROWTH RELATIVE TO BASELINE")

    for result in results:
        growth = (
            result["total_bytes"]
            / baseline["total_bytes"] - 1
        ) * 100

        label = (
            "ALL"
            if result["limit"] is None
            else result["limit"]
        )

        print(f"Limit {label}: {growth:+.2f}%")

    print()
    print("BASELINE DETAILS PER FEEDBACK EVENT")

    for detail in baseline["details"]:
        print(
            f"{detail['resource']}/"
            f"{detail['iteration']}: "
            f"total={detail['total']}, "
            f"included={detail['included']}, "
            f"omitted={detail['omitted']}, "
            f"bytes={detail['bytes']}"
        )

    print()
    print("CATEGORY COVERAGE PER CONFIGURATION")

    for result in results:
        label = (
            "ALL"
            if result["limit"] is None
            else result["limit"]
        )

        print()
        print(f"Limit: {label}")

        categories = sorted(
            set(result["included_categories"])
            | set(result["omitted_categories"])
        )

        for name in categories:
            included = result["included_categories"][name]
            omitted = result["omitted_categories"][name]
            total = included + omitted

            print(
                f"  {name}: "
                f"{included}/{total} included, "
                f"{omitted} omitted"
            )


def main():
    require(
        FEEDBACK_LIMIT == 5,
        "Historical feedback limit changed."
    )

    original_checksums = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    events = load_events()

    results = [
        evaluate_limit(events, limit)
        for limit in LIMITS
    ]

    baseline = results[0]

    require(
        baseline["total"] == 108,
        "Unexpected baseline finding count."
    )

    require(
        baseline["included"] == 41,
        "Unexpected baseline included count."
    )

    require(
        baseline["omitted"] == 67,
        "Unexpected baseline omitted count."
    )

    require(
        sum(
            len(event["findings"]) > 5
            for event in events
        ) == 7,
        "Unexpected feedback overflow count."
    )

    require(
        results[-1]["omitted"] == 0,
        "Unlimited feedback omitted findings."
    )

    for previous, current in zip(results, results[1:]):
        require(
            previous["included"] <= current["included"],
            "Unexpected coverage decrease."
        )

    current_checksums = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    require(
        original_checksums == current_checksums,
        "Original T1 evidence modified."
    )

    print_results(results)

    print()
    print("=" * 85)
    print("AUDIT SUMMARY")
    print("=" * 85)
    print("Feedback events:", len(events))
    print("Eligible findings: 108")
    print("Baseline included: 41")
    print("Baseline omitted: 67")
    print("Baseline coverage: 37.96%")
    print("Evidence modification: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Actual prompt delivery verified: NO")
    print("Final feedback limit decided: NO")
    print("Offline feedback audit: PASS")


if __name__ == "__main__":
    main()
