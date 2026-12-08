
from pathlib import Path
from collections import Counter
from datetime import date
import hashlib
import json
import csv


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent.parent

WORK = REPO / "work" / "laravel-t3-review"
PACKET = WORK / "review-packet"
DRAFT = WORK / "ai-annotation-draft"
RETURNED = WORK / "returned-review"

VALID_LABELS = {
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "UNDETERMINED"
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def load_labels(path, expected_pairs):
    required_fields = {
        "case_id",
        "rule_id",
        "label",
        "reason",
        "reference",
        "reviewer_name",
        "reviewed_at"
    }

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        require(
            required_fields.issubset(
                reader.fieldnames or []
            ),
            f"Invalid CSV columns: {path.name}"
        )

        rows = {}

        for row in reader:
            key = (
                row["case_id"],
                row["rule_id"]
            )

            require(
                key not in rows,
                f"Duplicate label: {key}"
            )

            require(
                row["label"] in VALID_LABELS,
                f"Invalid label: {key}"
            )

            require(
                bool(row["reason"].strip()),
                f"Missing reason: {key}"
            )

            require(
                bool(row["reference"].strip()),
                f"Missing reference: {key}"
            )

            rows[key] = row

    require(
        set(rows) == expected_pairs,
        "Missing or unexpected case-rule pairs."
    )

    return rows


def validate_sources():
    corpus = load_json(ROOT / "corpus.json")

    mapping = load_json(
        WORK / "private-case-map.json"
    )

    manifest = load_json(
        DRAFT / "annotation-manifest.json"
    )

    checksums = load_json(
        PACKET / "SHA256SUMS.json"
    )

    require(
        corpus["status"] == "draft",
        "Corpus must remain in draft status."
    )

    require(
        corpus["frozen"] is False,
        "Corpus must not be frozen."
    )

    require(
        len(corpus["cases"]) == 45,
        "Unexpected corpus size."
    )

    require(
        len(corpus["rule_ids"]) == 22,
        "Unexpected rule count."
    )

    require(
        manifest["human_review_attested"] is False,
        "AI manifest contains an invalid attestation."
    )

    require(
        sha256(WORK / "review-packet.zip")
        == manifest["source_packet_sha256"],
        "Original ZIP checksum mismatch."
    )

    for relative, expected in checksums.items():
        require(
            sha256(PACKET / relative) == expected,
            f"Original packet changed: {relative}"
        )

    for relative, expected in (
        manifest["output_sha256"].items()
    ):
        require(
            sha256(DRAFT / relative) == expected,
            f"AI draft changed: {relative}"
        )

    original_cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    review_cases = {
        item["review_id"]: item
        for item in mapping["cases"]
    }

    ai_cases = {
        item["case_id"]: item
        for item in manifest["source_case_hashes"]
    }

    require(
        len(review_cases) == 45
        and len(mapping["cases"]) == 45,
        "Invalid private mapping."
    )

    require(
        {
            item["original_case_id"]
            for item in mapping["cases"]
        } == set(original_cases),
        "Original case mapping mismatch."
    )

    require(
        set(review_cases) == set(ai_cases)
        and len(manifest["source_case_hashes"]) == 45,
        "AI case mapping mismatch."
    )

    applicability = {}

    for review_id, item in review_cases.items():

        original = original_cases[
            item["original_case_id"]
        ]

        ai_case = ai_cases[review_id]

        for key in (
            "controller_sha256",
            "spec_sha256"
        ):
            require(
                item[key] == original[key]
                == ai_case[key],
                f"Case checksum mismatch: {review_id}"
            )

        require(
            sha256(ROOT / original["controller"])
            == original["controller_sha256"],
            f"Controller changed: {review_id}"
        )

        require(
            sha256(ROOT / original["spec"])
            == original["spec_sha256"],
            f"Specification changed: {review_id}"
        )

        spec = load_json(ROOT / original["spec"])

        has_unique = any(
            rule.startswith("unique:")
            for field in spec["fields"]
            for rule in field["rules"]
        )

        applicability[review_id] = has_unique

    expected_pairs = {
        (review_id, rule_id)
        for review_id in review_cases
        for rule_id in corpus["rule_ids"]
    }

    require(
        len(expected_pairs) == 990,
        "Unexpected label matrix size."
    )

    print("Original packet integrity: PASS")
    print("AI draft checksums: PASS")
    print("Private case mapping: PASS")
    print("Corpus integrity: PASS")

    return expected_pairs, applicability, manifest


def validate_applicability(rows, applicability):

    for (case_id, rule_id), row in rows.items():

        not_applicable = (
            rule_id == "LV-V05"
            or (
                rule_id == "LV-V03"
                and not applicability[case_id]
            )
        )

        if not_applicable:
            require(
                row["label"] == "NOT_APPLICABLE",
                f"Invalid applicability: {case_id}/{rule_id}"
            )

        else:
            require(
                row["label"] != "NOT_APPLICABLE",
                f"Unexpected N/A: {case_id}/{rule_id}"
            )


def print_distribution(rows):
    counts = Counter(
        row["label"]
        for row in rows.values()
    )

    for label in sorted(VALID_LABELS):
        print(f"{label}: {counts[label]}")

    return counts


def validate_ai_draft(
    expected_pairs,
    applicability,
    manifest
):
    rows = load_labels(
        DRAFT / "labels-ai-draft.csv",
        expected_pairs
    )

    validate_applicability(
        rows,
        applicability
    )

    for key, row in rows.items():
        require(
            not row["reviewer_name"].strip()
            and not row["reviewed_at"].strip(),
            f"Unexpected human attribution: {key}"
        )

    print()
    print("AI labels:", len(rows))

    counts = print_distribution(rows)

    require(
        dict(counts) == manifest["draft_label_counts"],
        "AI label distribution mismatch."
    )

    print("AI annotation validation: PASS")

    return rows


def validate_human_review(
    ai_rows,
    expected_pairs,
    applicability
):
    labels_path = RETURNED / "labels.csv"
    reviewer_path = RETURNED / "reviewer.json"

    if not labels_path.exists() and not reviewer_path.exists():
        print()
        print("Human review: PENDING")
        print("Human-reviewed pairs: 0")
        print("Ground truth: NOT FINALIZED")
        print("Corpus freeze: NOT PERMITTED")
        return

    require(
        labels_path.is_file()
        and reviewer_path.is_file(),
        "Incomplete human review files."
    )

    reviewer = load_json(reviewer_path)

    name = reviewer["reviewer_name"].strip()

    require(
        bool(name),
        "Reviewer name is missing."
    )

    started = date.fromisoformat(
        reviewer["review_started_at"]
    )

    completed = date.fromisoformat(
        reviewer["review_completed_at"]
    )

    require(
        started <= completed <= date.today(),
        "Invalid review dates."
    )

    exposure = reviewer["previous_exposure"]

    require(
        exposure["proposed_labels"] is True,
        "AI draft exposure must be disclosed."
    )

    for field in (
        "t1_critic_results",
        "mutation_design"
    ):
        require(
            type(exposure[field]) is bool,
            f"Missing exposure declaration: {field}"
        )

    attestations = reviewer["attestations"]

    for field in (
        "read_controllers_and_specs",
        "reviewed_rule_references",
        "labels_reflect_own_review"
    ):
        require(
            attestations[field] is True,
            f"Missing human attestation: {field}"
        )

    require(
        type(
            attestations["did_not_use_critic_predictions"]
        ) is bool,
        "Missing Critic exposure declaration."
    )

    reviewed_rows = load_labels(
        labels_path,
        expected_pairs
    )

    validate_applicability(
        reviewed_rows,
        applicability
    )

    changes = []

    for key, row in reviewed_rows.items():

        require(
            row["reviewer_name"].strip() == name,
            f"Reviewer identity mismatch: {key}"
        )

        reviewed_at = date.fromisoformat(
            row["reviewed_at"]
        )

        require(
            started <= reviewed_at <= completed,
            f"Invalid review date: {key}"
        )

        previous = ai_rows[key]["label"]

        if previous != row["label"]:
            changes.append({
                "case_id": key[0],
                "rule_id": key[1],
                "ai_label": previous,
                "reviewed_label": row["label"]
            })

    print()
    print("Reviewer:", name)
    print("Human-reviewed pairs:", len(reviewed_rows))
    print("Changed labels:", len(changes))
    print("Unchanged labels:", len(reviewed_rows) - len(changes))

    print()
    print("Reviewed label distribution:")

    counts = print_distribution(reviewed_rows)

    print()
    print("Human review format validation: PASS")
    print("Unresolved labels:", counts["UNDETERMINED"])
    print("Review method: AI-assisted human review")
    print("Independent blind annotation: NO")
    print("Ground truth: AWAITING FINAL APPROVAL")
    print("Corpus freeze: NOT PERFORMED")


def main():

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

    print()
    print("Annotation validation: PASS")
    print("Corpus files modified: 0")


if __name__ == "__main__":
    main()
