
"""Incremental Laravel v4 detector implementation.

Development only. Not registered as a production profile.
"""

from . import laravel_rules as legacy

from .typed_spec import validate_spec
from .static import StaticEnvironmentError

from .laravel_policy_v4 import (
    RULE_IDS,
    MIXED_RULES,
    new_rule_results,
    combine_statuses,
    mandatory_status
)


TARGET_PROFILE = "laravel-12-v4"
IMPLEMENTATION_STATUS = "PARTIAL_DEVELOPMENT"

IMPLEMENTED_RULES = frozenset({
    "LV-S01", "LV-S02", "LV-S03",
    "LV-S04", "LV-S05", "LV-S06",
    "LV-S07", "LV-R01", "LV-R02",
    "LV-R03"
})

DEBUG_FUNCTIONS = {
    "dd", "dump", "var_dump",
    "print_r", "var_export"
}

OUTPUT_FUNCTIONS = {
    "header", "http_response_code",
    "json_encode", "printf"
}


def finding(results, rule, reason, *,
            method=None, line=None, part=None):

    location = {}

    if method is not None:
        location["method"] = method

    if line is not None:
        location["line"] = line

    item = {
        "source": "laravel",
        "check": rule,
        "location": location,
        "explanation": reason,
        "evidence": reason[:1200]
    }

    if part is not None:

        item["violated_part"] = part

        item["severity"] = MIXED_RULES[rule][part]

        results[rule]["parts"][part][
            "status"
        ] = "VIOLATED"

    else:

        item["severity"] = results[rule]["category"]

    if rule == "LV-G01":

        from .pint import PINT_DOCS

        item["documentation"] = PINT_DOCS

    else:

        anchor = legacy.RULES[rule][1]

        if anchor:

            item["documentation"] = legacy.DOCS + anchor

    results[rule]["findings"].append(item)

    results[rule]["status"] = "VIOLATED"
    results[rule]["reason"] = reason


def complete(results, rule, reason):

    if results[rule]["status"] == "NOT_EVALUATED":

        results[rule]["status"] = "COMPLIANT"
        results[rule]["reason"] = reason


def mark_pending(results, rule, reason):

    if results[rule]["status"] == "NOT_EVALUATED":

        results[rule]["reason"] = reason


def check_structure(results, tokens, spec):

    parser_tokens = tokens
    namespace_positions = [index for index, token in enumerate(tokens) if token[0] == "T_NAMESPACE"]
    if len(namespace_positions) == 1:
        terminator = next((index for index in range(namespace_positions[0] + 1, len(tokens))
                           if tokens[index][0] in {";", "{"}), None)
        if terminator is not None and tokens[terminator][0] == "{":
            closing = legacy._match(tokens, terminator)
            parser_tokens = [*tokens[:terminator], [";", ";", tokens[terminator][2]],
                             *tokens[terminator + 1:closing], *tokens[closing + 1:]]

    structural, context = legacy._structure(
        parser_tokens, spec
    )
    context["file_tokens"] = parser_tokens

    # S02, S03, S04, S06 and S07 reuse
    # the existing structural token parser.

    for rule, location, token in structural:

        if rule == "LV-S05":
            continue

        finding(
            results,
            rule,
            legacy.RULES[rule][0],
            method=location.get("method"),
            line=token[2] if token else None
        )

    for rule in ("LV-S02", "LV-S03"):

        complete(
            results,
            rule,
            "Structural check completed."
        )

    if results["LV-S03"]["status"] == "VIOLATED":

        for rule in (
            "LV-S04", "LV-S05",
            "LV-S06", "LV-S07"
        ):

            if results[rule]["status"] != "VIOLATED":

                results[rule]["status"] = "NOT_EVALUATED"
                results[rule]["reason"] = (
                    "Expected concrete class unavailable."
                )

        return None

    methods = context["methods"]

    actions = {
        name: methods[name]
        for name in legacy.ACTIONS
        if name in methods
    }

    complete(
        results,
        "LV-S04",
        "CRUD action existence checked."
    )

    complete(
        results,
        "LV-S06",
        "HTML action existence checked."
    )

    if not actions:

        for rule in ("LV-S05", "LV-S07"):

            mark_pending(
                results,
                rule,
                "No assessable CRUD action."
            )

        return context

    # K-7: parameter signature only.
    # Return types are not inspected.

    complete(
        results,
        "LV-S07",
        "Existing action parameters checked."
    )

    # Separate public and non-static requirements.

    rule = results["LV-S05"]

    for part in rule["parts"]:

        rule["parts"][part]["status"] = "COMPLIANT"

    for name, action in actions.items():

        modifiers = action["modifiers"]

        line = action["token"][2]

        if {"private", "protected"} & modifiers:

            finding(
                results,
                "LV-S05",
                "Controller action is not public.",
                method=name,
                line=line,
                part="public"
            )

        if "static" in modifiers:

            finding(
                results,
                "LV-S05",
                "Controller action is static.",
                method=name,
                line=line,
                part="non-static"
            )

    rule["status"] = combine_statuses(
        part["status"]
        for part in rule["parts"].values()
    )

    if rule["status"] == "COMPLIANT":

        rule["reason"] = (
            "Existing actions are public and non-static."
        )

    return context


def valid_response_return(body, index):

    # return response()->json(...);
    # return response()->noContent(...);

    if index + 6 >= len(body):
        return False

    if not (
        body[index + 1][1].lstrip("\\").lower() == "response"
        and body[index + 2][1] == "("
        and body[index + 3][1] == ")"
        and body[index + 4][0] == "T_OBJECT_OPERATOR"
        and body[index + 5][1].lower() in {"json", "nocontent"}
        and body[index + 6][1] == "("
    ):

        return False

    closing = legacy._match(
        body, index + 6
    )

    return (
        closing + 1 < len(body)
        and body[closing + 1][1] == ";"
    )


def check_responses(results, context):

    actions = {
        name: context["methods"][name]
        for name in legacy.ACTIONS
        if name in context["methods"]
    }

    if not actions:

        mark_pending(
            results,
            "LV-R01",
            "No assessable CRUD action."
        )

        return

    incomplete = False

    for method, action in actions.items():

        body = action["body"]

        # Do not mistake a closure's return statement
        # for the enclosing action's return.

        if any(
            token[0] in {
                "T_FUNCTION", "T_FN", "T_CLASS"
            }
            for token in body
        ):

            incomplete = True
            continue

        returns = [
            index
            for index, token in enumerate(body)
            if token[0] == "T_RETURN"
        ]

        if not returns:

            finding(
                results,
                "LV-R01",
                "Existing action has no return.",
                method=method,
                line=action["token"][2]
            )

        for index in returns:

            if not valid_response_return(
                body, index
            ):

                finding(
                    results,
                    "LV-R01",
                    "Unsupported response return.",
                    method=method,
                    line=body[index][2]
                )

        for token in body:

            if token[0] in {
                "T_ECHO",
                "T_PRINT",
                "T_OPEN_TAG_WITH_ECHO",
                "T_INLINE_HTML"
            }:

                finding(
                    results,
                    "LV-R01",
                    "Direct response output.",
                    method=method,
                    line=token[2]
                )

        for index, kind, name in legacy._calls(body):

            if (
                kind == "func"
                and name.lstrip("\\").lower()
                in OUTPUT_FUNCTIONS
            ):

                finding(
                    results,
                    "LV-R01",
                    f"Direct output function: {name}",
                    method=method,
                    line=body[index][2]
                )

    if incomplete:

        mark_pending(
            results,
            "LV-R01",
            "Nested functions require further analysis."
        )

    else:

        complete(
            results,
            "LV-R01",
            "Existing action return structures checked."
        )


def check_runtime(results, context):
    tokens = context["file_tokens"]
    locations = {id(token): method for method, action in context["methods"].items()
                 for token in action["body"]}
    aliases = {}
    for index in range(len(tokens) - 5):
        if ([token[0] for token in tokens[index:index + 2]] == ["T_USE", "T_FUNCTION"]
                and tokens[index + 2][0] in legacy.NAMES and tokens[index + 3][0] == "T_AS"
                and tokens[index + 4][0] == "T_STRING" and tokens[index + 5][0] == ";"):
            aliases[tokens[index + 4][1].lower()] = tokens[index + 2][1].lstrip("\\").lower()

    indirect = False
    for index, token in enumerate(tokens):
        if token[0] == "T_EXIT":
            finding(results, "LV-R02", "Execution termination detected.",
                    method=locations.get(id(token)), line=token[2])
        if token[0] == "T_VARIABLE" and index + 1 < len(tokens) and tokens[index + 1][0] == "(":
            indirect = True

    for index, kind, name in legacy._calls(tokens):
        bare = name.lstrip("\\").lower()
        if kind == "func" and name[0] != "\\":
            bare = aliases.get(bare, bare)
        token = tokens[index]
        if (kind == "func" and bare in DEBUG_FUNCTIONS
                or kind == "method" and bare in {"dd", "dump", "ddrawsql", "dumprawsql"}):
            finding(results, "LV-R02", f"Debugging helper: {name}",
                    method=locations.get(id(token)), line=token[2])
        if kind == "func" and bare == "env":
            finding(results, "LV-R03", "Direct env() access.",
                    method=locations.get(id(token)), line=token[2])
        if kind == "func" and bare in {"call_user_func", "call_user_func_array"}:
            indirect = True

    for rule, purpose in (("LV-R02", "debugging helpers"), ("LV-R03", "env()")):
        if indirect:
            mark_pending(results, rule, "Indirect call target cannot be checked.")
        else:
            complete(results, rule, f"Parsed file checked for {purpose}.")


def summarize(results):

    findings = [
        item
        for result in results.values()
        for item in result["findings"]
    ]

    return {
        "target_profile": TARGET_PROFILE,
        "implementation_status":
            IMPLEMENTATION_STATUS,

        "implemented_rules":
            sorted(IMPLEMENTED_RULES),

        "pending_rules":
            sorted(RULE_IDS - IMPLEMENTED_RULES),

        "rule_results": results,

        "findings": findings,

        "mandatory_status":
            mandatory_status(results),

        "dynamic_tests": "not_run",

        "production_ready": False
    }


def analyze_laravel_v4_partial(
    code: str,
    spec: dict,
    php="php"
):

    validate_spec(spec)

    results = new_rule_results()

    try:

        parsed = legacy._tokenize(
            code, php
        )

    except StaticEnvironmentError as error:

        results["LV-S01"]["status"] = "ERROR"

        results["LV-S01"]["reason"] = str(error)

        return summarize(results)

    if "error" in parsed:

        finding(
            results,
            "LV-S01",
            parsed["error"],
            line=parsed.get("line")
        )

        for rule in RULE_IDS - {"LV-S01"}:

            mark_pending(
                results,
                rule,
                "Invalid PHP syntax."
            )

        return summarize(results)

    complete(
        results,
        "LV-S01",
        "PHP lint and tokenization completed."
    )

    tokens = [
        token
        for token in parsed["tokens"]
        if token[0] not in legacy.IGNORED
    ]

    try:

        context = check_structure(
            results, tokens, spec
        )

    except (IndexError, KeyError, ValueError) as error:

        # Fail conservatively when the legacy parser
        # cannot process a valid PHP construct.

        results = new_rule_results()

        complete(
            results,
            "LV-S01",
            "PHP lint and tokenization completed."
        )

        for rule in IMPLEMENTED_RULES - {"LV-S01"}:

            mark_pending(
                results,
                rule,
                f"Unsupported structure: {error}"
            )

        return summarize(results)

    if context is not None:

        check_responses(
            results,
            context
        )

        check_runtime(
            results,
            context
        )

    return summarize(results)

def analyze_laravel_v4_development(
    code: str,
    spec: dict,
    php="php",
    *,
    pint_result=None,
    expected_pint_image_id=None
):

    from .laravel_checks_v4 import (
        EXTENDED_RULES,
        apply_applicability,
        check_remaining,
        apply_pint
    )

    validate_spec(spec)

    results = new_rule_results()

    apply_applicability(results, spec)

    def finish():

        apply_pint(
            results,
            code,
            pint_result,
            expected_pint_image_id
        )

        result = summarize(results)

        implemented = (
            IMPLEMENTED_RULES | EXTENDED_RULES
        )

        result.update({
            "implementation_status":
                "DEVELOPMENT_NOT_INTEGRATED",
            "implemented_rules":
                sorted(implemented),
            "pending_rules":
                sorted(RULE_IDS - implemented)
        })

        return result

    try:

        parsed = legacy._tokenize(code, php)

    except StaticEnvironmentError as error:

        results["LV-S01"].update(
            status="ERROR",
            reason=str(error)
        )

        return finish()

    if "error" in parsed:

        finding(
            results,
            "LV-S01",
            parsed["error"],
            line=parsed.get("line")
        )

        for rule in RULE_IDS - {"LV-S01"}:

            mark_pending(
                results, rule,
                "Invalid PHP syntax."
            )

        return finish()

    complete(
        results,
        "LV-S01",
        "PHP lint and tokenization completed."
    )

    tokens = [
        token
        for token in parsed["tokens"]
        if token[0] not in legacy.IGNORED
    ]

    try:

        context = check_structure(
            results, tokens, spec
        )

    except (IndexError, KeyError, ValueError) as error:

        results = new_rule_results()

        apply_applicability(results, spec)

        complete(
            results, "LV-S01",
            "PHP lint and tokenization completed."
        )

        for rule in RULE_IDS - {"LV-S01"}:

            mark_pending(
                results, rule,
                f"Unsupported structure: {error}"
            )

        return finish()

    if context is not None:

        check_responses(results, context)
        check_runtime(results, context)

        check_remaining(results, context, spec)

    return finish()
