"""Terminal view of one Qwen attempt: the generated controller with Critic findings inline.

Display only. It reads the attempt entry the loop already archived and never changes verdicts.
"""
import re

EVIDENCE_CHARS = 200


def _tag(finding):
    check = finding.get('check')
    if check:
        return check
    source = finding.get('source', 'temuan')
    return {'dynamic': 'TEST', 'format': 'FORMAT', 'static': 'STATIK'}.get(source, source.upper())


def _evidence(finding):
    evidence = ' '.join(str(finding.get('evidence', '')).split())
    if not evidence or evidence == 'Elemen tidak ditemukan pada token PHP.':
        return ''
    return evidence if len(evidence) <= EVIDENCE_CHARS else evidence[:EVIDENCE_CHARS-1]+'…'


def _method_line(method, lines):
    pattern = re.compile(r'function\s+'+re.escape(method)+r'\s*\(')
    for number, text in enumerate(lines, 1):
        if pattern.search(text):
            return number
    return None


def _diff_lines(diff):
    """Old-file line numbers removed or changed by a unified diff (Pint output)."""
    changed, current = [], None
    for text in diff.splitlines():
        hunk = re.match(r'@@ -(\d+)', text)
        if hunk:
            current = int(hunk.group(1))
        elif current is None or text.startswith(('---', '+++')):
            continue
        elif text.startswith('-'):
            changed.append(current)
            current += 1
        elif not text.startswith('+'):
            current += 1
    return changed


def locate(finding, lines):
    """Line numbers a finding points at; [] when it concerns the whole controller."""
    location = finding.get('location') or {}
    line = location.get('line')
    if type(line) is int and 1 <= line <= len(lines):
        return [line]
    if location.get('pint_rule'):
        return [n for n in _diff_lines(str(finding.get('evidence', ''))) if 1 <= n <= len(lines)]
    method = location.get('method')
    if method:
        found = _method_line(method, lines)
        return [found] if found else []
    return []


def _status(entry):
    parts = []
    tests = (entry.get('dynamic') or {}).get('summary') or {}
    if tests.get('total') is not None:
        parts.append(f"test internal {tests.get('passed')}/{tests.get('total')} lulus")
    elif entry.get('dynamic_status') == 'skipped':
        parts.append('test internal dilewati (kode belum lolos pemeriksaan struktur)')
    elif entry.get('dynamic_status') == 'reused':
        parts.append('kode identik dengan percobaan sebelumnya')
    if entry.get('style_status'):
        parts.append('Pint '+('sesuai' if entry['style_status'] == 'PASSED_STYLE' else 'tidak sesuai'))
    parts.append(f"{len(entry.get('findings', []))} temuan")
    return ', '.join(parts)


def render_attempt(label, entry, code):
    """Return the text block: header, numbered code with findings under their lines, other findings."""
    findings = entry.get('findings', [])
    out = [f'{label} — hasil Qwen: {_status(entry)}']
    if entry.get('error'):
        out.append(f"  ✗ Pemeriksaan tidak dapat dinilai: {entry['error']}")
    if code is None:
        out.append('  Qwen tidak menghasilkan satu blok kode PHP yang dapat diperiksa.')
        for finding in findings:
            out.append(f"  ✗ [{_tag(finding)}] {finding.get('explanation', '')}")
        return '\n'.join(out)
    lines = code.splitlines()
    width = len(str(len(lines)))
    attached, general, pint_rules, pint_lines = {}, [], [], set()
    for finding in findings:
        location = finding.get('location') or {}
        if location.get('pint_rule'):
            # Pint reports one diff for all its rules; mark the changed lines once, list rules below.
            pint_rules.append(location['pint_rule'])
            pint_lines.update(locate(finding, lines))
            continue
        where = locate(finding, lines)
        if where:
            attached.setdefault(where[0], []).append(finding)
        else:
            general.append(finding)
    pad = ' '*(width+4)+'| '
    first_line = {}
    for number, text in enumerate(lines, 1):
        mark = '>' if number in attached or number in pint_lines else ' '
        out.append(f' {mark} {number:>{width}} | {text.rstrip()}')
        for finding in attached.get(number, []):
            tag, explanation = _tag(finding), finding.get('explanation', '')
            key = (tag, explanation)
            if finding.get('source') != 'dynamic' and key in first_line:
                out.append(f'{pad}^ ✗ [{tag}] sama seperti baris {first_line[key]}')
                continue
            first_line.setdefault(key, number)
            out.append(f'{pad}^ ✗ [{tag}] {explanation}')
            evidence = _evidence(finding)
            if evidence and finding.get('source') != 'laravel' and evidence != explanation:
                out.append(f'{pad}    bukti: {evidence}')
        if number in pint_lines:
            out.append(f'{pad}^ ✗ [LV-G01] format baris ini tidak sesuai Laravel Pint')
    if general or pint_rules:
        out.append('  Temuan untuk controller secara umum:')
    for finding in general:
        location = finding.get('location') or {}
        where = location.get('test') or location.get('class') or ''
        out.append(f"  ✗ [{_tag(finding)}] {finding.get('explanation', '')}"+(f' ({where})' if where else ''))
        evidence = _evidence(finding)
        if evidence and evidence != finding.get('explanation'):
            out.append(f'      bukti: {evidence}')
    if pint_rules:
        out.append(f"  ✗ [LV-G01] Laravel Pint akan mengubah format ({len(pint_rules)} aturan): {', '.join(pint_rules)}"
                   + (f" — baris {', '.join(map(str, sorted(pint_lines)))}" if pint_lines else ''))
    if not findings and not entry.get('error'):
        out.append('  ✓ Tidak ada temuan dari Critic Agent.')
    return '\n'.join(out)
