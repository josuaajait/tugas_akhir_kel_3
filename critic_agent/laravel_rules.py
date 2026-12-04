"""Laravel 12 standard rules (ruleset laravel-12-v1), checked from PHP tokens only.

The candidate is linted and tokenized by PHP, never executed. Every rule cites the
Laravel 12.x documentation section it is based on (docs/draf-aturan-standar-laravel.md).
LV-G01 (Laravel Pint) runs separately in Docker; see pint.py.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from .spec import validate_spec
from .static import TOKENIZER, StaticEnvironmentError

RULESET_ID = 'laravel-12-v1'
DOCS = 'https://laravel.com/docs/12.x/'
ACTIONS = ('index', 'store', 'show', 'update', 'destroy')
REQUEST = 'Illuminate\\Http\\Request'
VALIDATOR = 'Illuminate\\Support\\Facades\\Validator'
RULE = 'Illuminate\\Validation\\Rule'
SCALAR_TYPES = {'string', 'int', 'float', 'bool', 'array', 'mixed', 'iterable', 'callable', 'object', 'null'}
# Official `make:controller --api` stub of the locked Laravel 12.70.2.
SIGNATURES = {'index': [], 'store': [REQUEST, '$request'], 'show': ['string', '$id'],
              'update': [REQUEST, '$request', ',', 'string', '$id'], 'destroy': ['string', '$id']}

RULES = {
    'LV-S01': ('The controller must be valid PHP.', None),
    'LV-S02': ('Use exactly one namespace: App\\Http\\Controllers (PSR-4, app/Http/Controllers).',
               'contributions#coding-style'),
    'LV-S03': ('Declare exactly one concrete class named as the specified controller (PSR-4).',
               'contributions#coding-style'),
    'LV-S04': ('An API resource controller needs index, store, show, update and destroy.',
               'controllers#api-resource-routes'),
    'LV-S05': ('Controller actions must be public, non-static methods.', 'controllers#basic-controllers'),
    'LV-S06': ('API resource controllers exclude the HTML methods create and edit; remove them.',
               'controllers#api-resource-routes'),
    'LV-S07': ('Use the signatures of `php artisan make:controller --api`: index(), store(Request $request), '
               'show(string $id), update(Request $request, string $id), destroy(string $id), with '
               'Request = Illuminate\\Http\\Request.', 'controllers#api-resource-routes'),
    'LV-V01': ('Validate input in store and update with $request->validate([...]) (or Validator::make(...)->validate()) '
               'before saving. Do not check input manually with if/isset/empty/has.',
               'validation#quick-writing-the-validation-logic'),
    'LV-V02': ('The validation rules must be an inline array (or a local array variable) with a key for every '
               'field of the specification.', 'validation#quick-writing-the-validation-logic'),
    'LV-V03': ('In update, a unique rule must be Rule::unique(table, column)->ignore($model) where $model is the '
               'record loaded with findOrFail. Never pass request input or the raw $id route value to ignore().',
               'validation#rule-unique'),
    'LV-V04': ('Let Laravel turn a failed validation into the automatic 422 JSON response. Do not catch '
               'ValidationException, check fails()/passes(), or build a 422 response yourself.',
               'validation#validation-error-response-format'),
    'LV-V05': ('Optional fields must have the nullable rule.', 'validation#a-note-on-optional-fields'),
    'LV-I01': ('Save only validated data: pass the value returned by validate()/validated()/safe() to '
               'create/update/fill, never request input.', 'validation#working-with-validated-input'),
    'LV-I02': ('After validation, do not read raw input again ($request->all(), input(), only(), except(), '
               'get(), post(), json(), $request->field, request()).', 'requests#retrieving-input'),
    'LV-E01': ('Load the record with Model::findOrFail($id) so Laravel returns 404 automatically. Do not use '
               'find()/first() with a manual null check or abort(404).', 'eloquent#not-found-exceptions'),
    'LV-E02': ('Use Eloquent models. Do not use the DB facade, raw SQL (DB::raw, *Raw methods), PDO or mysqli.',
               'queries#raw-expressions'),
    'LV-E03': ('Update and delete the loaded model instance ($model->update(...), $model->delete()), not a mass '
               'query such as Model::where(...)->update(...).', 'eloquent#mass-updates'),
    'LV-R01': ('Return every action with response()->json(data, status) or response()->noContent(). Do not use '
               'echo, print, printf, header(), http_response_code() or json_encode().', 'responses#json-responses'),
    'LV-R02': ('Remove exit/die and debug helpers (dd, dump, var_dump, print_r, var_export).',
               'helpers#method-dd'),
    'LV-R03': ('Do not call env() in a controller; read configuration with config().',
               'configuration#configuration-caching'),
    'LV-G05': ('Write each field\'s validation rules as an array, e.g. [\'required\', \'string\'].',
               'validation#quick-writing-the-validation-logic'),
}
IGNORED = {'T_WHITESPACE', 'T_COMMENT', 'T_DOC_COMMENT'}
NAMES = {'T_STRING', 'T_NAME_QUALIFIED', 'T_NAME_FULLY_QUALIFIED', 'T_NAME_RELATIVE'}
OPENERS = {'{', 'T_CURLY_OPEN', 'T_DOLLAR_OPEN_CURLY_BRACES'}
PERSIST = {'create', 'update', 'fill', 'forceFill', 'forceCreate', 'insert', 'insertGetId', 'updateOrCreate',
           'firstOrCreate', 'upsert', 'save'}


def ruleset_sha256():
    digest = hashlib.sha256(RULESET_ID.encode()+b'\0')
    for path in (Path(__file__), Path(__file__).with_name('data')/'pint_laravel_rules.json'):
        digest.update(path.name.encode()+b'\0'+path.read_bytes().replace(b'\r\n', b'\n')+b'\0')
    return digest.hexdigest()


def _tokenize(code, php):
    try:
        lint = subprocess.run([php, '-n', '-l'], input=code.encode('utf-8'),
                              capture_output=True, timeout=15, shell=False)
        process = subprocess.run([php, '-n', '-r', TOKENIZER], input=code.encode('utf-8'),
                                 capture_output=True, timeout=15, shell=False)
        if process.returncode:
            raise StaticEnvironmentError('PHP tokenizer gagal: '+process.stderr.decode('utf-8', errors='replace'))
        parsed = json.loads(process.stdout)
        if lint.returncode and 'error' not in parsed:
            message = (lint.stdout+lint.stderr).decode('utf-8', errors='replace').strip()
            line = re.search(r'on line (\d+)', message)
            parsed = {'error': message, 'line': int(line.group(1)) if line else 1}
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        raise StaticEnvironmentError(f'Tidak dapat menjalankan PHP tokenizer: {exc}') from exc
    return parsed


def _match(tokens, index):
    """Index of the bracket closing tokens[index]."""
    pairs = {'(': ')', '[': ']'}
    opening = tokens[index][0]
    if opening in OPENERS:
        depth = 0
        for j in range(index, len(tokens)):
            if tokens[j][0] in OPENERS:
                depth += 1
            elif tokens[j][0] == '}':
                depth -= 1
                if not depth:
                    return j
        return len(tokens)-1
    close, depth = pairs[tokens[index][1]], 0
    for j in range(index, len(tokens)):
        if tokens[j][1] == tokens[index][1] and tokens[j][0] == tokens[index][0]:
            depth += 1
        elif tokens[j][1] == close and tokens[j][0] == close:
            depth -= 1
            if not depth:
                return j
    return len(tokens)-1


def _args(tokens, open_index):
    """Split the argument list starting at '(' into token lists."""
    end = _match(tokens, open_index)
    parts, current, i = [], [], open_index+1
    while i < end:
        token = tokens[i]
        if token[1] in ('(', '[') and token[0] == token[1] or token[0] in OPENERS:
            close = _match(tokens, i)
            current.extend(tokens[i:close+1])
            i = close+1
            continue
        if token[1] == ',' and token[0] == ',':
            parts.append(current)
            current = []
        else:
            current.append(token)
        i += 1
    if current:
        parts.append(current)
    return parts


class _Names:
    def __init__(self, namespace, imports):
        self.namespace, self.imports = namespace, imports

    def resolve(self, text):
        if text.startswith('\\'):
            return text[1:]
        if text.lower() in SCALAR_TYPES or text.lower() in ('self', 'static', 'parent'):
            return text.lower()
        head, _, rest = text.partition('\\')
        if head in self.imports:
            return self.imports[head]+('\\'+rest if rest else '')
        return (self.namespace+'\\' if self.namespace else '')+text


def _imports(tokens):
    imports = {}
    depth = 0
    i = 0
    while i < len(tokens):
        kind = tokens[i][0]
        if kind in OPENERS:
            depth += 1
        elif kind == '}':
            depth -= 1
        elif kind == 'T_USE' and depth == 0:
            j, parts = i+1, []
            while j < len(tokens) and tokens[j][1] != ';':
                parts.append(tokens[j])
                j += 1
            texts = [p[1] for p in parts]
            if texts and texts[0].lower() in ('function', 'const'):
                i = j
                continue
            if '{' in texts:
                prefix = ''.join(texts[:texts.index('{')]).strip('\\')
                for group in ' '.join(texts[texts.index('{')+1:-1]).split(','):
                    words = group.split()
                    if words:
                        name = prefix+(words[0].strip('\\') if prefix.endswith('\\') else '\\'+words[0].strip('\\'))
                        imports[words[-1] if len(words) == 3 and words[1].lower() == 'as' else name.split('\\')[-1]] = name
            else:
                for clause in ' '.join(texts).split(','):
                    words = clause.split()
                    if words:
                        name = words[0].lstrip('\\')
                        imports[words[2] if len(words) == 3 and words[1].lower() == 'as' else name.split('\\')[-1]] = name
            i = j
        i += 1
    return imports


def _structure(tokens, spec):
    """Return (findings, context) for LV-S02..S07."""
    findings = []
    namespaces = [i for i, t in enumerate(tokens) if t[0] == 'T_NAMESPACE']
    namespace = ''
    if namespaces:
        j = namespaces[0]+1
        while j < len(tokens) and tokens[j][1] not in (';', '{'):
            namespace += tokens[j][1]
            j += 1
    if len(namespaces) != 1 or namespace != 'App\\Http\\Controllers':
        findings.append(('LV-S02', {'class': spec['controller']}, tokens[namespaces[0]] if namespaces else None))
    names = _Names(namespace, _imports(tokens))
    classes = [i for i, t in enumerate(tokens[:-1]) if t[0] == 'T_CLASS' and tokens[i+1][0] == 'T_STRING'
               and (i == 0 or tokens[i-1][0] != 'T_DOUBLE_COLON')]
    selected = [i for i in classes if tokens[i+1][1] == spec['controller']]
    context = {'names': names, 'methods': {}, 'class_tokens': []}
    if len(classes) != 1 or len(selected) != 1:
        findings.append(('LV-S03', {'class': spec['controller']}, None))
        return findings, context
    start = selected[0]
    if start and tokens[start-1][0] == 'T_ABSTRACT':
        findings.append(('LV-S03', {'class': spec['controller']}, tokens[start+1]))
    while start < len(tokens) and tokens[start][1] != '{':
        start += 1
    end = _match(tokens, start)
    context['class_tokens'] = tokens[start+1:end]
    methods, duplicates = {}, set()
    i, boundary = start+1, start+1
    while i < end:
        token = tokens[i]
        if token[0] == 'T_FUNCTION':
            j = i+1
            if tokens[j][1] == '&':
                j += 1
            name_token = tokens[j]
            close = _match(tokens, j+1)
            params = tokens[j+2:close]
            k = close+1
            while k < end and tokens[k][1] not in ('{', ';'):
                k += 1
            body = []
            if tokens[k][1] == '{':
                body_end = _match(tokens, k)
                body = tokens[k+1:body_end]
                k = body_end
            modifiers = {t[1].lower() for t in tokens[boundary:i]}
            if name_token[1] in methods:
                duplicates.add(name_token[1])
            methods[name_token[1]] = {'token': name_token, 'params': params, 'modifiers': modifiers, 'body': body}
            i = boundary = k+1
            continue
        if token[0] in OPENERS:
            i = _match(tokens, i)+1
            boundary = i
            continue
        if token[1] == ';':
            boundary = i+1
        i += 1
    context['methods'] = methods
    for name in sorted(duplicates):
        findings.append(('LV-S03', {'method': name}, methods[name]['token']))
    for method in ACTIONS:
        if method not in methods:
            findings.append(('LV-S04', {'method': method}, None))
            continue
        item = methods[method]
        if {'private', 'protected', 'static', 'abstract'} & item['modifiers']:
            findings.append(('LV-S05', {'method': method}, item['token']))
        normalized = [names.resolve(t[1]) if t[0] in NAMES else t[1] for t in item['params']]
        if normalized != SIGNATURES[method]:
            findings.append(('LV-S07', {'method': method}, item['token']))
    for name, item in methods.items():
        if name.lower() in ('create', 'edit'):
            findings.append(('LV-S06', {'method': name}, item['token']))
    return findings, context


def _calls(tokens):
    """Yield (index_of_name, kind, name) for every call; kind is func, method or static."""
    for i, token in enumerate(tokens[:-1]):
        if token[0] not in NAMES or tokens[i+1][1] != '(':
            continue
        previous = tokens[i-1] if i else ['', '', 0]
        if previous[0] in ('T_FUNCTION', 'T_NEW', 'T_FN'):
            continue
        kind = {'T_OBJECT_OPERATOR': 'method', 'T_NULLSAFE_OBJECT_OPERATOR': 'method',
                'T_DOUBLE_COLON': 'static'}.get(previous[0], 'func')
        yield i, kind, token[1]


def _text(tokens, limit=300):
    return ' '.join(t[1] for t in tokens)[:limit]


def _statements(tokens):
    statements, current, depth = [], [], 0
    for token in tokens:
        current.append(token)
        if token[1] in ('(', '[') and token[0] == token[1]:
            depth += 1
        elif token[1] in (')', ']') and token[0] == token[1]:
            depth -= 1
        elif depth == 0 and (token[1] == ';' or token[0] in OPENERS or token[0] == '}'):
            statements.append(current)
            current = []
    if current:
        statements.append(current)
    return statements


def _array_entries(tokens):
    """Return {key: value_tokens} for a literal array token list [ ... ]."""
    if not tokens or tokens[0][1] != '[' or _match(tokens, 0) != len(tokens)-1:
        return None
    entries = {}
    for part in _args([['(', '(', 0]]+tokens[1:-1]+[[')', ')', 0]], 0):
        if len(part) >= 2 and part[0][0] == 'T_CONSTANT_ENCAPSED_STRING' and part[1][0] == 'T_DOUBLE_ARROW':
            entries[part[0][1][1:-1]] = part[2:]
    return entries


def _validation_calls(body, names):
    """Return [(index, kind, rules_tokens)] for documented validation entry points."""
    found = []
    for i, kind, name in _calls(body):
        if kind == 'method' and name in ('validate', 'validateWithBag') and i >= 2 and body[i-2][1] == '$request':
            args = _args(body, i+1)
            found.append((i, 'request', args[-1] if args else []))
        elif kind == 'static' and name == 'make' and names.resolve(body[i-2][1]) in (VALIDATOR, 'Validator'):
            args = _args(body, i+1)
            found.append((i, 'validator', args[1] if len(args) > 1 else []))
    return found


def _resolve_rules(body, rules, before):
    if len(rules) == 1 and rules[0][0] == 'T_VARIABLE':
        for statement in _statements(body[:before]):
            if len(statement) > 2 and statement[0][1] == rules[0][1] and statement[1][1] == '=':
                value = statement[2:-1] if statement[-1][1] == ';' else statement[2:]
                return _array_entries(value)
        return None
    return _array_entries(rules)


def _strip_validated(tokens):
    """Remove $request->validate(...)/validated(...)/safe(...) spans, which are validated sources."""
    result, i = [], 0
    while i < len(tokens):
        if (tokens[i][1] == '$request' and i+3 < len(tokens) and tokens[i+1][0] == 'T_OBJECT_OPERATOR'
                and tokens[i+2][1] in ('validate', 'validated', 'safe', 'validateWithBag') and tokens[i+3][1] == '('):
            i = _match(tokens, i+3)+1
            continue
        result.append(tokens[i])
        i += 1
    return result


def _validated_variables(body, names):
    validated, validators = set(), set()
    for statement in _statements(body):
        if len(statement) < 3 or statement[0][0] != 'T_VARIABLE' or statement[1][1] != '=':
            continue
        target, rhs = statement[0][1], statement[2:]
        calls = {(kind, name) for _, kind, name in _calls(rhs)}
        variables = {t[1] for t in rhs if t[0] == 'T_VARIABLE'}
        static_make = any(kind == 'static' and name == 'make' and names.resolve(rhs[i-2][1]) in (VALIDATOR, 'Validator')
                          for i, kind, name in _calls(rhs))
        if (('method', 'validate') in calls or ('method', 'validated') in calls or ('method', 'safe') in calls
                or ('method', 'validateWithBag') in calls):
            if '$request' in variables or variables & validators or static_make:
                validated.add(target)
                continue
        if static_make:
            validators.add(target)
        elif variables and variables <= validated:
            validated.add(target)
    return validated


def _origin_findOrFail(body, variable):
    for statement in _statements(body):
        if len(statement) > 2 and statement[0][1] == variable and statement[1][1] == '=':
            if any(name in ('findOrFail', 'firstOrFail') for _, _, name in _calls(statement)):
                return True
    return False


def _rules(context, spec):
    names, methods = context['names'], context['methods']
    out = []

    def add(rule, method, token, evidence=None):
        location = {'method': method} if method else {'class': spec['controller']}
        if token is not None:
            location['line'] = token[2]
        out.append((rule, location, token, evidence))

    unique = {f['name'] for f in spec['fields'] if any(r.startswith('unique:') for r in f['rules'])}
    for method in ('store', 'update'):
        body = methods[method]['body']
        head = methods[method]['token']
        checks = _validation_calls(body, names)
        persistence = [i for i, kind, name in _calls(body) if kind in ('method', 'static') and name in PERSIST]
        # LV-V01: documented validation entry point, before persistence; no manual checks.
        if not checks:
            add('LV-V01', method, head, 'No $request->validate(...) or Validator::make(...) call.')
        elif persistence and min(persistence) < checks[0][0]:
            add('LV-V01', method, body[min(persistence)], 'Data is saved before validation runs.')
        for i, kind, name in _calls(body):
            if kind == 'func' and name in ('isset', 'empty'):
                inside = [t for part in _args(body, i+1) for t in part]
                if any(t[1] == '$request' for t in inside):
                    add('LV-V01', method, body[i], _text(body[i:_match(body, i+1)+1]))
            if kind == 'method' and i >= 2 and body[i-2][1] == '$request' and name in (
                    'has', 'filled', 'missing', 'exists', 'hasAny', 'anyFilled', 'isNotFilled', 'whenHas', 'whenFilled'):
                add('LV-V01', method, body[i], _text(body[i-2:_match(body, i+1)+1]))
        for index, kind, rules in checks:
            entries = _resolve_rules(body, rules, index)
            if entries is None:
                add('LV-V02', method, body[index], 'Rules are not a literal array: '+_text(rules))
                continue
            missing = [f['name'] for f in spec['fields'] if f['name'] not in entries]
            if missing:
                add('LV-V02', method, body[index], 'Fields without rules: '+', '.join(missing))
            for field, value in entries.items():
                if not value or value[0][1] != '[' or _match(value, 0) != len(value)-1:
                    add('LV-G05', method, value[0] if value else body[index], f"'{field}' => "+_text(value))
            for field in spec['fields']:
                if 'required' not in field['rules'] and field['name'] in entries and \
                        not any("nullable" in t[1] for t in entries[field['name']]):
                    add('LV-V05', method, body[index], f"'{field['name']}' is optional but not nullable.")
            if method == 'update':
                for field in sorted(unique & set(entries)):
                    value = entries[field]
                    ok = False
                    for i, kind, name in _calls(value):
                        if kind == 'static' and name == 'unique' and names.resolve(value[i-2][1]) == RULE:
                            after = _match(value, i+1)
                            if (after+3 < len(value) and value[after+1][0] == 'T_OBJECT_OPERATOR'
                                    and value[after+2][1] == 'ignore' and value[after+3][1] == '('):
                                args = _args(value, after+3)
                                first = args[0] if args else []
                                variables = [t[1] for t in first if t[0] == 'T_VARIABLE']
                                ok = (bool(first) and first[0][0] == 'T_VARIABLE' and '$request' not in variables
                                      and '$id' not in variables and not any(n == 'request' for _, _, n in _calls(first))
                                      and _origin_findOrFail(body, first[0][1]))
                    if not ok:
                        add('LV-V03', method, value[0] if value else body[index], f"'{field}' => "+_text(value))
        # LV-I01: persisted data comes from validated values only.
        validated = _validated_variables(body, names)
        for i, kind, name in _calls(body):
            if name not in PERSIST - {'save'} or kind == 'func':
                continue
            args = [t for part in _args(body, i+1) for t in part]
            remaining = _strip_validated(args)
            variables = {t[1] for t in remaining if t[0] == 'T_VARIABLE'}
            if any(t[1] == '$request' for t in remaining) or any(n == 'request' for _, k, n in _calls(remaining) if k == 'func') \
                    or not variables <= validated:
                add('LV-I01', method, body[i], _text(body[i:_match(body, i+1)+1]))
        for statement in _statements(body):
            if (len(statement) > 4 and statement[0][0] == 'T_VARIABLE' and statement[0][1] not in ('$this',)
                    and statement[1][0] == 'T_OBJECT_OPERATOR' and statement[2][0] == 'T_STRING'
                    and statement[3][1] == '='):
                rhs = statement[4:]
                variables = {t[1] for t in _strip_validated(rhs) if t[0] == 'T_VARIABLE'}
                if '$request' in variables or not variables <= validated:
                    add('LV-I01', method, statement[0], _text(statement))
        # LV-I02: no raw input reads except the data argument of Validator::make.
        allowed = set()
        for i, kind, name in _calls(body):
            if kind == 'static' and name == 'make' and names.resolve(body[i-2][1]) in (VALIDATOR, 'Validator'):
                start = i+2
                first_args = _args(body, i+1)
                if first_args:
                    allowed.update(range(start, start+len(first_args[0])))
        for i, token in enumerate(body):
            if token[1] == '$request' and i not in allowed:
                nxt = body[i+1:i+3]
                if not (len(nxt) == 2 and nxt[0][0] == 'T_OBJECT_OPERATOR'
                        and nxt[1][1] in ('validate', 'validated', 'safe', 'validateWithBag')):
                    add('LV-I02', method, token, _text(body[i:i+6]))
            elif token[0] == 'T_VARIABLE' and token[1] in ('$_POST', '$_GET', '$_REQUEST'):
                add('LV-I02', method, token, token[1])
        for i, kind, name in _calls(body):
            if kind == 'func' and name in ('request', '\\request'):
                add('LV-I02', method, body[i], _text(body[i:i+6]))
            if kind == 'static' and names.resolve(body[i-2][1]) in ('Illuminate\\Support\\Facades\\Request',):
                add('LV-I02', method, body[i], _text(body[i-2:i+4]))
    # LV-E01 and LV-E03 for actions that address one record.
    for method in ('show', 'update', 'destroy'):
        body = methods[method]['body']
        calls = list(_calls(body))
        if not any(name in ('findOrFail', 'firstOrFail') for _, _, name in calls):
            add('LV-E01', method, methods[method]['token'], 'No findOrFail()/firstOrFail() call.')
        for i, kind, name in calls:
            if kind in ('method', 'static') and name in ('find', 'first', 'findMany', 'firstWhere', 'sole'):
                add('LV-E01', method, body[i], _text(body[max(0, i-2):i+6]))
            if kind == 'func' and name.lstrip('\\') in ('abort', 'abort_if', 'abort_unless'):
                add('LV-E01', method, body[i], _text(body[i:i+6]))
        if method in ('update', 'destroy'):
            for statement in _statements(body):
                s = statement
                while s and s[0][0] in ('T_RETURN',):
                    s = s[1:]
                if len(s) > 2 and s[0][0] == 'T_VARIABLE' and s[1][1] == '=':
                    s = s[2:]
                if len(s) < 3 or s[0][0] not in NAMES or s[1][0] != 'T_DOUBLE_COLON':
                    continue
                chain = [name for _, kind, name in _calls(s)]
                for index, name in enumerate(chain):
                    if name in ('update', 'delete', 'forceDelete') and index > 0 and not (
                            {'findOrFail', 'firstOrFail'} & set(chain[:index])):
                        add('LV-E03', method, s[0], _text(s))
                        break
    # Class-wide rules.
    for method, item in methods.items():
        body = item['body']
        calls = list(_calls(body))
        for i, kind, name in calls:
            bare = name.lstrip('\\')
            target = names.resolve(body[i-2][1]) if kind == 'static' else ''
            if (kind == 'static' and (target.split('\\')[-1] in ('DB', 'PDO') or target.startswith('Illuminate\\Database\\')))\
                    or (kind in ('method', 'static') and (name == 'raw' or (name.endswith('Raw') and name != 'Raw')
                                                         or name in ('statement', 'unprepared', 'getPdo')))\
                    or (kind == 'func' and bare.startswith(('mysqli_', 'pg_', 'sqlite_'))):
                add('LV-E02', method, body[i], _text(body[max(0, i-2):i+6]))
            if kind == 'func' and bare in ('header', 'http_response_code', 'json_encode', 'printf', 'vprintf'):
                add('LV-R01', method, body[i], _text(body[i:i+6]))
            if kind == 'func' and bare in ('dd', 'dump', 'var_dump', 'print_r', 'var_export', 'debug_zval_dump',
                                          'debug_print_backtrace', 'ray'):
                add('LV-R02', method, body[i], _text(body[i:i+6]))
            if kind == 'method' and name in ('dd', 'dump', 'ddRawSql', 'dumpRawSql'):
                add('LV-R02', method, body[i], _text(body[max(0, i-2):i+4]))
            if kind == 'func' and bare == 'env':
                add('LV-R03', method, body[i], _text(body[i:i+6]))
            if kind == 'method' and name in ('fails', 'passes'):
                add('LV-V04', method, body[i], _text(body[max(0, i-2):i+4]))
        for i, token in enumerate(body):
            if token[0] == 'T_NEW' and i+1 < len(body) and names.resolve(body[i+1][1]).split('\\')[-1] in ('PDO', 'mysqli'):
                add('LV-E02', method, token, _text(body[i:i+5]))
            if token[0] in ('T_ECHO', 'T_PRINT', 'T_OPEN_TAG_WITH_ECHO', 'T_INLINE_HTML'):
                add('LV-R01', method, token, _text(body[i:i+5]))
            if token[0] == 'T_EXIT':
                add('LV-R02', method, token, _text(body[i:i+4]))
            if token[0] == 'T_LNUMBER' and token[1] == '422' or token[1] == 'HTTP_UNPROCESSABLE_ENTITY':
                add('LV-V04', method, token, _text(body[max(0, i-6):i+2]))
            if token[0] == 'T_CATCH' and i+1 < len(body):
                close = _match(body, i+1)
                for t in body[i+2:close]:
                    if t[0] in NAMES and names.resolve(t[1]).split('\\')[-1] == 'ValidationException':
                        add('LV-V04', method, token, _text(body[i:close+1]))
        if method in ACTIONS:
            returns = [i for i, t in enumerate(body) if t[0] == 'T_RETURN']
            if not returns:
                add('LV-R01', method, item['token'], 'Action has no return statement.')
            for i in returns:
                if not (i+2 < len(body) and body[i+1][1] in ('response', '\\response') and body[i+2][1] == '('):
                    add('LV-R01', method, body[i], _text(body[i:i+8]))
    return out


def analyze_laravel(code: str, spec: dict, php='php') -> dict:
    """Structure (LV-S) then Laravel rules. Rules run only when the structure is valid."""
    validate_spec(spec)
    parsed = _tokenize(code, php)
    findings = []

    def finding(rule, location, token, evidence=None):
        explanation, anchor = RULES[rule]
        item = {'source': 'laravel', 'check': rule, 'location': location, 'explanation': explanation,
                'evidence': (evidence if evidence is not None else
                             (token[1] if token else 'Elemen tidak ditemukan pada token PHP.'))[:1200]}
        if anchor:
            item['documentation'] = DOCS+anchor
        findings.append(item)

    if 'error' in parsed:
        finding('LV-S01', {'class': spec['controller'], 'line': parsed['line']}, None, parsed['error'])
        structure_ok = False
    else:
        tokens = [t for t in parsed['tokens'] if t[0] not in IGNORED]
        structural, context = _structure(tokens, spec)
        for rule, location, token in structural:
            if token is not None:
                location = dict(location, line=token[2])
            finding(rule, location, token)
        structure_ok = not structural
        if structure_ok:
            seen = set()
            for rule, location, token, evidence in _rules(context, spec):
                key = (rule, json.dumps(location, sort_keys=True))
                if key in seen:
                    continue
                seen.add(key)
                finding(rule, location, token, evidence)
    status = 'STATIC_FAIL' if not structure_ok else ('RULES_FAIL' if findings else 'RULES_PASSED')
    return {'ruleset': RULESET_ID, 'status': status, 'structure_ok': structure_ok,
            'dynamic_tests': 'not_run', 'findings': findings}
