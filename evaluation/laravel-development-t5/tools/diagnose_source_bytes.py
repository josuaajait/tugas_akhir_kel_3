
from collections import Counter
import hashlib

from verify_historical_compatibility import (
    ROOT,
    BASELINE,
    load_baseline_tree,
    calculate_baseline_engine_manifest,
    engine_manifest,
    git
)


def normalize_line_endings(content):

    return content.replace(b"\r\n", b"\n")


def line_endings(content):

    crlf = content.count(b"\r\n")

    return {
        "CRLF": crlf,
        "LF": content.count(b"\n") - crlf,
        "CR": content.count(b"\r") - crlf
    }


def classify_difference(expected, actual):

    if expected == actual:

        return "BYTE_IDENTICAL"

    if (
        normalize_line_endings(expected)
        == normalize_line_endings(actual)
    ):

        return "LINE_ENDING_ONLY"

    return "CONTENT_DIFFERENCE"


def main():

    baseline = load_baseline_tree()

    counts = Counter()

    line_ending_files = []
    content_differences = []
    missing_files = []

    print("=" * 75)
    print("T5 SOURCE BYTE DIAGNOSIS")
    print("=" * 75)

    print("Baseline:", BASELINE)
    print()

    for filename, object_id in sorted(
        baseline.items()
    ):

        path = ROOT / filename

        if not path.is_file():

            counts["MISSING"] += 1
            missing_files.append(filename)

            continue

        expected = git(
            "cat-file",
            "blob",
            object_id
        )

        actual = path.read_bytes()

        status = classify_difference(
            expected,
            actual
        )

        counts[status] += 1

        if status == "LINE_ENDING_ONLY":

            line_ending_files.append({
                "filename": filename,
                "baseline": line_endings(expected),
                "working_tree": line_endings(actual)
            })

        elif status == "CONTENT_DIFFERENCE":

            content_differences.append({
                "filename": filename,
                "baseline_sha256": hashlib.sha256(
                    expected
                ).hexdigest(),
                "working_sha256": hashlib.sha256(
                    actual
                ).hexdigest()
            })

    print("LINE ENDING DIFFERENCES")

    for row in line_ending_files:

        print(row["filename"])
        print("  Baseline:", row["baseline"])
        print("  Working: ", row["working_tree"])

    print()
    print("CONTENT DIFFERENCES")

    if content_differences:

        for row in content_differences:

            print(row["filename"])
            print(
                "  Baseline SHA256:",
                row["baseline_sha256"]
            )
            print(
                "  Working SHA256:",
                row["working_sha256"]
            )

    else:

        print("None")

    print()
    print("MISSING FILES")

    for filename in missing_files:

        print(filename)

    if not missing_files:

        print("None")

    expected_digest, expected_hashes = (
        calculate_baseline_engine_manifest(
            baseline
        )
    )

    actual_digest, actual_hashes = (
        engine_manifest()
    )

    print()
    print("=" * 75)
    print("DIAGNOSIS SUMMARY")
    print("=" * 75)

    print("Total protected files:", len(baseline))

    print(
        "Byte-identical files:",
        counts["BYTE_IDENTICAL"]
    )

    print(
        "Line-ending-only differences:",
        counts["LINE_ENDING_ONLY"]
    )

    print(
        "Content differences:",
        counts["CONTENT_DIFFERENCE"]
    )

    print(
        "Missing files:",
        counts["MISSING"]
    )

    print()
    print("ENGINE FINGERPRINT")

    print("Baseline engine files:", len(expected_hashes))
    print("Current engine files:", len(actual_hashes))
    print("Baseline SHA256:", expected_digest)
    print("Current SHA256:", actual_digest)

    print(
        "Engine fingerprint identical:",
        expected_digest == actual_digest
    )

    print(
        "Content equivalent after newline normalization:",
        counts["CONTENT_DIFFERENCE"] == 0
        and counts["MISSING"] == 0
    )

    print("Source modification performed: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")

    print()

    if (
        counts["CONTENT_DIFFERENCE"] > 0
        or counts["MISSING"] > 0
    ):

        print(
            "Diagnosis: CONTENT DIFFERENCES REQUIRE REVIEW"
        )

    elif counts["LINE_ENDING_ONLY"] > 0:

        print(
            "Diagnosis: LINE ENDING DIFFERENCES ONLY"
        )

    else:

        print(
            "Diagnosis: ALL SOURCE FILES BYTE-IDENTICAL"
        )


if __name__ == "__main__":

    main()
