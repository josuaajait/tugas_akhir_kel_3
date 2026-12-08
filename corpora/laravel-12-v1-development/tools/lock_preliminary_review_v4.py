
import shutil
import tempfile

from datetime import datetime, timezone
from pathlib import Path

from validate_preliminary_review_v4 import (
    WORK,
    SOURCE,
    require,
    sha256,
    load_json,
    validate_review,
)

from import_preliminary_review_v4 import (
    OUTPUT as IMPORT_DIR,
    input_checksums,
    verify_approved_decisions,
    build_reconciliation_records,
    write_json,
)


LOCK_DIR = WORK / "human-validation/preliminary-locked-v4"

IMPORT_FILES = {
    "preliminary-labels.json",
    "pending-reconciliations.json",
    "import-manifest.json",
}

PAYLOAD_FILES = IMPORT_FILES - {"import-manifest.json"}

STATUS_FLAGS = {
    "status": "PRELIMINARY_AI_ASSISTED",
    "independent_blind_annotation": False,
    "independent_review_completed": False,
    "independent_accuracy_evidence": False,
    "ground_truth_finalized": False,
    "protocol_compatible_as_final_ground_truth": False,
    "critic_predictions_used": False,
    "frozen": False,
    "held_out": False,
    "team_ratification": "OUTSTANDING",
}


def directory_checksums(directory, filenames):
    return {
        name: sha256(directory / name)
        for name in sorted(filenames)
    }


def verify_status(data):
    for key, expected in STATUS_FLAGS.items():
        require(
            key in data
            and type(data[key]) is type(expected)
            and data[key] == expected,
            f"Invalid status flag: {key}",
        )


def verify_import():
    require(
        IMPORT_DIR.is_dir(),
        "Import directory not found.",
    )

    require(
        {p.name for p in IMPORT_DIR.iterdir()} == IMPORT_FILES,
        "Unexpected import directory contents.",
    )

    manifest = load_json(
        IMPORT_DIR / "import-manifest.json"
    )

    payload = load_json(
        IMPORT_DIR / "preliminary-labels.json"
    )

    reconciliation = load_json(
        IMPORT_DIR / "pending-reconciliations.json"
    )

    current_inputs = input_checksums()

    require(
        manifest["input_checksums"] == current_inputs,
        "Import input checksum mismatch.",
    )

    require(
        manifest["output_checksums"]
        == directory_checksums(IMPORT_DIR, PAYLOAD_FILES),
        "Imported output checksum mismatch.",
    )

    verify_status(manifest)
    verify_status(payload)

    result = validate_review()

    reviewers = verify_approved_decisions(result)

    records = build_reconciliation_records(
        result["labels"]
    )

    require(
        reconciliation == {
            "count": len(records),
            "records": records,
        },
        "Reconciliation records mismatch.",
    )

    require(
        manifest["outstanding_reconciliations"] == 4,
        "Unexpected reconciliation count.",
    )

    require(
        manifest["reviewers_recorded_in_workbook"]
        == reviewers,
        "Reviewer metadata mismatch.",
    )

    for field in ("count", "decisions", "distribution"):
        require(
            manifest[field] == result[field]
            and payload[field] == result[field],
            f"Import summary mismatch: {field}",
        )

    source = load_json(SOURCE)

    require(
        source["rubric_sha256"]
        == current_inputs["rubric_sha256"],
        "Frozen rubric checksum mismatch.",
    )

    references = {
        (row["case_id"], row["rule_id"]): row
        for row in source["labels"]
    }

    expected_rows = []

    for row in result["labels"]:
        key = (row["case_id"], row["rule_id"])
        original = references[key]

        related = [
            record["record_id"]
            for record in records
            if record["case_id"] == row["case_id"]
            and row["rule_id"] in record["rule_ids"]
        ]

        expected_rows.append({
            **row,
            "origin": original["origin"],
            "reference_reason": original["reason"],
            "reference_evidence": original["evidence"],
            "reference_annotation_method":
                original["annotation_method"],
            "reconciliation_records": related,
            "team_ratification_pending": bool(related),
        })

    require(
        payload["labels"] == expected_rows,
        "Imported labels differ from validated workbook.",
    )

    for data in (manifest, payload):
        require(
            data["corpus_id"] == source["corpus_id"]
            and data["rubric"] == "laravel-12-v4",
            "Corpus or rubric identity mismatch.",
        )

    return {
        "count": result["count"],
        "decisions": result["decisions"],
        "distribution": result["distribution"],
        "input_checksums": current_inputs,
        "import_checksums": directory_checksums(
            IMPORT_DIR,
            IMPORT_FILES,
        ),
    }


def verify_snapshot(directory):
    require(
        directory.is_dir(),
        "Locked snapshot not found.",
    )

    require(
        {p.name for p in directory.iterdir()}
        == IMPORT_FILES | {"lock-manifest.json"},
        "Unexpected snapshot contents.",
    )

    manifest = load_json(
        directory / "lock-manifest.json"
    )

    verify_status(manifest)

    require(
        manifest["snapshot_locked"] is True,
        "Snapshot is not marked as locked.",
    )

    require(
        manifest["file_checksums"]
        == directory_checksums(directory, IMPORT_FILES),
        "Locked snapshot checksum mismatch.",
    )

    return manifest


def lock_review():
    require(
        not LOCK_DIR.exists(),
        "Locked snapshot already exists.",
    )

    verified = verify_import()

    manifest = {
        **STATUS_FLAGS,
        "snapshot_type": "preliminary_review_snapshot",
        "snapshot_locked": True,
        "corpus_id": "laravel-12-v1-development",
        "rubric": "laravel-12-v4",
        "locked_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "count": verified["count"],
        "decisions": verified["decisions"],
        "distribution": verified["distribution"],
        "outstanding_reconciliations": 4,
        "input_checksums": verified["input_checksums"],
        "file_checksums": verified["import_checksums"],
    }

    LOCK_DIR.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(
        dir=LOCK_DIR.parent
    ) as temporary:

        stage = Path(temporary) / "locked"
        stage.mkdir()

        for filename in sorted(IMPORT_FILES):
            shutil.copyfile(
                IMPORT_DIR / filename,
                stage / filename,
            )

        write_json(
            stage / "lock-manifest.json",
            manifest,
        )

        verify_snapshot(stage)

        require(
            verified["input_checksums"]
            == input_checksums(),
            "Input files changed during locking.",
        )

        require(
            verified["import_checksums"]
            == directory_checksums(
                IMPORT_DIR,
                IMPORT_FILES,
            ),
            "Import files changed during locking.",
        )

        require(
            not LOCK_DIR.exists(),
            "Locked snapshot already exists.",
        )

        stage.rename(LOCK_DIR)

    return verify_snapshot(LOCK_DIR)


def main():
    manifest = lock_review()

    print("Import integrity: PASS")
    print("Workbook-to-JSON comparison: PASS")
    print("Approved revisions: 6/6 PASS")
    print("Reconciliation integrity: PASS")
    print("Snapshot checksums: PASS")
    print("Locked pairs:", manifest["count"])
    print("Decisions:", manifest["decisions"])
    print("Distribution:", manifest["distribution"])
    print("Outstanding reconciliations: 4")
    print("Preliminary snapshot locked: YES")
    print("Ground truth finalized: NO")
    print("Corpus frozen: NO")

    print(
        "Lock manifest SHA256:",
        sha256(LOCK_DIR / "lock-manifest.json"),
    )

    print("Output:", LOCK_DIR)


if __name__ == "__main__":
    main()