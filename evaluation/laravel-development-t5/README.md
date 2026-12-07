
# T5 — Feedback Mechanism Development

## Overview

T5 investigates improvements to the feedback mechanism used by
the Critic Agent to revise Laravel CRUD API controllers generated
by Qwen2.5-7B-Instruct.

The historical feedback mechanism selects the first five findings
from each failed evaluation. This limitation may omit relevant
findings that could be useful during subsequent revisions.

T5 introduces an experimental feedback mechanism based on:

- Finding normalization.
- Evidence-preserving feedback grouping.
- Priority-based feedback selection.
- Feedback byte budgeting.
- Category representation.
- Baseline fallback.
- Experimental revision prompt construction.
- Deterministic evidence archiving.

## Development Status

Status: Experimental development checkpoint.

- Offline implementation: completed.
- T5 regression testing: 53/53 passed.
- Offline evidence archiving: completed.
- Evidence verification: completed.
- Production integration: pending.
- Final feedback strategy selection: pending.
- Model-level revision effectiveness evaluation: pending.

The experimental implementation does not replace the existing
production feedback mechanism.

## Historical Baseline

Branch:

    johannes-t5-feedback

Baseline commit:

    94a439e5bffd256f838ed575fd027c30edf8473f

Baseline engine SHA-256:

    6d59c79f918a369dfcacbfddacb5f1d5dc975c46ec1b134daf57e69e9e12926d

The experimental tools are intentionally located outside the
critic_agent directory to preserve the production engine
fingerprint.

The baseline verification covers:

- 46 files under critic_agent.
- 33 files under harness.
- 35 files under tests.
- 45 Python files included in the engine manifest.

All 114 protected files were verified as byte-identical to
the baseline commit.

## Research Questions

- How many findings are omitted by the historical feedback limit?
- Can repeated evidence be represented without losing findings?
- How does feedback grouping affect serialized feedback size?
- How do different selection strategies affect finding coverage?
- Can feedback remain actionable within a configurable byte budget?
- Can the experimental mechanism preserve historical compatibility?

## Data Sources

The offline experiment uses historical T1 development evidence
and original run artifacts.

Resources:

- Products.
- Books.
- Inventory Items.
- Notes.

Evaluation scope:

- 12 evaluated attempts.
- 2 reused attempts excluded.
- 3 terminal findings excluded.
- 10 eligible feedback events.
- 108 eligible finding occurrences.
- 14 dynamic finding occurrences.

Finding occurrences are counted per feedback event and are not
necessarily unique defects across different iterations.

The historical dataset is development evidence, not a held-out
evaluation dataset.

## Directory Structure

    laravel-development-t5/
    |-- README.md
    |-- feedback-design.md
    |-- results-summary.md
    |-- evidence/
    |   |-- baseline-comparison.json
    |   |-- compatibility-report.json
    |   |-- grouping-summary.json
    |   |-- prompt-comparison.json
    |   |-- regression-results.json
    |   |-- strategy-comparison.csv
    |   |-- strategy-comparison.json
    |   `-- SHA256SUMS.json
    `-- tools/
        |-- audit_feedback_baseline.py
        |-- verify_feedback_delivery.py
        |-- feedback_v2.py
        |-- feedback_budget.py
        |-- feedback_adapter.py
        |-- revision_prompt_v2.py
        |-- verify_historical_compatibility.py
        |-- diagnose_source_bytes.py
        |-- restore_baseline_bytes.py
        |-- archive_t5_evidence.py
        |-- verify_t5_evidence.py
        |-- test_feedback_v2.py
        |-- test_feedback_budget.py
        |-- test_feedback_adapter.py
        `-- test_revision_prompt_v2.py

## Requirements

- Python environment compatible with the repository.
- Git.
- Original T1 development evidence.
- Original historical run artifacts under runs/.
- Byte-identical protected production sources for the
  recorded baseline.

The offline T5 tools do not require new Qwen inference,
Docker execution, or candidate controller execution.

## Execution Order

Run the following scripts individually using the Python
interpreter configured for the repository.

### Historical Audit

- audit_feedback_baseline.py
- verify_feedback_delivery.py

### Experimental Mechanism

- feedback_v2.py
- feedback_budget.py
- feedback_adapter.py
- revision_prompt_v2.py

### Automated Tests

- test_feedback_v2.py
- test_feedback_budget.py
- test_feedback_adapter.py
- test_revision_prompt_v2.py

### Compatibility and Evidence

- verify_historical_compatibility.py
- archive_t5_evidence.py
- verify_t5_evidence.py

The archiver requires the original baseline HEAD, the
expected development branch, and an empty staging area.

Archive reproduction should therefore use the original
development state or an equivalent controlled workspace.

The evidence verifier can be used after committing the
checkpoint, provided all required historical artifacts and
fingerprinted source files remain available and unchanged.

## Maintenance Utilities

The following scripts were created to diagnose and resolve
Windows line-ending differences:

- diagnose_source_bytes.py
- restore_baseline_bytes.py

The restoration utility must remain in dry-run mode by
default:

    APPLY = False

Restoration must not be performed without inspecting the
diagnosis and preserving the original files.

These utilities are maintenance tools rather than components
of the experimental feedback mechanism.

## Evidence Verification

The evidence archive contains eight files, including a
SHA-256 manifest covering seven evidence payload files.

The separate evidence verifier checks:

- Manifest integrity.
- Evidence inventory.
- Finding accounting.
- Strategy metrics.
- Dynamic finding coverage.
- Feedback budget compliance.
- Cross-file prompt consistency.
- CSV and JSON consistency.
- Recorded regression consistency.
- Engine fingerprint.
- Historical and experimental source fingerprints.

The verifier checks 12 fingerprinted tool sources and
105 historical source artifacts.

The verifier does not independently execute the regression
tests or regenerate historical prompts.

## Summary of Results

- Historical feedback coverage: 41/108 findings (37.96%).
- Grouped representation: 108 findings in 31 groups.
- Finding loss during grouping: zero.
- Shared evidence size reduction: 64.37%.
- Evaluated feedback strategies: 11.
- Strategy-event records: 110.
- Historical fallback recoveries: 3/3.
- T5 regression tests: 53/53 passed.

See results-summary.md for the complete comparison.

## Research Limitations

- Byte measurements are not token measurements.
- Finding coverage does not measure correction accuracy.
- Grouping does not establish shared defect root causes.
- No new model inference was performed.
- Revision effectiveness has not been established.
- Full repository regression was not performed in T5.
- Historical final-v1/v2 package verification was not performed.
- Original run artifacts are required for complete reproduction.
- Final strategy selection requires further evaluation.

## Integration Plan

Production integration remains pending until T4 is completed,
the feedback strategy is agreed upon, token constraints are
verified, and the combined system passes regression testing.

Historical artifacts and fingerprints must remain unchanged.
