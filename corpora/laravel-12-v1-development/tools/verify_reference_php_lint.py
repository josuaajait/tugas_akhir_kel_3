
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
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


IMPORTED = WORK / "imported-ai-audit"
OUTPUT = WORK / "reference-verification"

IMAGE = "critic-pint:dev"

EXPECTED_IMAGE_ID = (
    "sha256:"
    "3f608763fb4d4eb12e7b13bdfe43ab5b8"
    "fa9d64512ed323347ea8f704c5fdd80"
)


def run_command(command, timeout=90):

    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False
    )


def docker_base_command():

    return [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges"
    ]


def docker_php_command():

    return docker_base_command() + [
        "--entrypoint", "php",
        EXPECTED_IMAGE_ID
    ]


def verify_environment():

    result = run_command([
        "docker",
        "image",
        "inspect",
        IMAGE,
        "--format",
        "{{.Id}}"
    ])

    require(
        result.returncode == 0,
        "Docker image inspection failed."
    )

    actual_image_id = result.stdout.strip()

    require(
        actual_image_id == EXPECTED_IMAGE_ID,
        "Docker image fingerprint mismatch."
    )

    version = run_command(
        docker_php_command() + ["-n", "-v"]
    )

    require(
        version.returncode == 0,
        "Unable to inspect Docker PHP version."
    )

    print("Docker image integrity: PASS")
    print(version.stdout.strip())

    return version.stdout.strip()


def verify_imported_annotations():

    checksums = load_json(
        IMPORTED / "SHA256SUMS.json"
    )

    expected_files = {
        "ai-audited-labels.json",
        "import-manifest.json",
        "unresolved-labels.json"
    }

    require(
        set(checksums) == expected_files,
        "Unexpected imported annotation files."
    )

    for filename, expected in checksums.items():

        require(
            sha256(IMPORTED / filename) == expected,
            f"Imported annotation changed: {filename}"
        )

    annotations = load_json(
        IMPORTED / "ai-audited-labels.json"
    )

    require(
        annotations["ground_truth_finalized"] is False,
        "Unexpected finalized ground truth."
    )

    require(
        annotations["human_review_attested"] is False,
        "Unexpected human review attribution."
    )

    rows = [
        row
        for row in annotations["labels"]
        if row["rule_id"] == "LV-S01"
    ]

    require(
        len(rows) == 45,
        "Unexpected LV-S01 label count."
    )

    labels = {
        row["case_id"]: row
        for row in rows
    }

    require(
        len(labels) == 45,
        "Duplicate LV-S01 labels."
    )

    print("Imported annotation integrity: PASS")

    return labels


def classify_lint(result):

    output = (
        result.stdout + "\n" + result.stderr
    ).lower()

    if (
        result.returncode == 0
        and "no syntax errors detected" in output
    ):

        return "COMPLIANT", "PASS"

    if (
        result.returncode == 255
        and "errors parsing" in output
        and (
            "parse error" in output
            or "fatal error" in output
        )
    ):

        return "VIOLATED", "SYNTAX_ERROR"

    return "UNDETERMINED", "ERROR"


def parse_batch_results(output, expected_ids):

    results = {}
    active_case = None
    output_lines = []

    for line in output.splitlines():

        if line.startswith("T3_LINT_BEGIN|"):

            require(
                active_case is None,
                "Unclosed lint result."
            )

            active_case = line.split("|", 1)[1]

            require(
                active_case in expected_ids,
                f"Unexpected case: {active_case}"
            )

            require(
                active_case not in results,
                f"Duplicate case: {active_case}"
            )

            output_lines = []

        elif line.startswith("T3_LINT_END|"):

            parts = line.split("|")

            require(
                len(parts) == 3,
                "Invalid lint result marker."
            )

            case_id = parts[1]
            exit_code = int(parts[2])

            require(
                case_id == active_case,
                "Batch result case mismatch."
            )

            results[case_id] = subprocess.CompletedProcess(
                args=[
                    "php",
                    "-n",
                    "-l",
                    f"/candidates/{case_id}.php"
                ],
                returncode=exit_code,
                stdout="\n".join(output_lines),
                stderr=""
            )

            active_case = None
            output_lines = []

        elif active_case is not None:

            output_lines.append(line)

        elif line.strip():

            raise ValueError(
                f"Unexpected batch output: {line}"
            )

    require(
        active_case is None,
        "Incomplete final batch result."
    )

    require(
        set(results) == expected_ids,
        "Incomplete PHP lint batch results."
    )

    return results


def run_batch_lint(corpus):

    expected_ids = {
        case["case_id"]
        for case in corpus["cases"]
    }

    require(
        len(corpus["cases"]) == 45
        and len(expected_ids) == 45,
        "Unexpected batch case count."
    )

    with tempfile.TemporaryDirectory(
        prefix="php-lint-batch-",
        dir=WORK
    ) as temp:

        staging = Path(temp)

        for case in corpus["cases"]:

            case_id = case["case_id"]

            require(
                case_id.replace("-", "").isalnum(),
                f"Invalid case ID: {case_id}"
            )

            controller = ROOT / case["controller"]

            destination = staging / f"{case_id}.php"

            destination.write_bytes(
                controller.read_bytes()
            )

            require(
                sha256(destination)
                == case["controller_sha256"],
                f"Staging checksum mismatch: {case_id}"
            )

        shell_script = """
for file in "$@"; do
    filename="${file##*/}"
    case_id="${filename%.php}"

    printf 'T3_LINT_BEGIN|%s\\n' "$case_id"

    php -n -l "$file" 2>&1
    exit_code=$?

    printf 'T3_LINT_END|%s|%s\\n' "$case_id" "$exit_code"
done
"""

        command = docker_base_command() + [
            "--mount",
            (
                f"type=bind,"
                f"source={staging.resolve()},"
                f"target=/candidates,"
                f"readonly"
            ),
            "--entrypoint", "/bin/sh",
            EXPECTED_IMAGE_ID,
            "-c",
            shell_script,
            "t3-batch"
        ]

        command.extend([
            f"/candidates/{case['case_id']}.php"
            for case in corpus["cases"]
        ])

        print()
        print("Starting single-container PHP lint batch...")
        print("Controllers:", len(expected_ids))

        batch = run_command(
            command,
            timeout=180
        )

        require(
            batch.returncode == 0,
            "Docker batch execution failed: "
            + batch.stderr
        )

        results = parse_batch_results(
            batch.stdout,
            expected_ids
        )

        for case in corpus["cases"]:

            destination = (
                staging / f"{case['case_id']}.php"
            )

            require(
                sha256(destination)
                == case["controller_sha256"],
                f"Staged controller changed: {case['case_id']}"
            )

        print("Batch result completeness: PASS")
        print("Batch candidate integrity: PASS")

        return results, command, batch.stderr.strip()


def verify_php_lint():

    destination = OUTPUT / "php-lint-evidence.json"

    require(
        not destination.exists(),
        "PHP lint evidence already exists."
    )

    validate_sources()

    labels = verify_imported_annotations()

    php_version = verify_environment()

    corpus_path = ROOT / "corpus.json"

    corpus_hash = sha256(corpus_path)

    corpus = load_json(corpus_path)

    require(
        corpus["frozen"] is False,
        "Corpus must remain unfrozen."
    )

    require(
        set(labels) == {
            case["case_id"]
            for case in corpus["cases"]
        },
        "LV-S01 case mapping mismatch."
    )

    imported_hashes = {
        filename: sha256(IMPORTED / filename)
        for filename in (
            "ai-audited-labels.json",
            "import-manifest.json",
            "unresolved-labels.json",
            "SHA256SUMS.json"
        )
    }

    for case in corpus["cases"]:

        case_id = case["case_id"]

        controller = ROOT / case["controller"]
        specification = ROOT / case["spec"]

        previous = labels[case_id]

        require(
            sha256(controller)
            == case["controller_sha256"],
            f"Controller checksum mismatch: {case_id}"
        )

        require(
            sha256(specification)
            == case["spec_sha256"],
            f"Specification checksum mismatch: {case_id}"
        )

        require(
            previous["controller_sha256"]
            == case["controller_sha256"]
            and previous["spec_sha256"]
            == case["spec_sha256"],
            f"Annotation source mismatch: {case_id}"
        )

    print()
    print("REFERENCE PHP LINT VERIFICATION")
    print("Candidate execution: NO")
    print("Critic predictions: NO")
    print()

    batch_results, batch_command, batch_stderr = (
        run_batch_lint(corpus)
    )

    results = []

    for case in corpus["cases"]:

        case_id = case["case_id"]

        controller = ROOT / case["controller"]
        specification = ROOT / case["spec"]

        original_hash = case["controller_sha256"]
        spec_hash = case["spec_sha256"]

        previous = labels[case_id]

        result = batch_results[case_id]

        proposed_label, status = classify_lint(result)

        exit_code = result.returncode
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        require(
            sha256(controller) == original_hash,
            f"Controller modified: {case_id}"
        )

        require(
            sha256(specification) == spec_hash,
            f"Specification modified: {case_id}"
        )

        results.append({
            "case_id": case_id,
            "review_id": previous["review_id"],
            "origin": case["origin"],
            "rule_id": "LV-S01",
            "previous_label": previous["label"],
            "proposed_label": proposed_label,
            "reference_status": status,
            "label_changed": (
                previous["label"] != proposed_label
            ),
            "controller_sha256": original_hash,
            "spec_sha256": spec_hash,
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            "command": batch_command
        })

        print(
            f"{case_id}: "
            f"{previous['label']} -> "
            f"{proposed_label} [{status}]"
        )

    require(
        sha256(corpus_path) == corpus_hash,
        "Corpus manifest modified."
    )

    for filename, expected_hash in imported_hashes.items():

        require(
            sha256(IMPORTED / filename) == expected_hash,
            f"Imported annotation modified: {filename}"
        )

    counts = Counter(
        row["proposed_label"]
        for row in results
    )

    errors = sum(
        row["reference_status"] == "ERROR"
        for row in results
    )

    changed = sum(
        row["label_changed"]
        for row in results
    )

    require(
        len(results) == 45,
        "Incomplete PHP lint verification."
    )

    evidence = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "profile": corpus["profile"],
        "rule_id": "LV-S01",
        "status": (
            "REFERENCE_VERIFICATION_COMPLETED"
            if errors == 0
            else "REFERENCE_VERIFICATION_WITH_ERRORS"
        ),
        "verified_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "reference_tool": "PHP lint",
        "reference_command": "php -n -l",
        "reference_execution_mode": "single_container_batch",
        "output_capture": "combined_stdout_stderr",
        "docker_image": IMAGE,
        "docker_image_id": EXPECTED_IMAGE_ID,
        "php_version": php_version,
        "batch_stderr": batch_stderr,
        "case_count": len(results),
        "label_counts": {
            label: counts[label]
            for label in (
                "COMPLIANT",
                "VIOLATED",
                "UNDETERMINED"
            )
        },
        "changed_labels": changed,
        "tool_errors": errors,
        "source_corpus_sha256": corpus_hash,
        "source_annotation_sha256": imported_hashes[
            "ai-audited-labels.json"
        ],
        "candidate_execution": False,
        "critic_predictions_used": False,
        "human_review_attested": False,
        "independent_accuracy_evidence": False,
        "ground_truth_finalized": False,
        "corpus_frozen": False,
        "results": results
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    with destination.open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as file:

        json.dump(
            evidence,
            file,
            indent=2,
            ensure_ascii=False
        )

        file.write("\n")

    print()
    print("=" * 60)
    print("PHP LINT REFERENCE SUMMARY")
    print("=" * 60)

    print("Controllers checked:", len(results))
    print("COMPLIANT:", counts["COMPLIANT"])
    print("VIOLATED:", counts["VIOLATED"])
    print("UNDETERMINED:", counts["UNDETERMINED"])
    print("Changed labels:", changed)
    print("Tool errors:", errors)

    print(
        "Reference verification:",
        "PASS" if errors == 0 else "INCOMPLETE"
    )

    print("Original annotations modified: 0")
    print("Corpus files modified: 0")
    print("Ground truth finalized: NO")
    print("Evidence file:", destination)
    print("Evidence SHA256:", sha256(destination))


if __name__ == "__main__":

    try:

        verify_php_lint()

    except subprocess.TimeoutExpired as error:

        raise SystemExit(
            f"Docker command timed out: {error.timeout} seconds. "
            "Reference verification incomplete."
        ) from None

    except KeyboardInterrupt:

        raise SystemExit(
            "\nVerification interrupted. "
            "Reference verification incomplete."
        ) from None

    except (OSError, ValueError) as error:

        raise SystemExit(
            f"Reference verification failed: {error}"
        ) from None
