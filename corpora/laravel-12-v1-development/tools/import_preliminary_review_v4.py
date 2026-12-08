
import json
import tempfile

from datetime import datetime, timezone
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
    validate_review,
)


OUTPUT = WORK / "human-validation/preliminary-import-v4"

RUBRIC = (
    REPO
    / "evaluation/laravel-rubric"
    / "rubrik-laravel-12-v4.md"
)

EXPECTED_REVISIONS = {
    ("SYN-006", "LV-I02"),
    ("SYN-016", "LV-I02"),
    ("SYN-024", "LV-S07"),
    ("EDGE-006", "LV-I02"),
    ("EDGE-008", "LV-S07"),
    ("QWN-008", "LV-R01"),
}

EXPECTED_DISTRIBUTION = {
    "COMPLIANT": 855,
    "VIOLATED": 62,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 20,
}

RECONCILIATIONS = [
    {
        "record_id": "REC-001",
        "case_id": "SYN-006",
        "rule_ids": ["LV-I01", "LV-I02"],
        "preliminary_decision": {
            "LV-I01": "VIOLATED",
            "LV-I02": "COMPLIANT",
        },
        "reason": (
            "Attribute the shared raw-input defect "
            "to LV-I01 under K-1."
        ),
    },
    {
        "record_id": "REC-002",
        "case_id": "SYN-016",
        "rule_ids": ["LV-V01", "LV-I01"],
        "preliminary_decision": {
            "LV-V01": "VIOLATED",
            "LV-I01": "VIOLATED",
        },
        "reason": (
            "Validation order and persistence data "
            "provenance are treated as distinct defects."
        ),
    },
    {
        "record_id": "REC-004",
        "case_id": "EDGE-005",
        "rule_ids": ["LV-V01", "LV-I01"],
        "preliminary_decision": {
            "LV-V01": "VIOLATED",
            "LV-I01": "VIOLATED",
        },
        "reason": (
            "Ineffective validation and persistence "
            "using getData() require separate corrections."
        ),
    },
    {
        "record_id": "REC-007",
        "case_id": "QWN-008",
        "rule_ids": ["LV-V02", "LV-V03"],
        "preliminary_decision": {
            "LV-V02": "VIOLATED",
            "LV-V03": "VIOLATED",
        },
        "reason": (
            "Field coverage and unique validation "
            "attribution require team ratification."
        ),
    },
]


def write_json(path, data):
    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def input_checksums():
    return {
        "workbook_sha256": sha256(WORKBOOK),
        "reference_sha256": sha256(SOURCE),
        "corpus_sha256": sha256(ROOT / "corpus.json"),
        "rubric_sha256": sha256(RUBRIC),
    }


def verify_approved_decisions(result):
    require(
        result["count"] == 990,
        "Unexpected review count.",
    )

    require(
        result["decisions"] == {
            "ACCEPT": 984,
            "REVISE": 6,
        },
        "Unexpected decision distribution.",
    )

    require(
        result["distribution"] == EXPECTED_DISTRIBUTION,
        "Unexpected label distribution.",
    )

    revisions = {
        (row["case_id"], row["rule_id"])
        for row in result["labels"]
        if row["decision"] == "REVISE"
    }

    require(
        revisions == EXPECTED_REVISIONS,
        "Revisions differ from approved decisions.",
    )

    for row in result["labels"]:
        if row["decision"] == "REVISE":
            require(
                row["reference_label"] == "VIOLATED"
                and row["label"] == "COMPLIANT",
                "Unexpected label transition.",
            )

    reviewers = {
        row["reviewer_name"]
        for row in result["labels"]
    }

    require(
        len(reviewers) == 1,
        "Expected one preliminary researcher.",
    )

    return sorted(reviewers)


def build_reconciliation_records(rows):
    lookup = {
        (row["case_id"], row["rule_id"]): row
        for row in rows
    }

    records = []

    for record in RECONCILIATIONS:
        for rule_id, expected_label in (
            record["preliminary_decision"].items()
        ):
            key = (record["case_id"], rule_id)

            require(
                key in lookup
                and lookup[key]["label"] == expected_label,
                f"Reconciliation mismatch: {key}",
            )

        records.append({
            **record,
            "researcher_approval": True,
            "team_ratified": False,
            "status": "PENDING_TEAM_RATIFICATION",
        })

    return records


def import_review():
    require(
        not OUTPUT.exists(),
        "Import already exists. Existing data preserved.",
    )

    before = input_checksums()

    source = load_json(SOURCE)

    require(
        source["rubric_sha256"] == before["rubric_sha256"],
        "Frozen rubric checksum mismatch.",
    )

    result = validate_review()

    reviewers = verify_approved_decisions(result)

    records = build_reconciliation_records(
        result["labels"]
    )

    references = {
        (row["case_id"], row["rule_id"]): row
        for row in source["labels"]
    }

    imported = []

    for row in result["labels"]:
        key = (row["case_id"], row["rule_id"])
        original = references[key]

        related_records = [
            record["record_id"]
            for record in records
            if record["case_id"] == row["case_id"]
            and row["rule_id"] in record["rule_ids"]
        ]

        imported.append({
            **row,
            "origin": original["origin"],
            "reference_reason": original["reason"],
            "reference_evidence": original["evidence"],
            "reference_annotation_method": (
                original["annotation_method"]
            ),
            "reconciliation_records": related_records,
            "team_ratification_pending": bool(related_records),
        })

    status = {
        "status": "PRELIMINARY_AI_ASSISTED",
        "review_type": "researcher_preliminary_ai_assisted",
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

    payload = {
        "corpus_id": source["corpus_id"],
        "corpus_version": source["corpus_version"],
        "rubric": "laravel-12-v4",
        **status,
        "count": len(imported),
        "decisions": result["decisions"],
        "distribution": result["distribution"],
        "labels": imported,
    }

    manifest = {
        "corpus_id": source["corpus_id"],
        "rubric": "laravel-12-v4",
        **status,
        "imported_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "reviewers_recorded_in_workbook": reviewers,
        "approval_date": "2026-12-08",
        "approval_channel": "researcher_chat_confirmation",
        "count": len(imported),
        "decisions": result["decisions"],
        "distribution": result["distribution"],
        "outstanding_reconciliations": len(records),
        "input_checksums": before,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(
        dir=OUTPUT.parent
    ) as temporary:

        stage = Path(temporary) / "import"
        stage.mkdir()

        write_json(
            stage / "preliminary-labels.json",
            payload,
        )

        write_json(
            stage / "pending-reconciliations.json",
            {
                "count": len(records),
                "records": records,
            },
        )

        manifest["output_checksums"] = {
            path.name: sha256(path)
            for path in sorted(stage.iterdir())
        }

        write_json(
            stage / "import-manifest.json",
            manifest,
        )

        require(
            before == input_checksums(),
            "Input files changed during import.",
        )

        require(
            not OUTPUT.exists(),
            "Output already exists.",
        )

        stage.rename(OUTPUT)

    return manifest


def main():
    manifest = import_review()

    print("Review import: PASS")
    print("Approved revisions: 6/6 PASS")
    print("Imported pairs:", manifest["count"])
    print("Decisions:", manifest["decisions"])
    print("Distribution:", manifest["distribution"])
    print(
        "Outstanding reconciliations:",
        manifest["outstanding_reconciliations"],
    )
    print("Independent review completed: NO")
    print("Ground truth finalized: NO")
    print("Corpus frozen: NO")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()