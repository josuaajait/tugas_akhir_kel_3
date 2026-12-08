
import hashlib
import json
import platform
import subprocess
import tempfile
import zipfile

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from validate_preliminary_review_v4 import (
    ROOT,
    REPO,
    WORK,
    SOURCE,
    WORKBOOK,
    require,
    sha256,
    load_json,
)

from import_preliminary_review_v4 import (
    RUBRIC,
    write_json,
)

from lock_preliminary_review_v4 import (
    IMPORT_DIR,
    LOCK_DIR,
    IMPORT_FILES,
    verify_import,
    verify_snapshot,
)


OUTPUT = (
    WORK
    / "human-validation"
    / "reproducibility-v4"
)

ARCHIVE_NAME = (
    "laravel-v4-preliminary-review-evidence.zip"
)

MANIFEST_NAME = "archive-manifest.json"

EXPECTED_LOCK_HASH = (
    "d1c19b1912c08130e324c2e5979118f7"
    "2bb73f1836c2238616d1da304d5a5348"
)

EXPECTED_DISTRIBUTION = {
    "COMPLIANT": 855,
    "VIOLATED": 62,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 20,
}

TOOLS = ROOT / "tools"

TOOL_FILES = [
    "validate_preliminary_review_v4.py",
    "import_preliminary_review_v4.py",
    "lock_preliminary_review_v4.py",
    "archive_preliminary_review_v4.py",
]

EVIDENCE_HASHES = {
    "php-lint-evidence.json":
        "83ba4ff747eca031f674f74815127d8ad1bd84fc3a8f32a263ddefe575dc4c51",

    "pint-evidence.json":
        "52cb15db0c8b0e922b17f99995ddb3b7ab2d8a8247b16c1c90c74470632ae1ea",
}


def git_command(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=REPO,
        text=True,
        encoding="utf-8",
    ).strip()


def verify_final_review():
    manifest_path = LOCK_DIR / "lock-manifest.json"

    require(
        sha256(manifest_path) == EXPECTED_LOCK_HASH,
        "Original lock manifest checksum mismatch.",
    )

    imported = verify_import()
    locked = verify_snapshot(LOCK_DIR)

    for field in (
        "count",
        "decisions",
        "distribution",
        "input_checksums",
    ):
        require(
            locked[field] == imported[field],
            f"Locked review mismatch: {field}",
        )

    require(
        locked["count"] == 990,
        "Invalid locked review count.",
    )

    require(
        locked["decisions"] == {
            "ACCEPT": 984,
            "REVISE": 6,
        },
        "Unexpected review decisions.",
    )

    require(
        locked["distribution"]
        == EXPECTED_DISTRIBUTION,
        "Unexpected label distribution.",
    )

    require(
        locked["outstanding_reconciliations"] == 4,
        "Unexpected reconciliation count.",
    )

    for filename in IMPORT_FILES:
        require(
            sha256(LOCK_DIR / filename)
            == sha256(IMPORT_DIR / filename),
            f"Locked file differs from import: {filename}",
        )

    return locked


def find_verified_file(directory, name, expected_hash):
    matches = [
        path
        for path in directory.rglob(name)
        if path.is_file()
        and sha256(path) == expected_hash
    ]

    require(
        bool(matches),
        f"Verified evidence not found: {name}",
    )

    return sorted(matches)[0]


def collect_sources():
    source = load_json(SOURCE)
    corpus = load_json(ROOT / "corpus.json")

    files = {
        SOURCE,
        WORKBOOK,
        RUBRIC,
        ROOT / "corpus.json",
        REPO / "tests/test_preliminary_review_v4.py",
    }

    # Preserve the rubric approval and freeze evidence.

    freeze = (
        RUBRIC.parent
        / "rubrik-laravel-12-v4.freeze.json"
    )

    decision = (
        RUBRIC.parent
        / "rapat-keputusan-rubrik-v3.md"
    )

    require(
        sha256(freeze)
        == source["freeze_manifest_sha256"],
        "Freeze manifest checksum mismatch.",
    )

    require(
        sha256(decision)
        == source["decision_record_sha256"],
        "Decision record checksum mismatch.",
    )

    files.update({freeze, decision})

    # Include all bound controller and spec files.

    for case in corpus["cases"]:
        for key in ("controller", "spec"):
            path = ROOT / case[key]

            require(
                sha256(path)
                == case[f"{key}_sha256"],
                f"Corpus source mismatch: {case['case_id']}",
            )

            files.add(path)

    # Include the original and checkpoint workbooks.

    for name in (
        "corpus-human-validation.xlsx",
        "corpus-human-validation-checkpoint.xlsx",
    ):
        files.add(WORKBOOK.parent / name)

    # Preserve the annotation reconciliation history.

    evidence_root = (
        WORK / "reference-verification"
    )

    for name, digest in (
        source["source_sha256"].items()
    ):
        files.add(
            find_verified_file(
                evidence_root,
                name,
                digest,
            )
        )

    for name, digest in EVIDENCE_HASHES.items():
        files.add(
            find_verified_file(
                evidence_root,
                name,
                digest,
            )
        )

    # Include approved interpretation artifacts.

    for name in (
        "applied-decisions.json",
        "interpretation-manifest.json",
        "unresolved-labels.json",
        "SHA256SUMS.json",
    ):
        files.add(SOURCE.parent / name)

    # Preserve imported and locked outputs.

    for name in IMPORT_FILES:
        files.add(IMPORT_DIR / name)
        files.add(LOCK_DIR / name)

    files.add(LOCK_DIR / "lock-manifest.json")

    # Include the tooling used by this workflow.

    for name in TOOL_FILES:
        files.add(TOOLS / name)

    sources = {}

    for path in sorted(files):
        require(
            path.is_file(),
            f"Required source missing: {path}",
        )

        relative = (
            path.resolve()
            .relative_to(REPO.resolve())
            .as_posix()
        )

        sources[relative] = {
            "sha256": sha256(path),
            "size_bytes": path.stat().st_size,
        }

    return sources


def verify_archive(archive_path):
    with zipfile.ZipFile(archive_path, "r") as archive:
        names = archive.namelist()

        require(
            len(names) == len(set(names)),
            "Duplicate archive members.",
        )

        require(
            archive.testzip() is None,
            "ZIP integrity check failed.",
        )

        manifest = json.loads(
            archive.read(MANIFEST_NAME)
        )

        sources = manifest["files"]

        require(
            set(names)
            == set(sources) | {MANIFEST_NAME},
            "Archive member mismatch.",
        )

        for name, metadata in sources.items():
            data = archive.read(name)

            digest = hashlib.sha256(
                data
            ).hexdigest()

            require(
                digest == metadata["sha256"],
                f"Archived checksum mismatch: {name}",
            )

            require(
                len(data) == metadata["size_bytes"],
                f"Archived size mismatch: {name}",
            )

        require(
            manifest["ground_truth_finalized"]
            is False,
            "Invalid archive ground truth status.",
        )

        return manifest


def create_archive():
    require(
        not OUTPUT.exists(),
        "Evidence archive already exists.",
    )

    locked = verify_final_review()
    sources = collect_sources()

    manifest = {
        "archive_type":
            "preliminary_review_reproducibility",

        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "corpus_id":
            "laravel-12-v1-development",

        "rubric": "laravel-12-v4",

        "git_commit": git_command(
            "rev-parse", "HEAD"
        ),

        "git_branch": git_command(
            "branch", "--show-current"
        ),

        "python_version":
            platform.python_version(),

        "openpyxl_version":
            version("openpyxl"),

        "lock_manifest_sha256":
            EXPECTED_LOCK_HASH,

        "review_type":
            "researcher_preliminary_ai_assisted",

        "count": locked["count"],
        "decisions": locked["decisions"],
        "distribution": locked["distribution"],

        "outstanding_reconciliations": 4,

        "independent_review_completed": False,
        "ground_truth_finalized": False,
        "frozen": False,
        "held_out": False,

        "restricted_internal_archive": True,
        "authorized_for_blind_review": False,

        "file_count": len(sources),
        "files": sources,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(
        dir=OUTPUT.parent
    ) as temporary:

        stage = Path(temporary) / "archive"
        stage.mkdir()

        archive_path = stage / ARCHIVE_NAME

        with zipfile.ZipFile(
            archive_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:

            for name in sorted(sources):
                archive.write(
                    REPO / name,
                    arcname=name,
                )

            archive.writestr(
                MANIFEST_NAME,
                json.dumps(
                    manifest,
                    ensure_ascii=False,
                    indent=2,
                ) + "\n",
            )

        verified = verify_archive(
            archive_path
        )

        require(
            verified == manifest,
            "Archive manifest mismatch.",
        )

        require(
            sources == collect_sources(),
            "Source files changed during archiving.",
        )

        verify_final_review()

        digest = sha256(archive_path)

        write_json(
            stage / MANIFEST_NAME,
            manifest,
        )

        (stage / "SHA256SUMS.txt").write_text(
            f"{digest}  {ARCHIVE_NAME}\n",
            encoding="utf-8",
        )

        require(
            not OUTPUT.exists(),
            "Evidence archive already exists.",
        )

        stage.rename(OUTPUT)

    return manifest, digest


def main():
    manifest, digest = create_archive()

    print("CF.5 final review verification: PASS")
    print("Locked pairs:", manifest["count"])
    print("Approved revisions: 6/6 PASS")
    print("Reconciliation records: 4")
    print("Original lock checksum: PASS")

    print("CF.6 archive creation: PASS")
    print(
        "Archived source files:",
        manifest["file_count"],
    )
    print("Archived file checksums: PASS")
    print("ZIP integrity: PASS")
    print("Archive SHA256:", digest)

    print("Independent review completed: NO")
    print("Ground truth finalized: NO")
    print("Corpus frozen: NO")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()