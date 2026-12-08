"""Adapt explicit v4 checks to the historical four-status prediction contract."""

import hashlib
import json

from component_evaluator_v4 import RULE_IDS
from validate_annotations import require

from critic_agent.laravel_policy_v4 import MIXED_RULES, STATUSES, combine_statuses, mandatory_status, rule_category
from critic_agent.laravel_profile import ANALYZERS, profile_manifest
from critic_agent.laravel_profile_v4 import check_pint_for_v4


PROFILE = "laravel-12-v4"
STATUS_MAPPING = {
    status: "NOT_EVALUATED" if status == "NOT_APPLICABLE" else status
    for status in sorted(STATUSES)
}
EXECUTION_FLAGS = {
    "reference_labels_used": False,
    "candidate_execution": False,
    "dynamic_tests_executed": False,
}
RESEARCH_FLAGS = {
    "ground_truth_finalized": False,
    "independent_review_completed": False,
    "summative_evaluation": False,
    "held_out": False,
    "corpus_frozen": False,
    "p11_approved": False,
}


def prediction_rows(case_id, detector, binding):
    require(detector["target_profile"] == PROFILE, "Detector profile mismatch.")
    require(detector["dynamic_tests"] == "not_run", "Unexpected dynamic tests.")
    results = detector["rule_results"]
    require(set(results) == RULE_IDS, "Incomplete rule coverage.")
    require(detector["mandatory_status"] == mandatory_status(results), "Invalid mandatory status.")

    rows = []
    for rule, check in sorted(results.items()):
        status = check["status"]
        require(check["rule_id"] == rule and status in STATUSES, f"Invalid check: {rule}")
        require(check["category"] == rule_category(rule), f"Invalid rule category: {rule}")
        require(bool(check["reason"]), f"Missing coverage reason: {rule}")
        require(bool(check["findings"]) == (status == "VIOLATED"), f"Invalid findings: {rule}")
        parts = check["parts"]
        require({part: item["category"] for part, item in parts.items()} == MIXED_RULES.get(rule, {}),
                f"Invalid mixed components: {rule}")
        if parts:
            require(combine_statuses(item["status"] for item in parts.values()) == status, f"Invalid mixed status: {rule}")
        rows.append({
            "case_id": case_id,
            "rule_id": rule,
            "status": STATUS_MAPPING[status],
            "detector_status": status,
            "reason": check["reason"],
            "finding_count": len(check["findings"]),
            **binding,
        })
    return rows


def run_detector(case, controller, specification, *, php, pint_runner):
    source = controller.read_bytes()
    spec_bytes = specification.read_bytes()
    binding = {
        "controller_sha256": hashlib.sha256(source).hexdigest(),
        "spec_sha256": hashlib.sha256(spec_bytes).hexdigest(),
    }
    require(all(case[key] == value for key, value in binding.items()), "Source binding mismatch.")
    code = source.decode("utf-8")
    spec = json.loads(spec_bytes.decode("utf-8-sig"))
    detector = ANALYZERS[PROFILE](code, spec, php)
    pint = check_pint_for_v4(detector, code, controller, spec["controller"], pint_runner)
    if pint["status"] in {"PASSED_STYLE", "FAILED_STYLE"}:
        require(pint["candidate_sha256"] == binding["controller_sha256"], "Pint source binding mismatch.")
    require(
        controller.read_bytes() == source and specification.read_bytes() == spec_bytes,
        "Detector input was modified.",
    )

    return {
        "case_id": case["case_id"],
        "profile": PROFILE,
        "profile_manifest": profile_manifest(PROFILE),
        **binding,
        "coverage_method": "EXPLICIT_V4_RULE_RESULTS",
        "detector_result": detector,
        "pint_result": pint,
        "predictions": prediction_rows(case["case_id"], detector, binding),
        **EXECUTION_FLAGS,
    }
