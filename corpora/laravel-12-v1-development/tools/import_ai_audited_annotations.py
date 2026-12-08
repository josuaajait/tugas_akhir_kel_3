
from collections import Counter
from pathlib import Path
import csv
import json
import tempfile

from validate_annotations import (
    ROOT,
    WORK,
    DRAFT,
    VALID_LABELS,
    require,
    sha256,
    load_json,
    load_labels,
    validate_sources,
    validate_ai_draft,
    validate_applicability
)


AUDIT = WORK / "ai-annotation-audit"
OUTPUT = WORK / "imported-ai-audit"

AUDIT_MANIFEST_SHA256 = (
    "3ab2ae847030924a47034569d9aaabf4ee"
    "87a00bef9873ccf5a0a7d4ed815a3c"
)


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


def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def distribution(rows):

    counts = Counter(
        row["label"]
        for row in rows
    )

    return {
        label: counts[label]
        for label in sorted(VALID_LABELS)
    }


def validate_audit_manifest(
    draft_manifest,
    corpus
):

    manifest_path = AUDIT / "audit-manifest.json"

    require(
        sha256(manifest_path)
        == AUDIT_MANIFEST_SHA256,
        "Audit manifest checksum mismatch."
    )

    manifest = load_json(manifest_path)

    require(
        manifest["status"]
        == "AI_AUDITED_EXPLORATORY_ONLY",
        "Invalid audit status."
    )

    require(
        manifest["annotation_method"]
        == "ai_only_second_pass",
        "Invalid annotation method."
    )

    for field in (
        "human_review_attested",
        "independent_blind_annotation",
        "ground_truth_finalized",
        "frozen",
        "held_out",
        "protocol_compatible_as_final_ground_truth"
    ):

        require(
            manifest[field] is False,
            f"Invalid audit declaration: {field}"
        )

    require(
        manifest["human_reviewed_pairs"] == 0,
        "Unexpected human review attribution."
    )

    for field in (
        "corpus_id",
        "corpus_version",
        "profile",
        "baseline_commit"
    ):

        require(
            manifest[field] == corpus[field],
            f"Corpus metadata mismatch: {field}"
        )

    require(
        manifest["case_count"] == 45
        and manifest["rule_count"] == 22
        and manifest["pair_count"] == 990,
        "Unexpected audit dimensions."
    )

    sources = {
        "source_packet_sha256":
            WORK / "review-packet.zip",

        "source_draft_csv_sha256":
            DRAFT / "labels-ai-draft.csv",

        "source_draft_manifest_sha256":
            DRAFT / "annotation-manifest.json",

        "source_corpus_sha256":
            ROOT / "corpus.json",

        "source_protocol_sha256":
            ROOT / "protocol.md"
    }

    for field, path in sources.items():

        require(
            sha256(path) == manifest[field],
            f"Source checksum mismatch: {path.name}"
        )

    require(
        manifest["source_case_hashes"]
        == draft_manifest["source_case_hashes"],
        "Audit source case hashes mismatch."
    )

    expected_files = {
        "labels-ai-audited.csv",
        "label-changes.csv",
        "audit-evidence.csv",
        "audit-report.md"
    }

    require(
        set(manifest["output_sha256"])
        == expected_files,
        "Unexpected audit output files."
    )

    for filename, expected in (
        manifest["output_sha256"].items()
    ):

        require(
            sha256(AUDIT / filename) == expected,
            f"Audit file changed: {filename}"
        )

    require(
        all(
            manifest["tools_executed"][field] is False
            for field in (
                "php_lint",
                "pint",
                "critic",
                "candidate_execution"
            )
        ),
        "Unexpected tool execution declaration."
    )

    print("Audit manifest integrity: PASS")
    print("Audit source integrity: PASS")
    print("Audit output checksums: PASS")

    return manifest


def validate_audited_labels(
    ai_rows,
    expected_pairs,
    applicability,
    manifest
):

    audited_rows = load_labels(
        AUDIT / "labels-ai-audited.csv",
        expected_pairs
    )

    validate_applicability(
        audited_rows,
        applicability
    )

    for key, row in audited_rows.items():

        require(
            not row["reviewer_name"].strip()
            and not row["reviewed_at"].strip(),
            f"Unexpected human attribution: {key}"
        )

    counts = distribution(
        audited_rows.values()
    )

    require(
        counts == manifest["label_counts"],
        "Audit distribution mismatch."
    )

    require(
        distribution(ai_rows.values())
        == manifest["draft_label_counts"],
        "Original draft distribution mismatch."
    )

    for rule_id in {
        key[1] for key in expected_pairs
    }:

        rows = [
            row
            for key, row in audited_rows.items()
            if key[1] == rule_id
        ]

        require(
            distribution(rows)
            == manifest["label_counts_by_rule"][rule_id],
            f"Rule distribution mismatch: {rule_id}"
        )

    changes = {}

    for key, row in audited_rows.items():

        previous = ai_rows[key]

        if previous["label"] != row["label"]:

            changes[key] = {
                "case_id": key[0],
                "rule_id": key[1],
                "old_label": previous["label"],
                "new_label": row["label"],
                "old_reason": previous["reason"],
                "new_reason": row["reason"]
            }

    recorded_changes = {}

    for row in read_csv(
        AUDIT / "label-changes.csv"
    ):

        key = (
            row["case_id"],
            row["rule_id"]
        )

        require(
            key not in recorded_changes,
            f"Duplicate audit change: {key}"
        )

        recorded_changes[key] = row

    require(
        recorded_changes == changes,
        "Recorded audit changes mismatch."
    )

    require(
        len(changes) == manifest["changed_labels"],
        "Changed label count mismatch."
    )

    require(
        len(audited_rows) - len(changes)
        == manifest["retained_labels"],
        "Retained label count mismatch."
    )

    evidence = {}

    for row in read_csv(
        AUDIT / "audit-evidence.csv"
    ):

        key = (
            row["case_id"],
            row["rule_id"]
        )

        require(
            key not in evidence,
            f"Duplicate audit evidence: {key}"
        )

        require(
            key in audited_rows,
            f"Unexpected evidence: {key}"
        )

        require(
            row["label"] == audited_rows[key]["label"],
            f"Evidence label mismatch: {key}"
        )

        require(
            bool(row["source"].strip()),
            f"Missing evidence source: {key}"
        )

        require(
            row["human_review_attested"] == "False",
            f"Invalid human attribution: {key}"
        )

        expected_disposition = (
            "LABEL_REVISED"
            if key in changes
            else "LABEL_RETAINED"
        )

        require(
            row["audit_disposition"]
            == expected_disposition,
            f"Invalid audit disposition: {key}"
        )

        evidence[key] = row

    require(
        set(evidence) == expected_pairs,
        "Audit evidence is incomplete."
    )

    print("Audited label matrix: PASS")
    print("Audit changes verification: PASS")
    print("Audit evidence verification: PASS")
    print("Human attribution checks: PASS")

    return audited_rows, changes, evidence


def import_ai_audit():

    require(
        not OUTPUT.exists(),
        "Imported AI audit already exists."
    )

    expected_pairs, applicability, draft_manifest = (
        validate_sources()
    )

    ai_rows = validate_ai_draft(
        expected_pairs,
        applicability,
        draft_manifest
    )

    corpus = load_json(ROOT / "corpus.json")

    manifest = validate_audit_manifest(
        draft_manifest,
        corpus
    )

    audited_rows, changes, evidence = (
        validate_audited_labels(
            ai_rows,
            expected_pairs,
            applicability,
            manifest
        )
    )

    mapping = load_json(
        WORK / "private-case-map.json"
    )

    review_to_original = {
        item["review_id"]: item["original_case_id"]
        for item in mapping["cases"]
    }

    original_cases = {
        item["case_id"]: item
        for item in corpus["cases"]
    }

    imported = []

    for key, row in sorted(audited_rows.items()):

        review_id, rule_id = key

        original_id = review_to_original[review_id]

        original = original_cases[original_id]

        imported.append({
            "case_id": original_id,
            "review_id": review_id,
            "origin": original["origin"],
            "rule_id": rule_id,
            "label": row["label"],
            "reason": row["reason"],
            "reference": row["reference"],
            "evidence": evidence[key]["source"],
            "ai_draft_label": ai_rows[key]["label"],
            "label_changed": key in changes,
            "annotation_method": "ai_only_second_pass",
            "annotated_by": manifest["prepared_by"],
            "audit_date": manifest["audit_date"],
            "human_review_attested": False,
            "reviewer_name": None,
            "reviewed_at": None,
            "controller_sha256":
                original["controller_sha256"],
            "spec_sha256":
                original["spec_sha256"]
        })

    expected_original_pairs = {
        (case_id, rule_id)
        for case_id in original_cases
        for rule_id in corpus["rule_ids"]
    }

    actual_pairs = {
        (row["case_id"], row["rule_id"])
        for row in imported
    }

    require(
        len(imported) == 990
        and actual_pairs == expected_original_pairs,
        "Imported case-rule mapping mismatch."
    )

    counts = distribution(imported)

    origin_counts = {}

    for origin in sorted({
        row["origin"] for row in imported
    }):

        origin_counts[origin] = distribution([
            row
            for row in imported
            if row["origin"] == origin
        ])

    unresolved = [
        row for row in imported
        if row["label"] == "UNDETERMINED"
    ]

    binary_count = (
        counts["COMPLIANT"]
        + counts["VIOLATED"]
    )

    metadata = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "profile": corpus["profile"],
        "baseline_commit": corpus["baseline_commit"],
        "status": "AI_AUDITED_EXPLORATORY_ONLY",
        "annotation_method": "ai_only_second_pass",
        "annotated_by": manifest["prepared_by"],
        "audit_date": manifest["audit_date"],
        "human_review_attested": False,
        "human_reviewed_pairs": 0,
        "independent_blind_annotation": False,
        "ground_truth_finalized": False,
        "frozen": False,
        "held_out": False,
        "protocol_compatible_as_final_ground_truth": False,
        "methodology_approval": "PENDING",
        "pair_count": len(imported),
        "changed_labels": len(changes),
        "retained_labels": len(imported) - len(changes),
        "label_counts": counts,
        "label_counts_by_origin": origin_counts,
        "binary_label_pairs": binary_count,
        "not_applicable_pairs": counts["NOT_APPLICABLE"],
        "unresolved_pairs": len(unresolved),
        "binary_label_coverage": (
            binary_count / len(imported)
        ),
        "prior_exposure": manifest["prior_exposure"],
        "tools_executed": manifest["tools_executed"],
        "source_sha256": {
            "corpus.json":
                sha256(ROOT / "corpus.json"),
            "protocol.md":
                sha256(ROOT / "protocol.md"),
            "private-case-map.json":
                sha256(WORK / "private-case-map.json"),
            "audit-manifest.json":
                sha256(AUDIT / "audit-manifest.json"),
            "labels-ai-audited.csv":
                sha256(AUDIT / "labels-ai-audited.csv")
        }
    }

    with tempfile.TemporaryDirectory(
        prefix="ai-audit-import-",
        dir=OUTPUT.parent
    ) as temp:

        staging = Path(temp) / "result"
        staging.mkdir()

        write_json(
            staging / "ai-audited-labels.json",
            {
                **metadata,
                "labels": imported
            }
        )

        write_json(
            staging / "unresolved-labels.json",
            {
                "status": "UNDETERMINED",
                "count": len(unresolved),
                "labels": unresolved
            }
        )

        write_json(
            staging / "import-manifest.json",
            metadata
        )

        checksums = {
            path.name: sha256(path)
            for path in sorted(staging.iterdir())
            if path.is_file()
        }

        write_json(
            staging / "SHA256SUMS.json",
            checksums
        )

        require(
            not OUTPUT.exists(),
            "Imported AI audit already exists."
        )

        staging.rename(OUTPUT)

    print()
    print("AI audited annotation import: PASS")
    print("Imported pairs:", len(imported))
    print("Changed labels:", len(changes))
    print("Retained labels:", len(imported) - len(changes))

    print()
    print("Label distribution:")

    for label, count in counts.items():

        print(f"{label}: {count}")

    print()
    print("Distribution by origin:")

    for origin, values in origin_counts.items():

        print(f"\n{origin}:")

        for label, count in values.items():

            print(f"  {label}: {count}")

    print()
    print("Binary label pairs:", binary_count)

    print(
        "Binary label coverage:",
        f"{binary_count / len(imported):.2%}"
    )

    print("Unresolved pairs:", len(unresolved))
    print("Human-reviewed pairs: 0")
    print("Methodology approval: PENDING")
    print("Ground truth: NOT FINALIZED")
    print("Corpus freeze: NOT PERFORMED")
    print("Corpus files modified: 0")
    print("Output directory:", OUTPUT)


if __name__ == "__main__":

    import_ai_audit()
