"""Compare the locked v3 baseline and an audited v4 evaluation."""

import argparse
from collections import Counter
from pathlib import Path

import evaluate_component_baseline_v3 as baseline
import evaluate_component_detector_v4 as v4
from component_detector_adapter_v4 import RESEARCH_FLAGS
from component_evaluator_v4 import BINARY
from run_component_baseline_v3 import write_json
from run_component_detector_v4 import now, STATUS
from validate_annotations import ROOT, WORK, load_json, require, sha256


OUTPUT = WORK / "component-detector-v3-v4-comparison"
BASELINE_EVALUATION_SHA256 = "9c1d5e5d78ab34fde3985f540a5a482eab0271f4b66287dfe147a0b142d02f09"
BASELINE_EVALUATION_MANIFEST_SHA256 = "4c2f3998ebc99b13095800ab98e62e9c5c7871861091508f4eebff826392ce49"
RATES = ("precision", "recall", "full_reference_recall", "fpr", "f1", "accuracy",
         "prediction_coverage", "overall_scored_coverage")
COUNTS = ("confusion_matrix", "excluded_pairs", "uncovered_violations")
ROW_EVENTS = (
    "corrected_fp", "corrected_fn", "new_fp", "new_fn", "persisting_fp", "persisting_fn",
    "fp_to_unscored", "fn_to_unscored", "newly_evaluated", "newly_unevaluated",
    "newly_scored", "newly_unscored",
)


def locked_baseline():
    data = baseline.verify_inputs()
    path = baseline.OUTPUT_DIR / "evaluation-v3.json"
    manifest_path = baseline.OUTPUT_DIR / "evaluation-manifest.json"
    require(sha256(path) == BASELINE_EVALUATION_SHA256
            and sha256(manifest_path) == BASELINE_EVALUATION_MANIFEST_SHA256, "Baseline evaluation fingerprint mismatch.")
    manifest = load_json(manifest_path)
    require(manifest["input_checksums"] == data["fingerprints"]
            and manifest["evaluation_sha256"] == sha256(path), "Baseline evaluation binding mismatch.")
    result = load_json(path)
    require(result == baseline.evaluate(data), "Baseline evaluation does not match its recomputation.")
    return result, {
        **data["fingerprints"],
        "evaluation_sha256": sha256(path),
        "evaluation_manifest_sha256": sha256(manifest_path),
    }


def align(old_rows, new_rows, key_fields):
    def index(rows):
        return {tuple(row[key] for key in key_fields): row for row in rows}

    old, new = index(old_rows), index(new_rows)
    require(len(old) == len(old_rows) and len(new) == len(new_rows), "Duplicate comparison observations.")
    require(old.keys() == new.keys(), "Comparison populations differ.")
    pairs = [(old[key], new[key]) for key in sorted(old)]
    require(all(a["reference"] == b["reference"] and a["origin"] == b["origin"] for a, b in pairs),
            "Comparison reference or origin differs.")
    return pairs


def paired_metrics(old, new):
    rates = {}
    for field in RATES:
        a, b = old[field], new[field]
        delta = None if a["value"] is None or b["value"] is None else (b["value"] - a["value"]) * 100
        rates[field] = {"v3": a, "v4": b, "delta_percentage_points": delta}
    counts = {
        field: {key: {"v3": value, "v4": new[field][key], "delta": new[field][key] - value}
                for key, value in old[field].items()}
        for field in COUNTS
    }
    for field in ("pair_count", "scored_pairs", "reference_binary_count", "total_reference_violations"):
        counts[field] = {"v3": old[field], "v4": new[field], "delta": new[field] - old[field]}
    return {"rates": rates, "counts": counts}


def compare_group(pairs):
    old, new, common_old, common_new = [], [], [], []
    transitions = Counter()
    events = {event: [] for event in ROW_EVENTS}
    for a, b in pairs:
        reference = a["reference"]
        before, after = a["prediction"], b["prediction"]
        old.append((reference, before))
        new.append((reference, after))
        transitions[(before, after)] += 1
        old_binary, new_binary = before in BINARY, after in BINARY
        reference_binary = reference in BINARY
        if reference_binary and old_binary and new_binary:
            common_old.append((reference, before))
            common_new.append((reference, after))
        old_category, new_category = a["category"], b["category"]
        record = {key: a[key] for key in ("case_id", "rule_id", "origin", "reference") if key in a}
        record.update(v3=before, v4=after, v3_category=old_category, v4_category=new_category)
        for error, correction in (("fp", "TN"), ("fn", "TP")):
            if old_category == error.upper():
                if new_category == correction:
                    events[f"corrected_{error}"].append(record)
                elif new_category == old_category:
                    events[f"persisting_{error}"].append(record)
                elif not new_binary:
                    events[f"{error}_to_unscored"].append(record)
            elif new_category == error.upper():
                events[f"new_{error}"].append(record)
        if old_binary != new_binary:
            events["newly_evaluated" if new_binary else "newly_unevaluated"].append(record)
            if reference_binary:
                events["newly_scored" if new_binary else "newly_unscored"].append(record)
    return {
        "complete_case": paired_metrics(baseline.summarize(old), baseline.summarize(new)),
        "common_scored": {
            "count": len(common_old),
            **paired_metrics(baseline.summarize(common_old), baseline.summarize(common_new)),
        },
        "prediction_status_transitions": [
            {"v3": a, "v4": b, "count": count} for (a, b), count in sorted(transitions.items())
        ],
        "event_counts": {name: len(records) for name, records in events.items()},
        "events": events,
    }


def compare(v3, current):
    require(v3["status"] == current["status"] == STATUS, "Unexpected comparison status.")
    require(v3["reference_rubric"] == current["reference_rubric"] == v4.PROFILE, "Different reference rubrics.")
    rule_pairs = align(v3["pair_results"], current["pair_results"], ("case_id", "rule_id"))
    code_pairs = align(v3["code_level"]["cases"], current["code_level"]["cases"], ("case_id",))
    rules = sorted({a["rule_id"] for a, _ in rule_pairs})
    origins = sorted({a["origin"] for a, _ in rule_pairs})
    return {
        "status": STATUS, "reference_rubric": v4.PROFILE,
        "detector_profiles": {"v3": v3["detector_profile"], "v4": current["detector_profile"]},
        "common_scored_definition": "Binary reference and binary predictions from both detectors.",
        "event_definition": {
            "newly_evaluated": "Nonbinary v3 prediction became binary in v4 across all references.",
            "newly_scored": "Newly evaluated with binary reference.",
            "corrected_fp_fn": "Prior FP or FN became TN or TP respectively, with the reference held constant.",
        },
        "rule_level": {
            "overall": compare_group(rule_pairs),
            "by_rule": {rule: compare_group([p for p in rule_pairs if p[0]["rule_id"] == rule]) for rule in rules},
            "by_origin": {origin: compare_group([p for p in rule_pairs if p[0]["origin"] == origin]) for origin in origins},
        },
        "code_level": {
            "overall": compare_group(code_pairs),
            "by_origin": {origin: compare_group([p for p in code_pairs if p[0]["origin"] == origin]) for origin in origins},
        },
        **RESEARCH_FLAGS,
    }


def comparison_inputs(run, evaluation):
    old, old_hashes = locked_baseline()
    new, data = v4.verified_evaluation(run, evaluation)
    for key in ("reference_sha256", "lock_manifest_sha256", "corpus_sha256"):
        require(old_hashes[key] == data["fingerprints"][key], f"Nonidentical comparison input: {key}")
    return old, new, {
        "v3": old_hashes,
        "v4": {
            **data["fingerprints"],
            "evaluation_sha256": sha256(evaluation / "evaluation-v4.json"),
            "evaluation_manifest_sha256": sha256(evaluation / "evaluation-manifest.json"),
        },
    }


def comparison_hashes():
    return {path.name: sha256(path) for path in (Path(__file__), ROOT / "tools" / "evaluate_component_baseline_v3.py")}


def run_comparison(run, evaluation, output):
    require(not output.exists(), f"Output already exists: {output}")
    old, new, inputs = comparison_inputs(run, evaluation)
    sources = comparison_hashes()
    comparison = compare(old, new)
    require(comparison_inputs(run, evaluation)[2] == inputs and comparison_hashes() == sources,
            "Comparison inputs changed.")
    output.mkdir(parents=True, exist_ok=False)
    path = output / "comparison-v3-v4.json"
    write_json(path, comparison)
    write_json(output / "comparison-manifest.json", {
        "status": STATUS, "created_at": now(), "input_checksums": inputs,
        "comparison_tool_sha256": sources, "comparison_sha256": sha256(path),
        **RESEARCH_FLAGS,
    })
    return comparison


def verified_comparison(run, evaluation, output):
    old, new, inputs = comparison_inputs(run, evaluation)
    manifest = load_json(output / "comparison-manifest.json")
    path = output / "comparison-v3-v4.json"
    require(manifest["status"] == STATUS and all(manifest[flag] is False for flag in RESEARCH_FLAGS),
            "Wrong comparison research status.")
    require(manifest["comparison_sha256"] == sha256(path) and manifest["input_checksums"] == inputs
            and manifest["comparison_tool_sha256"] == comparison_hashes(), "Comparison binding mismatch.")
    result = load_json(path)
    require(result == compare(old, new), "Comparison does not match its recomputation.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=v4.RUN)
    parser.add_argument("--evaluation", type=Path, default=v4.OUTPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    action = verified_comparison if args.audit else run_comparison
    report = action(args.run, args.evaluation, args.output)
    print("Common scored rule pairs:", report["rule_level"]["overall"]["common_scored"]["count"])
    print("Common scored controllers:", report["code_level"]["overall"]["common_scored"]["count"])


if __name__ == "__main__":
    main()
