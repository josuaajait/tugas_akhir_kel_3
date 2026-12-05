
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess
import tempfile

from validate_annotations import (
    ROOT,
    WORK,
    require,
    sha256,
    load_json,
    validate_sources
)

from verify_reference_php_lint import classify_lint

from verify_reference_pint import (
    IMPORTED,
    OUTPUT,
    PACKET,
    LINT_EVIDENCE,
    PINT_EVIDENCE,
    EXPECTED_IMAGE_ID,
    EXPECTED_LINT_SHA256,
    EXPECTED_PINT_VERSION,
    PINT_ARGUMENTS,
    classify_pint,
    load_reference_inputs,
    get_expected_filenames
)


DESTINATION = OUTPUT / "reconciled-ai-reference"

ANNOTATIONS = IMPORTED / "ai-audited-labels.json"

EXPECTED_PINT_SHA256 = (
    "52cb15db0c8b0e922b17f99995ddb3b7a"
    "b2d8a8247b16c1c90c74470632ae1ea"
)

LABELS = (
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "UNDETERMINED"
)

RULE_IDS = {
    "LV-S01", "LV-S02", "LV-S03", "LV-S04",
    "LV-S05", "LV-S06", "LV-S07",
    "LV-G01", "LV-G05",
    "LV-V01", "LV-V02", "LV-V03",
    "LV-V04", "LV-V05",
    "LV-I01", "LV-I02",
    "LV-E01", "LV-E02", "LV-E03",
    "LV-R01", "LV-R02", "LV-R03"
}

EXPECTED_INITIAL_COUNTS = {
    "COMPLIANT": 777,
    "VIOLATED": 62,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 98
}

EXPECTED_RECONCILED_COUNTS = {
    "COMPLIANT": 846,
    "VIOLATED": 68,
    "NOT_APPLICABLE": 53,
    "UNDETERMINED": 23
}

PENDING_INTERPRETATIONS = {
    ("SYN-020", "LV-R01"): {
        "proposed_label": "COMPLIANT",
        "reason": (
            "LV-R01 is interpreted as a structural "
            "response rule. The required return is "
            "present and uses response()->json(). "
            "The preceding dd() is addressed by LV-R02. "
            "Return reachability requires explicit "
            "methodological clarification."
        )
    },
    ("SYN-024", "LV-R01"): {
        "proposed_label": "COMPLIANT",
        "reason": (
            "The existing action methods use the "
            "required response format. The missing "
            "index action is addressed by LV-S04 "
            "and LV-S07. The scope of LV-R01 "
            "requires explicit clarification."
        )
    },
    ("EDGE-005", "LV-V04"): {
        "proposed_label": "VIOLATED",
        "reason": (
            "Validator::make creates a validator, "
            "but getData() is used without executing "
            "validation. Automatic ValidationException "
            "handling cannot operate for the store "
            "action. The positive obligation of "
            "LV-V04 requires explicit clarification."
        )
    }
}


def distribution(rows):

    counts = Counter(
        row["label"]
        for row in rows
    )

    return {
        label: counts[label]
        for label in LABELS
    }


def write_json(path, data):

    with path.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

        file.write("\n")


def get_source_hashes():

    paths = [
        ROOT / "corpus.json",
        ROOT / "protocol.md",
        PACKET,
        WORK / "private-case-map.json",
        ANNOTATIONS,
        IMPORTED / "import-manifest.json",
        IMPORTED / "unresolved-labels.json",
        IMPORTED / "SHA256SUMS.json",
        LINT_EVIDENCE,
        PINT_EVIDENCE
    ]

    return {
        path: sha256(path)
        for path in paths
    }


def validate_source_hashes(source_hashes):

    for path, expected in source_hashes.items():

        require(
            sha256(path) == expected,
            f"Research source changed: {path}"
        )


def load_audited_labels(corpus):

    annotations = load_json(ANNOTATIONS)

    rows = annotations["labels"]

    require(
        len(rows) == 990,
        "Unexpected annotation count."
    )

    require(
        annotations["ground_truth_finalized"] is False,
        "Unexpected finalized annotation."
    )

    require(
        annotations["human_review_attested"] is False,
        "Unexpected human review attribution."
    )

    cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    expected_pairs = {
        (case_id, rule_id)
        for case_id in cases
        for rule_id in RULE_IDS
    }

    require(
        len(expected_pairs) == 990,
        "Unexpected case-rule coverage."
    )

    indexed = {}

    for row in rows:

        case_id = row["case_id"]
        rule_id = row["rule_id"]

        key = (case_id, rule_id)

        require(
            key in expected_pairs,
            f"Unexpected annotation pair: {key}"
        )

        require(
            key not in indexed,
            f"Duplicate annotation pair: {key}"
        )

        require(
            row["label"] in LABELS,
            f"Invalid label: {key}"
        )

        require(
            row["human_review_attested"] is False,
            f"Unexpected human review: {key}"
        )

        require(
            row["reviewer_name"] is None
            and row["reviewed_at"] is None,
            f"Unexpected reviewer attribution: {key}"
        )

        case = cases[case_id]

        require(
            row["origin"] == case["origin"],
            f"Annotation origin mismatch: {key}"
        )

        require(
            row["controller_sha256"]
            == case["controller_sha256"]
            and row["spec_sha256"]
            == case["spec_sha256"],
            f"Annotation source mismatch: {key}"
        )

        indexed[key] = row

    require(
        set(indexed) == expected_pairs,
        "Incomplete annotation matrix."
    )

    require(
        distribution(rows)
        == EXPECTED_INITIAL_COUNTS,
        "Unexpected initial label distribution."
    )

    print("Audited annotation matrix: PASS")

    return rows, indexed


def validate_reference_metadata(
    evidence,
    expected_rule,
    source_hashes
):

    require(
        evidence["rule_id"] == expected_rule,
        f"Reference rule mismatch: {expected_rule}"
    )

    require(
        evidence["status"]
        == "REFERENCE_VERIFICATION_COMPLETED",
        f"Incomplete reference: {expected_rule}"
    )

    require(
        evidence["case_count"] == 45
        and len(evidence["results"]) == 45,
        f"Invalid reference case count: {expected_rule}"
    )

    require(
        evidence["tool_errors"] == 0,
        f"Reference contains tool errors: {expected_rule}"
    )

    require(
        evidence["docker_image_id"]
        == EXPECTED_IMAGE_ID,
        f"Reference image mismatch: {expected_rule}"
    )

    require(
        evidence["source_corpus_sha256"]
        == source_hashes[ROOT / "corpus.json"],
        f"Reference corpus mismatch: {expected_rule}"
    )

    require(
        evidence["source_annotation_sha256"]
        == source_hashes[ANNOTATIONS],
        f"Reference annotation mismatch: {expected_rule}"
    )

    for field in (
        "candidate_execution",
        "critic_predictions_used",
        "human_review_attested",
        "independent_accuracy_evidence",
        "ground_truth_finalized",
        "corpus_frozen"
    ):

        require(
            evidence[field] is False,
            f"Unexpected reference metadata: {field}"
        )


def validate_reference_results(
    evidence,
    indexed,
    filenames,
    source_hash,
    source_filename
):

    rule_id = evidence["rule_id"]

    results = {}

    for row in evidence["results"]:

        key = (row["case_id"], rule_id)

        require(
            row["rule_id"] == rule_id,
            f"Reference rule mismatch: {key}"
        )

        require(
            key in indexed,
            f"Unknown reference pair: {key}"
        )

        require(
            key not in results,
            f"Duplicate reference pair: {key}"
        )

        original = indexed[key]

        for field in (
            "case_id",
            "review_id",
            "origin",
            "controller_sha256",
            "spec_sha256"
        ):

            require(
                row[field] == original[field],
                f"Reference mapping mismatch: {key}, {field}"
            )

        require(
            row["previous_label"] == original["label"],
            f"Reference previous label mismatch: {key}"
        )

        if rule_id == "LV-S01":

            result = subprocess.CompletedProcess(
                args=["php", "-n", "-l"],
                returncode=row["exit_code"],
                stdout=row["stdout"],
                stderr=row["stderr"]
            )

            label, status = classify_lint(result)

        elif rule_id == "LV-G01":

            require(
                row["expected_filename"]
                == filenames[row["case_id"]],
                f"Pint filename mismatch: {key}"
            )

            if row["case_id"] == "SYN-023":

                require(
                    row["php_lint_label"] == "VIOLATED"
                    and row["exit_code"] is None
                    and not row["fixers"],
                    "Invalid Pint exclusion."
                )

                label = "UNDETERMINED"
                status = "SKIPPED_INVALID_SYNTAX"

            else:

                require(
                    row["php_lint_label"] == "COMPLIANT",
                    f"Unexpected Pint eligibility: {key}"
                )

                classification = classify_pint(
                    row["exit_code"],
                    row["stdout"],
                    row["expected_filename"]
                )

                label = classification["proposed_label"]
                status = classification["reference_status"]

                require(
                    row["fixers"]
                    == classification["fixers"],
                    f"Pint fixer mismatch: {key}"
                )

                require(
                    row["diff"]
                    == classification["diff"],
                    f"Pint diff mismatch: {key}"
                )

        else:

            raise ValueError(
                f"Unsupported reference rule: {rule_id}"
            )

        require(
            status != "ERROR",
            f"Reference tool error: {key}"
        )

        require(
            row["proposed_label"] == label
            and row["reference_status"] == status,
            f"Reference classification mismatch: {key}"
        )

        changed = original["label"] != label

        require(
            row["label_changed"] is changed,
            f"Reference change history mismatch: {key}"
        )

        if changed:

            require(
                original["label"] == "UNDETERMINED",
                f"Unexpected binary label override: {key}"
            )

        results[key] = {
            "label": label,
            "status": status,
            "source_filename": source_filename,
            "source_sha256": source_hash,
            "exit_code": row["exit_code"],
            "fixers": row.get("fixers", [])
        }

    expected_pairs = {
        key
        for key in indexed
        if key[1] == rule_id
    }

    require(
        set(results) == expected_pairs,
        f"Incomplete reference coverage: {rule_id}"
    )

    counts = Counter(
        result["label"]
        for result in results.values()
    )

    require(
        {
            label: counts[label]
            for label in (
                "COMPLIANT",
                "VIOLATED",
                "UNDETERMINED"
            )
        } == evidence["label_counts"],
        f"Reference distribution mismatch: {rule_id}"
    )

    changed = sum(
        indexed[key]["label"] != result["label"]
        for key, result in results.items()
    )

    expected_changes = (
        44 if rule_id == "LV-S01" else 31
    )

    require(
        changed == expected_changes
        and changed == evidence["changed_labels"],
        f"Unexpected reference change count: {rule_id}"
    )

    return results


def load_reference_results(
    indexed,
    filenames,
    source_hashes
):

    require(
        source_hashes[LINT_EVIDENCE]
        == EXPECTED_LINT_SHA256,
        "PHP lint evidence checksum mismatch."
    )

    require(
        source_hashes[PINT_EVIDENCE]
        == EXPECTED_PINT_SHA256,
        "Pint evidence checksum mismatch."
    )

    lint = load_json(LINT_EVIDENCE)
    pint = load_json(PINT_EVIDENCE)

    validate_reference_metadata(
        lint,
        "LV-S01",
        source_hashes
    )

    validate_reference_metadata(
        pint,
        "LV-G01",
        source_hashes
    )

    require(
        lint["label_counts"] == {
            "COMPLIANT": 44,
            "VIOLATED": 1,
            "UNDETERMINED": 0
        },
        "Unexpected PHP lint distribution."
    )

    require(
        pint["label_counts"] == {
            "COMPLIANT": 25,
            "VIOLATED": 19,
            "UNDETERMINED": 1
        },
        "Unexpected Pint distribution."
    )

    require(
        pint["controllers_checked"] == 44
        and pint["skipped_invalid_syntax"] == 1,
        "Unexpected Pint coverage."
    )

    require(
        pint["candidate_modified"] is False,
        "Unexpected candidate modification."
    )

    require(
        pint["pint_version"]
        == f"Pint {EXPECTED_PINT_VERSION}",
        "Unexpected Pint version."
    )

    require(
        pint["preset"] == "laravel"
        and pint["arguments"] == PINT_ARGUMENTS,
        "Unexpected Pint configuration."
    )

    require(
        pint["source_lint_evidence_sha256"]
        == EXPECTED_LINT_SHA256,
        "Pint source lint fingerprint mismatch."
    )

    lint_results = validate_reference_results(
        lint,
        indexed,
        filenames,
        EXPECTED_LINT_SHA256,
        LINT_EVIDENCE.name
    )

    pint_results = validate_reference_results(
        pint,
        indexed,
        filenames,
        EXPECTED_PINT_SHA256,
        PINT_EVIDENCE.name
    )

    require(
        lint_results[
            ("SYN-023", "LV-S01")
        ]["label"] == "VIOLATED",
        "Expected invalid syntax case is missing."
    )

    require(
        not set(lint_results).intersection(pint_results),
        "Overlapping reference results."
    )

    combined = {
        **lint_results,
        **pint_results
    }

    require(
        len(combined) == 90,
        "Incomplete combined reference results."
    )

    print("PHP lint evidence validation: PASS")
    print("Pint evidence validation: PASS")
    print("Combined reference coverage: 90/90")

    return combined


def reconcile_labels(rows, references):

    reconciled = []
    changes = []

    for original in rows:

        key = (
            original["case_id"],
            original["rule_id"]
        )

        reference = references.get(key)

        new_label = original["label"]
        reason = original["reason"]
        method = "ai_only_second_pass"
        evidence = original["evidence"]

        if reference is not None:

            new_label = reference["label"]

            method = "reference_tool_verification"

            reason = (
                f"Reference verification: "
                f"{reference['status']}. "
                f"Recorded in "
                f"{reference['source_filename']}."
            )

            evidence = (
                f"{reference['source_filename']}: "
                f"{key[0]} / {key[1]}"
            )

            if (
                reference["status"]
                == "SKIPPED_INVALID_SYNTAX"
            ):

                method = "reference_tool_exclusion"

                reason = (
                    "PHP lint confirmed invalid syntax. "
                    "Pint style compliance cannot be "
                    "assessed reliably."
                )

        changed = new_label != original["label"]

        row = {
            "case_id": original["case_id"],
            "review_id": original["review_id"],
            "origin": original["origin"],
            "rule_id": original["rule_id"],
            "label": new_label,
            "reason": reason,
            "reference": original["reference"],
            "evidence": evidence,
            "annotation_method": method,
            "controller_sha256": (
                original["controller_sha256"]
            ),
            "spec_sha256": original["spec_sha256"],
            "human_review_attested": False,
            "reviewer_name": None,
            "reviewed_at": None,
            "reconciliation": {
                "previous_label": original["label"],
                "label_changed": changed,
                "reference_verification": reference,
                "interpretation_pending": (
                    key in PENDING_INTERPRETATIONS
                )
            },
            "audit_annotation": original
        }

        reconciled.append(row)

        if changed:

            require(
                reference is not None,
                f"Change without reference evidence: {key}"
            )

            changes.append({
                "case_id": row["case_id"],
                "review_id": row["review_id"],
                "origin": row["origin"],
                "rule_id": row["rule_id"],
                "old_label": original["label"],
                "new_label": new_label,
                "old_reason": original["reason"],
                "new_reason": reason,
                "reference_verification": reference,
                "controller_sha256": (
                    row["controller_sha256"]
                ),
                "spec_sha256": row["spec_sha256"]
            })

    require(
        len(reconciled) == 990,
        "Incomplete reconciled annotations."
    )

    require(
        len(changes) == 75,
        "Unexpected reconciliation change count."
    )

    require(
        distribution(reconciled)
        == EXPECTED_RECONCILED_COUNTS,
        "Unexpected reconciled distribution."
    )

    require(
        Counter(
            row["rule_id"]
            for row in changes
        ) == {
            "LV-S01": 44,
            "LV-G01": 31
        },
        "Unexpected rules changed."
    )

    print("Reconciled annotation matrix: PASS")

    return reconciled, changes


def prepare_pending_interpretations(reconciled):

    indexed = {
        (row["case_id"], row["rule_id"]): row
        for row in reconciled
    }

    pending = []

    for key, proposal in PENDING_INTERPRETATIONS.items():

        row = indexed[key]

        require(
            row["label"] == "UNDETERMINED",
            f"Interpretation applied prematurely: {key}"
        )

        pending.append({
            "case_id": row["case_id"],
            "review_id": row["review_id"],
            "rule_id": row["rule_id"],
            "current_label": row["label"],
            "proposed_label": proposal["proposed_label"],
            "proposed_reason": proposal["reason"],
            "original_reason": (
                row["audit_annotation"]["reason"]
            ),
            "reference": row["reference"],
            "evidence": (
                row["audit_annotation"]["evidence"]
            ),
            "controller_sha256": row["controller_sha256"],
            "spec_sha256": row["spec_sha256"],
            "approval_status": "PENDING",
            "approved_by": None,
            "approved_at": None,
            "applied": False
        })

    require(
        len(pending) == 3,
        "Unexpected interpretation count."
    )

    return pending


def prepare_unresolved_labels(reconciled):

    unresolved = [
        row
        for row in reconciled
        if row["label"] == "UNDETERMINED"
    ]

    require(
        len(unresolved) == 23,
        "Unexpected unresolved label count."
    )

    invalid_syntax = [
        row
        for row in unresolved
        if row["case_id"] == "SYN-023"
    ]

    require(
        len(invalid_syntax) == 20,
        "Unexpected invalid syntax exclusions."
    )

    remaining_keys = {
        (row["case_id"], row["rule_id"])
        for row in unresolved
        if row["case_id"] != "SYN-023"
    }

    require(
        remaining_keys == set(PENDING_INTERPRETATIONS),
        "Unexpected remaining unresolved labels."
    )

    print("Unresolved label verification: PASS")

    return unresolved


def distribution_by_origin(rows):

    origins = sorted({
        row["origin"]
        for row in rows
    })

    return {
        origin: distribution([
            row for row in rows
            if row["origin"] == origin
        ])
        for origin in origins
    }


def reconcile():

    require(
        not DESTINATION.exists(),
        "Reconciled annotations already exist."
    )

    source_hashes = get_source_hashes()

    corpus, pint_labels, lint_rows, eligible = (
        load_reference_inputs()
    )

    require(
        corpus["frozen"] is False,
        "Corpus must remain unfrozen."
    )

    require(
        corpus["held_out"] is False,
        "Unexpected held-out corpus attribution."
    )

    rows, indexed = load_audited_labels(corpus)

    filenames = get_expected_filenames(
        corpus,
        pint_labels
    )

    references = load_reference_results(
        indexed,
        filenames,
        source_hashes
    )

    reconciled, changes = reconcile_labels(
        rows,
        references
    )

    pending = prepare_pending_interpretations(
        reconciled
    )

    unresolved = prepare_unresolved_labels(
        reconciled
    )

    counts = distribution(reconciled)

    binary_count = (
        counts["COMPLIANT"]
        + counts["VIOLATED"]
    )

    applicable_count = (
        len(reconciled)
        - counts["NOT_APPLICABLE"]
    )

    binary_coverage = (
        binary_count / len(reconciled) * 100
    )

    applicable_coverage = (
        binary_count / applicable_count * 100
    )

    metadata = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "profile": corpus["profile"],
        "status": "RECONCILED_EXPLORATORY_ONLY",
        "annotation_method": (
            "ai_annotation_with_reference_tool_verification"
        ),
        "reconciled_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "methodology_approval": "PENDING",
        "interpretation_approval": "PENDING",
        "human_review_attested": False,
        "human_reviewed_pairs": 0,
        "independent_blind_annotation": False,
        "independent_accuracy_evidence": False,
        "protocol_compatible_as_final_ground_truth": False,
        "ground_truth_finalized": False,
        "frozen": False,
        "held_out": False,
        "candidate_execution": False,
        "critic_predictions_used": False
    }

    manifest = {
        **metadata,
        "case_count": 45,
        "rule_count": 22,
        "pair_count": 990,
        "reference_verified_pairs": 89,
        "reference_excluded_pairs": 1,
        "reference_evidence_records": 90,
        "initial_label_counts": EXPECTED_INITIAL_COUNTS,
        "reconciled_label_counts": counts,
        "distribution_by_origin": (
            distribution_by_origin(reconciled)
        ),
        "changed_labels": 75,
        "unchanged_labels": 915,
        "php_lint_changes": 44,
        "pint_changes": 31,
        "pending_interpretations": 3,
        "applied_interpretations": 0,
        "unresolved_labels": 23,
        "invalid_syntax_unresolved_labels": 20,
        "binary_label_count": binary_count,
        "binary_label_coverage_percent": round(
            binary_coverage,
            4
        ),
        "applicable_label_count": applicable_count,
        "applicable_binary_coverage_percent": round(
            applicable_coverage,
            4
        ),
        "source_corpus_sha256": (
            source_hashes[ROOT / "corpus.json"]
        ),
        "source_protocol_sha256": (
            source_hashes[ROOT / "protocol.md"]
        ),
        "source_annotation_sha256": (
            source_hashes[ANNOTATIONS]
        ),
        "source_lint_evidence_sha256": (
            EXPECTED_LINT_SHA256
        ),
        "source_pint_evidence_sha256": (
            EXPECTED_PINT_SHA256
        ),
        "docker_image_id": EXPECTED_IMAGE_ID,
        "limitations": [
            "No actual human review was performed.",
            "AI-only methodology approval remains pending.",
            "Prior exposure prevents a blind annotation claim.",
            "PHP lint and Pint are tool-reference checks.",
            "Tool agreement is not independent detection accuracy.",
            "Three rule interpretations remain unapplied.",
            "Twenty labels remain unresolved due to invalid syntax.",
            "This corpus is development data, not held-out data."
        ]
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.TemporaryDirectory(
        prefix="reconcile-",
        dir=OUTPUT
    ) as temporary:

        staging = Path(temporary) / "payload"

        staging.mkdir()

        payloads = {
            "reconciled-labels.json": {
                **metadata,
                "count": len(reconciled),
                "labels": reconciled
            },
            "label-changes.json": {
                "count": len(changes),
                "changes": changes
            },
            "pending-interpretations.json": {
                "status": "PENDING_APPROVAL",
                "count": len(pending),
                "applied_count": 0,
                "proposals": pending
            },
            "unresolved-labels.json": {
                "count": len(unresolved),
                "labels": unresolved
            },
            "reconciliation-manifest.json": manifest
        }

        for filename, payload in payloads.items():

            write_json(
                staging / filename,
                payload
            )

        checksums = {
            filename: sha256(staging / filename)
            for filename in payloads
        }

        write_json(
            staging / "SHA256SUMS.json",
            checksums
        )

        for filename, expected in checksums.items():

            require(
                sha256(staging / filename) == expected,
                f"Output checksum mismatch: {filename}"
            )

        validate_source_hashes(source_hashes)

        validate_sources()

        require(
            not DESTINATION.exists(),
            "Destination already exists."
        )

        staging.rename(DESTINATION)

    for filename, expected in checksums.items():

        require(
            sha256(DESTINATION / filename) == expected,
            f"Final output checksum mismatch: {filename}"
        )

    validate_source_hashes(source_hashes)

    print()
    print("=" * 60)
    print("ANNOTATION RECONCILIATION SUMMARY")
    print("=" * 60)

    print("Controllers:", 45)
    print("Rules:", 22)
    print("Total labels:", len(reconciled))
    print("PHP lint changes:", 44)
    print("Pint changes:", 31)
    print("Total changed labels:", len(changes))
    print("Unchanged labels:", 990 - len(changes))

    print()

    for label, count in counts.items():

        print(f"{label}: {count}")

    print()
    print("Distribution by origin:")

    for origin, values in (
        distribution_by_origin(reconciled).items()
    ):

        print(f"  {origin}: {values}")

    print()
    print("Pending interpretations:", len(pending))
    print("Applied interpretations: 0")
    print("Invalid syntax unresolved labels: 20")
    print("Binary labels:", binary_count)
    print(f"Binary coverage: {binary_coverage:.2f}%")
    print(
        f"Applicable binary coverage: "
        f"{applicable_coverage:.2f}%"
    )

    print()
    print("Source integrity: PASS")
    print("Output checksums: 5/5 PASS")
    print("Original annotations modified: 0")
    print("Corpus files modified: 0")
    print("Human-reviewed pairs: 0")
    print("Methodology approval: PENDING")
    print("Ground truth finalized: NO")
    print("Corpus frozen: NO")
    print("Reconciliation: PASS")
    print("Output:", DESTINATION)

    print()
    print("Output SHA256:")

    for filename, checksum in checksums.items():

        print(f"  {filename}: {checksum}")


if __name__ == "__main__":

    try:

        reconcile()

    except (OSError, ValueError, KeyError) as error:

        raise SystemExit(
            f"Annotation reconciliation failed: {error}"
        ) from None

    except KeyboardInterrupt:

        raise SystemExit(
            "\nAnnotation reconciliation interrupted."
        ) from None
