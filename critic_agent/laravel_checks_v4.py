
"""Additional Laravel v4 development checks.

Conservative token-based analysis of supported controller patterns.
Unsupported control flow must not imply compliance.
"""

import hashlib

from collections import defaultdict

from . import laravel_rules as legacy
from . import laravel_rules_v4 as base

from .laravel_policy_v4 import combine_statuses
from .pint import ARGUMENTS


C = "COMPLIANT"
V = "VIOLATED"
NA = "NOT_APPLICABLE"
NE = "NOT_EVALUATED"
ERROR = "ERROR"

EXTENDED_RULES = frozenset({
    "LV-V01", "LV-V02", "LV-V03",
    "LV-V04", "LV-V05",
    "LV-I01", "LV-I02",
    "LV-E01", "LV-E02", "LV-E03",
    "LV-G01", "LV-G05"
})

CONTROL_TOKENS = {
    "T_IF", "T_ELSE", "T_ELSEIF",
    "T_SWITCH", "T_MATCH",
    "T_FOR", "T_FOREACH", "T_WHILE", "T_DO",
    "T_TRY", "T_CATCH", "T_FINALLY",
    "T_FUNCTION", "T_FN", "T_GOTO",
    "T_THROW", "T_BOOLEAN_AND", "T_BOOLEAN_OR",
    "T_LOGICAL_AND", "T_LOGICAL_OR",
    "T_COALESCE"
}


def texts(tokens):
    return [token[1] for token in tokens]


def literal(tokens):

    if (
        len(tokens) == 1
        and tokens[0][0] == "T_CONSTANT_ENCAPSED_STRING"
    ):

        return tokens[0][1][1:-1]

    return None


def array_items(tokens):

    if (
        tokens
        and tokens[0][1] == "["
        and legacy._match(tokens, 0) == len(tokens) - 1
    ):

        wrapped = (
            [["(", "(", 0]]
            + tokens[1:-1]
            + [[")", ")", 0]]
        )

        return legacy._args(wrapped, 0)

    return None


def rule_strings(tokens):

    items = array_items(tokens)

    if items is None:

        value = literal(tokens)

        return value.split("|") if value is not None else []

    return [
        value
        for item in items
        if (value := literal(item)) is not None
    ]


class Observations:

    def __init__(self, results):

        self.results = results
        self.items = defaultdict(list)

    def add(self, rule, status, reason,
            *, method=None, line=None, part=None):

        self.items[(rule, part)].append(status)

        if status == V:

            base.finding(
                self.results,
                rule,
                reason,
                method=method,
                line=line,
                part=part
            )

        elif status == NE:

            base.mark_pending(
                self.results, rule, reason
            )

    def finish(self):

        mixed = set()

        for (rule, part), statuses in self.items.items():

            status = combine_statuses(statuses)

            if part:

                mixed.add(rule)

                self.results[rule]["parts"][part][
                    "status"
                ] = status

            else:

                self.results[rule]["status"] = status

                if status == C:

                    self.results[rule]["reason"] = (
                        "Supported checks completed."
                    )

        for rule in mixed:

            self.results[rule]["status"] = combine_statuses(
                part["status"]
                for part in self.results[rule]["parts"].values()
            )

            if self.results[rule]["status"] == C:

                self.results[rule]["reason"] = (
                    "Both rule components checked."
                )


def apply_applicability(results, spec):

    unique = any(
        rule.startswith("unique:")
        for field in spec["fields"]
        for rule in field["rules"]
    )

    nullable = any(
        "nullable" in field["rules"]
        for field in spec["fields"]
    )

    if not unique:

        results["LV-V03"].update(
            status=NA,
            reason="Specification has no unique fields."
        )

    if not nullable:

        results["LV-V05"].update(
            status=NA,
            reason="Specification has no nullable fields."
        )


def split_assignment(statement):

    expression = list(statement)

    if expression and expression[-1][1] == ";":
        expression.pop()

    if (
        len(expression) >= 3
        and expression[0][0] == "T_VARIABLE"
        and expression[1][1] == "="
    ):

        return expression[0][1], expression[2:]

    if expression and expression[0][0] == "T_RETURN":

        return None, expression[1:]

    return None, expression


def is_model_load(expression, names, spec):

    if len(expression) < 4:
        return False

    if expression[0][0] not in legacy.NAMES:
        return False

    model = names.resolve(expression[0][1])

    if model.split("\\")[-1] != spec["model"]:
        return False

    if expression[1][0] != "T_DOUBLE_COLON":
        return False

    calls = list(legacy._calls(expression))

    return (
        any(
            name in ("findOrFail", "firstOrFail")
            for _, _, name in calls
        )
        and not any(
            name in legacy.PERSIST | {"delete", "forceDelete"}
            for _, _, name in calls
        )
    )


def raw_input(tokens):

    return (
        any(
            token[0] == "T_VARIABLE"
            and token[1] in {
                "$request", "$_GET",
                "$_POST", "$_REQUEST"
            }
            for token in tokens
        )
        or any(
            kind == "func"
            and name.lstrip("\\").lower() == "request"
            for _, kind, name in legacy._calls(tokens)
        )
    )


def direct_call(expression):

    if len(expression) < 4:
        return None

    if expression[3][1] != "(":
        return None

    if expression[1][0] not in {
        "T_OBJECT_OPERATOR", "T_DOUBLE_COLON"
    }:

        return None

    end = legacy._match(expression, 3)

    return (
        expression[0][1],
        expression[1][0],
        expression[2][1],
        legacy._args(expression, 3),
        end
    )


def resolve_entries(argument, local_arrays):

    if (
        len(argument) == 1
        and argument[0][0] == "T_VARIABLE"
    ):

        return local_arrays.get(argument[0][1])

    return legacy._array_entries(argument)


def manual_failure_guard(statements, index, validators):

    if index + 2 >= len(statements):
        return False

    condition = texts(statements[index])

    if len(condition) != 9:
        return False

    variable = condition[2]

    if condition != [
        "if", "(", variable, "->", "fails",
        "(", ")", ")", "{"
    ]:

        return False

    if variable not in validators:
        return False

    response = statements[index + 1]

    if not response or response[0][0] != "T_RETURN":
        return False

    if not base.valid_response_return(response, 0):
        return False

    if response[5][1] != "json":
        return False

    args = legacy._args(response, 6)

    return (
        len(args) >= 2
        and texts(args[1]) == ["422"]
        and texts(statements[index + 2]) == ["}"]
    )


def inspect_validation_action(action, names, spec):

    body = action["body"]

    # This implementation is restricted to the
    # canonical Request parameter and supported bodies.

    params = texts(action["params"])

    if "$request" not in params:
        return None

    statements = legacy._statements(body)

    arrays = {}
    validators = set()
    validated = set()
    loaded = set()

    declarations = []
    input_statuses = []

    effective = False
    manual = False
    alternative = False
    premature_save = False
    raw_reads = False
    save_count = 0
    uncertain = False

    index = 0

    while index < len(statements):

        statement = statements[index]

        if manual_failure_guard(
            statements, index, validators
        ):

            effective = True
            manual = True
            index += 3
            continue

        if any(
            token[0] in CONTROL_TOKENS
            or token[1] in {"?", "{", "}"}
            for token in statement
        ):

            return None

        if (
            statement[0][0] == "T_RETURN"
            and index != len(statements) - 1
        ):

            return None

        target, expression = split_assignment(statement)

        previous_effective = effective

        direct = direct_call(expression)

        recognized = False
        creates_validator = False
        produces_validated = False

        if direct:

            receiver, operator, name, args, end = direct

            if (
                receiver == "$request"
                and operator == "T_OBJECT_OPERATOR"
                and name in {"validate", "validateWithBag"}
                and end == len(expression) - 1
            ):

                argument_index = (
                    1 if name == "validateWithBag" else 0
                )

                argument = (
                    args[argument_index]
                    if len(args) > argument_index
                    else []
                )

                declarations.append((
                    resolve_entries(argument, arrays),
                    set(loaded)
                ))

                effective = True
                produces_validated = True
                recognized = True

                if name == "validateWithBag":
                    alternative = True

            elif (
                operator == "T_DOUBLE_COLON"
                and names.resolve(receiver) in {
                    legacy.VALIDATOR, "Validator"
                }
                and name == "make"
            ):

                argument = args[1] if len(args) > 1 else []

                declarations.append((
                    resolve_entries(argument, arrays),
                    set(loaded)
                ))

                tail = texts(expression[end + 1:])

                if tail in (
                    ["->", "validate", "(", ")"],
                    ["->", "validated", "(", ")"]
                ):

                    effective = True
                    produces_validated = True
                    recognized = True

                elif not tail:

                    recognized = True
                    creates_validator = bool(target)

                else:

                    uncertain = True

            elif (
                receiver in validators
                and operator == "T_OBJECT_OPERATOR"
                and name in {"validate", "validated"}
                and not args
                and end == len(expression) - 1
            ):

                effective = True
                produces_validated = True
                recognized = True

        calls = list(legacy._calls(expression))

        if not recognized and any(
            name in {"validate", "validated", "safe",
                     "validateWithBag"}
            for _, _, name in calls
        ):

            uncertain = True

        raw_persistence = False

        for call_index, kind, name in calls:

            if kind == "func" or name not in legacy.PERSIST:
                continue

            save_count += 1

            if not effective:

                premature_save = True
                input_statuses.append(NE)
                continue

            arguments = legacy._args(
                expression, call_index + 1
            )

            flattened = [
                token
                for argument in arguments
                for token in argument
            ]

            if raw_input(flattened):

                input_statuses.append(V)
                raw_persistence = True

            elif (
                name in {
                    "create", "update", "fill",
                    "forceFill", "forceCreate"
                }
                and len(arguments) == 1
            ):

                argument = arguments[0]

                if (
                    len(argument) == 1
                    and argument[0][1] in validated
                ):

                    input_statuses.append(C)

                elif (
                    legacy._array_entries(argument) is not None
                    or (
                        len(argument) == 1
                        and argument[0][1] in arrays
                    )
                ):

                    input_statuses.append(V)

                else:

                    input_statuses.append(NE)

            else:

                input_statuses.append(NE)

        if (
            previous_effective
            and not recognized
            and raw_input(expression)
            and not raw_persistence
        ):

            raw_reads = True

        # Invalidate tracked variables after reassignment.

        if target:

            arrays.pop(target, None)
            validators.discard(target)
            validated.discard(target)
            loaded.discard(target)

            entries = legacy._array_entries(expression)

            if entries is not None:
                arrays[target] = entries

            if creates_validator:
                validators.add(target)

            if produces_validated:
                validated.add(target)

            if is_model_load(expression, names, spec):
                loaded.add(target)

        elif (
            len(statement) > 1
            and statement[0][1] in validated
            and statement[1][1] in {"[", "->"}
            and "=" in texts(statement)
        ):

            validated.discard(statement[0][1])

        index += 1

    if uncertain:

        core = NE

    elif premature_save:

        core = V

    elif effective and save_count:

        core = C

    else:

        core = NE

    return {
        "core": core,
        "method": (
            V if alternative else C
        ) if core == C else NE,
        "manual": manual,
        "declarations": declarations,
        "input_statuses": input_statuses,
        "raw_reads": raw_reads,
        "effective": effective,
        "uncertain": uncertain
    }


def inspect_unique(value, loaded, names, spec, field):

    if "unique:" in "|".join(rule_strings(value)):
        return V

    for index, kind, name in legacy._calls(value):

        if (
            kind != "static"
            or name != "unique"
            or names.resolve(value[index - 2][1])
            != legacy.RULE
        ):

            continue

        args = legacy._args(value, index + 1)

        if (
            len(args) < 2
            or literal(args[0]) != spec["resource"]
            or literal(args[1]) != field
        ):

            return NE

        end = legacy._match(value, index + 1)

        if texts(value[end + 1:end + 4]) != [
            "->", "ignore", "("
        ]:

            return V

        ignore_args = legacy._args(value, end + 3)

        if not ignore_args:
            return V

        first = texts(ignore_args[0])

        if not first:
            return V

        if "$id" in first or "$request" in first:
            return V

        for model in loaded:

            if first in (
                [model],
                [model, "->", "getKey", "(", ")"],
                [
                    model, "->",
                    spec.get("primary_key", "id")
                ]
            ):

                return C

        return NE

    return V if rule_strings(value) else NE


def check_validation(results, context, spec, observations):

    names = context["names"]
    methods = context["methods"]

    validation_rules = [
        "LV-V02", "LV-V04",
        "LV-I01", "LV-I02", "LV-G05"
    ]

    for method in ("store", "update"):

        applicable = list(validation_rules)

        if results["LV-V05"]["status"] != NA:
            applicable.append("LV-V05")

        if method == "update" and results["LV-V03"]["status"] != NA:
            applicable.append("LV-V03")

        action = methods.get(method)

        info = (
            inspect_validation_action(action, names, spec)
            if action else None
        )

        if info is None:

            for part in ("core", "method"):

                observations.add(
                    "LV-V01", NE,
                    "Action unavailable or unsupported control flow.",
                    method=method,
                    part=part
                )

            for rule in applicable:

                observations.add(
                    rule, NE,
                    "Action unavailable or unsupported control flow.",
                    method=method
                )

            continue

        line = action["token"][2]

        def add(rule, status, reason, part=None):

            observations.add(
                rule, status, reason,
                method=method,
                line=line,
                part=part
            )

        add(
            "LV-V01", info["core"],
            "Effective validation before persistence not satisfied.",
            "core"
        )

        add(
            "LV-V01", info["method"],
            "Alternative validation method.",
            "method"
        )

        add(
            "LV-V04",
            V if info["manual"]
            else C if info["core"] in {C, V}
            else NE,
            "Manual validation failure handling."
        )

        add(
            "LV-I01",
            combine_statuses(info["input_statuses"])
            if info["input_statuses"] else NE,
            "Persistence input is not established as validated."
        )

        add(
            "LV-I02",
            V if info["raw_reads"]
            else C if info["effective"] and not info["uncertain"]
            else NE,
            "Raw input read after validation."
        )

        declaration_rules = [
            rule for rule in applicable
            if rule in {
                "LV-V02", "LV-V03",
                "LV-V05", "LV-G05"
            }
        ]

        if not info["declarations"]:

            for rule in declaration_rules:
                add(rule, NE, "No assessable validation declaration.")

        for entries, loaded in info["declarations"]:

            if entries is None:

                add(
                    "LV-V02", V,
                    "Validation rules are not a resolved array."
                )

                for rule in declaration_rules:

                    if rule != "LV-V02":
                        add(rule, NE, "Validation array unavailable.")

                continue

            missing = [
                field["name"]
                for field in spec["fields"]
                if field["name"] not in entries
            ]

            add(
                "LV-V02",
                V if missing else C,
                "Missing validation fields: " + ", ".join(missing)
            )

            for field in spec["fields"]:

                name = field["name"]
                value = entries.get(name)

                if value is not None:

                    add(
                        "LV-G05",
                        C if array_items(value) is not None
                        else V if literal(value) is not None
                        else NE,
                        f"Validation rule format: {name}"
                    )

                else:

                    add("LV-G05", NE, f"Missing field: {name}")

                if (
                    "LV-V03" in applicable
                    and any(
                        rule.startswith("unique:")
                        for rule in field["rules"]
                    )
                ):

                    add(
                        "LV-V03",
                        inspect_unique(
                            value, loaded, names, spec, name
                        ) if value is not None else NE,
                        f"Unique validation and ignore source: {name}"
                    )

                if (
                    "LV-V05" in applicable
                    and "nullable" in field["rules"]
                ):

                    if "default" in field or value is None:

                        status = NE

                    else:

                        status = (
                            C if "nullable" in rule_strings(value)
                            else V if rule_strings(value)
                            else NE
                        )

                    add(
                        "LV-V05", status,
                        f"Nullable field contract: {name}"
                    )

def check_eloquent(results, context, spec, observations):

    methods = context["methods"]
    names = context["names"]

    bad_lookup = {
        "find", "first", "findMany",
        "firstWhere", "sole"
    }

    for method in ("show", "update", "destroy"):

        action = methods.get(method)

        if action is None:

            observations.add(
                "LV-E01", NE,
                "Required action unavailable.",
                method=method
            )

            continue

        body = action["body"]

        calls = list(legacy._calls(body))

        bad = [
            index
            for index, kind, name in calls
            if (
                kind in {"method", "static"}
                and name in bad_lookup
            ) or (
                kind == "func"
                and name.lstrip("\\") in {
                    "abort", "abort_if", "abort_unless"
                }
            )
        ]

        good = any(
            name in {"findOrFail", "firstOrFail"}
            for _, _, name in calls
        )

        observations.add(
            "LV-E01",
            V if bad else C if good else NE,
            "Unsupported record lookup or manual abort.",
            method=method,
            line=body[bad[0]][2] if bad
            else action["token"][2]
        )

    # E02: direct raw SQL and query builder patterns.

    for method, action in methods.items():

        body = action["body"]
        violations = []

        for index, kind, name in legacy._calls(body):

            target = (
                names.resolve(body[index - 2][1])
                if kind == "static" else ""
            )

            if (
                kind == "static"
                and (
                    target.split("\\")[-1] in {"DB", "PDO"}
                    or target.startswith("Illuminate\\Database\\")
                )
            ) or (
                kind in {"method", "static"}
                and (
                    name == "raw"
                    or name.endswith("Raw")
                    or name in {
                        "statement", "unprepared", "getPdo"
                    }
                )
            ) or (
                kind == "func"
                and name.lstrip("\\").lower().startswith(
                    ("mysqli_", "pg_", "sqlite_")
                )
            ):

                violations.append(body[index][2])

        for index, token in enumerate(body):

            if (
                token[0] == "T_NEW"
                and index + 1 < len(body)
                and names.resolve(
                    body[index + 1][1]
                ).split("\\")[-1] in {"PDO", "mysqli"}
            ):

                violations.append(token[2])

        if violations:

            observations.add(
                "LV-E02", V,
                "Raw SQL or direct database access detected.",
                method=method,
                line=min(violations)
            )

        else:

            observations.add(
                "LV-E02", C,
                "No direct database access pattern found.",
                method=method
            )

    # E03: persistence on a loaded model instance.

    for method in ("update", "destroy"):

        action = methods.get(method)

        if action is None:

            observations.add(
                "LV-E03", NE,
                "Action unavailable.",
                method=method
            )

            continue

        loaded = set()
        statuses = []

        expected = (
            {"update"} if method == "update"
            else {"delete", "forceDelete"}
        )

        for statement in legacy._statements(action["body"]):

            target, expression = split_assignment(statement)

            calls = list(legacy._calls(expression))

            for index, kind, name in calls:

                if name not in expected or kind == "func":
                    continue

                earlier = {
                    call_name
                    for position, _, call_name in calls
                    if position < index
                }

                receiver = (
                    expression[index - 2][1]
                    if index >= 2 else ""
                )

                if (
                    kind == "method"
                    and receiver in loaded
                ) or (
                    kind == "method"
                    and {
                        "findOrFail", "firstOrFail"
                    } & earlier
                ):

                    statuses.append(C)

                elif kind == "static" or (
                    earlier & {
                        "where", "whereKey",
                        "query", "whereIn"
                    }
                ):

                    statuses.append(V)

                else:

                    statuses.append(NE)

            if target:

                loaded.discard(target)

                if is_model_load(expression, names, spec):
                    loaded.add(target)

        observations.add(
            "LV-E03",
            combine_statuses(statuses) if statuses else NE,
            "Mutation must use a loaded model instance.",
            method=method,
            line=action["token"][2]
        )


def apply_pint(results, code, pint_result, expected_image_id):

    if pint_result is None:
        return

    rule = results["LV-G01"]

    if results["LV-S01"]["status"] != C:

        base.mark_pending(
            results, "LV-G01",
            "PHP syntax check did not pass."
        )

        return

    if pint_result.get("status") == ERROR:

        rule.update(
            status=ERROR,
            reason=pint_result.get("reason", "Pint failed.")
        )

        return

    expected_hash = hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()

    command = pint_result.get("command", [])

    config_matches = any(
        command[index:index + len(ARGUMENTS)] == ARGUMENTS
        for index in range(len(command))
    )

    if (
        not expected_image_id
        or pint_result.get("image_id") != expected_image_id
        or pint_result.get("candidate_sha256") != expected_hash
        or not config_matches
    ):

        rule.update(
            status=ERROR,
            reason="Pint candidate or configuration binding mismatch."
        )

        return

    fixers = pint_result.get("fixers")

    if (
        pint_result.get("status") == "PASSED_STYLE"
        and fixers == []
    ):

        base.complete(
            results, "LV-G01",
            "Pint completed without style violations."
        )

    elif (
        pint_result.get("status") == "FAILED_STYLE"
        and isinstance(fixers, list)
        and fixers
        and all(isinstance(fixer, str) for fixer in fixers)
    ):

        for fixer in sorted(set(fixers)):

            base.finding(
                results,
                "LV-G01",
                f"Laravel Pint fixer: {fixer}"
            )

    else:

        rule.update(
            status=ERROR,
            reason="Inconsistent Pint result."
        )


def check_remaining(results, context, spec):

    observations = Observations(results)

    check_validation(
        results, context, spec, observations
    )

    check_eloquent(
        results, context, spec, observations
    )

    observations.finish()