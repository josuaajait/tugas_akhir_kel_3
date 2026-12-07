"""Freeze the human rubric: record SHA-256 hashes after the team has decided K-1..K-9 and P-10.

Refuses while the rubric still has draft markers or the decision record still has blank fields,
and never overwrites an existing freeze record. Names and dates come only from the command line.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DRAFT_MARKERS = [r'\bDRAF\b', r'[Mm]enunggu keputusan', r'Belum disahkan']


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rubric', type=pathlib.Path, default=HERE/'rubrik-laravel-12-v3.md')
    parser.add_argument('--decision-record', type=pathlib.Path, required=True)
    parser.add_argument('--meeting-date', required=True, help='YYYY-MM-DD of the actual meeting')
    parser.add_argument('--participant', action='append', required=True, help='Real name; repeat per person')
    args = parser.parse_args(argv)

    datetime.date.fromisoformat(args.meeting_date)
    out = args.rubric.with_suffix('.freeze.json')
    if out.exists():
        sys.exit(f'{out.name} already exists. A changed rubric needs a new version, not a new freeze.')

    problems = []
    rubric_text = args.rubric.read_text(encoding='utf-8')
    for pattern in DRAFT_MARKERS:
        for match in re.finditer(pattern, rubric_text):
            line = rubric_text.count('\n', 0, match.start())+1
            problems.append(f'{args.rubric.name}:{line}: draft marker "{match.group(0)}"')
    record_text = args.decision_record.read_text(encoding='utf-8')
    blanks = [i+1 for i, line in enumerate(record_text.splitlines()) if '`____`' in line]
    if blanks:
        problems.append(f'{args.decision_record.name}: blank fields on lines {blanks}')
    if problems:
        sys.exit('Not frozen:\n  '+'\n  '.join(problems))

    record = {
        'rubric': args.rubric.name,
        'rubric_sha256': sha256(args.rubric),
        'decision_record': args.decision_record.name,
        'decision_record_sha256': sha256(args.decision_record),
        'meeting_date': args.meeting_date,
        'participants': args.participant,
        'frozen_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
    }
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(f'Frozen: {out}\nrubric_sha256 {record["rubric_sha256"]}')


if __name__ == '__main__':
    main()
