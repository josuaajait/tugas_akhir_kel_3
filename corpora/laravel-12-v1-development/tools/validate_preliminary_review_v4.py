
import hashlib
import json

from collections import Counter
from datetime import date
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent.parent
WORK = REPO / "work/laravel-t3-review"

SOURCE = (
    WORK
    / "reference-verification"
    / "approved-interpretations-v4"
    / "updated-labels.json"
)

WORKBOOK = (
    WORK
    / "human-validation"
    / "corpus-human-validation-preliminary-final.xlsx"
)

SOURCE_HASH = (
    "c0557baa051585447793e2181191f9bfdacd"
    "31619abcf9f71380193af97aaccd"
)

LABELS = {
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "UNDETERMINED",
}

SOURCE_FIELDS = (
    "case_id",
    "origin",
    "rule_id",
    "label",
    "reason",
    "reference",
    "evidence",
    "annotation_method",
)

HEADERS = (
    "Case ID",
    "Origin",
    "Rule ID",
    "Reference Label",
    "Reference Reason",
    "Reference",
    "Evidence",
    "Annotation Method",
    "Decision",
    "Human Label",
    "Violated Part",
    "Human Reason",
    "Human Reference",
    "Line Reference",
    "Reviewer",
    "Reviewed At",
)

MIXED_PARTS = {
    "LV-S05": {"public", "non-static", "both"},
    "LV-V01": {"core", "method", "both"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def as_text(value):
    if value is None:
        return ""

    if isinstance(value, str):
        return value

    return json.dumps(
        value,
        ensure_ascii=False,
        indent=2,
    )


def validate_review(workbook_path=WORKBOOK, source_path=SOURCE):
    require(
        sha256(source_path) == SOURCE_HASH,
        "Reference checksum mismatch.",
    )

    source = load_json(source_path)
    corpus = load_json(ROOT / "corpus.json")

    cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    expected_pairs = {
        (case_id, rule_id)
        for case_id in cases
        for rule_id in corpus["rule_ids"]
    }

    annotations = source["labels"]

    reference = {
        (row["case_id"], row["rule_id"]): row
        for row in annotations
    }

    require(
        len(cases) == 45
        and len(corpus["rule_ids"]) == 22,
        "Unexpected corpus dimensions.",
    )

    require(
        len(annotations) == len(reference) == 990
        and set(reference) == expected_pairs,
        "Invalid reference matrix.",
    )

    for case in cases.values():
        for path_key, hash_key in (
            ("controller", "controller_sha256"),
            ("spec", "spec_sha256"),
        ):
            require(
                sha256(ROOT / case[path_key]) == case[hash_key],
                f"Source integrity mismatch: {case['case_id']}",
            )

    for row in annotations:
        case = cases[row["case_id"]]

        require(
            row["controller_sha256"] == case["controller_sha256"]
            and row["spec_sha256"] == case["spec_sha256"]
            and row["origin"] == case["origin"],
            "Reference annotation binding mismatch.",
        )

    workbook = load_workbook(
        workbook_path,
        read_only=False,
        data_only=False,
    )

    try:
        sheet = workbook["Validation"]

        require(
            sheet.max_row == 991
            and sheet.max_column == 16,
            "Invalid workbook dimensions.",
        )

        headers = tuple(
            cell.value for cell in sheet[1]
        )

        require(
            headers == HEADERS,
            "Workbook headers changed.",
        )

        seen = set()
        decisions = Counter()
        labels = Counter()
        results = []

        for cells in sheet.iter_rows(min_row=2):
            require(
                all(cell.data_type != "f" for cell in cells),
                f"Unexpected formula at row {cells[0].row}",
            )

            values = [cell.value for cell in cells]

            case_id, _, rule_id = values[:3]
            key = (case_id, rule_id)

            require(
                key in reference and key not in seen,
                f"Invalid or duplicate pair: {key}",
            )

            seen.add(key)
            original = reference[key]

            require(
                [as_text(v) for v in values[:8]]
                == [
                    as_text(original[field])
                    for field in SOURCE_FIELDS
                ],
                f"Reference columns changed: {key}",
            )

            (
                decision,
                label,
                part,
                reason,
                citation,
                line_reference,
                reviewer,
                reviewed_at,
            ) = values[8:16]

            require(
                decision in {"ACCEPT", "REVISE"},
                f"Unfinished decision: {key}",
            )

            require(
                label in LABELS,
                f"Invalid label: {key}",
            )

            require(
                (decision == "ACCEPT")
                == (label == original["label"]),
                f"Inconsistent decision: {key}",
            )

            require(
                all(
                    isinstance(v, str) and v.strip()
                    for v in (
                        reason,
                        citation,
                        line_reference,
                        reviewer,
                        reviewed_at,
                    )
                ),
                f"Incomplete review metadata: {key}",
            )

            date.fromisoformat(reviewed_at)

            if label == "VIOLATED" and rule_id in MIXED_PARTS:
                require(
                    part in MIXED_PARTS[rule_id],
                    f"Invalid violated part: {key}",
                )
            else:
                require(
                    not part,
                    f"Unexpected violated part: {key}",
                )

            decisions[decision] += 1
            labels[label] += 1

            results.append({
                "case_id": case_id,
                "rule_id": rule_id,
                "reference_label": original["label"],
                "decision": decision,
                "label": label,
                "violated_part": part,
                "reason": reason,
                "reference": citation,
                "line_reference": line_reference,
                "reviewer_name": reviewer,
                "reviewed_at": reviewed_at,
                "controller_sha256": original["controller_sha256"],
                "spec_sha256": original["spec_sha256"],
                "review_type": "researcher_preliminary_ai_assisted",
                "independent_blind_annotation": False,
                "ground_truth_finalized": False,
            })

        require(
            seen == expected_pairs,
            "Incomplete review matrix.",
        )

        return {
            "count": len(results),
            "decisions": dict(decisions),
            "distribution": dict(labels),
            "labels": results,
        }

    finally:
        workbook.close()


def main():
    result = validate_review()

    print("Reference checksum: PASS")
    print("Controller and spec integrity: 45/45 PASS")
    print("Reference columns: 990/990 PASS")
    print("Review matrix: 990/990 PASS")

    print("Decisions:", result["decisions"])
    print("Label distribution:", result["distribution"])

    print("Review type: PRELIMINARY AI-ASSISTED")
    print("Independent review completed: NO")
    print("Ground truth finalized: NO")
    print("Team ratification: OUTSTANDING")


if __name__ == "__main__":
    main()
