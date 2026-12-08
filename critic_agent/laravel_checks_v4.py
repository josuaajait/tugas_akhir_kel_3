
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
    "T_COALESCE", "T_COALESCE_EQUAL", "T_YIELD", "T_YIELD_FROM",
    "T_NULLSAFE_OBJECT_OPERATOR",
}

LOOKUP = {"findOrFail", "firstOrFail", "find", "first", "firstWhere", "sole"}
BUILDER = {"query", "where", "whereKey", "whereIn", "whereNull", "whereNotNull",
           "orWhere", "select", "orderBy", "with", "without", "lockForUpdate", "newQuery"}
WRITES = legacy.PERSIST | {"increment", "decrement", "replace", "updateOrInsert"}
RAW_REQUEST_METHODS = {"all", "input", "only", "except", "get", "post", "query", "json",
                       "collect", "string", "integer", "float", "boolean", "date", "enum",
                       "array", "has", "exists", "filled", "missing", "file", "allFiles"}
RAW_VARIABLES = {"$_GET", "$_POST", "$_REQUEST", "$_FILES"}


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
        and tokens[0][0] == "["
        and legacy._match(tokens, 0) == len(tokens) - 1
    ):

        wrapped = (
            [["(", "(", 0]]
            + tokens[1:-1]
            + [[")", ")", 0]]
        )

        return legacy._args(wrapped, 0)

    if (len(tokens) >= 3 and tokens[0][0] == "T_ARRAY"
            and tokens[1][0] == "(" and legacy._match(tokens, 1) == len(tokens) - 1):
        return legacy._args(tokens, 1)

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

        self.items[(rule, part)].append({
            "status": status, "reason": reason, "method": method, "line": line,
        })

        if status == V:

            base.finding(
                self.results,
                rule,
                reason,
                method=method,
                line=line,
                part=part
            )

    def finish(self):

        mixed = set()

        for (rule, part), observations in self.items.items():

            status = combine_statuses(item["status"] for item in observations)
            summary = next(item["reason"] for item in observations if item["status"] == status)

            if part:

                mixed.add(rule)

                self.results[rule]["parts"][part].update(
                    status=status, reason=summary, observations=observations,
                )

            else:

                self.results[rule].update(status=status, reason=summary, observations=observations)

        for rule in mixed:

            self.results[rule]["status"] = combine_statuses(
                part["status"]
                for part in self.results[rule]["parts"].values()
            )

            status = self.results[rule]["status"]
            self.results[rule]["reason"] = next(
                part["reason"] for part in self.results[rule]["parts"].values()
                if part["status"] == status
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


def model_class(name, names, spec):
    return names.resolve(name).lower() == ("App\\Models\\" + spec["model"]).lower()


def chain(expression):
    """An expression that consists entirely of one receiver and its call chain."""
    if not expression or expression[0][0] not in legacy.NAMES | {"T_VARIABLE"}:
        return None
    root = expression[0][1]
    calls = []
    index = 1
    if index < len(expression) and expression[index][0] == "(":
        end = legacy._match(expression, index)
        calls.append(("func", root, legacy._args(expression, index)))
        index = end + 1
    while index < len(expression):
        operator = expression[index][0]
        if (operator not in {"T_OBJECT_OPERATOR", "T_DOUBLE_COLON"}
                or index + 2 >= len(expression) or expression[index + 2][0] != "("
                or expression[index + 1][0] not in legacy.NAMES):
            return None
        calls.append((operator, expression[index + 1][1], legacy._args(expression, index + 2)))
        index = legacy._match(expression, index + 2) + 1
    return root, calls


def model_origin(expression, variables, names, spec):
    if (len(expression) >= 2 and expression[0][0] == "T_NEW"
            and model_class(expression[1][1], names, spec)
            and (len(expression) == 2 or expression[2][0] == "("
                 and legacy._match(expression, 2) == len(expression) - 1)):
        return "new_model"
    parsed = chain(expression)
    if parsed is None:
        return None
    root, calls = parsed
    origin = variables.get(root)
    if calls and calls[0][0] == "T_DOUBLE_COLON" and model_class(root, names, spec):
        origin = "builder"
    builders = {"builder", "scoped_builder"}
    for _, name, _ in calls:
        if origin in builders and name in LOOKUP:
            origin = "loaded" if name in {"findOrFail", "firstOrFail"} else "model"
        elif origin not in builders or name not in BUILDER:
            return None
    return origin if origin in builders | {"loaded", "model", "new_model"} else None


def raw_input(tokens, origins):
    for index, token in enumerate(tokens):
        name = token[1]
        if token[0] == "T_VARIABLE" and (name in RAW_VARIABLES or origins.get(name) == "raw"):
            return True
        if token[0] != "T_VARIABLE" or origins.get(name) != "request":
            continue
        if index + 1 == len(tokens) or tokens[index + 1][0] == "[":
            return True
        if tokens[index + 1][0] in {"T_OBJECT_OPERATOR", "T_NULLSAFE_OBJECT_OPERATOR"}:
            member = tokens[index + 2:index + 4]
            if len(member) < 2 or member[1][0] != "(" or member[0][1] in RAW_REQUEST_METHODS:
                return True
    for index, kind, name in legacy._calls(tokens):
        if kind != "func" or name.lstrip("\\").lower() != "request":
            continue
        end = legacy._match(tokens, index + 1)
        if end > index + 2 or end + 2 >= len(tokens):
            return True
        if tokens[end + 1][0] != "T_OBJECT_OPERATOR" or tokens[end + 2][1] in RAW_REQUEST_METHODS:
            return True
    return False


def resolve_entries(argument, local_arrays):

    if (
        len(argument) == 1
        and argument[0][0] == "T_VARIABLE"
    ):

        return local_arrays.get(argument[0][1])

    parts = array_items(argument)
    if parts is None:
        return None
    entries = {}
    for part in parts:
        if len(part) < 3 or part[1][0] != "T_DOUBLE_ARROW" or literal(part[:1]) is None:
            return None
        entries[literal(part[:1])] = part[2:]
    return entries


def request_parameters(action, names):
    params = [["(", "(", 0], *action["params"], [")", ")", 0]]
    return {
        parameter[1][1] for parameter in legacy._args(params, 0)
        if len(parameter) >= 2 and parameter[0][0] in legacy.NAMES
        and names.resolve(parameter[0][1]).lower() == legacy.REQUEST.lower()
        and parameter[1][0] == "T_VARIABLE"
    }


def subscript_origin(expression, origins, origin):
    return (len(expression) >= 4 and origins.get(expression[0][1]) == origin
            and expression[1][0] == "[" and legacy._match(expression, 1) == len(expression) - 1)


def data_origin(expression, origins):
    if not expression:
        return None
    if len(expression) == 1:
        origin = origins.get(expression[0][1])
        if expression[0][1] in RAW_VARIABLES:
            return "raw"
        if origin is not None:
            return origin
    if (len(expression) == 3 and expression[0][1].lstrip("\\").lower() == "request"
            and texts(expression[1:]) == ["(", ")"]):
        return "request"
    if raw_input(expression, origins):
        return "raw"
    if subscript_origin(expression, origins, "validated"):
        return "validated"
    items = array_items(expression)
    if items is not None:
        values = [item[2:] if len(item) >= 2 and item[1][0] == "T_DOUBLE_ARROW" else item
                  for item in items]
        sources = {data_origin(value, origins) for value in values}
        if "raw" in sources:
            return "raw"
        if sources == {"validated"}:
            return "validated"
        return "unvalidated" if None not in sources else None
    if all(token[0] in {"T_CONSTANT_ENCAPSED_STRING", "T_LNUMBER", "T_DNUMBER"}
           or token[1].lower() in {"true", "false", "null"} for token in expression):
        return "unvalidated"
    parsed = chain(expression)
    if parsed:
        root, calls = parsed
        if (origins.get(root) == "loaded" and len(calls) == 1
                and calls[0][1] == "getKey" and not calls[0][2]):
            return "model_key"
        if origins.get(root) in {"validator", "validator_unverified"} and calls:
            if calls[0][1] == "getData":
                return "raw"
        if origins.get(root) == "validated_container" and all(
            name in {"only", "except", "all"} for _, name, _ in calls
        ):
            return "validated"
    return None


def assigned_variable(statement):
    if not statement or statement[0][0] != "T_VARIABLE":
        return None
    assignment = {"=", "T_INC", "T_DEC", "T_PLUS_EQUAL", "T_MINUS_EQUAL", "T_MUL_EQUAL",
                  "T_DIV_EQUAL", "T_CONCAT_EQUAL", "T_MOD_EQUAL", "T_AND_EQUAL", "T_OR_EQUAL",
                  "T_XOR_EQUAL", "T_SL_EQUAL", "T_SR_EQUAL", "T_POW_EQUAL", "T_COALESCE_EQUAL"}
    if any(token[0] in assignment for token in statement[1:]):
        return statement[0][1]
    return None


def response_status(tokens, response_index):
    """Literal status argument of a JSON/no-content response helper."""
    prefix = texts(tokens[response_index:response_index + 6])
    if (len(prefix) != 6 or prefix[0].lstrip("\\").lower() != "response"
            or prefix[1:4] != ["(", ")", "->"] or prefix[5] != "("
            or prefix[4].lower() not in {"json", "nocontent"}):
        return None
    args = legacy._args(tokens, response_index + 5)
    for argument in args:
        if texts(argument[:2]) == ["status", ":"]:
            args = [argument[2:]]
            break
    else:
        args = args[1:2] if prefix[4].lower() == "json" else args[:1]
    return int(args[0][0][1]) if (args and len(args[0]) == 1
                                  and args[0][0][0] == "T_LNUMBER"
                                  and args[0][0][1].isascii()
                                  and args[0][0][1].isdigit()
                                  and not args[0][0][1].startswith("0")) else None


def manual_failure_guard(statements, index, origins):
    if index + 1 >= len(statements):
        return None
    condition = texts(statements[index])
    if condition[:2] != ["if", "("] or condition[-2:] != [")", "{"]:
        return None
    predicate = condition[2:-2]
    negated = predicate[:1] == ["!"]
    if negated:
        predicate = predicate[1:]
    if len(predicate) != 5 or predicate[1:] != ["->", "passes" if negated else "fails", "(", ")"]:
        return None
    validator = predicate[0]
    if origins.get(validator) not in {"validator", "validator_unverified"}:
        return None
    response = statements[index + 1]
    if texts(response) == ["}"]:
        return index + 2, False
    if (index + 2 < len(statements) and response[0][0] == "T_RETURN"
            and base.valid_response_return(response, 0)
            and texts(statements[index + 2]) == ["}"]):
        return index + 3, True
    return None


def not_found_guard(statements, index, origins):
    """`if (!$model) { return response(...); }` after find(): skip it and treat $model as loaded."""
    condition = texts(statements[index])
    if index + 2 >= len(statements) or condition[:2] != ["if", "("] or condition[-2:] != [")", "{"]:
        return None
    predicate = condition[2:-2]
    variable = next((name for name, origin in origins.items() if origin == "model" and predicate in (
        ["!", name], [name, "===", "null"], ["null", "===", name], ["is_null", "(", name, ")"])), None)
    response = statements[index + 1]
    if (variable is None or response[0][0] != "T_RETURN" or not base.valid_response_return(response, 0)
            or texts(statements[index + 2]) != ["}"]):
        return None
    return index + 3, variable


def manual_response_line(body, names, validation_status):
    """Detect a bound custom validation response independently of flow support."""
    validation_caught = any(
        token[0] == "T_CATCH" and any(
            candidate[0] in legacy.NAMES and (
                names.resolve(candidate[1]).lower() == "illuminate\\validation\\validationexception"
            )
            for candidate in body[index + 2:legacy._match(body, index + 1)]
        )
        for index, token in enumerate(body[:-1])
        if body[index + 1][0] == "("
    )
    if validation_caught:
        return next(token[2] for token in body if token[0] == "T_CATCH")
    validation_context = any(
        name in {"fails", "passes", "errors", "validate", "validateWithBag", "validated"}
        for _, _, name in legacy._calls(body)
    ) or any(token[0] in {"T_ISSET", "T_EMPTY"} for token in body)
    if validation_context:
        return next((
            body[index][2] for index, token in enumerate(body[:-1])
            if token[0] == "T_RETURN" and response_status(body, index + 1) == validation_status
        ), None)
    return None


def validated_call(expression, origins, arrays, names):
    """Return binding of a recognized validation expression and its local rules."""
    parsed = chain(expression)
    if parsed is None:
        return None
    receiver, calls = parsed
    if not calls:
        return None
    operator, name, arguments = calls[0]
    tail = calls[1:]
    request_helper = (operator == "func" and name.lstrip("\\").lower() == "request"
                      and not arguments and bool(tail))
    if request_helper:
        operator, name, arguments = tail[0]
        tail = tail[1:]
    if ((origins.get(receiver) == "request" or request_helper)
            and operator == "T_OBJECT_OPERATOR" and name in {"validate", "validateWithBag"}):
        index = 1 if name == "validateWithBag" else 0
        entries = resolve_entries(arguments[index] if len(arguments) > index else [], arrays)
        return True, True, entries, "validated" if not tail else None, name != "validate" or request_helper

    declares_rules = operator == "T_DOUBLE_COLON" and name == "make"
    if declares_rules and names.resolve(receiver).lower() in {legacy.VALIDATOR.lower(), "validator"}:
        source = data_origin(arguments[0], origins) if arguments else None
        entries = resolve_entries(arguments[1] if len(arguments) > 1 else [], arrays)
        input_verified = source in {"raw", "validated"}
        if not tail:
            return False, True, entries, "validator" if input_verified else "validator_unverified", False
        operator, name, arguments = tail[0]
        tail = tail[1:]
        alternative = name == "safe"
    elif origins.get(receiver) in {"validator", "validator_unverified"}:
        entries = None
        input_verified = origins[receiver] == "validator"
        alternative = name == "safe"
    else:
        return None

    if operator != "T_OBJECT_OPERATOR" or name not in {"validate", "validated", "safe"}:
        return None
    if name == "safe":
        origin = "validated_container" if not tail else (
            "validated" if all(op == "T_OBJECT_OPERATOR" and call in {"only", "except", "all"}
                               for op, call, _ in tail) else None
        )
    else:
        origin = "validated" if not tail else None
    if not input_verified:
        origin = None
    return input_verified, declares_rules, entries, origin, alternative


def supported_validation_body(body):
    return not any(token[0] in CONTROL_TOKENS or token[0] in {"?", "{", "}", "T_HALT_COMPILER"}
                   for token in body)


def inspect_validation_action(action, names, spec, method):
    body = action["body"]
    validation_status = spec["operations"][method]["validation_error_status"]
    origins = {name: "request" for name in request_parameters(action, names)}
    possible_form_request = any(
        token[0] in legacy.NAMES and token[1].lower().endswith("request")
        and names.resolve(token[1]).lower() != legacy.REQUEST.lower()
        for token in action["params"]
    )
    for token in action["params"]:
        if token[0] == "T_VARIABLE":
            origins.setdefault(token[1], "route")
    statements = legacy._statements(body)
    arrays = {}
    pending_model_changes = {}
    declarations = []
    input_checks = []
    effective = False
    manual_line = manual_response_line(body, names, validation_status)
    alternative = False
    premature_line = None
    raw_read_line = None
    writes = 0
    unknown_line = None

    index = 0
    while index < len(statements):
        statement = statements[index]
        guard = manual_failure_guard(statements, index, origins)
        if guard:
            next_index, handled = guard
            if handled:
                validator = next(token[1] for token in statement if token[0] == "T_VARIABLE")
                effective = effective or origins[validator] == "validator"
                manual_line = statement[0][2]
            index = next_index
            continue
        missing = not_found_guard(statements, index, origins)
        if missing:
            index, variable = missing
            origins[variable] = "loaded"
            continue
        if not supported_validation_body(statement) or (
            statement[0][0] == "T_RETURN" and index != len(statements) - 1
        ):
            unknown_line = statement[0][2]
            break

        target, expression = split_assignment(statement)
        if (target and expression[0][1] == "&"
                or any(token[0] == "=" for token in expression)
                and (target or not assigned_variable(statement))
                or statement[0][0] in {"T_INC", "T_DEC", "T_UNSET"}):
            unknown_line = statement[0][2]
            break
        previous_effective = effective
        source = data_origin(expression, origins)
        lookup = model_origin(expression, origins, names, spec)
        recognized = validated_call(expression, origins, arrays, names)
        if recognized:
            executed, declares_rules, rules, source, differs = recognized
            if declares_rules:
                declarations.append((rules, origins.copy(), expression[0][2]))
            effective = effective or executed
            alternative = alternative or differs and executed

        calls = list(legacy._calls(expression))
        if not recognized and any(
            name in {"validate", "validated", "safe", "validateWithBag"}
            for _, _, name in calls
        ):
            unknown_line = expression[0][2]
            break

        persisted_raw_reads = set()
        for call_index, kind, name in calls:
            if kind == "func" or name not in WRITES:
                continue
            line = expression[call_index][2]
            receiver = expression[call_index - 2][1]
            arguments = legacy._args(expression, call_index + 1)
            if name not in {"fill", "forceFill"}:
                writes += 1
            if not effective:
                if name in {"fill", "forceFill"}:
                    continue
                premature_line = premature_line or line
            # Write order and the origin of the written payload are independent checks.
            if name == "save":
                status = pending_model_changes.get(receiver, NE)
                input_checks.append((status, line))
                continue
            argument = arguments[0] if arguments else []
            if not argument or name in {"increment", "decrement"}:
                input_checks.append((NE, line))
                continue
            sources = {data_origin(argument, origins) for argument in arguments}
            status = (V if sources & {"raw", "request", "unvalidated"}
                      else C if sources == {"validated"} else NE)
            if name in {"fill", "forceFill"}:
                pending_model_changes[receiver] = status
            input_checks.append((status, line))
            opening = call_index + 1
            closing = legacy._match(expression, opening)
            persisted_raw_reads.update(range(opening, closing + 1))

        changed = assigned_variable(statement)
        if (changed and not target and len(statement) >= 4 and statement[1][0] == "T_OBJECT_OPERATOR"
                and statement[3][0] == "=" and origins.get(changed) in {"loaded", "model", "new_model"}
                and changed not in RAW_VARIABLES):
            attribute_source = data_origin(statement[4:-1], origins)
            status = C if attribute_source in {"validated", "unvalidated"} else V if attribute_source == "raw" else NE
            pending_model_changes[changed] = combine_statuses(
                [status, pending_model_changes.get(changed, status)]
            )
            if status == V and effective:
                persisted_raw_reads.update(range(len(expression)))

        if previous_effective and not recognized and source != "request" and raw_input(
            [token for position, token in enumerate(expression) if position not in persisted_raw_reads],
            {name: origin for name, origin in origins.items() if origin == "request"},
        ):
            raw_read_line = raw_read_line or statement[0][2]

        if target:
            entries = resolve_entries(expression, arrays)
            arrays.pop(target, None)
            if entries is not None:
                arrays[target] = entries
            origins.pop(target, None)
            pending_model_changes.pop(target, None)
            if lookup or source:
                origins[target] = lookup or source
        elif changed and (len(statement) < 2 or statement[1][0] != "T_OBJECT_OPERATOR"):
            arrays.pop(changed, None)
            origins.pop(changed, None)
        for call_index, kind, name in calls:
            if kind == "method" and name in {"setRules", "addRules", "setData", "after"}:
                receiver = expression[call_index - 2][1]
                if origins.get(receiver) == "validator":
                    origins[receiver] = "validator_unverified"
        index += 1

    if premature_line is not None and not possible_form_request:
        core = V
    elif unknown_line is not None or premature_line is not None:
        core = NE
    elif effective and writes:
        core = C
    else:
        core = NE

    if unknown_line and not effective and not writes:
        calls = list(legacy._calls(body))
        explicit_manual = any(token[0] in {"T_ISSET", "T_EMPTY"} for token in body) or any(
            name in {"has", "exists", "filled", "missing"} for _, _, name in calls
        )
        if (explicit_manual and any(kind != "func" and name in WRITES for _, kind, name in calls)
                and not any(name in {"validate", "validated", "safe", "validateWithBag", "make"}
                            for _, _, name in calls)):
            core = V
            premature_line = unknown_line

    return {
        "core": core,
        "core_line": premature_line or unknown_line,
        "method": (V if alternative else C) if core == C else NE,
        "manual_line": manual_line,
        "declarations": declarations,
        "input_checks": input_checks,
        "raw_read_line": raw_read_line,
        "effective": effective,
        "unknown_line": unknown_line,
    }



def inspect_unique(value, origins, names, spec, field):
    # The leading literal also covers concatenated rules such as 'unique:products,sku,' . $product->id.
    heads = [item[0][1][1:-1] for item in (array_items(value) or [value])
             if item and item[0][0] == "T_CONSTANT_ENCAPSED_STRING"]
    if any(rule.startswith("unique:") for head in heads for rule in head.split("|")):
        return V, "Update uses a string unique rule without a model-based ignore."
    for index, kind, name in legacy._calls(value):
        if kind == "static" and name == "unique" and value[index - 2][1] == "Rule" and (
                names.resolve("Rule").lower() != legacy.RULE.lower()):
            return V, "Rule is not imported; add `use Illuminate\\Validation\\Rule;` (it resolves to another class)."
        if (kind != "static" or name != "unique"
                or names.resolve(value[index - 2][1]).lower() != legacy.RULE.lower()):
            continue
        args = legacy._args(value, index + 1)
        if len(args) < 2:
            return V, "Unique rule does not explicitly bind both table and column."
        table, column = literal(args[0]), literal(args[1])
        if (table is not None and table != spec["resource"]) or (column is not None and column != field):
            return V, f"Unique rule targets a different table or column for {field}."
        end = legacy._match(value, index + 1)
        if texts(value[end + 1:end + 4]) != ["->", "ignore", "("]:
            return V, "Unique rule has no model-based ignore."
        ignore_args = legacy._args(value, end + 3)
        if not ignore_args or not ignore_args[0]:
            return V, "Unique ignore has no loaded model argument."
        first = ignore_args[0]
        first_origin = data_origin(first, origins)
        if (first_origin in {"raw", "route", "request", "validated", "validated_container"}
                or any(origins.get(token[1]) == "route" for token in first)):
            return V, "Unique ignore receives user-controlled input."
        if table is None or column is None:
            return NE, "Unique table or column cannot be resolved to a literal."
        key = spec.get("primary_key", "id")
        if len(ignore_args) > 1:
            ignore_key = literal(ignore_args[1])
            if ignore_key is None:
                return NE, "Unique ignore key column cannot be resolved."
            if ignore_key != key:
                return V, "Unique ignore uses a different primary-key column."
        tokens = texts(first)
        if (first_origin == "model_key" or any(
            tokens in ([model], [model, "->", key])
            for model, origin in origins.items() if origin == "loaded"
        )):
            return C, f"Unique table, column and loaded model verified for {field}."
        return NE, "Unique ignore model provenance could not be established."
    items = array_items(value)
    if literal(value) is not None or items is not None and all(literal(item) is not None for item in items):
        return V, f"Unique update rule absent for {field}."
    return NE, f"Unique rule declaration could not be resolved for {field}."


def check_validation(results, context, spec, observations):
    names = context["names"]
    methods = context["methods"]
    for method in ("store", "update"):
        rule_ids = ["LV-V02", "LV-V04", "LV-I01", "LV-I02", "LV-G05"]
        if results["LV-V05"]["status"] != NA:
            rule_ids.append("LV-V05")
        if method == "update" and results["LV-V03"]["status"] != NA:
            rule_ids.append("LV-V03")
        action = methods.get(method)
        if action is None:
            for part in ("core", "method"):
                observations.add("LV-V01", NE, "Action unavailable.", method=method, part=part)
            for rule in rule_ids:
                observations.add(rule, NE, "Action unavailable.", method=method)
            continue

        info = inspect_validation_action(action, names, spec, method)
        line = action["token"][2]

        def add(rule, status, reason, *, part=None, location=None):
            observations.add(rule, status, reason, method=method, line=location or line, part=part)

        core = info["core"]
        core_reason = {
            C: "A supported validation path runs before persistence.",
            V: "Persistence can be reached without effective Laravel validation.",
            NE: "Validation before persistence could not be established.",
        }[core]
        add("LV-V01", core, core_reason, part="core", location=info["core_line"])
        mode = info["method"]
        add("LV-V01", mode, {
            C: "Supported validation method; any manual response is assessed by LV-V04.",
            V: "Effective validation uses an alternative validation method.",
            NE: "Validation method cannot be checked without established effective validation.",
        }[mode], part="method")

        handling = V if info["manual_line"] else C if core in {C, V} and not info["unknown_line"] else NE
        add("LV-V04", handling, {
            V: "Manual validation failure response.",
            C: "No independent manual validation failure response in the inspected path.",
            NE: "Failure response could not be assessed across all paths.",
        }[handling], location=info["manual_line"])

        for status, write_line in info["input_checks"]:
            add("LV-I01", status, {
                C: "Persistence data comes from a validation result.",
                V: "Persistence data comes from raw or unvalidated input.",
                NE: "Persistence data provenance is unresolved.",
            }[status], location=write_line)
        if not info["input_checks"] or info["unknown_line"]:
            add("LV-I01", NE, "Persistence input not established on all paths.",
                location=info["unknown_line"])

        raw_read = info["raw_read_line"]
        input_read = V if raw_read else C if info["effective"] and not info["unknown_line"] else NE
        add("LV-I02", input_read, {
            V: "Independent raw input read after validation.",
            C: "No independent raw input read after validation in the inspected path.",
            NE: "Raw input after validation could not be assessed across all paths.",
        }[input_read], location=raw_read)

        declaration_rules = set(rule_ids) & {"LV-V02", "LV-V03", "LV-V05", "LV-G05"}
        if not info["declarations"] or info["unknown_line"]:
            for rule in sorted(declaration_rules):
                add(rule, NE, "Validation declarations are unavailable or flow-dependent.",
                    location=info["unknown_line"])

        for entries, origins, declaration_line in info["declarations"]:
            if entries is None:
                add("LV-V02", V, "Validation rules are not a resolved associative array.",
                    location=declaration_line)
                for rule in sorted(declaration_rules - {"LV-V02"}):
                    add(rule, NE, "Validation array unavailable.", location=declaration_line)
                continue
            missing = [field["name"] for field in spec["fields"]
                       if not entries.get(field["name"]) or array_items(entries[field["name"]]) == []]
            add("LV-V02", V if missing else C,
                "Missing validation rules: " + ", ".join(missing) if missing
                else "Validation array covers all specification fields.",
                location=declaration_line)
            for name, value in entries.items():
                status = C if array_items(value) is not None else V if literal(value) is not None else NE
                add("LV-G05", status, f"Validation rule format for {name}.", location=value[0][2])
            if not entries:
                add("LV-G05", NE, "No field rule format can be checked.", location=declaration_line)
            for field in spec["fields"]:
                name = field["name"]
                value = entries.get(name)
                field_line = value[0][2] if value else declaration_line
                if "LV-V03" in declaration_rules and any(rule.startswith("unique:") for rule in field["rules"]):
                    status, reason = (
                        inspect_unique(value, origins, names, spec, name) if value else
                        (NE, f"Unique field {name} is absent from validation; LV-V02 covers omission.")
                    )
                    add("LV-V03", status, reason, location=field_line)
                if "LV-V05" in declaration_rules and "nullable" in field["rules"]:
                    strings = rule_strings(value) if value else []
                    status = (C if "nullable" in strings else
                              NE if not strings or "default" in field else V)
                    add("LV-V05", status, f"Nullable input contract for {name}.", location=field_line)



def receiver_start(tokens, end):
    """Left edge of the call chain directly before a member operator."""
    while end >= 0 and tokens[end][0] == ")":
        depth = 1
        opening = end - 1
        while opening >= 0 and depth:
            if tokens[opening][0] == ")":
                depth += 1
            elif tokens[opening][0] == "(":
                depth -= 1
            opening -= 1
        if depth or opening < 0 or tokens[opening][0] not in legacy.NAMES:
            return end
        if opening < 2 or tokens[opening - 1][0] not in {"T_OBJECT_OPERATOR", "T_DOUBLE_COLON"}:
            return opening
        end = opening - 2
    return end


def db_class(name, names):
    resolved = names.resolve(name).lower()
    return (resolved in {"illuminate\\support\\facades\\db", "pdo", "mysqli", "db"}
            or resolved.startswith("illuminate\\database\\query\\")
            or resolved.startswith("illuminate\\database\\connection"))


def per_id_scope(value, origins):
    if len(value) == 1:
        return origins.get(value[0][1]) == "route"
    return False


def scoped_builder(expression, origins, names, spec):
    parsed = chain(expression)
    if not parsed:
        return False
    receiver, calls = parsed
    if origins.get(receiver) == "scoped_builder":
        return True
    static_model = calls and calls[0][0] == "T_DOUBLE_COLON" and model_class(receiver, names, spec)
    if origins.get(receiver) != "builder" and not static_model:
        return False
    key = spec.get("primary_key", "id")
    return any(
        name == "whereKey" and len(args) == 1 and per_id_scope(args[0], origins)
        or name == "where" and len(args) in {2, 3} and literal(args[0]) == key
        and (len(args) == 2 or literal(args[1]) == "=")
        and per_id_scope(args[-1], origins)
        for _, name, args in calls
    )


def check_eloquent(context, spec, observations):
    methods = context["methods"]
    names = context["names"]
    for method in (*legacy.ACTIONS, *(name for name in methods if name not in legacy.ACTIONS)):
        action = methods.get(method)
        if action is None:
            for rule, relevant in (("LV-E01", {"show", "update", "destroy"}),
                                   ("LV-E03", {"update", "destroy"})):
                if method in relevant:
                    observations.add(rule, NE, "Action unavailable.", method=method)
            continue

        body = action["body"]
        line = action["token"][2]
        database_line = None
        for index, kind, name in legacy._calls(body):
            if (kind == "static" and db_class(body[index - 2][1], names)
                    or kind in {"method", "static"} and (
                        name == "raw" or name.endswith("Raw")
                        or name in {"statement", "unprepared", "getPdo"}
                    )
                    or kind == "func" and name.lstrip("\\").lower().startswith(
                        ("mysqli_", "pg_", "sqlite_")
                    )):
                database_line = body[index][2]
                break
        if database_line is None:
            database_line = next((
                body[index][2] for index, token in enumerate(body[:-1])
                if token[0] == "T_NEW" and db_class(body[index + 1][1], names)
            ), None)
        observations.add(
            "LV-E02", V if database_line else C,
            "Direct database access or raw SQL." if database_line
            else "Parsed calls checked for direct database access and raw SQL.",
            method=method, line=database_line or line,
        )

        if method not in {"show", "update", "destroy"}:
            continue
        origins = {token[1]: "route" for token in action["params"] if token[0] == "T_VARIABLE"}
        origins.update({name: "request" for name in request_parameters(action, names)})
        lookups = []
        mutations = []
        unknown = False
        statements = legacy._statements(body)
        for statement in statements:
            if any(token[0] in {"T_FUNCTION", "T_FN", "T_CLASS"} for token in statement):
                unknown = True
                break
            if not supported_validation_body(statement):
                origins = {name: value for name, value in origins.items() if value in {"route", "request"}}
                unknown = True
            target, expression = split_assignment(statement)
            for index, kind, name in legacy._calls(expression):
                if kind == "func":
                    if name.lstrip("\\") in {"abort", "abort_if", "abort_unless"}:
                        arguments = legacy._args(expression, index + 1)
                        status_index = 0 if name.lstrip("\\") == "abort" else 1
                        if len(arguments) > status_index and texts(arguments[status_index]) == ["404"]:
                            lookups.append((V, expression[index][2]))
                    continue
                if name not in LOOKUP | {"update", "save", "delete", "forceDelete", "destroy",
                                         "increment", "decrement", "forceDestroy"}:
                    continue

                start = receiver_start(expression, index - 2)
                receiver = expression[start:index - 1]
                receiver_value = receiver[0][1]
                if kind == "static" and model_class(receiver_value, names, spec):
                    origin = "builder"
                else:
                    origin = model_origin(receiver, origins, names, spec)
                if not origin and len(receiver) == 1:
                    origin = origins.get(receiver_value)

                if name in LOOKUP:
                    if origin in {"builder", "scoped_builder"}:
                        arguments = legacy._args(expression, index + 1)
                        qualified = (
                            len(arguments) >= 1 and per_id_scope(arguments[0], origins)
                            if name == "findOrFail" else scoped_builder(receiver, origins, names, spec)
                        )
                        status = V if name not in {"findOrFail", "firstOrFail"} else C if qualified else NE
                        lookups.append((status, expression[index][2]))
                    else:
                        lookups.append((NE, expression[index][2]))
                    continue

                expected = {"delete", "forceDelete", "destroy", "forceDestroy"} if method == "destroy" else {
                    "update", "save", "increment", "decrement",
                }
                if name in expected and method != "show":
                    status = (C if origin in {"loaded", "model"}
                              else V if origin in {"builder", "scoped_builder", "new_model"} else NE)
                    mutations.append((status, expression[index][2]))

            changed = target or assigned_variable(statement)
            if changed and (target or len(statement) < 2 or statement[1][0] != "T_OBJECT_OPERATOR"):
                origin = None
                if target:
                    origin = model_origin(expression, origins, names, spec)
                    if origin == "builder" and scoped_builder(expression, origins, names, spec):
                        origin = "scoped_builder"
                    origin = origin or data_origin(expression, origins)
                origins.pop(changed, None)
                if origin:
                    origins[changed] = origin

        lookup_status = combine_statuses(status for status, _ in lookups) if lookups else NE
        lookup_line = next((location for status, location in lookups if status == lookup_status), line)
        observations.add(
            "LV-E01", lookup_status,
            {C: "Per-ID model lookup uses findOrFail or firstOrFail.",
             V: "Per-ID lookup uses a non-throwing or manual not-found pattern.",
             NE: "Per-ID model lookup could not be established."}[lookup_status],
            method=method, line=lookup_line,
        )
        if method == "show":
            continue
        if unknown:
            mutations.append((NE, line))
        mutation_status = combine_statuses(status for status, _ in mutations) if mutations else NE
        mutation_line = next((location for status, location in mutations if status == mutation_status), line)
        observations.add(
            "LV-E03", mutation_status,
            {C: "Mutation receiver is a loaded model instance.",
             V: "Mutation uses a static model or query-builder receiver.",
             NE: "Mutation receiver provenance could not be established."}[mutation_status],
            method=method, line=mutation_line,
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

    check_eloquent(context, spec, observations)

    observations.finish()
