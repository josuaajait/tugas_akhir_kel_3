"""UNIT-ONLY rebinding of the historical A/B draft plan to the current package fingerprint.

The real draft plan and validation evidence (docs/evidence/*2026-11-23*) bind package
f2b648…, computed before the 20-field cap was removed from spec.py on 7 December 2026.
They are historical and are never edited. Protocol-machinery tests use these disposable
copies instead; they are not validation of the current package.
"""
import json
from pathlib import Path

from critic_agent.ab_archive import ROOT, relative, sha
from critic_agent.final_package import package_manifest

PLAN = ROOT/'docs/evidence/final-ab-plan-2026-11-23.draft.json'
EVIDENCE = ROOT/'docs/evidence/final-v1-validation-2026-11-23.json'
HISTORICAL_FINAL_V1 = 'f2b648aeb042f4edcbb46b1b0160c87f93c326d084009cbc6de2f0f121e4a9b7'
HISTORICAL_FINAL_V2 = 'c7d27473bc8f947c96849b8d19b558acb879c4ee614812b31c3bbc0ed0b843ad'


def rebound_plan():
    plan = json.loads(PLAN.read_bytes())
    plan['package_sha256'] = package_manifest('categories')['package_sha256']
    for item in plan['specifications']:
        resource = json.loads((ROOT/item['spec_path']).read_bytes())['resource']
        meta = package_manifest(resource)
        for role in ('internal', 'reference'):
            item[role+'_suite_sha256'] = meta[role+'_sha256']
    plan['unit_fixture_note'] = 'UNIT TEST ONLY: rebound copy of the historical draft plan.'
    return plan


def unit_evidence(folder):
    """Copy of the historical validation evidence relabelled for the current package (UNIT-ONLY)."""
    record = json.loads(EVIDENCE.read_bytes())
    record['package_sha256'] = package_manifest('categories')['package_sha256']
    record['unit_fixture_note'] = 'UNIT TEST ONLY: not an actual validation of the current package.'
    path = Path(folder)/'UNIT-ONLY-validation.json'
    path.write_text(json.dumps(record))
    return {'path': relative(ROOT, path), 'sha256': sha(path)}
