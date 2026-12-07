
"""Safely restore protected working-tree bytes to the T5 baseline."""

from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import tempfile

from verify_historical_compatibility import (
    ROOT,
    BASELINE,
    PROTECTED_PATHS,
    git,
    git_text,
    require,
    load_baseline_tree,
    verify_protected_sources,
    verify_engine
)

from diagnose_source_bytes import classify_difference


# Set True only after reviewing the dry-run result.
APPLY = False


def digest(content):

    return hashlib.sha256(content).hexdigest()


def verify_index(baseline):

    raw = git(
        "ls-files",
        "--stage",
        "-z",
        "--",
        *PROTECTED_PATHS
    )

    indexed = {}

    for entry in raw.split(b"\0"):

        if not entry:

            continue

        metadata, filename = entry.split(b"\t", 1)

        mode, object_id, stage = (
            metadata.decode("ascii").split()
        )

        name = filename.decode("utf-8")

        require(
            stage == "0",
            f"Unmerged protected file: {name}"
        )

        require(
            name not in indexed,
            f"Duplicate index entry: {name}"
        )

        indexed[name] = object_id

    require(
        indexed == baseline,
        "Protected Git index differs from baseline."
    )


def main():

    require(
        git_text("branch", "--show-current")
        == "johannes-t5-feedback",
        "Unexpected active branch."
    )

    require(
        git_text("rev-parse", "HEAD") == BASELINE,
        "Unexpected HEAD commit."
    )

    baseline = load_baseline_tree()

    verify_index(baseline)

    untracked = git(
        "ls-files",
        "--others",
        "--exclude-standard",
        "-z",
        "--",
        *PROTECTED_PATHS
    )

    require(
        not untracked,
        "Unexpected untracked protected files."
    )

    planned = []

    identical = 0

    for filename, object_id in sorted(
        baseline.items()
    ):

        path = ROOT / filename

        require(
            path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(ROOT),
            f"Missing or unsafe file: {filename}"
        )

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

        require(
            status != "CONTENT_DIFFERENCE",
            f"Content difference detected: {filename}"
        )

        if status == "BYTE_IDENTICAL":

            identical += 1

            continue

        planned.append({
            "filename": filename,
            "path": path,
            "original": actual,
            "expected": expected
        })

    print("=" * 75)
    print("T5 BASELINE BYTE RESTORATION")
    print("=" * 75)

    print("Baseline:", BASELINE)
    print("Protected files:", len(baseline))
    print("Already identical:", identical)
    print("Files requiring restoration:", len(planned))
    print("Content differences: 0")
    print("Protected index verification: PASS")

    if not planned:

        verify_protected_sources(baseline)
        engine = verify_engine(baseline)

        print("All protected files already identical.")
        print("Engine SHA256:", engine["current_digest"])

        return

    if not APPLY:

        print()
        print("Mode: DRY RUN")
        print("Files modified: 0")
        print("Restoration plan: PASS")

        return

    backup = Path(
        tempfile.mkdtemp(
            prefix="t5-protected-byte-backup-",
            dir=ROOT.parent
        )
    )

    manifest = {
        "baseline": BASELINE,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "files": {}
    }

    # Complete and verify all backups before restoring.
    for item in planned:

        destination = backup / item["filename"]

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        destination.write_bytes(
            item["original"]
        )

        require(
            destination.read_bytes()
            == item["original"],
            f"Backup verification failed: {item['filename']}"
        )

        manifest["files"][item["filename"]] = {
            "original_sha256": digest(item["original"]),
            "baseline_sha256": digest(item["expected"])
        }

    manifest_path = backup / "backup-manifest.json"

    with manifest_path.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=2
        )

        file.write("\n")

    print()
    print("Backup directory:", backup)
    print("Backup verification: PASS")

    # Recheck all inputs before making any changes.
    verify_index(baseline)

    for item in planned:

        require(
            item["path"].read_bytes()
            == item["original"],
            f"File changed after planning: {item['filename']}"
        )

    restored = []

    try:

        for item in planned:

            require(
                item["path"].read_bytes()
                == item["original"],
                f"File changed during restoration: {item['filename']}"
            )

            restored.append(item)

            item["path"].write_bytes(
                item["expected"]
            )

            require(
                item["path"].read_bytes()
                == item["expected"],
                f"Restoration failed: {item['filename']}"
            )

        verified = verify_protected_sources(
            baseline
        )

        verify_index(baseline)

        engine = verify_engine(baseline)

    except (Exception, KeyboardInterrupt):

        print("Restoration interrupted.")
        print("Recovery backup:", backup)

        for item in reversed(restored):

            current = item["path"].read_bytes()

            if current == item["expected"]:

                item["path"].write_bytes(
                    item["original"]
                )

            elif current != item["original"]:

                print(
                    "Manual recovery required:",
                    item["filename"]
                )

        raise

    print()
    print("=" * 75)
    print("RESTORATION SUMMARY")
    print("=" * 75)

    print("Files restored:", len(restored))
    print("Byte-identical files:", len(verified))
    print("Engine files:", engine["file_count"])
    print("Baseline SHA256:", engine["baseline_digest"])
    print("Current SHA256:", engine["current_digest"])
    print("Engine fingerprint: PASS")
    print("Protected Git index unchanged: PASS")
    print("Production logic modified: NO")
    print("Git commits modified: NO")
    print("Candidate execution: NO")
    print("Backup retained:", backup)
    print("Baseline byte restoration: PASS")


if __name__ == "__main__":

    main()
