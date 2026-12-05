
"""Verify T5 isolation from the historical production baseline."""

from pathlib import PurePosixPath
import hashlib
import json
import subprocess
import sys

sys.dont_write_bytecode = True

from audit_feedback_baseline import (
    ROOT,
    EVIDENCE,
    require,
    sha256,
    load_events
)

from critic_agent.ab_archive import engine_manifest


BASELINE = (
    "94a439e5bffd256f838ed575fd027c30edf8473f"
)

PROTECTED_PATHS = (
    "critic_agent",
    "harness",
    "tests"
)


def git(*arguments):

    result = subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        capture_output=True,
        check=False
    )

    require(
        result.returncode == 0,
        result.stderr.decode(
            "utf-8",
            errors="replace"
        )
    )

    return result.stdout


def git_text(*arguments):

    return git(*arguments).decode(
        "utf-8"
    ).strip()


def parse_paths(raw):

    return {
        item.decode("utf-8")
        for item in raw.split(b"\0")
        if item
    }


def load_baseline_tree():

    raw = git(
        "ls-tree",
        "-r",
        "-z",
        BASELINE,
        "--",
        *PROTECTED_PATHS
    )

    files = {}

    for entry in raw.split(b"\0"):

        if not entry:

            continue

        metadata, filename = entry.split(
            b"\t",
            1
        )

        mode, object_type, object_id = (
            metadata.decode("ascii").split()
        )

        require(
            object_type == "blob"
            and mode in {"100644", "100755"},
            "Unsupported protected tree entry."
        )

        name = filename.decode("utf-8")

        require(
            name not in files,
            f"Duplicate baseline path: {name}"
        )

        files[name] = object_id

    require(
        bool(files),
        "Protected baseline tree is empty."
    )

    return files


def git_blob_hash(content, algorithm):

    header = (
        f"blob {len(content)}\0"
    ).encode("ascii")

    digest = hashlib.new(algorithm)

    digest.update(header)
    digest.update(content)

    return digest.hexdigest()


def verify_protected_sources(baseline):

    indexed = parse_paths(
        git(
            "ls-files",
            "-z",
            "--",
            *PROTECTED_PATHS
        )
    )

    require(
        indexed == set(baseline),
        "Protected tracked file inventory changed."
    )

    untracked = parse_paths(
        git(
            "ls-files",
            "--others",
            "--exclude-standard",
            "-z",
            "--",
            *PROTECTED_PATHS
        )
    )

    require(
        not untracked,
        "Unexpected untracked protected files: "
        + ", ".join(sorted(untracked))
    )

    algorithm = git_text(
        "rev-parse",
        "--show-object-format"
    )

    require(
        algorithm in {"sha1", "sha256"},
        "Unsupported Git object format."
    )

    verified = []
    mismatches = []

    for filename, expected in sorted(
        baseline.items()
    ):

        path = ROOT / filename

        require(
            path.is_file()
            and not path.is_symlink(),
            f"Protected file missing or invalid: {filename}"
        )

        content = path.read_bytes()

        actual = git_blob_hash(
            content,
            algorithm
        )

        if actual != expected:

            mismatches.append(filename)

        else:

            verified.append(filename)

    if mismatches:

        print()
        print("BYTE-LEVEL SOURCE MISMATCHES")

        for filename in mismatches:

            print(" ", filename)

        raise ValueError(
            "Protected source bytes differ from baseline."
        )

    changed = parse_paths(
        git(
            "diff",
            "--name-only",
            "-z",
            BASELINE,
            "--",
            *PROTECTED_PATHS
        )
    )

    require(
        not changed,
        "Protected Git diff is not empty."
    )

    return verified


def calculate_baseline_engine_manifest(baseline):

    hashes = {}

    for filename in sorted(baseline):

        path = PurePosixPath(filename)

        if (
            path.parent.as_posix()
            != "critic_agent"
            or path.suffix != ".py"
        ):

            continue

        content = git(
            "cat-file",
            "blob",
            baseline[filename]
        )

        hashes[filename] = hashlib.sha256(
            content
        ).hexdigest()

    require(
        bool(hashes),
        "Baseline engine manifest is empty."
    )

    serialized = json.dumps(
        hashes,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    digest = hashlib.sha256(
        serialized
    ).hexdigest()

    return digest, hashes


def verify_engine(baseline):

    expected_digest, expected_hashes = (
        calculate_baseline_engine_manifest(
            baseline
        )
    )

    actual_digest, actual_hashes = (
        engine_manifest()
    )

    require(
        set(actual_hashes)
        == set(expected_hashes),
        "Engine file inventory changed."
    )

    require(
        actual_hashes == expected_hashes,
        "Engine source fingerprints changed."
    )

    require(
        actual_digest == expected_digest,
        "Engine manifest fingerprint changed."
    )

    return {
        "file_count": len(actual_hashes),
        "baseline_digest": expected_digest,
        "current_digest": actual_digest
    }


def main():

    branch = git_text(
        "branch",
        "--show-current"
    )

    require(
        branch == "johannes-t5-feedback",
        f"Unexpected active branch: {branch}"
    )

    require(
        git_text("rev-parse", BASELINE)
        == BASELINE,
        "Baseline commit mismatch."
    )

    baseline_tree = load_baseline_tree()

    evidence_snapshot = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    verified = verify_protected_sources(
        baseline_tree
    )

    engine = verify_engine(
        baseline_tree
    )

    events = load_events()

    require(
        len(events) == 10,
        "Unexpected T1 feedback event count."
    )

    current_snapshot = {
        path: sha256(path)
        for path in EVIDENCE.rglob("*")
        if path.is_file()
    }

    require(
        evidence_snapshot == current_snapshot,
        "T1 evidence was modified."
    )

    print()
    print("=" * 75)
    print("T5 HISTORICAL COMPATIBILITY SUMMARY")
    print("=" * 75)

    print("Active branch:", branch)
    print("Baseline commit:", BASELINE)

    print()
    print("PROTECTED SOURCE FILES")

    for folder in PROTECTED_PATHS:

        count = sum(
            filename.startswith(folder + "/")
            for filename in verified
        )

        print(f"  {folder}: {count}")

    print("Total protected files:", len(verified))
    print("Byte-identical files:", len(verified))
    print("Source mismatches: 0")
    print("Unexpected untracked files: 0")

    print()
    print("ENGINE FINGERPRINT")

    print("Engine files:", engine["file_count"])

    print(
        "Baseline SHA256:",
        engine["baseline_digest"]
    )

    print(
        "Current SHA256:",
        engine["current_digest"]
    )

    print()
    print("Protected source inventory: PASS")
    print("Protected source byte integrity: PASS")
    print("Protected Git diff: PASS")
    print("Engine file fingerprints: PASS")
    print("Engine manifest fingerprint: PASS")
    print("T1 evidence integrity: PASS")
    print("T1 baseline reproduction: PASS")
    print("Production source modified: NO")
    print("Harness modified: NO")
    print("Historical evidence modified: NO")
    print("Candidate execution: NO")
    print("New model calls: 0")
    print("Historical final package verification: NOT PERFORMED")
    print("Production integration: NO")
    print("Historical compatibility check: PASS")


if __name__ == "__main__":

    try:

        main()

    except (OSError, ValueError) as error:

        raise SystemExit(
            f"Compatibility check failed: {error}"
        ) from None
