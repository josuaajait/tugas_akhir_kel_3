
from pathlib import Path
from collections import Counter
import json

from validate_annotations import (
    ROOT,
    WORK,
    DRAFT,
    RETURNED,
    VALID_LABELS,
    require,
    sha256,
    load_json,
    load_labels,
    validate_sources,
    validate_ai_draft,
    validate_human_review,
    validate_applicability
)


OUTPUT = WORK / "imported-review"


def write_json(path, data):
    with path.open(
        "w",
        encoding="utf-8",
        newline="\n"
    ) as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )
        file.write("\n")


def import_annotations():

    labels_path = RETURNED / "labels.csv"
    reviewer_path = RETURNED / "reviewer.json"

    if not labels_path.exists() and not reviewer_path.exists():
        print("Human review: PENDING")
        print("Import status: BLOCKED")
        print("Reason: Human-reviewed files are not available.")
        print("Corpus files modified: 0")
        return

    require(
        labels_path.is_file()
        and reviewer_path.is_file(),
        "Incomplete human review files."
    )

    require(
        not OUTPUT.exists(),
        "Imported review already exists."
    )

    expected_pairs, applicability, manifest = (
        validate_sources()
    )

    ai_rows = validate_ai_draft(
        expected_pairs,
        applicability,
        manifest
    )

    validate_human_review(
        ai_rows,
        expected_pairs,
        applicability
    )

    reviewed_rows = load_labels(
        labels_path,
        expected_pairs
    )

    validate_applicability(
        reviewed_rows,
        applicability
    )

    reviewer = load_json(reviewer_path)

    require(
        reviewer["attestations"][
            "did_not_use_critic_predictions"
        ] is True,
        "Review used Critic predictions. "
        "Independent evaluation eligibility requires "
        "further methodological review."
    )

    corpus = load_json(ROOT / "corpus.json")

    mapping = load_json(
        WORK / "private-case-map.json"
    )

    original_cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    review_to_original = {
        item["review_id"]: item["original_case_id"]
        for item in mapping["cases"]
    }

    imported_labels = []

    changes = []

    origin_counts = {}

    for key, reviewed in reviewed_rows.items():

        review_id, rule_id = key

        original_id = review_to_original[
            review_id
        ]

        original = original_cases[original_id]

        previous = ai_rows[key]

        changed = (
            previous["label"] != reviewed["label"]
        )

        entry = {
            "case_id": original_id,
            "review_id": review_id,
            "origin": original["origin"],
            "rule_id": rule_id,
            "label": reviewed["label"],
            "reason": reviewed["reason"],
            "reference": reviewed["reference"],
            "reviewer_name": reviewed["reviewer_name"],
            "reviewed_at": reviewed["reviewed_at"],
            "ai_proposed_label": previous["label"],
            "label_changed": changed,
            "controller_sha256": original[
                "controller_sha256"
            ],
            "spec_sha256": original[
                "spec_sha256"
            ]
        }

        imported_labels.append(entry)

        origin = original["origin"]

        if origin not in origin_counts:
            origin_counts[origin] = Counter()

        origin_counts[origin][reviewed["label"]] += 1

        if changed:
            changes.append({
                "case_id": original_id,
                "review_id": review_id,
                "rule_id": rule_id,
                "ai_label": previous["label"],
                "reviewed_label": reviewed["label"],
                "ai_reason": previous["reason"],
                "reviewed_reason": reviewed["reason"],
                "reviewer_name": reviewed["reviewer_name"],
                "reviewed_at": reviewed["reviewed_at"]
            })

    require(
        len(imported_labels) == 990,
        "Unexpected imported label count."
    )

    imported_pairs = {
        (item["case_id"], item["rule_id"])
        for item in imported_labels
    }

    expected_original_pairs = {
        (case_id, rule_id)
        for case_id in original_cases
        for rule_id in corpus["rule_ids"]
    }

    require(
        imported_pairs == expected_original_pairs,
        "Original case-rule mapping mismatch."
    )

    counts = Counter(
        item["label"]
        for item in imported_labels
    )

    unresolved = [
        item for item in imported_labels
        if item["label"] == "UNDETERMINED"
    ]

    require(
        corpus["frozen"] is False,
        "Corpus is already frozen."
    )

    OUTPUT.mkdir(
        parents=True,
        exist_ok=False
    )

    write_json(
        OUTPUT / "reviewed-labels.json",
        {
            "corpus_id": corpus["corpus_id"],
            "profile": corpus["profile"],
            "status": "HUMAN_REVIEW_IMPORTED",
            "final_ground_truth": False,
            "frozen": False,
            "held_out": False,
            "annotation_method": (
                "ai_assisted_human_review"
            ),
            "independent_blind_annotation": False,
            "human_review_attested_by_reviewer": True,
            "total_pairs": len(imported_labels),
            "labels": imported_labels
        }
    )

    write_json(
        OUTPUT / "label-changes.json",
        {
            "total_pairs": len(imported_labels),
            "changed_labels": len(changes),
            "unchanged_labels": (
                len(imported_labels) - len(changes)
            ),
            "changes": changes
        }
    )

    write_json(
        OUTPUT / "unresolved-labels.json",
        {
            "count": len(unresolved),
            "status": (
                "REQUIRES_RESOLUTION_OR_APPROVED_EXCLUSION"
            ),
            "labels": unresolved
        }
    )

    write_json(
        OUTPUT / "reviewer.json",
        reviewer
    )

    import_manifest = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "profile": corpus["profile"],
        "baseline_commit": corpus["baseline_commit"],
        "status": "AWAITING_FINAL_APPROVAL",
        "ground_truth_finalized": False,
        "corpus_frozen": False,
        "annotation_method": (
            "ai_assisted_human_review"
        ),
        "independent_blind_annotation": False,
        "human_reviewed_pairs": len(imported_labels),
        "changed_labels": len(changes),
        "unchanged_labels": (
            len(imported_labels) - len(changes)
        ),
        "unresolved_labels": len(unresolved),
        "reviewer_name": reviewer["reviewer_name"],
        "review_started_at": reviewer["review_started_at"],
        "review_completed_at": reviewer[
            "review_completed_at"
        ],
        "previous_exposure": reviewer["previous_exposure"],
        "label_counts": {
            label: counts[label]
            for label in sorted(VALID_LABELS)
        },
        "label_counts_by_origin": {
            origin: {
                label: values[label]
                for label in sorted(VALID_LABELS)
            }
            for origin, values in origin_counts.items()
        },
        "source_sha256": {
            "corpus.json": sha256(
                ROOT / "corpus.json"
            ),
            "private-case-map.json": sha256(
                WORK / "private-case-map.json"
            ),
            "labels-ai-draft.csv": sha256(
                DRAFT / "labels-ai-draft.csv"
            ),
            "annotation-manifest.json": sha256(
                DRAFT / "annotation-manifest.json"
            ),
            "reviewed-labels.csv": sha256(labels_path),
            "reviewer.json": sha256(reviewer_path)
        }
    }

    write_json(
        OUTPUT / "import-manifest.json",
        import_manifest
    )

    checksums = {
        path.name: sha256(path)
        for path in sorted(OUTPUT.iterdir())
        if path.is_file()
    }

    write_json(
        OUTPUT / "SHA256SUMS.json",
        checksums
    )

    print()
    print("Human annotation import: PASS")
    print("Imported pairs:", len(imported_labels))
    print("Changed labels:", len(changes))
    print("Unchanged labels:",
          len(imported_labels) - len(changes))
    print("Unresolved labels:", len(unresolved))

    print()
    print("Label distribution:")

    for label in sorted(VALID_LABELS):
        print(f"{label}: {counts[label]}")

    print()
    print("Distribution by origin:")

    for origin, values in origin_counts.items():

        print(f"\n{origin}:")

        for label in sorted(VALID_LABELS):
            print(f"  {label}: {values[label]}")

    print()
    print("Ground truth: AWAITING FINAL APPROVAL")
    print("Corpus freeze: NOT PERFORMED")
    print("Corpus files modified: 0")
    print("Output directory:", OUTPUT)


if __name__ == "__main__":
    import_annotations()
