
MANDATORY_RULES = frozenset({
    "LV-S01", "LV-S02", "LV-S03",
    "LV-V02", "LV-V03", "LV-V05",
    "LV-R02", "LV-R03"
})

ADVISORY_RULES = frozenset({
    "LV-S04", "LV-S06", "LV-S07",
    "LV-V04", "LV-I01", "LV-I02",
    "LV-E01", "LV-E02", "LV-E03",
    "LV-R01", "LV-G01", "LV-G05"
})

MIXED_RULES = {
    "LV-S05": {
        "public": "MANDATORY",
        "non-static": "ADVISORY"
    },
    "LV-V01": {
        "core": "MANDATORY",
        "method": "ADVISORY"
    }
}

RULE_IDS = frozenset(
    MANDATORY_RULES
    | ADVISORY_RULES
    | MIXED_RULES.keys()
)

STATUSES = frozenset({
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "NOT_EVALUATED",
    "ERROR"
})


def rule_category(rule_id):

    if rule_id in MANDATORY_RULES:
        return "MANDATORY"

    if rule_id in ADVISORY_RULES:
        return "ADVISORY"

    if rule_id in MIXED_RULES:
        return "MIXED"

    raise ValueError(
        f"Unknown rule: {rule_id}"
    )


def new_rule_results():

    results = {}

    for rule_id in sorted(RULE_IDS):

        results[rule_id] = {
            "rule_id": rule_id,
            "category": rule_category(rule_id),
            "status": "NOT_EVALUATED",
            "reason": "Rule implementation or check pending.",
            "findings": [],
            "parts": {
                part: {
                    "category": category,
                    "status": "NOT_EVALUATED"
                }
                for part, category
                in MIXED_RULES.get(
                    rule_id, {}
                ).items()
            }
        }

    return results


def combine_statuses(statuses):

    statuses = list(statuses)

    if not statuses or not set(statuses) <= STATUSES:
        raise ValueError("Invalid rule statuses.")

    for status in (
        "VIOLATED",
        "ERROR",
        "NOT_EVALUATED",
        "COMPLIANT"
    ):

        if status in statuses:
            return status

    return "NOT_APPLICABLE"


def mandatory_status(results):

    if set(results) != RULE_IDS:
        raise ValueError("Incomplete rule results.")

    statuses = []

    for rule in MANDATORY_RULES:

        status = results[rule]["status"]

        if status == "NOT_APPLICABLE" and rule not in {
            "LV-V03", "LV-V05"
        }:

            raise ValueError(
                f"Mandatory rule cannot be N/A: {rule}"
            )

        statuses.append(status)

    for rule, parts in MIXED_RULES.items():

        for part, category in parts.items():

            if category == "MANDATORY":

                status = results[rule]["parts"][part]["status"]

                if status == "NOT_APPLICABLE":

                    raise ValueError(
                        f"Mandatory part cannot be N/A: "
                        f"{rule}/{part}"
                    )

                statuses.append(status)

    overall = combine_statuses(statuses)

    return {
        "VIOLATED": "MANDATORY_RULES_FAILED",
        "ERROR": "MANDATORY_CHECK_ERROR",
        "NOT_EVALUATED": "MANDATORY_CHECKS_INCOMPLETE",
        "COMPLIANT": "MANDATORY_RULES_PASSED"
    }[overall]
