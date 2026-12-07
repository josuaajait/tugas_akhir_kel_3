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
## 10. Second-pass AI Annotation Audit

A second-pass AI annotation audit was conducted on all 45 controllers and 990 case-rule pairs.

The audit retained 987 labels and revised three labels to UNDETERMINED because of unresolved rule interpretations.

### Audited Label Distribution

| Label | Initial Draft | Audited |
|---|---:|---:|
| COMPLIANT | 779 | 777 |
| VIOLATED | 63 | 62 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 95 | 98 |
| Total | 990 | 990 |

Binary label coverage: 839/990 (84.75%).

### Distribution by Origin

| Origin | COMPLIANT | VIOLATED | NOT_APPLICABLE | UNDETERMINED |
|---|---:|---:|---:|---:|
| Synthetic | 431 | 25 | 25 | 69 |
| Edge case | 143 | 8 | 8 | 17 |
| Qwen | 203 | 29 | 20 | 12 |

## 11. AI Audit Import Tooling

Added:

- import_ai_audited_annotations.py
- test_ai_annotation_import.py

The AI audit importer is separate from the human-reviewed annotation importer.

The importer verifies source integrity, audit checksums, label completeness, change history, evidence coverage, and case mapping.

The importer does not generate human attestations, finalize ground truth, or freeze the corpus.

An issue involving directory renaming across Windows drives was resolved by creating temporary staging directories under the output parent directory.

## 12. AI Audit Import Verification

| Test | Result |
|---|---|
| Valid audit import | PASS |
| Missing manifest | PASS |
| Modified manifest | PASS |
| Modified label file | PASS |
| Invalid label | PASS |
| Duplicate label | PASS |
| Invalid human attribution | PASS |
| Invalid change history | PASS |
| Missing evidence | PASS |
| Repeated import | PASS |

Total tests: 10.

Passed: 10.

Failed: 0.

Errors: 0.

Observed execution time: 4.457 seconds.

The previous human annotation import tests also passed 8/8.

Actual AI audit import: PASS.

Imported pairs: 990.

Output checksum verification: PASS (3/3).

Original corpus modifications during import: 0.

## 13. Methodological Status

- Annotation method: AI-only second-pass review.
- Human-reviewed pairs: 0.
- Independent blind annotation: False.
- Methodology approval: PENDING.
- Ground truth finalized: False.
- Corpus frozen: False.
- Held-out evaluation: False.

The audited annotations are intended as an exploratory development reference.

The original annotation protocol remains unchanged. Adoption of AI-only annotations as final ground truth requires explicit methodological approval and documented protocol revision.

No new Critic predictions, PHP lint, Pint checks, or candidate execution were performed during the annotation audit.

Binary label coverage must not be interpreted as Critic detection accuracy.

The original review packet, private case mapping, AI draft, audit package, and imported results must be preserved separately.

## 14. Audit Checkpoint Conclusion

The second-pass AI audit and its import tooling have been implemented and verified.

The corpus remains unfrozen pending methodological approval and final annotation decisions.

## 15. Reference PHP Lint Verification

Added:

- tools/verify_reference_php_lint.py
- tools/test_reference_php_lint.py

All 45 controllers were checked using PHP lint in an isolated Docker environment.

The initial per-controller container approach was replaced with a single-container batch mechanism to reduce Docker startup overhead.

### Reference Environment

- PHP: 8.3.37
- Docker: 29.9.2
- Image: critic-pint:dev
- Image ID: sha256:3f608763fb4d4eb12e7b13bdfe43ab5b8fa9d64512ed323347ea8f704c5fdd80
- Command: php -n -l
- Network: disabled
- Candidate mount: read-only
- Candidate execution: no

### LV-S01 Results

| Label | Before | After |
|---|---:|---:|
| COMPLIANT | 0 | 44 |
| VIOLATED | 1 | 1 |
| UNDETERMINED | 44 | 0 |
| Total | 45 | 45 |

SYN-023 was confirmed to contain invalid PHP syntax.

- Controllers checked: 45/45
- Changed labels: 44
- Tool errors: 0
- Original corpus modifications: 0
- Automated tests: 10/10 PASS
- Test duration: 0.041 seconds

Evidence:

work/laravel-t3-review/reference-verification/php-lint-evidence.json

SHA256:

83ba4ff747eca031f674f74815127d8ad1bd84fc3a8f32a263ddefe575dc4c51

## 16. Reference Laravel Pint Verification

Added:

- tools/verify_reference_pint.py
- tools/test_reference_pint.py

Laravel Pint was executed using the same pinned image and configuration as the existing Laravel profile implementation.

### Reference Configuration

- Pint version: 1.32.3
- Preset: laravel
- Arguments: --test --no-config --preset=laravel --format=json -v --no-ansi
- Execution mode: single-container batch
- Candidate filenames: expected controller filenames
- Candidate modification: no
- Candidate execution: no

SYN-023 was excluded from style assessment because PHP lint confirmed invalid syntax.

### LV-G01 Results

| Label | Before | After |
|---|---:|---:|
| COMPLIANT | 0 | 25 |
| VIOLATED | 13 | 19 |
| UNDETERMINED | 32 | 1 |
| Total | 45 | 45 |

- Controllers checked: 44
- Invalid syntax exclusions: 1
- Changed labels: 31
- Tool errors: 0
- Automated tests: 12/12 PASS
- Test duration: 0.502 seconds

All 13 previously identified style violations were confirmed. Six additional violations were identified among previously undetermined labels.

### Pint Results by Origin

| Origin | COMPLIANT | VIOLATED | UNDETERMINED |
|---|---:|---:|---:|
| Synthetic | 20 | 4 | 1 |
| Edge case | 5 | 3 | 0 |
| Qwen | 0 | 12 | 0 |
| Total | 25 | 19 | 1 |

### Pint Fixer Occurrences

| Fixer | Occurrences |
|---|---:|
| ordered_imports | 17 |
| blank_line_before_statement | 9 |
| fully_qualified_strict_types | 6 |
| not_operator_with_successor_space | 6 |
| single_blank_line_at_eof | 4 |
| no_whitespace_in_blank_line | 2 |
| single_quote | 1 |
| concat_space | 1 |
| Total | 46 |

A controller may contain multiple Pint fixer findings. These findings are limited to the selected development corpus and must not be generalized to all Qwen-generated code.

Evidence:

work/laravel-t3-review/reference-verification/pint-evidence.json

SHA256:

52cb15db0c8b0e922b17f99995ddb3b7ab2d8a8247b16c1c90c74470632ae1ea

## 17. Unresolved Rule Interpretations

Three remaining annotation ambiguities were examined using the original controller source, specification, and documented research rules.

| Case | Rule | Current Label | Proposed Label |
|---|---|---|---|
| SYN-020 | LV-R01 | UNDETERMINED | COMPLIANT |
| SYN-024 | LV-R01 | UNDETERMINED | COMPLIANT |
| EDGE-005 | LV-V04 | UNDETERMINED | VIOLATED |

### SYN-020

The show method contains a correctly structured return statement after dd().

The proposed interpretation treats LV-R01 as a structural response rule, while LV-R02 addresses the prohibited debugging helper.

### SYN-024

The required index method is missing and is replaced by listing.

The proposed interpretation limits LV-R01 to response structure in existing action methods. Missing required methods remain violations of LV-S04 and LV-S07.

### EDGE-005

Validator::make constructs a validator, but getData() is used without executing validation.

The proposed interpretation requires LV-V04 to positively delegate validation failures to the framework rather than merely avoid manual failure handling.

All three interpretations remain pending approval and have not been applied.

Twenty additional labels associated with SYN-023 remain UNDETERMINED because of invalid PHP syntax.

No research rule definitions were modified.

## 18. Reference Annotation Reconciliation

Added:

- tools/reconcile_reference_annotations.py
- tools/test_reference_reconciliation.py

The reconciliation combines the AI-audited annotations with the PHP lint and Laravel Pint reference evidence.

The original annotations, review packet, private case mapping, protocol, and corpus are preserved.

### Reconciliation Summary

- Controllers: 45
- Rules: 22
- Annotation pairs: 990
- Reference evidence records: 90
- Successfully verified reference pairs: 89
- Reference exclusions: 1
- PHP lint label changes: 44
- Pint label changes: 31
- Total changed labels: 75
- Unchanged labels: 915
- Pending interpretations: 3
- Applied interpretations: 0

### Reconciled Distribution

| Label | AI Audit | Reconciled |
|---|---:|---:|
| COMPLIANT | 777 | 846 |
| VIOLATED | 62 | 68 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 98 | 23 |
| Total | 990 | 990 |

### Distribution by Origin

| Origin | COMPLIANT | VIOLATED | NOT_APPLICABLE | UNDETERMINED |
|---|---:|---:|---:|---:|
| Synthetic | 475 | 28 | 25 | 22 |
| Edge case | 156 | 11 | 8 | 1 |
| Qwen | 215 | 29 | 20 | 0 |
| Total | 846 | 68 | 53 | 23 |

### Annotation Coverage

- Binary labels: 914
- Total annotation pairs: 990
- Applicable annotation pairs: 937
- Overall binary coverage: 92.32%
- Applicable binary coverage: 97.55%

Coverage represents the availability of binary reference labels, not Critic Agent detection accuracy.

### Reconciliation Outputs

Directory:

work/laravel-t3-review/reference-verification/reconciled-ai-reference/

| File | SHA256 |
|---|---|
| reconciled-labels.json | 002f3dc4207a824c6025110f64066b0870cf7773f1e806f976047881681c83ab |
| label-changes.json | 7cecc0717993ca573ecdc566c4a39ceafdd3791873374c36776eb6b31afa29de |
| pending-interpretations.json | fbd67b71af8c0e761b9bf3afec027c0db173abd73df1a247c23c748120a62043 |
| unresolved-labels.json | 8a351421211c9fd02eb7e19598ae31a1be79c68017ed1e651da689b5abfa2730 |
| reconciliation-manifest.json | 60d29bba6e377e97da861077a113a147bb30b7aa53312136f58e1f39f4fc155d |

All five payload checksums were verified successfully.

The original audit annotations are retained within each reconciled annotation record.

## 19. Reconciliation Testing

| Test | Result |
|---|---|
| Actual output checksums | PASS |
| Complete annotation matrix | PASS |
| Reconciliation reproducibility | PASS |
| Label change history | PASS |
| Label distribution | PASS |
| Pending interpretation protection | PASS |
| Unresolved label integrity | PASS |
| Invalid annotation matrix rejection | PASS |
| Invalid reference metadata rejection | PASS |
| Invalid reference results rejection | PASS |
| Reference checksum mismatch rejection | PASS |
| Methodology and overwrite protection | PASS |

- Tests executed: 12
- Tests passed: 12
- Test duration: 0.584 seconds

Negative tests used in-memory copies and mocking without modifying the original research evidence.

### Accumulated T3 Tooling Tests

| Test Suite | Passed | Total |
|---|---:|---:|
| Human annotation importer | 8 | 8 |
| AI annotation importer | 10 | 10 |
| PHP lint verifier | 10 | 10 |
| Laravel Pint verifier | 12 | 12 |
| Reference reconciliation | 12 | 12 |
| Total | 52 | 52 |

These results represent separate T3 tooling test executions, including evidence regression tests. They do not represent a full repository regression run.

Evidence regression tests require the original local research artifacts and pinned checksums.

## 20. Methodological Status and Limitations

Current status: RECONCILED_EXPLORATORY_ONLY

- Human-reviewed pairs: 0
- Human review attested: false
- Independent blind annotation: false
- Independent accuracy evidence: false
- Methodology approval: PENDING
- Rule interpretation approval: PENDING
- Ground truth finalized: false
- Corpus frozen: false
- Held-out corpus: false
- Critic predictions used for reconciliation: false

Prior exposure to mutation designs and T1 development results prevents an independent blind annotation claim.

PHP lint and Pint are reference-tool checks. Agreement with Critic components using the same tools must be reported as tool agreement rather than independent detection accuracy.

The three proposed rule interpretations require documented approval before application.

The existing protocol requires actual human review for final ground truth. An AI-only alternative requires an explicitly approved methodological revision.

The corpus remains unfrozen and is restricted to exploratory development use.

No new Critic Agent predictions or dynamic candidate execution were performed during reference reconciliation.

The local research artifacts remain outside Git and require separate backup. Committing the tooling and documenting checksums does not back up the evidence files.

## T3.3 — Approved Rubric Interpretation Reconciliation

### Status

COMPLETED_EXPLORATORY_ONLY

### Objective

Apply three approved rule interpretations from the frozen Laravel v4 human evaluation rubric to the existing reconciled development annotations without modifying historical corpus files, annotations, or reference evidence.

### Implementation

New tooling:

- `tools/apply_approved_interpretations.py`
- `tools/test_approved_interpretations.py`

The implementation validates frozen rubric fingerprints, verifies historical evidence checksums, checks annotation matrix completeness, applies approved interpretations, preserves source annotations, records label changes, and prevents output overwrite.

### Approved Rubric

- Profile: `laravel-12-v4`
- Meeting date: 2026-12-07
- Freeze commit: `ec64f0c`
- Rubric SHA-256: `df9d17b92457ac65fc2605a3501279e3d4c395f52f3794d8f1b22d341ece42a1`
- Decision record SHA-256: `cd00fae7625a59ea24f835a8d15a1fe043dd3032c40cea3ba3b16677f9a03613`

### Applied Decisions

| Case ID | Rule ID | Previous label | Updated label | Decision |
| --- | --- | --- | --- | --- |
| SYN-020 | LV-R01 | UNDETERMINED | COMPLIANT | DEC-T2-005 / K-2 |
| SYN-024 | LV-R01 | UNDETERMINED | COMPLIANT | DEC-T2-006 / K-3 |
| EDGE-005 | LV-V04 | UNDETERMINED | COMPLIANT | DEC-T2-009 / K-4 / T3.2 |

The ineffective validation defect in EDGE-005 remains attributed to LV-V01. The same defect is not counted again under LV-V04.

### Annotation Results

| Label | Previous | Updated |
| --- | ---: | ---: |
| COMPLIANT | 846 | 849 |
| VIOLATED | 68 | 68 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 23 | 20 |
| Total | 990 | 990 |

- Controllers: 45
- Rules: 22
- Applied interpretations: 3/3
- Changed labels: 3
- Unchanged labels: 987
- Binary labels: 917/990 (92.63%)
- Applicable binary coverage: 917/937 (97.87%)
- Remaining undetermined labels: 20
- All remaining undetermined labels belong to SYN-023, which contains invalid PHP syntax.

### Testing Results

| Test module | Passed | Failed |
| --- | ---: | ---: |
| AI annotation importer | 10 | 0 |
| Human annotation importer | 8 | 0 |
| Approved interpretations | 13 | 0 |
| PHP lint verifier | 10 | 0 |
| Laravel Pint verifier | 12 | 0 |
| Reference reconciliation | 12 | 0 |
| Total | 65 | 0 |

- New test suite: 13/13 PASS, 3.066 seconds.
- Complete T3 regression suite: 65/65 PASS, 5.423 seconds.
- Historical evidence integrity: PASS.
- Output checksum verification: 4/4 PASS.
- Overwrite protection: PASS.
- Input preservation: PASS.
- False human-review attribution rejection: PASS.

### Output Artifacts

Output directory:

`work/laravel-t3-review/reference-verification/approved-interpretations-v4/`

| Artifact | SHA-256 |
| --- | --- |
| updated-labels.json | `c0557baa051585447793e2181191f9bfdacd31619abcf9f71380193af97aaccd` |
| applied-decisions.json | `2ffde7799573b36f8ce848cc925cf2df952dcf1c43fb47019a286bc882798c99` |
| unresolved-labels.json | `7810b559627433aedf0d2fb9cb673ef15608955b93921406531494ff2d69be90` |
| interpretation-manifest.json | `cbec8e0466cf0effe7ebda86e88b230cbeddf0754c83140e6ecf0283ab00da07` |

All four artifact fingerprints were independently verified against the generated `SHA256SUMS.json` using PowerShell Get-FileHash.

### Methodological Limitations

- The approved interpretation stage only applies three specific rule decisions.
- The remaining labels have not undergone a comprehensive reassessment against the frozen v4 rubric.
- Human-reviewed annotation pairs: 0/990.
- Independent blind annotation: NO.
- Independent detection accuracy evidence: NO.
- Critic predictions used for annotation: NO.
- Final ground truth established: NO.
- Corpus frozen: NO.
- Held-out corpus: NO.
- Full v4 detector implementation: pending.
- Final evaluation aggregation policy (P-11): pending.
- Six historical fingerprint-related failures outside the T3 tooling suite remain unresolved.
- Output artifacts stored outside Git require separate backup.

Binary label coverage describes annotation availability, not Critic Agent detection accuracy. The results must be treated as formative development evidence.

### Next Stage

T3.4 — Independent human review.

Prepare a review process bound to the frozen Laravel v4 rubric, preserve reviewer independence, record prior exposure, collect separate annotations, and reconcile disagreements before finalizing ground truth. Historical AI annotations and approved interpretation outputs must not be disclosed to independent reviewers before their initial annotations are locked.