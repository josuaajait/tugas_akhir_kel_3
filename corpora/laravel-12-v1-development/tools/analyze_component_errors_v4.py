"""Record v4 disagreements and revisit the eight v3 discrepancies."""

import argparse
import re
from collections import Counter
from pathlib import Path

import compare_component_detectors_v3_v4 as comparison
import evaluate_component_detector_v4 as evaluator
from component_detector_adapter_v4 import RESEARCH_FLAGS
from component_evaluator_v4 import BINARY
from run_component_baseline_v3 import write_json
from run_component_detector_v4 import STATUS, now
from validate_annotations import ROOT, WORK, load_json, require, sha256


OUTPUT = WORK / "component-detector-v4-error-analysis"
BASELINE_DISCREPANCIES = {
    ("EDGE-004", "LV-V04"): "FP",
    ("SYN-006", "LV-I02"): "FP",
    ("SYN-016", "LV-I02"): "FP",
    ("EDGE-001", "LV-E03"): "FN",
    ("EDGE-003", "LV-I01"): "FN",
    ("EDGE-005", "LV-V01"): "FN",
    ("EDGE-007", "LV-V03"): "NOT_EVALUATED",
    ("QWN-008", "LV-V03"): "NOT_EVALUATED",
}
CAUSES = {
    "implementation_defect", "unsupported_syntax", "unsupported_control_flow", "data_flow_limitation",
    "applicability_issue", "coverage_reporting_limitation", "rule_interpretation_difference",
    "provisional_reference_attribution", "environment_error",
}
LIMITATION = "Perbandingan terhadap snapshot preliminary pada korpus pengembangan."
OVERRIDABLE = {"cause", "root_cause", "proposed_improvement", "research_limitation", "methods", "source_locations"}


def location(path, source, method, line):
    valid_line = line if isinstance(line, int) and 1 <= line <= len(source) else None
    return {
        "path": path, "method": method, "line": valid_line,
        "excerpt": source[valid_line - 1].strip() if valid_line else None,
    }


def evidence_locations(path, source, check, reference):
    places = []
    part_observations = [item for part in check["parts"].values() for item in part.get("observations", [])]
    for evidence in [*check.get("observations", []), *part_observations, *check["findings"]]:
        detail = evidence.get("location", evidence)
        if detail.get("method") or detail.get("line"):
            place = location(path, source, detail.get("method"), detail.get("line"))
            if place not in places:
                places.append(place)
    if not places:
        ref_line = reference.get("line_reference") or ""
        match = re.search(r"(?i)(?:\bL|\bline\s+|\bbaris\s+)([0-9]+)\b", ref_line)
        places.append(location(path, source, None, int(match[1]) if match else None))
    return places


def implementation(rule):
    if rule == "LV-G01":
        return ["critic_agent/pint_v4.py", "critic_agent/laravel_profile_v4.py"]
    return ["critic_agent/laravel_rules_v4.py" if rule.startswith(("LV-S", "LV-R"))
            else "critic_agent/laravel_checks_v4.py"]


def diagnose(row, detector, reference):
    rule = row["rule_id"]
    check = detector["rule_results"][rule]
    reason = check["reason"]
    detail = " ".join([reason, *(item.get("reason", "") for item in check.get("observations", []))]).lower()
    status = check["status"]
    if status == "ERROR":
        return ("environment_error", reason, "Periksa receipt alat dan reproduksi kegagalan lingkungan.")
    if status == "NOT_APPLICABLE" and row["reference"] in BINARY:
        return ("applicability_issue", reason, "Bandingkan syarat penerapan dari spesifikasi dengan interpretasi acuan.")
    if status == "NOT_EVALUATED":
        if detector["rule_results"]["LV-S01"]["status"] == "ERROR":
            return ("environment_error", "Tahap PHP mendahului pemeriksaan aturan ini.",
                    "Pulihkan lingkungan PHP dan gunakan direktori run baru.")
        if detector["rule_results"]["LV-S01"]["status"] == "VIOLATED" or "unsupported structure" in detail:
            return ("unsupported_syntax", reason, "Pertahankan gate sintaks dan status cakupan per aturan.")
        if detector["rule_results"]["LV-S03"]["status"] == "VIOLATED" and (
                "pending" in detail or "concrete class unavailable" in detail):
            return ("coverage_reporting_limitation", "Kelas konkret yang diharapkan tidak ditemukan.",
                    "Catat prasyarat kelas pada setiap pemeriksaan yang dilewati.")
        if reference["team_ratification_pending"] and rule == "LV-V03":
            return ("provisional_reference_attribution", reason,
                    "Ratifikasi atribusi field unique yang hilang terhadap LV-V02 dan LV-V03.")
        if "flow" in detail or "across all paths" in detail:
            return ("unsupported_control_flow", reason, "Tambahkan cabang yang dikenali dan uji seluruh jalur menuju penyimpanan.")
        if rule in {"LV-I01", "LV-I02", "LV-E03", "LV-V03"} and "unavailable" not in detail:
            return ("data_flow_limitation", reason, "Perluas asal nilai, alias receiver, dan invalidasi saat assignment.")
        return ("coverage_reporting_limitation", reason,
                "Catat prasyarat yang hilang dan lokasi metode agar abstensi dapat ditelusuri.")
    if row["reference"] == "NOT_APPLICABLE":
        return ("applicability_issue", reason, "Telusuri perbedaan syarat applicability antara spesifikasi dan acuan.")
    if reference["team_ratification_pending"]:
        return ("provisional_reference_attribution", reason,
                "Minta ratifikasi terhadap catatan rekonsiliasi terkait sebelum mengubah interpretasi.")
    return ("rule_interpretation_difference", reason,
            "Tinjau potongan PHP dan kriteria rubrik, lalu buat fixture pembanding terpisah.")


def error_records(report, data, run, reviews=None):
    reviews = {} if reviews is None else reviews
    output = []
    used = set()
    for row in report["pair_results"]:
        category = row["category"]
        if category in {"TP", "TN"}:
            continue
        if category.startswith("REFERENCE_") and row["prediction"] != "VIOLATED":
            continue
        case_id, rule = row["case_id"], row["rule_id"]
        key = case_id, rule
        case = data["cases"][case_id]
        reference = data["references"][key]
        receipt_path = run / "cases" / f"{case_id}.json"
        detector = load_json(receipt_path)["detector_result"]
        check = detector["rule_results"][rule]
        source = (ROOT / case["controller"]).read_text(encoding="utf-8").splitlines()
        places = evidence_locations(case["controller"], source, check, reference)
        cause, root_cause, proposed = diagnose(row, detector, reference)
        detail = {
            **row,
            "methods": sorted({place["method"] for place in places if place["method"]}),
            "source_locations": places,
            "evidence": {
                "receipt": f"cases/{case_id}.json",
                "detector_reason": check["reason"],
                "detector_findings": check["findings"],
                "observations": check.get("observations", []),
                "mixed_parts": check["parts"],
                "reference_reason": reference["reference_reason"],
                "reference_location": reference["line_reference"],
                "reference_evidence": reference["reference_evidence"],
                "reference_annotation_method": reference["reference_annotation_method"],
            },
            "cause": cause, "root_cause": root_cause, "related_detector_implementation": implementation(rule),
            "proposed_improvement": proposed, "research_limitation": LIMITATION,
            "team_ratification_pending": reference["team_ratification_pending"],
            "reconciliation_records": reference["reconciliation_records"],
            "analysis_basis": "DETECTOR_DIAGNOSTICS_AND_PRELIMINARY_REFERENCE",
        }
        if key in reviews:
            review = reviews[key]
            require(review.keys() <= OVERRIDABLE and review["cause"] in CAUSES, f"Invalid case analysis: {key}")
            detail.update(review, analysis_basis="TECHNICAL_SOURCE_INSPECTION")
            used.add(key)
        output.append(detail)
    require(used == reviews.keys(), "Case analysis is not bound to a reported discrepancy.")
    return output


def revisit_baseline(old, new, data):
    before = {(row["case_id"], row["rule_id"]): row for row in old["pair_results"]}
    after = {(row["case_id"], row["rule_id"]): row for row in new["pair_results"]}
    pending = load_json(ROOT / "labels" / "pending-reconciliations.json")["records"]
    rows = []
    for key, old_category in BASELINE_DISCREPANCIES.items():
        a, b = before[key], after[key]
        require(a["category"] == old_category and a["reference"] == b["reference"], f"Changed baseline discrepancy: {key}")
        if b["prediction"] not in BINARY:
            outcome = "STILL_NOT_EVALUATED" if old_category == "NOT_EVALUATED" else "NOW_UNSCORED"
        elif old_category == "NOT_EVALUATED":
            outcome = "NEWLY_EVALUATED"
        else:
            outcome = "CORRECTED" if b["category"] in {"TP", "TN"} else "STILL_INCORRECT"
        case_id, rule = key
        rows.append({
            "case_id": case_id, "rule_id": rule, "origin": b["origin"], "reference": b["reference"],
            "v3_prediction": a["prediction"], "v3_category": a["category"],
            "v4_prediction": b["prediction"], "v4_detector_status": b["detector_status"],
            "v4_category": b["category"], "outcome": outcome,
            "affected_by_provisional_interpretation": any(record["case_id"] == case_id for record in pending),
            "team_ratification_pending_for_rule": data["references"][key]["team_ratification_pending"],
        })
    return rows


def build_analysis(run, evaluation, compare_dir, reviews_path):
    comparison.verified_comparison(run, evaluation, compare_dir)
    old, _ = comparison.locked_baseline()
    report, data = evaluator.verified_evaluation(run, evaluation)
    reviews = {}
    if reviews_path:
        review_data = load_json(reviews_path)
        require(review_data["prediction_sha256"] == data["fingerprints"]["predictions_sha256"], "Review belongs to another run.")
        for item in review_data["records"]:
            key = item["case_id"], item["rule_id"]
            require(key not in reviews, f"Duplicate technical analysis: {key}")
            reviews[key] = item["analysis"]
    records = error_records(report, data, run, reviews)
    cases = [row for row in report["code_level"]["cases"] if row["category"] not in {"TP", "TN"}]
    return {
        "status": STATUS,
        "record_count": len(records),
        "by_category": dict(Counter(row["category"] for row in records)),
        "by_cause": dict(Counter(row["cause"] for row in records)),
        "records": records,
        "code_level_disagreements": [
            {**case,
             "rule_records": [row["rule_id"] for row in records if row["case_id"] == case["case_id"]],
             "nonbinary_predictions": [
                 {"rule_id": row["rule_id"], "detector_status": row["detector_status"], "reference": row["reference"]}
                 for row in report["pair_results"]
                 if row["case_id"] == case["case_id"] and row["prediction"] not in BINARY
             ]}
            for case in cases
        ],
        "baseline_discrepancies": revisit_baseline(old, report, data),
        **RESEARCH_FLAGS,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=evaluator.RUN)
    parser.add_argument("--evaluation", type=Path, default=evaluator.OUTPUT)
    parser.add_argument("--comparison", type=Path, default=comparison.OUTPUT)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if not args.audit:
        require(not args.output.exists(), f"Output already exists: {args.output}")
    result = build_analysis(args.run, args.evaluation, args.comparison, args.reviews)
    report_path = args.output / "error-analysis-v4.json"
    binding = {
        "run_manifest_sha256": sha256(args.run / "run-manifest.json"),
        "evaluation_manifest_sha256": sha256(args.evaluation / "evaluation-manifest.json"),
        "comparison_manifest_sha256": sha256(args.comparison / "comparison-manifest.json"),
        "reviews_sha256": sha256(args.reviews) if args.reviews else None,
        "tool_sha256": sha256(Path(__file__)),
    }
    manifest_path = args.output / "error-analysis-manifest.json"
    if args.audit:
        manifest = load_json(manifest_path)
        require(manifest["input_checksums"] == binding and manifest["report_sha256"] == sha256(report_path)
                and load_json(report_path) == result, "Error analysis integrity check failed.")
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        write_json(report_path, result)
        write_json(manifest_path, {
            "status": STATUS, "created_at": now(), "input_checksums": binding,
            "report_sha256": sha256(report_path), **RESEARCH_FLAGS,
        })
    print(f"{result['record_count']} rule-level discrepancies; {len(result['baseline_discrepancies'])} baseline follow-ups")


if __name__ == "__main__":
    main()
