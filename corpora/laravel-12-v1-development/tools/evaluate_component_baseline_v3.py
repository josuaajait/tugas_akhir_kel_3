
import argparse

from collections import Counter
from datetime import datetime, timezone

from validate_annotations import (
    ROOT,
    WORK,
    require,
    sha256,
    load_json,
)

from component_evaluator_v4 import (
    RULE_IDS,
    index_rows,
    calculate_metrics,
    aggregate_reference,
    aggregate_prediction,
    ratio,
)

from run_component_baseline_v3 import write_json


CORPUS = ROOT / "corpus.json"
LABEL_DIR = ROOT / "labels"

BASELINE_DIR = WORK / "component-baseline-v3"

OUTPUT_DIR = WORK / "component-baseline-v3-evaluation"

EXPECTED_LOCK_SHA256 = (
    "d1c19b1912c08130e324c2e5979118f72"
    "bb73f1836c2238616d1da304d5a5348"
)

EXPECTED_PREDICTIONS_SHA256 = (
    "9e7018de937b846dc6effa2d3d06cf1e"
    "21422148cf89e62ec2de90c62bbf53a6"
)

EXPECTED_RUN_MANIFEST_SHA256 = (
    "d058b55ea68005aa848c4b00248328317"
    "a074c21e3c4483c991e3890845b8a7e"
)


def verify_inputs():

    corpus = load_json(CORPUS)

    lock_path = LABEL_DIR / "lock-manifest.json"

    reference_path = (
        LABEL_DIR / "preliminary-labels.json"
    )

    manifest_path = (
        BASELINE_DIR / "run-manifest.json"
    )

    prediction_path = (
        BASELINE_DIR / "predictions-v3.json"
    )

    require(
        sha256(lock_path)
        == EXPECTED_LOCK_SHA256,
        "Reference lock fingerprint mismatch.",
    )

    require(
        sha256(manifest_path)
        == EXPECTED_RUN_MANIFEST_SHA256,
        "Baseline manifest fingerprint mismatch.",
    )

    require(
        sha256(prediction_path)
        == EXPECTED_PREDICTIONS_SHA256,
        "Baseline prediction fingerprint mismatch.",
    )

    lock = load_json(lock_path)
    manifest = load_json(manifest_path)

    require(
        set(lock["file_checksums"]) == {
            "preliminary-labels.json",
            "pending-reconciliations.json",
            "import-manifest.json",
        },
        "Unexpected snapshot file scope.",
    )

    for filename, expected in (
        lock["file_checksums"].items()
    ):
        require(
            sha256(LABEL_DIR / filename)
            == expected,
            f"Reference checksum mismatch: {filename}",
        )

    require(
        sha256(prediction_path)
        == manifest["predictions_sha256"],
        "Prediction manifest mismatch.",
    )

    require(
        sha256(CORPUS)
        == manifest["environment"]["corpus_sha256"],
        "Corpus checksum mismatch.",
    )

    reference = load_json(reference_path)
    prediction = load_json(prediction_path)

    require(
        reference["rubric"] == "laravel-12-v4",
        "Unexpected reference rubric.",
    )

    require(
        prediction["detector_profile"]
        == manifest["detector_profile"]
        == "laravel-12-v3",
        "Unexpected detector profile.",
    )

    require(
        prediction["comparison_target_rubric"]
        == manifest["comparison_target_rubric"]
        == "laravel-12-v4",
        "Unexpected comparison target.",
    )

    require(
        reference["corpus_id"]
        == prediction["corpus_id"]
        == manifest["corpus_id"]
        == corpus["corpus_id"],
        "Corpus identity mismatch.",
    )

    for data in (reference, lock):
        require(
            data["status"]
            == "PRELIMINARY_AI_ASSISTED",
            "Invalid reference status.",
        )

        for field in (
            "ground_truth_finalized",
            "independent_review_completed",
            "independent_accuracy_evidence",
            "held_out",
            "frozen",
        ):
            require(
                data[field] is False,
                f"Invalid reference flag: {field}",
            )

    require(
        lock["snapshot_locked"] is True,
        "Reference snapshot is not locked.",
    )

    for field in (
        "reference_labels_used",
        "candidate_execution",
        "dynamic_tests_executed",
        "ground_truth_finalized",
        "summative_evaluation",
    ):
        require(
            manifest[field] is False,
            f"Unexpected baseline flag: {field}",
        )

    cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    rules = set(corpus["rule_ids"])

    require(
        len(cases) == len(corpus["cases"]) == 45
        and len(corpus["rule_ids"]) == 22
        and rules == RULE_IDS,
        "Unexpected corpus dimensions.",
    )

    require(
        corpus["frozen"] is False
        and corpus["held_out"] is False,
        "Invalid corpus research status.",
    )

    expected_pairs = {
        (case_id, rule)
        for case_id in cases
        for rule in rules
    }

    references = index_rows(
        reference["labels"],
        expected_pairs,
        "label",
    )

    predictions = index_rows(
        prediction["predictions"],
        expected_pairs,
        "status",
    )

    require(
        len(references) == len(predictions) == 990,
        "Invalid evaluation matrix.",
    )

    for case_id, case in cases.items():

        for field, filename in (
            ("controller_sha256", "controller"),
            ("spec_sha256", "spec"),
        ):
            require(
                sha256(ROOT / case[filename])
                == case[field],
                f"Source checksum mismatch: {case_id}",
            )

            for rule in rules:
                key = (case_id, rule)

                require(
                    references[key][field]
                    == predictions[key][field]
                    == case[field],
                    f"Source binding mismatch: {key}",
                )

    reference_distribution = dict(Counter(
        row["label"]
        for row in references.values()
    ))

    prediction_distribution = dict(Counter(
        row["status"]
        for row in predictions.values()
    ))

    require(
        reference_distribution == {
            "COMPLIANT": 855,
            "VIOLATED": 62,
            "NOT_APPLICABLE": 53,
            "UNDETERMINED": 20,
        },
        "Unexpected reference distribution.",
    )

    require(
        prediction_distribution
        == manifest["distribution"]
        == {
            "COMPLIANT": 678,
            "VIOLATED": 60,
            "NOT_EVALUATED": 252,
        },
        "Unexpected prediction distribution.",
    )

    fingerprints = {
        "corpus_sha256": sha256(CORPUS),
        "reference_sha256": sha256(reference_path),
        "lock_manifest_sha256": sha256(lock_path),
        "predictions_sha256": sha256(prediction_path),
        "run_manifest_sha256": sha256(manifest_path),
    }

    print("Reference snapshot integrity: PASS")
    print("Baseline fingerprints: PASS")
    print("Source binding: 990/990 PASS")
    print("Reference matrix: 990/990 PASS")
    print("Prediction matrix: 990/990 PASS")
    print("Reference distribution: PASS")
    print("Prediction distribution: PASS")

    return {
        "cases": cases,
        "rules": rules,
        "references": references,
        "predictions": predictions,
        "fingerprints": fingerprints,
        "baseline_environment":
            manifest["environment"],
    }


def summarize(pairs):

    metrics = calculate_metrics(pairs)

    violated = metrics["cross_counts"]["VIOLATED"]

    total_violations = sum(violated.values())

    metrics["full_reference_recall"] = ratio(
        violated["VIOLATED"],
        total_violations,
    )

    metrics["uncovered_violations"] = {
        "NOT_EVALUATED":
            violated["NOT_EVALUATED"],
        "ERROR":
            violated["ERROR"],
    }

    metrics["total_reference_violations"] = (
        total_violations
    )

    return metrics


def classify(reference, prediction):

    if reference == "NOT_APPLICABLE":
        return "REFERENCE_NOT_APPLICABLE"

    if reference == "UNDETERMINED":
        return "REFERENCE_UNDETERMINED"

    if prediction == "NOT_EVALUATED":
        return "NOT_EVALUATED"

    if prediction == "ERROR":
        return "ERROR"

    mapping = {
        ("VIOLATED", "VIOLATED"): "TP",
        ("COMPLIANT", "VIOLATED"): "FP",
        ("COMPLIANT", "COMPLIANT"): "TN",
        ("VIOLATED", "COMPLIANT"): "FN",
    }

    return mapping[(reference, prediction)]


def evaluate(data):

    cases = data["cases"]
    rules = data["rules"]
    references = data["references"]
    predictions = data["predictions"]

    rows = []

    for key in sorted(references):

        case_id, rule_id = key

        reference = references[key]["label"]
        prediction = predictions[key]["status"]

        rows.append({
            "case_id": case_id,
            "rule_id": rule_id,
            "origin": cases[case_id]["origin"],
            "reference": reference,
            "prediction": prediction,
            "category": classify(
                reference, prediction
            ),
        })

    def summarize_rows(selected):

        return summarize(
            (
                row["reference"],
                row["prediction"],
            )
            for row in selected
        )

    origins = sorted({
        case["origin"]
        for case in cases.values()
    })

    rule_level = {
        "unit": "CASE_RULE_PAIR",
        "overall": summarize_rows(rows),

        "by_rule": {
            rule: summarize_rows([
                row for row in rows
                if row["rule_id"] == rule
            ])
            for rule in sorted(rules)
        },

        "by_origin": {
            origin: summarize_rows([
                row for row in rows
                if row["origin"] == origin
            ])
            for origin in origins
        },
    }

    code_rows = []

    for case_id in sorted(cases):

        selected = [
            row for row in rows
            if row["case_id"] == case_id
        ]

        reference = aggregate_reference(
            row["reference"]
            for row in selected
        )

        prediction = aggregate_prediction(
            row["prediction"]
            for row in selected
        )

        code_rows.append({
            "case_id": case_id,
            "origin": cases[case_id]["origin"],
            "reference": reference,
            "prediction": prediction,
            "category": classify(
                reference, prediction
            ),
        })

    code_level = {
        "unit": "CONTROLLER",

        "classification_target":
            "ANY_RULE_VIOLATION_IN_DECLARED_SCOPE",

        "overall": summarize_rows(code_rows),

        "by_origin": {
            origin: summarize_rows([
                row for row in code_rows
                if row["origin"] == origin
            ])
            for origin in origins
        },

        "cases": code_rows,

        "dynamic_behavior_included": False,
        "code_level_policy_approved": False,
    }

    disagreements = [
        row for row in rows
        if row["category"] in {
            "FP",
            "FN",
            "NOT_EVALUATED",
            "ERROR",
        }
    ]

    excluded_predicted_violations = [
        row for row in rows
        if row["reference"] in {
            "NOT_APPLICABLE",
            "UNDETERMINED",
        }
        and row["prediction"] == "VIOLATED"
    ]

    return {
        "status": "EXPLORATORY_EVALUATION_ONLY",
        "detector_profile": "laravel-12-v3",
        "reference_rubric": "laravel-12-v4",

        "comparison_type":
            "CROSS_VERSION_DEVELOPMENT_BASELINE",

        "case_count": len(cases),
        "rule_count": len(rules),
        "pair_count": len(rows),

        "rule_level": rule_level,
        "code_level": code_level,
        "pair_results": rows,
        "disagreements": disagreements,

        "excluded_predicted_violations":
            excluded_predicted_violations,

        "ground_truth_finalized": False,
        "independent_review_completed": False,
        "summative_evaluation": False,
        "held_out": False,
    }


def print_metrics(name, metrics):

    print(f"\n{name}")

    print(
        "Confusion matrix:",
        metrics["confusion_matrix"],
    )

    print(
        "Scored pairs:",
        metrics["scored_pairs"],
    )

    print(
        "Excluded pairs:",
        metrics["excluded_pairs"],
    )

    for field in (
        "precision",
        "recall",
        "full_reference_recall",
        "fpr",
        "f1",
        "accuracy",
        "prediction_coverage",
        "overall_scored_coverage",
    ):

        metric = metrics[field]
        value = metric["value"]

        formatted = (
            "UNDEFINED"
            if value is None
            else f"{value:.4%}"
        )

        print(
            f"{field}: {formatted} "
            f"({metric['numerator']}/"
            f"{metric['denominator']})"
        )

    print(
        "Uncovered violations:",
        metrics["uncovered_violations"],
    )


def run_evaluation():

    require(
        not OUTPUT_DIR.exists(),
        "Evaluation output already exists.",
    )

    data = verify_inputs()

    result = evaluate(data)

    require(
        verify_inputs()["fingerprints"]
        == data["fingerprints"],
        "Evaluation inputs changed.",
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    report = OUTPUT_DIR / "evaluation-v3.json"

    write_json(report, result)

    manifest = {
        "status": result["status"],
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "detector_profile":
            result["detector_profile"],

        "reference_rubric":
            result["reference_rubric"],

        "case_count": result["case_count"],
        "rule_count": result["rule_count"],
        "pair_count": result["pair_count"],

        "input_checksums":
            data["fingerprints"],

        "baseline_environment":
            data["baseline_environment"],

        "evaluator_sha256":
            sha256(ROOT / (
                "tools/"
                "evaluate_component_baseline_v3.py"
            )),

        "evaluation_sha256": sha256(report),

        "ground_truth_finalized": False,
        "summative_evaluation": False,
    }

    write_json(
        OUTPUT_DIR / "evaluation-manifest.json",
        manifest,
    )

    print_metrics(
        "RULE-LEVEL EVALUATION",
        result["rule_level"]["overall"],
    )

    print_metrics(
        "CODE-LEVEL EVALUATION",
        result["code_level"]["overall"],
    )

    print("\nEvaluation complete.")
    print("Ground truth finalized: NO")
    print("Summative evaluation: NO")
    print("Output:", OUTPUT_DIR)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--check-only",
        action="store_true",
    )

    args = parser.parse_args()

    if args.check_only:

        verify_inputs()

        print("Evaluation preflight: PASS")

    else:

        run_evaluation()