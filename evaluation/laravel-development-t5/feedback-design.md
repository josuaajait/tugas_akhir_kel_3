
# Experimental Feedback Mechanism Design

## 1. Background

The Critic Agent evaluates generated Laravel CRUD API
controllers and provides observed findings to Qwen2.5-7B-Instruct
during the revision process.

The historical mechanism uses a maximum of five individual
findings per feedback event.

Although this approach limits prompt growth, it may omit
additional findings relevant to controller correction.

The T5 mechanism investigates whether grouped feedback can
improve finding representation while controlling feedback size.

## 2. Historical Feedback Mechanism

The historical process consists of:

    Candidate controller
        |
        v
    Evaluation
        |
        v
    Combined findings
        |
        v
    Select first five findings
        |
        v
    Feedback JSON
        |
        v
    Revision prompt

The existing production implementation remains unchanged.

Historical findings contain:

- id
- source
- check
- location
- explanation
- evidence
- documentation

The historical finding order prioritizes structural findings,
dynamic test failures, Laravel token rules, and Pint findings.

## 3. Experimental Architecture

    Raw findings
        |
        v
    Normalization
        |
        v
    Feedback grouping
        |
        v
    Priority selection
        |
        v
    Feedback budgeting
        |
        v
    Adapter validation
        |
        +---- Invalid ----> Baseline fallback
        |                          |
        |                    Validation
        |                          |
        |                    Invalid: BLOCKED
        |                          |
        v                          v
    Valid grouped feedback or valid fallback
        |
        v
    Experimental revision prompt

The experimental mechanism is implemented separately from
the production Critic Agent.

## 4. Finding Normalization

Normalization converts observed findings into a consistent
internal representation.

The normalized representation preserves:

- Original finding ID.
- Finding source.
- Rule or check identifier.
- Location.
- Explanation.
- Evidence.
- Documentation.

A derived category is added for grouping and priority selection.

Categories:

- format
- syntax
- structure
- dynamic
- laravel
- pint
- other

Invalid input and duplicate finding identifiers are rejected.

Additional fields outside the normalized schema are not
included in the experimental representation.

Lossless reconstruction refers to the normalized finding
schema rather than arbitrary original metadata.

## 5. Feedback Grouping

### 5.1 Individual Findings

Format, syntax, structural, and findings that cannot be grouped
under the supported rules remain individually represented.

### 5.2 Parameterized Dynamic Findings

Dynamic findings may be grouped when the following conditions
are equivalent:

- Finding source and check.
- Affected method.
- Parameterized test identity.
- Shared evidence body.

Dataset-specific evidence remains separately identifiable.

Identical assertion evidence does not establish that the
underlying failures have the same root cause.

### 5.3 Laravel Rule Findings

Laravel findings may be grouped when the following fields match:

- Rule identifier.
- Explanation.
- Documentation.

Individual locations and evidence references remain preserved.

### 5.4 Pint Findings

Pint findings may share a group when their controller identity,
formatting diff, and documentation match the grouping criteria.

Individual fixer locations remain represented.

### 5.5 Shared Evidence Representation

Each group maintains:

- Group identifier.
- Category.
- Finding source.
- Check identifier.
- Instruction mapping.
- Evidence mapping.
- Documentation mapping.
- Member list.

Each member retains its original finding identifier and location.

Members reference shared content through:

- instruction_id
- evidence_ids
- documentation_id

This representation reduces repeated text while retaining
traceability.

## 6. Priority Selection

The experimental category priority is:

| Priority | Category |
|----------|----------|
| 0 | Format |
| 1 | Syntax |
| 2 | Structure |
| 3 | Dynamic |
| 4 | Laravel |
| 5 | Pint |
| 6 | Other |

Format, syntax, structure, and dynamic findings are considered
critical for the experimental adapter policy.

After critical groups are prioritized, the mechanism attempts
to represent the remaining categories before considering
additional groups.

Selection is deterministic.

This is an experimental engineering policy, not a universal
definition of Laravel rule severity.

## 7. Feedback Budget

The budget mechanism supports:

- Maximum number of feedback groups.
- Maximum serialized feedback bytes.
- Combined group and byte constraints.
- Unlimited grouped feedback.

Feedback size is calculated using UTF-8 encoding of JSON
serialized with:

    json.dumps(
        payload,
        ensure_ascii=False,
        indent=2
    )

The serialization matches the historical revision prompt
feedback representation.

Groups are selected atomically.

If a group exceeds the remaining budget, the entire group
is omitted and its finding IDs are recorded.

Omission reasons:

- BYTE_BUDGET
- GROUP_LIMIT

The mechanism uses deterministic greedy selection rather
than global optimization.

The byte budget applies to the feedback payload and does
not include the complete prompt or generated response.

## 8. Feedback Adapter

The adapter performs additional validation before constructing
a revision prompt.

A feedback payload is accepted when:

- At least one finding is represented.
- No required critical finding is omitted.
- The feedback byte budget is satisfied.
- The feedback unit limit is satisfied.
- Finding identifiers are valid and unique.

Adapter statuses:

| Status | Description |
|--------|-------------|
| READY_FOR_PROMPT | Valid feedback is available |
| SKIPPED | Revision is not required |
| BLOCKED | No acceptable feedback is available |

READY_FOR_PROMPT refers to adapter validation only.

It does not establish that the complete prompt fits the model
context window.

## 9. Baseline Fallback

Fallback is attempted when grouped feedback:

- Contains no included findings.
- Omits critical findings.
- Exceeds the applicable constraints.

The fallback uses the historical individual-finding format.

It attempts the historical maximum limit of five findings,
reducing the limit when necessary to satisfy the constraints.

A fallback is accepted only if all adapter requirements pass.

If no fallback can satisfy the constraints, the adapter
returns BLOCKED without constructing a revision prompt.

Fallback is a recovery mechanism and does not guarantee
maximum finding coverage.

## 10. Revision Lifecycle

The historical maximum of three revisions remains unchanged.

The experimental adapter skips feedback construction when:

- The evaluation status is terminal.
- The maximum revision count has been reached.

The orchestrator remains responsible for handling identical
candidate detection, evaluation execution, and overall
revision lifecycle management.

Production orchestration has not been changed by T5.

## 11. Experimental Revision Prompt

Grouped prompts preserve the historical specification and
previous candidate output.

A grouped-feedback guidance section explains how to:

- Read every included group member.
- Resolve instruction references.
- Resolve shared evidence fragments.
- Resolve documentation references.
- Identify the affected code location.
- Preserve existing correct behavior.

The prompt instructs the model to return the complete
controller rather than a patch.

Omitted findings are not treated as resolved.

Baseline fallback uses the original historical prompt format
without grouped-feedback guidance.

## 12. Audit Separation

The experimental mechanism separates model-facing feedback
from research audit metadata.

Audit metadata includes:

- Included finding IDs.
- Omitted finding IDs.
- Selected group IDs.
- Omission reasons.
- Critical finding coverage.
- Category coverage.
- Serialized feedback size.
- Fallback attempts.
- Budget compliance.
- Prompt fingerprint.

Audit metadata is not appended to the model-facing prompt.

## 13. Experimental Configurations

| ID | Strategy | Limit |
|----|----------|-------|
| B01 | Historical baseline | 5 findings |
| B02 | Baseline | 10 findings |
| B03 | Baseline | 15 findings |
| B04 | Baseline | 20 findings |
| B05 | Baseline unlimited | All findings |
| G01 | Grouped feedback | 5 groups |
| G02 | Grouped budget | 4096 bytes |
| G03 | Grouped budget | 6144 bytes |
| G04 | Grouped budget | 8192 bytes |
| G05 | Baseline-equivalent budget | Per-event B01 bytes |
| G06 | Grouped unlimited | All groups |

The G strategies use the experimental adapter, including
fallback when necessary.

B01 represents the historical feedback delivered during T1.

B02 through B05 and G01 through G06 are offline
counterfactual configurations.

## 14. Historical Compatibility

Experimental modules remain outside critic_agent.

The historical engine manifest calculates SHA-256 fingerprints
from Python files directly under critic_agent.

Windows CRLF differences were identified in 106 protected
working-tree files.

The files were backed up and restored using the exact
baseline Git blob contents.

After restoration:

- 114/114 protected files were byte-identical.
- 45/45 engine source files matched the baseline.
- The engine manifest fingerprint matched the baseline.
- All 53 T5 regression tests passed.

Historical commits, evidence, and recorded fingerprints
were not rewritten.

## 15. Integration Requirements

Before production integration:

- Complete and coordinate T4 harness development.
- Agree on the final experimental strategy.
- Verify model tokenization and context capacity.
- Define input and output token constraints.
- Establish controlled model-level evaluation.
- Evaluate actual revision outcomes.
- Perform combined repository regression.
- Version and fingerprint the integrated implementation.

These requirements remain pending at the offline T5
development checkpoint.