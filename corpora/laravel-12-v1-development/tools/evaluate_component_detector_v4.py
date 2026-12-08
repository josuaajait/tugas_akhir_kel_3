"""Evaluate and re-audit the v4 matrix against the locked preliminary snapshot."""

import argparse
from collections import Counter
from pathlib import Path

import evaluate_component_baseline_v3 as baseline
from component_detector_adapter_v4 import EXECUTION_FLAGS, PROFILE, RESEARCH_FLAGS, STATUS_MAPPING, prediction_rows
from component_evaluator_v4 import index_rows
from run_component_detector_v4 import OUTPUT as RUN, STATUS, file_hashes, now, object_sha256, tooling_fingerprints, validate_corpus
from run_component_baseline_v3 import write_json
from validate_annotations import ROOT, WORK, load_json, require, sha256

from critic_agent.laravel_profile import profile_manifest


OUTPUT = WORK / "component-detector-v4-evaluation"
EXPECTED_CORPUS = "2c0aa608fca902dbfdddc4c4bc3da28ee5b5737510c14c3cd7b468b40628a006"


def reference_snapshot(expected_pairs, corpus_hash):
    label_dir = ROOT / "labels"
    lock_path = label_dir / "lock-manifest.json"
    require(sha256(lock_path) == baseline.EXPECTED_LOCK_SHA256, "Changed label lock.")
    lock = load_json(lock_path)
    require(
        lock["snapshot_locked"] is True and lock["input_checksums"]["corpus_sha256"] == corpus_hash,
        "Reference lock does not bind this corpus.",
    )
    require(set(lock["file_checksums"]) == {"preliminary-labels.json", "pending-reconciliations.json",
                                          "import-manifest.json"}, "Invalid reference lock scope.")
    for filename, digest in lock["file_checksums"].items():
        require(sha256(label_dir / filename) == digest, f"Changed preliminary snapshot: {filename}")
    label_path = label_dir / "preliminary-labels.json"
    document = load_json(label_path)
    for data in (document, lock):
        require(data["status"] == "PRELIMINARY_AI_ASSISTED" and data["rubric"] == PROFILE
                and data["corpus_id"] == "laravel-12-v1-development", "Invalid reference identity.")
        require(all(data[flag] is False for flag in ("independent_review_completed", "independent_accuracy_evidence",
                                                     "ground_truth_finalized", "held_out", "frozen")),
                "Invalid reference status.")
    references = index_rows(document["labels"], expected_pairs, "label")
    distribution = dict(Counter(row["label"] for row in references.values()))
    require(distribution == lock["distribution"] == document["distribution"], "Invalid reference distribution.")
    return references, {
        "reference_sha256": sha256(label_path),
        "lock_manifest_sha256": sha256(lock_path),
        "pending_reconciliations_sha256": lock["file_checksums"]["pending-reconciliations.json"],
    }


def verify_inputs(run, *, verify_checkout=True):
    corpus, corpus_hash = validate_corpus()
    require(corpus_hash == EXPECTED_CORPUS, "Corpus differs from the baseline.")
    cases = {case["case_id"]: case for case in corpus["cases"]}
    rules = set(corpus["rule_ids"])
    expected_pairs = {(case_id, rule) for case_id in cases for rule in rules}
    manifest_path = run / "run-manifest.json"
    manifest = load_json(manifest_path)
    path = run / "predictions-v4.json"
    document = load_json(path)
    require(sha256(path) == manifest["predictions_sha256"], "Changed prediction matrix.")
    require(manifest["research_status"] == STATUS, "Unexpected research status.")
    for flag in EXECUTION_FLAGS | RESEARCH_FLAGS:
        require(manifest[flag] is False, f"Unexpected run flag: {flag}")
    for data in (document, manifest):
        require(data["detector_profile"] == PROFILE and data["corpus_id"] == corpus["corpus_id"], "Wrong run identity.")
    require(document["comparison_target_rubric"] == PROFILE and document["status_mapping"] == STATUS_MAPPING,
            "Wrong target rubric or status mapping.")
    environment = manifest["environment"]
    require(object_sha256(environment) == manifest["environment_sha256"], "Invalid environment fingerprint.")
    require(environment["corpus_sha256"] == corpus_hash, "Invalid corpus binding.")
    recorded_profile = environment["profile_manifest"]
    require(recorded_profile["profile"] == PROFILE, "Wrong detector fingerprint profile.")
    if verify_checkout:
        require(recorded_profile == profile_manifest(PROFILE), "Run does not match the current detector fingerprint.")
        require(environment["tooling_sha256"] == tooling_fingerprints(), "Run tooling fingerprint changed.")
    references, reference_hashes = reference_snapshot(expected_pairs, corpus_hash)
    predictions = index_rows(document["predictions"], expected_pairs, "status")
    require(
        (manifest["case_count"], manifest["rule_count"], manifest["prediction_count"])
        == (len(cases), len(rules), len(predictions)),
        "Wrong manifest dimensions.",
    )
    results_dir = run / "cases"
    require(manifest["case_result_checksums"] == file_hashes(results_dir), "Changed case receipts.")
    require(set(manifest["case_result_checksums"]) == {f"{case_id}.json" for case_id in cases}, "Wrong receipt scope.")
    require(manifest["pint_file_checksums"] == file_hashes(run / "pint"), "Changed Pint evidence.")
    pint_counts = Counter()
    for case_id, case in cases.items():
        result = load_json(results_dir / f"{case_id}.json")
        binding = {field: case[field] for field in ("controller_sha256", "spec_sha256")}
        require(result["case_id"] == case_id and result["profile"] == PROFILE, "Wrong case receipt identity.")
        require(result["profile_manifest"] == recorded_profile, "Wrong case detector fingerprint.")
        require(result["coverage_method"] == "EXPLICIT_V4_RULE_RESULTS"
                and all(result[flag] is False for flag in EXECUTION_FLAGS), "Wrong detector behavior.")
        require(all(result[field] == value for field, value in binding.items()), "Wrong case source binding.")
        rows = prediction_rows(case_id, result["detector_result"], binding)
        require(rows == result["predictions"], f"Case predictions do not match explicit checks: {case_id}")
        for row in rows:
            key = case_id, row["rule_id"]
            require(row == predictions[key], f"Case and run predictions differ: {key}")
            require(all(references[key][field] == value for field, value in binding.items()), f"Wrong label binding: {key}")
            require(references[key]["origin"] == case["origin"], f"Wrong label origin: {key}")
        pint = result["pint_result"]
        pint_status = pint["status"]
        pint_counts[pint_status] += 1
        expected_status = {"PASSED_STYLE": "COMPLIANT", "FAILED_STYLE": "VIOLATED",
                           "NOT_EXECUTED": "NOT_EVALUATED", "ERROR": "ERROR"}
        require(predictions[case_id, "LV-G01"]["status"] == expected_status[pint_status], f"Wrong Pint mapping: {case_id}")
        if pint_status in {"PASSED_STYLE", "FAILED_STYLE"}:
            require(pint["candidate_sha256"] == case["controller_sha256"]
                    and pint["verification"]["preserved"] is True
                    and pint["verification"]["expected_identity"] == environment["pint"],
                    f"Wrong Pint binding: {case_id}")
        if pint_status == "NOT_EXECUTED":
            require(predictions[case_id, "LV-S01"]["status"] != "COMPLIANT", f"Unexpected Pint skip: {case_id}")
    for field, source in (("distribution", "status"), ("detector_distribution", "detector_status")):
        require(manifest[field] == dict(Counter(row[source] for row in predictions.values())), f"Wrong {field}.")
    require(manifest["pint_distribution"] == dict(pint_counts), "Wrong Pint distribution.")
    expected_run_status = "PREDICTIONS_GENERATED_WITH_ERRORS" if manifest["distribution"].get("ERROR") else "PREDICTIONS_GENERATED"
    require(manifest["status"] == expected_run_status, "Wrong run completion status.")

    return {
        "cases": cases, "rules": rules, "references": references, "predictions": predictions,
        "environment": environment,
        "fingerprints": {
            **reference_hashes,
            "corpus_sha256": corpus_hash,
            "predictions_sha256": sha256(path),
            "run_manifest_sha256": sha256(manifest_path),
        },
    }


def evaluate(data):
    result = baseline.evaluate(data)
    for row in result["pair_results"]:
        row["detector_status"] = data["predictions"][row["case_id"], row["rule_id"]]["detector_status"]
    return {
        **result,
        "detector_profile": PROFILE,
        "comparison_type": "SAME_RUBRIC_DEVELOPMENT_EVALUATION",
        "status_mapping": STATUS_MAPPING,
        **RESEARCH_FLAGS,
    }


def evaluator_fingerprints():
    names = (Path(__file__).name, "evaluate_component_baseline_v3.py", "component_evaluator_v4.py")
    return {name: sha256(ROOT / "tools" / name) for name in names}


def audit_metrics(report):
    """Independently reconcile classification counts with all displayed rates."""
    def check(rows, metrics):
        categories = Counter(row["category"] for row in rows)
        tp, fp, tn, fn = (categories[key] for key in ("TP", "FP", "TN", "FN"))
        scored = tp + fp + tn + fn
        violations = [row for row in rows if row["reference"] == "VIOLATED"]
        uncovered = Counter(row["prediction"] for row in violations if row["prediction"] in {"NOT_EVALUATED", "ERROR"})
        binary = scored + categories["NOT_EVALUATED"] + categories["ERROR"]
        require(metrics["confusion_matrix"] == dict(TP=tp, FP=fp, TN=tn, FN=fn), "Wrong confusion counts.")
        require(metrics["scored_pairs"] == scored and metrics["reference_binary_count"] == binary
                and metrics["pair_count"] == len(rows) and metrics["total_reference_violations"] == len(violations),
                "Wrong sample counts.")
        require(metrics["uncovered_violations"] == {key: uncovered[key] for key in ("NOT_EVALUATED", "ERROR")},
                "Wrong uncovered-violation counts.")
        require(metrics["excluded_pairs"] == {
            "reference_not_applicable": categories["REFERENCE_NOT_APPLICABLE"],
            "reference_undetermined": categories["REFERENCE_UNDETERMINED"],
            "binary_reference_not_evaluated": categories["NOT_EVALUATED"],
            "binary_reference_error": categories["ERROR"],
        }, "Wrong excluded-pair counts.")
        for field, (numerator, denominator) in {
            "precision": (tp, tp + fp), "recall": (tp, tp + fn),
            "full_reference_recall": (tp, len(violations)), "fpr": (fp, tn + fp),
            "f1": (2 * tp, 2 * tp + fp + fn), "accuracy": (tp + tn, scored),
            "reference_binary_coverage": (binary, len(rows)), "prediction_coverage": (scored, binary),
            "overall_scored_coverage": (scored, len(rows)),
        }.items():
            require(metrics[field] == {
                "numerator": numerator, "denominator": denominator,
                "value": numerator / denominator if denominator else None,
            }, f"Metric does not reconcile: {field}")

    for level, rows in (("rule_level", report["pair_results"]), ("code_level", report["code_level"]["cases"])):
        section = report[level]
        check(rows, section["overall"])
        for key, field in (("by_rule", "rule_id"), ("by_origin", "origin")):
            if key in section:
                require(set(section[key]) == {row[field] for row in rows}, f"Incomplete aggregation: {key}")
                for name, metrics in section[key].items():
                    check([row for row in rows if row[field] == name], metrics)


def run_evaluation(run, output):
    require(not output.exists(), f"Output already exists: {output}")
    data = verify_inputs(run)
    sources = evaluator_fingerprints()
    report = evaluate(data)
    audit_metrics(report)
    require(verify_inputs(run)["fingerprints"] == data["fingerprints"] and evaluator_fingerprints() == sources,
            "Evaluation inputs changed.")
    output.mkdir(parents=True, exist_ok=False)
    path = output / "evaluation-v4.json"
    write_json(path, report)
    write_json(output / "evaluation-manifest.json", {
        "status": STATUS, "created_at": now(), "detector_profile": PROFILE, "reference_rubric": PROFILE,
        "case_count": report["case_count"], "rule_count": report["rule_count"], "pair_count": report["pair_count"],
        "input_checksums": data["fingerprints"], "evaluator_sha256": sources,
        "environment_sha256": object_sha256(data["environment"]), "evaluation_sha256": sha256(path),
        **RESEARCH_FLAGS,
    })
    return report


def verified_evaluation(run, output):
    data = verify_inputs(run)
    path = output / "evaluation-v4.json"
    report = load_json(path)
    manifest = load_json(output / "evaluation-manifest.json")
    require(manifest["status"] == STATUS and manifest["detector_profile"] == manifest["reference_rubric"] == PROFILE,
            "Wrong evaluation identity.")
    require(all(manifest[flag] is False for flag in RESEARCH_FLAGS), "Wrong evaluation research flags.")
    require(manifest["input_checksums"] == data["fingerprints"]
            and manifest["environment_sha256"] == object_sha256(data["environment"])
            and manifest["evaluator_sha256"] == evaluator_fingerprints()
            and manifest["evaluation_sha256"] == sha256(path), "Evaluation binding mismatch.")
    require(all(manifest[key] == report[key] for key in ("case_count", "rule_count", "pair_count")),
            "Wrong evaluation dimensions.")
    require(report == evaluate(data), "Evaluation does not match a recomputation.")
    audit_metrics(report)
    return report, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-only", action="store_true")
    modes.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if args.check_only:
        data = verify_inputs(args.run)
        print(f"Source, receipts, predictions and reference verified: {len(data['predictions'])} pairs")
    elif args.audit:
        report, _ = verified_evaluation(args.run, args.output)
        print(f"Evaluation recomputed and verified: {report['pair_count']} pairs")
    else:
        report = run_evaluation(args.run, args.output)
        for level in ("rule_level", "code_level"):
            baseline.print_metrics(level, report[level]["overall"])


if __name__ == "__main__":
    main()
