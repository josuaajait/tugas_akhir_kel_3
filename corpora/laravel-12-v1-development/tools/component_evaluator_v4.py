
from collections import Counter

from validate_annotations import require
from reconcile_reference_annotations import RULE_IDS


REFERENCE_LABELS = (
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "UNDETERMINED"
)

PREDICTION_STATUSES = (
    "COMPLIANT",
    "VIOLATED",
    "NOT_EVALUATED",
    "ERROR"
)

BINARY = {"COMPLIANT", "VIOLATED"}

STATIC_RULES = RULE_IDS - {"LV-G01"}


def normalize_predictions(
    case_id,
    static_result,
    pint_result=None,
    *,
    expected_profile,
    checked_rules=(),
    static_error=None
):
    """Normalize findings without assuming unchecked rules pass."""

    require(
        bool(case_id),
        "Missing case identifier."
    )

    checked = set(checked_rules)

    require(
        checked <= STATIC_RULES,
        "Invalid checked rule identifiers."
    )

    observed = Counter()

    predictions = {}

    if static_result is None:

        require(
            not checked,
            "Checks cannot be confirmed without a result."
        )

    else:

        require(
            static_error is None,
            "Conflicting static analyzer result."
        )

        require(
            static_result["ruleset"]
            == expected_profile,
            "Detector profile mismatch."
        )

        require(
            static_result["status"] in {
                "STATIC_FAIL",
                "RULES_FAIL",
                "RULES_PASSED"
            },
            "Invalid static analyzer status."
        )

        structure_ok = static_result["structure_ok"]

        require(
            isinstance(structure_ok, bool),
            "Invalid structure status."
        )

        require(
            structure_ok
            == (static_result["status"] != "STATIC_FAIL"),
            "Inconsistent static analyzer status."
        )

        for finding in static_result["findings"]:

            rule = finding["check"]

            require(
                rule in STATIC_RULES,
                f"Unknown static rule: {rule}"
            )

            observed[rule] += 1

        require(
            bool(observed)
            == (static_result["status"] != "RULES_PASSED"),
            "Inconsistent findings status."
        )

        if not structure_ok:

            require(
                all(
                    rule.startswith("LV-S")
                    for rule in checked | set(observed)
                ),
                "Non-structural checks cannot be confirmed "
                "after structural failure."
            )

        if "LV-S01" in observed:

            require(
                checked <= {"LV-S01"}
                and set(observed) == {"LV-S01"},
                "Invalid syntax must not imply "
                "other completed checks."
            )

    for rule in sorted(STATIC_RULES):

        if static_error is not None:

            status = "ERROR"
            reason = static_error

        elif rule in observed:

            status = "VIOLATED"
            reason = "Observed detector finding."

        elif rule in checked:

            status = "COMPLIANT"
            reason = "Explicitly confirmed completed check."

        else:

            status = "NOT_EVALUATED"
            reason = "Completed rule check not confirmed."

            if (
                static_result is not None
                and not static_result["structure_ok"]
            ):

                reason = (
                    "Structural failure or incomplete "
                    "rule coverage."
                )

        predictions[rule] = {
            "case_id": case_id,
            "rule_id": rule,
            "status": status,
            "reason": reason,
            "finding_count": observed[rule]
        }

    # Pint is evaluated separately from static findings.

    if pint_result is None:

        status = "NOT_EVALUATED"
        reason = "Pint was not executed."
        count = 0

    else:

        pint_status = pint_result["status"]

        fixers = pint_result.get("fixers", [])

        require(
            isinstance(fixers, list),
            "Invalid Pint fixers."
        )

        if pint_status == "PASSED_STYLE":

            require(
                not fixers,
                "Passed Pint result contains fixers."
            )

            status = "COMPLIANT"
            reason = "Pint completed without findings."
            count = 0

        elif pint_status == "FAILED_STYLE":

            require(
                bool(fixers)
                and all(
                    isinstance(item, str) and item
                    for item in fixers
                ),
                "Missing Pint findings."
            )

            status = "VIOLATED"
            reason = "Pint reported style violations."
            count = len(set(fixers))

        elif pint_status == "ERROR":

            status = "ERROR"
            reason = (
                pint_result.get("reason")
                or "Pint execution failed."
            )

            count = 0

        else:

            raise ValueError(
                f"Unknown Pint status: {pint_status}"
            )

    predictions["LV-G01"] = {
        "case_id": case_id,
        "rule_id": "LV-G01",
        "status": status,
        "reason": reason,
        "finding_count": count
    }

    return [
        predictions[rule]
        for rule in sorted(predictions)
    ]


def ratio(numerator, denominator):

    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": (
            numerator / denominator
            if denominator else None
        )
    }


def calculate_metrics(pairs):
    """Calculate descriptive complete-case binary metrics."""

    cross_counts = {
        reference: {
            prediction: 0
            for prediction in PREDICTION_STATUSES
        }
        for reference in REFERENCE_LABELS
    }

    for reference, prediction in pairs:

        require(
            reference in REFERENCE_LABELS,
            f"Invalid reference label: {reference}"
        )

        require(
            prediction in PREDICTION_STATUSES,
            f"Invalid prediction status: {prediction}"
        )

        cross_counts[reference][prediction] += 1

    c = cross_counts["COMPLIANT"]
    v = cross_counts["VIOLATED"]

    tp = v["VIOLATED"]
    fp = c["VIOLATED"]
    tn = c["COMPLIANT"]
    fn = v["COMPLIANT"]

    scored = tp + fp + tn + fn

    not_applicable = sum(
        cross_counts["NOT_APPLICABLE"].values()
    )

    undetermined = sum(
        cross_counts["UNDETERMINED"].values()
    )

    not_evaluated = (
        c["NOT_EVALUATED"]
        + v["NOT_EVALUATED"]
    )

    errors = c["ERROR"] + v["ERROR"]

    applicable_binary = (
        scored + not_evaluated + errors
    )

    total = (
        applicable_binary
        + not_applicable
        + undetermined
    )

    return {
        "pair_count": total,
        "reference_binary_count": applicable_binary,
        "scored_pairs": scored,

        "confusion_matrix": {
            "TP": tp,
            "FP": fp,
            "TN": tn,
            "FN": fn
        },

        "excluded_pairs": {
            "reference_not_applicable":
                not_applicable,

            "reference_undetermined":
                undetermined,

            "binary_reference_not_evaluated":
                not_evaluated,

            "binary_reference_error":
                errors
        },

        "cross_counts": cross_counts,

        "precision": ratio(tp, tp + fp),

        "recall": ratio(tp, tp + fn),

        "fpr": ratio(fp, fp + tn),

        "f1": ratio(
            2 * tp,
            2 * tp + fp + fn
        ),

        "accuracy": ratio(
            tp + tn,
            scored
        ),

        "reference_binary_coverage": ratio(
            applicable_binary,
            total
        ),

        "prediction_coverage": ratio(
            scored,
            applicable_binary
        ),

        "overall_scored_coverage": ratio(
            scored,
            total
        ),

        "aggregation_policy":
            "EXPLORATORY_COMPLETE_CASE_ONLY"
    }


def index_rows(rows, expected_pairs, field):

    indexed = {}

    allowed = (
        REFERENCE_LABELS
        if field == "label"
        else PREDICTION_STATUSES
    )

    for row in rows:

        key = (
            row["case_id"],
            row["rule_id"]
        )

        require(
            key in expected_pairs,
            f"Unexpected annotation pair: {key}"
        )

        require(
            key not in indexed,
            f"Duplicate annotation pair: {key}"
        )

        require(
            row[field] in allowed,
            f"Invalid {field}: {key}"
        )

        if field == "status":

            require(
                isinstance(row.get("reason"), str)
                and bool(row["reason"].strip()),
                f"Missing prediction reason: {key}"
            )

        indexed[key] = row

    require(
        set(indexed) == expected_pairs,
        "Incomplete annotation matrix."
    )

    return indexed


def evaluate_rule_matrix(
    reference_rows,
    prediction_rows,
    *,
    case_origins,
    rule_ids,
    reference_profile,
    prediction_profile
):

    require(
        bool(reference_profile)
        and reference_profile == prediction_profile,
        "Reference and prediction profiles must match."
    )

    rules = list(rule_ids)

    require(
        bool(rules)
        and len(rules) == len(set(rules))
        and set(rules) <= RULE_IDS,
        "Invalid evaluation rule scope."
    )

    require(
        bool(case_origins)
        and all(
            isinstance(origin, str) and origin.strip()
            for origin in case_origins.values()
        ),
        "Invalid case origin mapping."
    )

    expected = {
        (case_id, rule_id)
        for case_id in case_origins
        for rule_id in rules
    }

    references = index_rows(
        reference_rows,
        expected,
        "label"
    )

    predictions = index_rows(
        prediction_rows,
        expected,
        "status"
    )

    def summarize(keys):

        return calculate_metrics(
            (
                references[key]["label"],
                predictions[key]["status"]
            )
            for key in sorted(keys)
        )

    by_rule = {
        rule: summarize({
            key for key in expected
            if key[1] == rule
        })
        for rule in sorted(rules)
    }

    by_origin = {}

    for origin in sorted(
        set(case_origins.values())
    ):

        by_origin[origin] = summarize({
            key for key in expected
            if case_origins[key[0]] == origin
        })

    return {
        "status": "EXPLORATORY_EVALUATION_ONLY",
        "profile": reference_profile,
        "unit": "CASE_RULE_PAIR",
        "case_count": len(case_origins),
        "rule_count": len(rules),

        "overall": summarize(expected),

        "by_rule": by_rule,

        "by_origin": by_origin,

        "ground_truth_finalized": False,
        "summative_evaluation": False,
        "code_level_policy_approved": False
    }

def aggregate_reference(labels):

    labels = list(labels)

    require(
        bool(labels)
        and set(labels) <= set(REFERENCE_LABELS),
        "Invalid reference aggregation input."
    )

    if "VIOLATED" in labels:
        return "VIOLATED"

    if "UNDETERMINED" in labels:
        return "UNDETERMINED"

    if "COMPLIANT" in labels:
        return "COMPLIANT"

    return "NOT_APPLICABLE"


def aggregate_prediction(statuses):

    statuses = list(statuses)

    require(
        bool(statuses)
        and set(statuses) <= set(PREDICTION_STATUSES),
        "Invalid prediction aggregation input."
    )

    if "VIOLATED" in statuses:
        return "VIOLATED"

    if "ERROR" in statuses:
        return "ERROR"

    if "NOT_EVALUATED" in statuses:
        return "NOT_EVALUATED"

    return "COMPLIANT"


def evaluate_code_matrix(
    reference_rows,
    prediction_rows,
    *,
    case_origins,
    rule_ids,
    reference_profile,
    prediction_profile
):

    reference_rows = list(reference_rows)
    prediction_rows = list(prediction_rows)
    rules = list(rule_ids)

    # Reuse existing validation of profiles,
    # rule scope, duplicates and matrix completeness.

    evaluate_rule_matrix(
        reference_rows,
        prediction_rows,
        case_origins=case_origins,
        rule_ids=rules,
        reference_profile=reference_profile,
        prediction_profile=prediction_profile
    )

    expected = {
        (case_id, rule)
        for case_id in case_origins
        for rule in rules
    }

    references = index_rows(
        reference_rows,
        expected,
        "label"
    )

    predictions = index_rows(
        prediction_rows,
        expected,
        "status"
    )

    cases = []

    for case_id in sorted(case_origins):

        reference = {
            rule: references[
                (case_id, rule)
            ]["label"]
            for rule in rules
        }

        prediction = {
            rule: predictions[
                (case_id, rule)
            ]["status"]
            for rule in rules
        }

        reference_status = aggregate_reference(
            reference.values()
        )

        # Reference applicability is not used
        # to construct the detector prediction.

        prediction_status = aggregate_prediction(
            prediction.values()
        )

        reference_violations = {
            rule
            for rule, label in reference.items()
            if label == "VIOLATED"
        }

        predicted_violations = {
            rule
            for rule, status in prediction.items()
            if status == "VIOLATED"
        }

        matched_violations = (
            reference_violations
            & predicted_violations
        )

        cases.append({
            "case_id": case_id,
            "origin": case_origins[case_id],
            "reference_status": reference_status,
            "prediction_status": prediction_status,

            "reference_violations":
                sorted(reference_violations),

            "predicted_violations":
                sorted(predicted_violations),

            "matched_violations":
                sorted(matched_violations),

            "unmatched_reference_violations":
                sorted(
                    reference_violations
                    - predicted_violations
                ),

            "unmatched_predicted_violations":
                sorted(
                    predicted_violations
                    - reference_violations
                ),

            "reference_label_counts":
                dict(Counter(reference.values())),

            "prediction_status_counts":
                dict(Counter(prediction.values()))
        })

    def summarize(selected):

        return calculate_metrics(
            (
                case["reference_status"],
                case["prediction_status"]
            )
            for case in selected
        )

    by_origin = {
        origin: summarize([
            case for case in cases
            if case["origin"] == origin
        ])
        for origin in sorted(
            set(case_origins.values())
        )
    }

    return {
        "status": "EXPLORATORY_EVALUATION_ONLY",
        "unit": "CONTROLLER",
        "profile": reference_profile,
        "classification_target":
            "ANY_RULE_VIOLATION_IN_DECLARED_SCOPE",
        "rule_scope": sorted(rules),
        "case_count": len(cases),
        "rule_count": len(rules),
        "overall": summarize(cases),
        "by_origin": by_origin,
        "cases": cases,
        "dynamic_behavior_included": False,
        "pass_fail_policy_evaluation": False,
        "code_level_policy_approved": False,
        "ground_truth_finalized": False,
        "summative_evaluation": False
    }