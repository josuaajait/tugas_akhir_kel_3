
# T5 — Offline Experimental Results

## 1. Experiment Scope

The experiment evaluates alternative feedback representations
using historical Laravel controller development evidence.

Dataset:

- Four CRUD resources.
- Ten eligible feedback events.
- 108 finding occurrences.
- 14 dynamic finding occurrences.
- Eleven feedback configurations.
- 110 strategy-event prompt records.

The historical B01 prompts were verified against the
original run artifacts.

All alternative configurations were evaluated offline.

No new candidate generation or model inference was performed.

## 2. Historical Feedback Limit

The historical mechanism included 41 of 108 eligible findings.

| Metric | Result |
|--------|-------:|
| Eligible findings | 108 |
| Included findings | 41 |
| Omitted findings | 67 |
| Finding coverage | 37.96% |
| Dynamic findings included | 14/14 |
| Mean feedback bytes | 2584.9 |
| Maximum feedback bytes | 4041 |
| Mean complete prompt bytes | 6790.3 |
| Maximum complete prompt bytes | 8712 |

Seven of the ten feedback events exceeded the original
five-finding limit.

All 67 omitted findings belonged to Laravel rule or
Pint-related findings rather than dynamic test failures.

Historical prompt reconstruction verified all ten revision
prompt fingerprints.

The original run metadata recorded successful model transport
for those ten revisions.

This does not independently establish model comprehension
of the feedback.

## 3. Grouping Results

| Metric | Result |
|--------|-------:|
| Original finding occurrences | 108 |
| Feedback groups | 31 |
| Represented findings | 108 |
| Lost normalized findings | 0 |
| Group count reduction | 71.30% |
| Original evidence bytes | 36668 |
| Grouped evidence bytes | 13063 |
| Evidence bytes saved | 23605 |
| Evidence size reduction | 64.37% |

Grouping preserved all normalized finding information
during reconstruction tests.

The evidence size reduction measures shared evidence content,
not the size reduction of the complete model prompt.

## 4. Baseline Comparison

| Strategy | Included | Omitted | Coverage | Mean Feedback Bytes | Mean Prompt Bytes |
|----------|---------:|--------:|---------:|--------------------:|------------------:|
| B01 | 41 | 67 | 37.96% | 2584.9 | 6790.3 |
| B02 | 72 | 36 | 66.67% | 4453.5 | 8658.9 |
| B03 | 95 | 13 | 87.96% | 6844.0 | 11049.4 |
| B04 | 105 | 3 | 97.22% | 8071.2 | 12276.6 |
| B05 | 108 | 0 | 100.00% | 8587.3 | 12792.7 |

Increasing the individual-finding limit increases feedback
coverage but also increases serialized feedback size.

## 5. Experimental Strategy Comparison

The following results include the adapter and fallback
mechanism.

| Strategy | Included | Omitted | Coverage | Mean Feedback Bytes | Mean Prompt Bytes |
|----------|---------:|--------:|---------:|--------------------:|------------------:|
| G01 | 102 | 6 | 94.44% | 6402.2 | 11333.6 |
| G02 | 51 | 57 | 47.22% | 3079.9 | 8011.3 |
| G03 | 73 | 35 | 67.59% | 4445.8 | 9377.2 |
| G04 | 80 | 28 | 74.07% | 5371.8 | 10303.2 |
| G05 | 31 | 77 | 28.70% | 2214.5 | 6928.1 |
| G06 | 108 | 0 | 100.00% | 6623.1 | 11554.5 |

All eleven configurations represented all 14 historical
dynamic finding occurrences.

This result applies to the observed T1 development events
and does not guarantee dynamic finding coverage under
arbitrary future byte budgets.

## 6. Full Prompt Size

| Strategy | Mean Bytes | Maximum Bytes | Growth vs B01 |
|----------|-----------:|--------------:|--------------:|
| B01 | 6790.3 | 8712 | 0.00% |
| G01 | 11333.6 | 16447 | 66.91% |
| G02 | 8011.3 | 9186 | 17.98% |
| G03 | 9377.2 | 11291 | 38.10% |
| G04 | 10303.2 | 12762 | 51.73% |
| G05 | 6928.1 | 9186 | 2.03% |
| G06 | 11554.5 | 18656 | 70.16% |

The complete grouped prompt includes additional instructions
for interpreting the grouped representation.

A smaller feedback payload does not necessarily produce
a smaller complete prompt.

## 7. Equal-Coverage Comparison

B05 and G06 both represent all 108 finding occurrences.

| Metric | B05 | G06 |
|--------|----:|----:|
| Included findings | 108 | 108 |
| Coverage | 100% | 100% |
| Mean feedback bytes | 8587.3 | 6623.1 |
| Mean complete prompt bytes | 12792.7 | 11554.5 |

At equal finding coverage, G06 achieved:

- Mean feedback size reduction of approximately 22.87%.
- Mean complete prompt size reduction of approximately 9.68%.

This demonstrates improved byte efficiency for complete
finding representation on the historical development dataset.

It does not establish improved token efficiency, inference
latency, or controller correction accuracy.

## 8. Baseline-Equivalent Budget

G05 uses the historical B01 feedback byte size as the
maximum budget for each corresponding event.

Before fallback:

- Included findings: 25/108.
- Finding coverage: 23.15%.
- Empty failed feedback events: 3.

After fallback:

- Included findings: 31/108.
- Finding coverage: 28.70%.
- Empty failed feedback events: 0.

Recovered events:

- books, iteration 1.
- books, iteration 2.
- notes, iteration 2.

All three fallback prompts matched their historical
counterparts exactly.

G05 remained below the historical B01 coverage of 37.96%.

The grouped representation introduces structural overhead,
and atomic grouping can make individual groups too large
for small budgets.

Therefore, grouping is not uniformly superior to individual
feedback selection.

## 9. Automated Testing

The experimental tooling was tested before and after
baseline byte restoration.

Final recorded post-restoration results:

| Test Suite | Passed | Total | Duration (s) |
|------------|-------:|------:|-------------:|
| Normalization and grouping | 15 | 15 | 0.046 |
| Feedback budget | 13 | 13 | 0.076 |
| Feedback adapter | 13 | 13 | 0.072 |
| Revision prompt | 12 | 12 | 0.121 |
| Total | 53 | 53 | 0.315 |

The duration represents the sum of the reported durations
of the four individual test suites.

These results were recorded from operator-supplied terminal
output.

The archive generator and evidence verifier did not
independently rerun those tests.

The 53 tests cover T5 experimental tooling rather than
the entire repository.

## 10. Historical Compatibility

Baseline commit:

    94a439e5bffd256f838ed575fd027c30edf8473f

Baseline and verified current engine fingerprint:

    6d59c79f918a369dfcacbfddacb5f1d5dc975c46ec1b134daf57e69e9e12926d

| Protected Area | Verified Files |
|----------------|---------------:|
| critic_agent | 46/46 |
| harness | 33/33 |
| tests | 35/35 |
| Total | 114/114 |

The engine manifest covered 45 Python source files.

A byte-level diagnosis found 106 Windows line-ending
differences and zero program content differences after
newline normalization.

After restoring the exact baseline bytes, the production
engine fingerprint matched the baseline.

No protected source changes remained in the Git diff.

Historical final-v1/v2 package validity was not evaluated.

## 11. Evidence Archive

The evidence archive contains:

- Eight evidence files.
- Seven verified SHA-256 payload checksums.
- Fifty baseline strategy-event records.
- Sixty grouped strategy-event records.
- 110 prompt records.
- Twelve verified experimental tool sources.
- 105 verified historical source artifacts.

Prompt record classification:

- Ten historical B01 prompts.
- Forty counterfactual baseline prompts.
- Fifty-seven grouped mechanism prompts.
- Three historical fallback prompts.

These are prompt records, not new model calls or necessarily
110 unique prompt strings.

The evidence verifier confirmed manifest integrity,
finding accounting, strategy metrics, budget compliance,
cross-file consistency, and source fingerprints.

## 12. Interpretation

The offline experiment supports the following observations:

- The historical five-finding limit omits a substantial
  proportion of eligible findings.
- Repeated evidence can be grouped without losing normalized
  finding information.
- Grouping can reduce serialized feedback size when finding
  coverage is held constant.
- Small byte budgets may reduce the usefulness of grouped
  representations.
- Fallback can recover empty grouped feedback under the
  historical per-event budget.
- Deterministic selection and traceability can be maintained.

These findings concern feedback representation and prompt
construction rather than the effectiveness of model correction.

## 13. Candidate Strategies for Further Evaluation

G06 is a primary candidate because it achieved complete
finding coverage with lower mean prompt bytes than B05.

G03 is a useful bounded-budget candidate because it provides
67.59% finding coverage with a feedback budget of 6144 bytes.

B01 should remain the historical control.

B05 is useful as a full-coverage individual-feedback control,
allowing the effect of grouping to be examined at equal
finding coverage.

G05 is not preferred in its current form because its
coverage remained below B01 despite fallback recovery.

These are candidate recommendations, not a final strategy
selection or an approved evaluation protocol.

## 14. Limitations

- Only ten historical feedback events were examined.
- The findings are development observations.
- No held-out evaluation was performed.
- Byte counts do not establish token counts.
- Model context capacity was not verified.
- No new Qwen revisions were generated.
- Controller correctness improvement was not evaluated.
- Runtime and inference latency were not measured.
- Full repository regression was not completed.
- T4 integration remains pending.

## 15. Conclusion

The T5 offline development checkpoint demonstrates that
feedback grouping, budgeting, priority selection, and
fallback can be implemented with deterministic finding
representation and verifiable historical compatibility.

The strongest equal-coverage comparison is G06 against B05,
where grouped feedback reduced the mean complete prompt size
by approximately 9.68% while representing all 108 findings.

Further controlled model-level experiments are required to
determine whether the experimental mechanism improves
self-debugging outcomes.

Production integration and final strategy selection remain
pending team coordination and completion of the required
evaluation stages.