
"""Diagnosis fingerprint sumber T5 tanpa mengubah artefak."""

import hashlib
import json
import subprocess

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

REPORT = (
    ROOT
    / "evaluation"
    / "laravel-development-t5"
    / "evidence"
    / "compatibility-report.json"
)

T5_COMMIT = "64c90b1"


def sha256(content):

    if content is None:
        return None

    return hashlib.sha256(content).hexdigest()


def git_blob(reference):

    result = subprocess.run(
        ["git", "cat-file", "blob", reference],
        cwd=ROOT,
        capture_output=True,
        check=False
    )

    if result.returncode != 0:
        return None

    return result.stdout


def working_bytes(relative_path):

    path = ROOT / relative_path

    if not path.resolve().is_relative_to(ROOT):
        raise ValueError(
            f"Path tidak aman: {relative_path}"
        )

    if not path.is_file():
        return None

    return path.read_bytes()


def identify_line_ending(content):

    if content is None:
        return "MISSING"

    crlf = content.count(b"\r\n")

    remaining = content.replace(
        b"\r\n",
        b""
    )

    lf = remaining.count(b"\n")
    cr = remaining.count(b"\r")

    if cr:
        return "OTHER_OR_MIXED"

    if crlf and lf:
        return "MIXED"

    if crlf:
        return "CRLF"

    if lf:
        return "LF"

    return "NO_NEWLINE"


def classify(content, expected):

    if content is None:
        return "MISSING"

    if sha256(content) == expected:
        return "EXACT_MATCH"

    lf_content = content.replace(
        b"\r\n",
        b"\n"
    )

    crlf_content = lf_content.replace(
        b"\n",
        b"\r\n"
    )

    if sha256(lf_content) == expected:
        return "MATCH_AFTER_LF_NORMALIZATION"

    if sha256(crlf_content) == expected:
        return "MATCH_AFTER_CRLF_NORMALIZATION"

    return "UNRESOLVED_MISMATCH"


def print_comparison(
    name,
    content,
    expected
):

    print(f"  {name}")
    print(f"    SHA256: {sha256(content)}")
    print(
        "    Line ending:",
        identify_line_ending(content)
    )
    print(
        "    Status:",
        classify(content, expected)
    )


def verify_tools(index):

    matched = 0
    mismatched = 0

    for relative_path, expected in sorted(
        index.items()
    ):

        working = working_bytes(relative_path)

        staged = git_blob(
            f":{relative_path}"
        )

        head = git_blob(
            f"HEAD:{relative_path}"
        )

        original = git_blob(
            f"{T5_COMMIT}:{relative_path}"
        )

        print()
        print(relative_path)

        versions = {
            "Working tree": working,
            "Git index": staged,
            "HEAD": head,
            "Original T5 commit": original
        }

        exact_match = all(
            sha256(content) == expected
            for content in versions.values()
        )

        if exact_match:

            matched += 1

            print("  Semua fingerprint: PASS")

            continue

        mismatched += 1

        print("  Expected SHA256:", expected)

        for name, content in versions.items():

            print_comparison(
                name,
                content,
                expected
            )

        print(
            "  Working tree == index:",
            working is not None
            and staged is not None
            and working == staged
        )

        print(
            "  Index == HEAD:",
            staged is not None
            and head is not None
            and staged == head
        )

        print(
            "  HEAD == original T5 commit:",
            head is not None
            and original is not None
            and head == original
        )

    return {
        "total": len(index),
        "matched": matched,
        "mismatched": mismatched
    }


def verify_historical_sources(index):

    matched = 0
    mismatched = 0

    for relative_path, expected in sorted(
        index.items()
    ):

        content = working_bytes(relative_path)

        if sha256(content) == expected:

            matched += 1

            continue

        mismatched += 1

        print()
        print(relative_path)
        print("  Expected SHA256:", expected)

        print_comparison(
            "Working tree",
            content,
            expected
        )

    return {
        "total": len(index),
        "matched": matched,
        "mismatched": mismatched
    }


def main():

    report = json.loads(
        REPORT.read_text(encoding="utf-8")
    )

    print("=" * 80)
    print("T1.2.1 - DIAGNOSIS FINGERPRINT SUMBER T5")
    print("=" * 80)

    print()
    print("PEMERIKSAAN SOURCE TOOLING")

    tools = verify_tools(
        report["tool_source_sha256"]
    )

    print()
    print("PEMERIKSAAN SOURCE HISTORIS")

    historical = verify_historical_sources(
        report["historical_source_sha256"]
    )

    print()
    print("=" * 80)
    print("RINGKASAN DIAGNOSIS")
    print("=" * 80)

    print("Total tool sources:", tools["total"])
    print("Exact tool matches:", tools["matched"])
    print("Tool mismatches:", tools["mismatched"])

    print(
        "Total historical sources:",
        historical["total"]
    )

    print(
        "Exact historical matches:",
        historical["matched"]
    )

    print(
        "Historical mismatches:",
        historical["mismatched"]
    )

    all_matched = (
        tools["mismatched"] == 0
        and historical["mismatched"] == 0
    )

    print()
    print("Source files modified: NO")
    print("Git index modified: NO")
    print("Evidence modified: NO")
    print("Manifest modified: NO")
    print("Line ending restoration applied: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")

    print(
        "Fingerprint integrity:",
        "PASS" if all_matched else "FAIL"
    )

    print("Diagnosis completed: YES")


if __name__ == "__main__":

    main()