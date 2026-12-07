
from copy import deepcopy
from pathlib import Path
import tempfile

from validate_annotations import (
    ROOT, REPO, require, sha256,
    load_json, validate_sources
)

from reconcile_reference_annotations import (
    DESTINATION, RULE_IDS, LABELS,
    distribution, distribution_by_origin, write_json
)


SOURCE = DESTINATION

OUTPUT = SOURCE.parent / "approved-interpretations-v4"

RUBRIC_DIR = REPO / "evaluation" / "laravel-rubric"

FREEZE = RUBRIC_DIR / "rubrik-laravel-12-v4.freeze.json"

RUBRIC_HASH = (
    "df9d17b92457ac65fc2605a3501279e3d"
    "4c395f52f3794d8f1b22d341ece42a1"
)

DECISION_HASH = (
    "cd00fae7625a59ea24f835a8d15a1fe04"
    "3dd3032c40cea3ba3b16677f9a03613"
)

SOURCE_HASHES = {
    "reconciled-labels.json":
        "002f3dc4207a824c6025110f64066b0870cf7773f1e806f976047881681c83ab",
    "label-changes.json":
        "7cecc0717993ca573ecdc566c4a39ceafdd3791873374c36776eb6b31afa29de",
    "pending-interpretations.json":
        "fbd67b71af8c0e761b9bf3afec027c0db173abd73df1a247c23c748120a62043",
    "unresolved-labels.json":
        "8a351421211c9fd02eb7e19598ae31a1be79c68017ed1e651da689b5abfa2730",
    "reconciliation-manifest.json":
        "60d29bba6e377e97da861077a113a147bb30b7aa53312136f58e1f39f4fc155d"
}

BEFORE_COUNTS = {
    "COMPLIANT": 846,
    "VIOLATED": 68,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 23
}

AFTER_COUNTS = {
    "COMPLIANT": 849,
    "VIOLATED": 68,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 20
}

DECISIONS = {
    ("SYN-020", "LV-R01"): {
        "decision": "DEC-T2-005 / K-2",
        "reason": (
            "Response structure is compliant. "
            "The preceding debugging call is attributed "
            "to LV-R02."
        )
    },
    ("SYN-024", "LV-R01"): {
        "decision": "DEC-T2-006 / K-3",
        "reason": (
            "Existing assessable CRUD actions satisfy "
            "the response rule. Missing actions are "
            "attributed to LV-S04."
        )
    },
    ("EDGE-005", "LV-V04"): {
        "decision": "DEC-T2-009 / K-4 / T3.2",
        "reason": (
            "Ineffective validation is attributed "
            "to the mandatory core of LV-V01. "
            "The same defect is not counted again "
            "under LV-V04."
        )
    }
}


def pair(row):
    return row["case_id"], row["rule_id"]


def validate_freeze():
    record = load_json(FREEZE)

    require(
        record["rubric"] == "rubrik-laravel-12-v4.md"
        and record["decision_record"]
        == "rapat-keputusan-rubrik-v3.md",
        "Unexpected freeze document names."
    )

    require(
        record["meeting_date"] == "2026-12-07",
        "Unexpected approval date."
    )

    require(
        record["rubric_sha256"] == RUBRIC_HASH
        and record["decision_record_sha256"]
        == DECISION_HASH,
        "Unexpected approved fingerprints."
    )

    require(
        sha256(RUBRIC_DIR / record["rubric"])
        == RUBRIC_HASH,
        "Frozen rubric checksum mismatch."
    )

    require(
        sha256(RUBRIC_DIR / record["decision_record"])
        == DECISION_HASH,
        "Frozen decision record checksum mismatch."
    )

    return record


def validate_source_package():
    require(
        load_json(SOURCE / "SHA256SUMS.json")
        == SOURCE_HASHES,
        "Historical checksum manifest mismatch."
    )

    for name, expected in SOURCE_HASHES.items():
        require(
            sha256(SOURCE / name) == expected,
            f"Historical evidence changed: {name}"
        )

    manifest = load_json(
        SOURCE / "reconciliation-manifest.json"
    )

    require(
        sha256(ROOT / "corpus.json")
        == manifest["source_corpus_sha256"],
        "Corpus fingerprint mismatch."
    )

    validate_sources()

    return load_json(
        SOURCE / "reconciled-labels.json"
    )


def apply_decisions(rows, case_ids):
    require(
        len(case_ids) == 45,
        "Unexpected corpus size."
    )

    expected_pairs = {
        (case_id, rule)
        for case_id in case_ids
        for rule in RULE_IDS
    }

    indexed = {pair(row): row for row in rows}

    require(
        len(rows) == len(indexed) == 990
        and set(indexed) == expected_pairs,
        "Invalid annotation matrix."
    )

    require(
        all(row["label"] in LABELS for row in rows),
        "Invalid reference label."
    )

    require(
        distribution(rows) == BEFORE_COUNTS,
        "Unexpected source distribution."
    )

    for row in rows:
        require(
            row["human_review_attested"] is False
            and row["reviewer_name"] is None
            and row["reviewed_at"] is None,
            "Unexpected human review attribution."
        )

    require(
        indexed[("EDGE-005", "LV-V01")]["label"]
        == "VIOLATED",
        "Expected LV-V01 attribution is missing."
    )

    updated = deepcopy(rows)
    changes = []

    for row in updated:
        key = pair(row)

        if key not in DECISIONS:
            continue

        require(
            row["label"] == "UNDETERMINED",
            f"Unexpected previous label: {key}"
        )

        require(
            row["reconciliation"]["interpretation_pending"]
            is True,
            f"Expected pending interpretation: {key}"
        )

        decision = DECISIONS[key]

        change = {
            "case_id": row["case_id"],
            "rule_id": row["rule_id"],
            "old_label": row["label"],
            "new_label": "COMPLIANT",
            "old_reason": row["reason"],
            "new_reason": decision["reason"],
            "decision": decision["decision"],
            "controller_sha256": row["controller_sha256"],
            "spec_sha256": row["spec_sha256"],
            "rubric_sha256": RUBRIC_HASH,
            "decision_record_sha256": DECISION_HASH
        }

        row["label"] = "COMPLIANT"
        row["reason"] = decision["reason"]
        row["annotation_method"] = (
            "approved_interpretation_applied"
        )

        row["approved_interpretation"] = change

        changes.append(change)

    require(
        len(changes) == 3,
        "Expected exactly three label changes."
    )

    require(
        distribution(updated) == AFTER_COUNTS,
        "Unexpected resulting distribution."
    )

    unresolved = [
        row for row in updated
        if row["label"] == "UNDETERMINED"
    ]

    require(
        len(unresolved) == 20
        and all(
            row["case_id"] == "SYN-023"
            for row in unresolved
        ),
        "Unexpected unresolved labels."
    )

    return updated, changes, unresolved


def run():
    require(
        not OUTPUT.exists(),
        "Output already exists. Refusing overwrite."
    )

    freeze = validate_freeze()
    source = validate_source_package()

    corpus = load_json(ROOT / "corpus.json")

    require(
        source["ground_truth_finalized"] is False
        and source["human_review_attested"] is False
        and corpus["frozen"] is False
        and corpus["held_out"] is False,
        "Unexpected methodology status."
    )

    case_ids = {
        case["case_id"] for case in corpus["cases"]
    }

    rows, changes, unresolved = apply_decisions(
        source["labels"], case_ids
    )

    counts = distribution(rows)

    metadata = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "source_profile": corpus["profile"],
        "interpretation_rubric": "laravel-12-v4",
        "status": "EXPLORATORY_ONLY",
        "scope": "three_approved_interpretations_only",
        "rubric_frozen": True,
        "rubric_sha256": RUBRIC_HASH,
        "decision_record_sha256": DECISION_HASH,
        "freeze_manifest_sha256": sha256(FREEZE),
        "meeting_date": freeze["meeting_date"],
        "interpretation_approval": "APPROVED",
        "source_sha256": SOURCE_HASHES,
        "human_review_attested": False,
        "human_reviewed_pairs": 0,
        "independent_blind_annotation": False,
        "independent_accuracy_evidence": False,
        "protocol_compatible_as_final_ground_truth": False,
        "ground_truth_finalized": False,
        "frozen": False,
        "held_out": False,
        "critic_predictions_used": False
    }

    manifest = {
        **metadata,
        "pair_count": len(rows),
        "changed_labels": len(changes),
        "unchanged_labels": len(rows) - len(changes),
        "before_counts": BEFORE_COUNTS,
        "after_counts": counts,
        "distribution_by_origin":
            distribution_by_origin(rows),
        "unresolved_labels": len(unresolved),
        "binary_label_count":
            counts["COMPLIANT"] + counts["VIOLATED"],
        "limitations": [
            "Only three approved interpretations applied.",
            "Remaining labels have not been re-reviewed "
            "against the complete v4 rubric.",
            "No independent human review performed.",
            "Not a finalized ground truth.",
            "No Critic predictions used."
        ]
    }

    payloads = {
        "updated-labels.json": {
            **metadata,
            "count": len(rows),
            "labels": rows
        },
        "applied-decisions.json": {
            "count": len(changes),
            "changes": changes
        },
        "unresolved-labels.json": {
            "count": len(unresolved),
            "labels": unresolved
        },
        "interpretation-manifest.json": manifest
    }

    with tempfile.TemporaryDirectory(
        prefix="approved-v4-",
        dir=OUTPUT.parent
    ) as temporary:

        staging = Path(temporary) / "payload"
        staging.mkdir()

        for name, payload in payloads.items():
            write_json(staging / name, payload)

        checksums = {
            name: sha256(staging / name)
            for name in payloads
        }

        write_json(
            staging / "SHA256SUMS.json",
            checksums
        )

        validate_freeze()
        validate_source_package()

        require(
            not OUTPUT.exists(),
            "Output already exists."
        )

        staging.rename(OUTPUT)

    for name, expected in checksums.items():
        require(
            sha256(OUTPUT / name) == expected,
            f"Output checksum mismatch: {name}"
        )

    print("Approved interpretations: 3/3")
    print("Annotation pairs:", len(rows))
    print("Changed labels:", len(changes))

    for label, count in counts.items():
        print(f"{label}: {count}")

    print("Output checksums: 4/4 PASS")
    print("Human-reviewed pairs: 0")
    print("Ground truth finalized: NO")
    print("Corpus frozen: NO")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    try:
        run()
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(
            f"Reconciliation failed: {error}"
        ) from None
