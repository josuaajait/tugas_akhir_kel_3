# T3 — Laravel Development Corpus Progress

## 1. Development Status

- Task: T3 — Rule-level annotated controller corpus.
- Profile: laravel-12-v1.
- Baseline commit: 94a439e.
- Working branch: johannes-t3-corpus.
- Dataset type: Development.
- Corpus status: DRAFT.
- Ground truth status: PENDING HUMAN REVIEW.
- Frozen: False.
- Held-out: False.

## 2. Corpus Composition

| Origin | Cases |
|---|---:|
| Synthetic | 25 |
| Edge cases | 8 |
| Qwen | 12 |
| Total | 45 |

The corpus contains 22 rule definitions and 990 case-rule pairs.

The Qwen subset preserves 14 original attempt occurrences, including two duplicate occurrences. Twelve unique controller-specification pairs are retained.

Original controller bytes and specification checksums have been verified.

## 3. AI-assisted Annotation

| Label | Count |
|---|---:|
| COMPLIANT | 779 |
| VIOLATED | 63 |
| NOT_APPLICABLE | 53 |
| UNDETERMINED | 95 |
| Total | 990 |

These annotations are AI-generated proposals, not finalized human ground truth.

Human-reviewed pairs recorded at this checkpoint: 0.

The annotation process is not independent blind annotation because previous mutation designs and T1 result summaries were available during development.

## 4. Review Packet Verification

- Original packet checksums: PASS (95/95).
- ZIP integrity: PASS.
- Private metadata exclusion: PASS.
- Case mapping: PASS (45/45).
- Controller integrity: PASS (45/45).
- Specification integrity: PASS (45/45).
- Label matrix: PASS (990/990).

The original review packet and private case mapping must be preserved.

## 5. Annotation Tools

- prepare_review_packet.py
- verify_review_packet.py
- validate_annotations.py
- import_reviewed_annotations.py
- test_annotation_import.py

The tools support review packet preparation, integrity verification, AI annotation validation, human review validation, and annotation import.

The current import workflow supports one reviewer for the complete corpus.

## 6. Verification Results

Annotation validation: PASS.

Import without human-reviewed files: BLOCKED as expected.

### Import simulation tests

| Test | Result |
|---|---|
| Missing review | PASS |
| Incomplete review | PASS |
| Invalid label | PASS |
| Incorrect reviewer identity | PASS |
| Duplicate label | PASS |
| Use of Critic predictions | PASS |
| Valid simulated review import | PASS |
| Repeated import | PASS |

Total: 8 tests.

Passed: 8.

Failed: 0.

Skipped: 0.

Observed execution time: 2.355 seconds.

Simulation-only identities, dates, attestations, and label changes are not actual human review evidence. Simulation outputs must not be included as research ground truth.

## 7. Remaining Work

- Complete actual human review of the proposed annotations.
- Resolve ambiguous rule interpretations.
- Resolve or explicitly approve exclusions for UNDETERMINED labels.
- Record reviewer identity and actual review dates.
- Import verified human-reviewed annotations.
- Obtain final approval.
- Freeze the corpus and generate final integrity checksums.
- Perform empirical Critic evaluation after corpus preparation.

## 8. Limitations

LV-V05 is not applicable to the current MVP specification contract.

LV-V03 is conditional on the presence of unique fields.

UNDETERMINED, NOT_APPLICABLE, NOT_EVALUATED, and ERROR must not automatically be counted as True Negative.

The current checkpoint does not establish Critic detection accuracy or completed human review.

Historical artifacts, source candidates, ruleset definitions, and previous T1–T2 evidence remain unchanged.

## 9. Checkpoint Conclusion

Corpus construction, AI-assisted draft annotation, and annotation import tooling have been completed.

The corpus remains in draft status pending actual human review, final approval, and freezing.