
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from uuid import uuid4
from zipfile import ZipFile
import base64
import json
import re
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

from verify_reference_php_lint import (
    EXPECTED_IMAGE_ID,
    run_command,
    verify_imported_annotations
)


IMPORTED = WORK / "imported-ai-audit"
OUTPUT = WORK / "reference-verification"

PACKET = WORK / "review-packet.zip"

LINT_EVIDENCE = OUTPUT / "php-lint-evidence.json"
PINT_EVIDENCE = OUTPUT / "pint-evidence.json"

EXPECTED_LINT_SHA256 = (
    "83ba4ff747eca031f674f74815127d8ad"
    "1bd84fc3a8f32a263ddefe575dc4c51"
)

IMAGE = "critic-pint:dev"

EXPECTED_PINT_VERSION = "1.32.3"

PINT_ARGUMENTS = [
    "--test",
    "--no-config",
    "--preset=laravel",
    "--format=json",
    "-v",
    "--no-ansi"
]


def verify_environment():

    identity = run_command([
        "docker",
        "image",
        "inspect",
        IMAGE,
        "--format",
        "{{.Id}}"
    ])

    require(
        identity.returncode == 0,
        "Docker image inspection failed."
    )

    require(
        identity.stdout.strip() == EXPECTED_IMAGE_ID,
        "Docker image fingerprint mismatch."
    )

    print("Docker image integrity: PASS")


def load_reference_inputs():

    validate_sources()

    verify_imported_annotations()

    require(
        sha256(LINT_EVIDENCE) == EXPECTED_LINT_SHA256,
        "PHP lint evidence checksum mismatch."
    )

    corpus = load_json(ROOT / "corpus.json")

    annotations = load_json(
        IMPORTED / "ai-audited-labels.json"
    )

    lint = load_json(LINT_EVIDENCE)

    require(
        corpus["frozen"] is False,
        "Corpus must remain unfrozen."
    )

    require(
        lint["status"]
        == "REFERENCE_VERIFICATION_COMPLETED",
        "PHP lint verification is incomplete."
    )

    require(
        lint["source_corpus_sha256"]
        == sha256(ROOT / "corpus.json"),
        "PHP lint corpus fingerprint mismatch."
    )

    require(
        lint["source_annotation_sha256"]
        == sha256(IMPORTED / "ai-audited-labels.json"),
        "PHP lint annotation fingerprint mismatch."
    )

    require(
        lint["docker_image_id"] == EXPECTED_IMAGE_ID,
        "PHP lint Docker image mismatch."
    )

    require(
        lint["tool_errors"] == 0,
        "PHP lint evidence contains tool errors."
    )

    for field in (
        "candidate_execution",
        "critic_predictions_used",
        "human_review_attested",
        "ground_truth_finalized",
        "corpus_frozen"
    ):

        require(
            lint[field] is False,
            f"Unexpected PHP lint metadata: {field}"
        )

    pint_rows = [
        row
        for row in annotations["labels"]
        if row["rule_id"] == "LV-G01"
    ]

    pint_labels = {
        row["case_id"]: row
        for row in pint_rows
    }

    lint_rows = {
        row["case_id"]: row
        for row in lint["results"]
    }

    case_ids = {
        case["case_id"]
        for case in corpus["cases"]
    }

    require(
        len(corpus["cases"]) == 45
        and len(case_ids) == 45
        and len(pint_rows) == 45
        and len(pint_labels) == 45
        and len(lint["results"]) == 45
        and len(lint_rows) == 45,
        "Invalid reference case count."
    )

    require(
        set(pint_labels) == case_ids
        and set(lint_rows) == case_ids,
        "Reference case mapping mismatch."
    )

    eligible = []

    for case in corpus["cases"]:

        case_id = case["case_id"]

        controller_hash = sha256(
            ROOT / case["controller"]
        )

        spec_hash = sha256(
            ROOT / case["spec"]
        )

        require(
            controller_hash == case["controller_sha256"]
            and spec_hash == case["spec_sha256"],
            f"Corpus source mismatch: {case_id}"
        )

        for row in (
            pint_labels[case_id],
            lint_rows[case_id]
        ):

            require(
                row["controller_sha256"] == controller_hash
                and row["spec_sha256"] == spec_hash,
                f"Reference source mismatch: {case_id}"
            )

        require(
            pint_labels[case_id]["review_id"]
            == lint_rows[case_id]["review_id"],
            f"Review ID mismatch: {case_id}"
        )

        require(
            lint_rows[case_id]["rule_id"] == "LV-S01",
            f"Unexpected lint rule: {case_id}"
        )

        if (
            lint_rows[case_id]["proposed_label"]
            == "COMPLIANT"
            and lint_rows[case_id]["reference_status"]
            == "PASS"
        ):

            eligible.append(case)

        else:

            require(
                case_id == "SYN-023"
                and lint_rows[case_id]["proposed_label"]
                == "VIOLATED",
                f"Unexpected lint exclusion: {case_id}"
            )

            require(
                pint_labels[case_id]["label"]
                == "UNDETERMINED",
                "Invalid syntax case must remain undetermined."
            )

    require(
        len(eligible) == 44,
        "Unexpected number of eligible Pint cases."
    )

    print("PHP lint evidence integrity: PASS")
    print("Pint case mapping: PASS")

    return corpus, pint_labels, lint_rows, eligible


def get_expected_filenames(corpus, labels):

    filenames = {}

    with ZipFile(PACKET, "r") as packet:

        members = packet.namelist()

        for case in corpus["cases"]:

            case_id = case["case_id"]
            review_id = labels[case_id]["review_id"]

            matches = []

            for member in members:

                path = PurePosixPath(member)

                if (
                    len(path.parts) >= 3
                    and path.parts[-3] == "cases"
                    and path.parts[-2] == review_id
                    and path.suffix == ".php"
                ):

                    matches.append(member)

            require(
                len(matches) == 1,
                f"Unexpected packet PHP files: {review_id}"
            )

            member = matches[0]

            filename = PurePosixPath(member).name

            require(
                re.fullmatch(
                    r"[A-Z][A-Za-z0-9_]*Controller\.php",
                    filename
                ) is not None,
                f"Invalid expected filename: {filename}"
            )

            controller = ROOT / case["controller"]

            require(
                packet.read(member)
                == controller.read_bytes(),
                f"Review packet source mismatch: {case_id}"
            )

            filenames[case_id] = filename

    print("Expected controller filenames: PASS")

    return filenames


def classify_pint(exit_code, stdout, expected_name):

    def error(reason):

        return {
            "proposed_label": "UNDETERMINED",
            "reference_status": "ERROR",
            "reason": reason,
            "fixers": [],
            "diff": ""
        }

    if exit_code not in (0, 1):

        return error(
            f"Unexpected Pint exit code: {exit_code}"
        )

    try:

        report = json.loads(stdout)

    except (ValueError, TypeError):

        return error("Invalid Pint JSON output.")

    if not isinstance(report, dict):

        return error("Unexpected Pint report type.")

    if report.get("errors"):

        return error("Pint report contains errors.")

    files = report.get("files")

    if not isinstance(files, list):

        return error("Missing Pint file list.")

    if exit_code == 0 and not files:

        return {
            "proposed_label": "COMPLIANT",
            "reference_status": "PASSED_STYLE",
            "reason": "Pint test passed.",
            "fixers": [],
            "diff": ""
        }

    if exit_code == 1 and len(files) == 1:

        entry = files[0]

        if not isinstance(entry, dict):

            return error("Invalid Pint file entry.")

        name = str(
            entry.get("name", "")
        ).replace("\\", "/")

        fixers = entry.get("appliedFixers")

        if not (
            name == expected_name
            or name.endswith("/" + expected_name)
        ):

            return error(
                "Unexpected Pint filename."
            )

        if not (
            isinstance(fixers, list)
            and fixers
            and all(
                isinstance(fixer, str)
                and re.fullmatch(
                    r"[A-Za-z_/]+",
                    fixer
                )
                for fixer in fixers
            )
        ):

            return error(
                "Missing or invalid Pint fixer list."
            )

        return {
            "proposed_label": "VIOLATED",
            "reference_status": "FAILED_STYLE",
            "reason": "Pint reported style violations.",
            "fixers": sorted(set(fixers)),
            "diff": str(entry.get("diff", ""))
        }

    return error(
        "Inconsistent Pint exit code and report."
    )


def decode_output(encoded):

    return base64.b64decode(
        encoded,
        validate=True
    ).decode(
        "utf-8",
        errors="strict"
    )


def parse_batch_results(output, expected_ids):

    results = {}
    version = None

    for line in output.splitlines():

        if line.startswith("T3_PINT_VERSION|"):

            require(
                version is None,
                "Duplicate Pint version marker."
            )

            version = decode_output(
                line.split("|", 1)[1]
            ).strip()

        elif line.startswith("T3_PINT_RESULT|"):

            parts = line.split("|")

            require(
                len(parts) == 5,
                "Invalid Pint result marker."
            )

            _, case_id, code, stdout, stderr = parts

            require(
                case_id in expected_ids,
                f"Unexpected Pint case: {case_id}"
            )

            require(
                case_id not in results,
                f"Duplicate Pint case: {case_id}"
            )

            results[case_id] = {
                "exit_code": int(code),
                "stdout": decode_output(stdout),
                "stderr": decode_output(stderr)
            }

        elif line.strip():

            raise ValueError(
                f"Unexpected Pint batch output: {line}"
            )

    require(
        version is not None
        and re.search(
            r"\b" + re.escape(EXPECTED_PINT_VERSION) + r"\b",
            version
        ) is not None,
        "Pint version mismatch."
    )

    require(
        set(results) == expected_ids,
        "Incomplete Pint batch results."
    )

    return results, version


def run_batch_pint(eligible, filenames):

    expected_ids = {
        case["case_id"]
        for case in eligible
    }

    require(
        len(eligible) == 44
        and len(expected_ids) == 44,
        "Unexpected Pint batch case count."
    )

    with tempfile.TemporaryDirectory(
        prefix="pint-batch-",
        dir=WORK
    ) as temp:

        staging = Path(temp)

        container_paths = []

        for case in eligible:

            case_id = case["case_id"]

            require(
                re.fullmatch(
                    r"[A-Z]+-[0-9]+",
                    case_id
                ) is not None,
                f"Invalid case ID: {case_id}"
            )

            folder = staging / case_id

            folder.mkdir()

            filename = filenames[case_id]

            destination = folder / filename

            destination.write_bytes(
                (ROOT / case["controller"]).read_bytes()
            )

            require(
                sha256(destination)
                == case["controller_sha256"],
                f"Pint staging checksum mismatch: {case_id}"
            )

            container_paths.append(
                f"/input/{case_id}/{filename}"
            )

        shell_script = r"""
set -eu

version="$(php /opt/pint/vendor/bin/pint --version --no-ansi 2>&1)"

printf 'T3_PINT_VERSION|'
printf '%s' "$version" | base64 -w 0
printf '\n'

for file in "$@"; do

    folder="${file%/*}"
    case_id="${folder##*/}"

    scratch="$(mktemp -d /tmp/t3-pint.XXXXXX)"

    if (
        cd "$scratch"
        export HOME="$scratch"

        php /opt/pint/vendor/bin/pint \
            --test \
            --no-config \
            --preset=laravel \
            --format=json \
            -v \
            --no-ansi \
            "$file"
    ) > "$scratch/stdout.log" 2> "$scratch/stderr.log"; then

        exit_code=0

    else

        exit_code=$?

    fi

    printf 'T3_PINT_RESULT|%s|%s|' "$case_id" "$exit_code"

    base64 -w 0 "$scratch/stdout.log"

    printf '|'

    base64 -w 0 "$scratch/stderr.log"

    printf '\n'

    rm -rf "$scratch"

done
"""

        container_name = (
            "t3-reference-pint-" + uuid4().hex
        )

        require(
            "," not in str(staging.resolve()),
            "Docker staging path contains a comma."
        )

        command = [
            "docker",
            "run",
            "--rm",
            "--name", container_name,
            "--pull=never",
            "--network=none",
            "--read-only",
            "--log-driver=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=10001:10001",
            "--memory=256m",
            "--cpus=1",
            "--pids-limit=64",
            "--tmpfs",
            "/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777",
            "--mount",
            (
                f"type=bind,"
                f"src={staging.resolve()},"
                f"dst=/input,"
                f"readonly"
            ),
            "--entrypoint", "/bin/sh",
            EXPECTED_IMAGE_ID,
            "-c",
            shell_script,
            "t3-pint-batch"
        ]

        command.extend(container_paths)

        print()
        print("Starting single-container Pint batch...")
        print("Controllers:", len(expected_ids))

        try:

            batch = run_command(
                command,
                timeout=300
            )

        except (
            subprocess.TimeoutExpired,
            KeyboardInterrupt,
            OSError
        ):

            try:

                cleanup = run_command([
                    "docker",
                    "rm",
                    "--force",
                    container_name
                ], timeout=15)

                if cleanup.returncode != 0:

                    print(
                        "Docker cleanup:",
                        cleanup.stderr.strip()
                    )

            except (
                OSError,
                subprocess.TimeoutExpired
            ):

                print(
                    "Check temporary container:",
                    container_name
                )

            raise

        require(
            batch.returncode == 0,
            "Docker Pint batch failed: "
            + batch.stderr
        )

        results, version = parse_batch_results(
            batch.stdout,
            expected_ids
        )

        for case in eligible:

            case_id = case["case_id"]

            destination = (
                staging
                / case_id
                / filenames[case_id]
            )

            require(
                sha256(destination)
                == case["controller_sha256"],
                f"Pint modified staged controller: {case_id}"
            )

        print("Pint version:", version)
        print("Batch result completeness: PASS")
        print("Batch candidate integrity: PASS")

        return (
            results,
            version,
            command,
            batch.stderr.strip()
        )


def verify_pint():

    require(
        not PINT_EVIDENCE.exists(),
        "Pint evidence already exists."
    )

    corpus, labels, lint_rows, eligible = (
        load_reference_inputs()
    )

    verify_environment()

    filenames = get_expected_filenames(
        corpus,
        labels
    )

    tracked_files = [
        ROOT / "corpus.json",
        ROOT / "protocol.md",
        PACKET,
        LINT_EVIDENCE,
        IMPORTED / "ai-audited-labels.json",
        IMPORTED / "import-manifest.json",
        IMPORTED / "unresolved-labels.json",
        IMPORTED / "SHA256SUMS.json"
    ]

    tracked_hashes = {
        path: sha256(path)
        for path in tracked_files
    }

    print()
    print("REFERENCE LARAVEL PINT VERIFICATION")
    print("Candidate execution: NO")
    print("Candidate modification: NO")
    print("Critic predictions: NO")
    print("Preset: laravel")
    print("Eligible controllers: 44")
    print("Invalid syntax exclusions: 1")

    batch, version, command, batch_stderr = (
        run_batch_pint(
            eligible,
            filenames
        )
    )

    results = []

    for case in corpus["cases"]:

        case_id = case["case_id"]

        previous = labels[case_id]

        if case_id not in batch:

            require(
                lint_rows[case_id]["proposed_label"]
                == "VIOLATED",
                f"Unexpected Pint exclusion: {case_id}"
            )

            classification = {
                "proposed_label": "UNDETERMINED",
                "reference_status": "SKIPPED_INVALID_SYNTAX",
                "reason": (
                    "PHP lint confirmed invalid syntax. "
                    "Style compliance cannot be assessed."
                ),
                "fixers": [],
                "diff": ""
            }

            exit_code = None
            stdout = ""
            stderr = ""

        else:

            raw = batch[case_id]

            exit_code = raw["exit_code"]
            stdout = raw["stdout"]
            stderr = raw["stderr"]

            classification = classify_pint(
                exit_code,
                stdout,
                filenames[case_id]
            )

        require(
            sha256(ROOT / case["controller"])
            == case["controller_sha256"],
            f"Controller modified: {case_id}"
        )

        require(
            sha256(ROOT / case["spec"])
            == case["spec_sha256"],
            f"Specification modified: {case_id}"
        )

        row = {
            "case_id": case_id,
            "review_id": previous["review_id"],
            "origin": case["origin"],
            "rule_id": "LV-G01",
            "expected_filename": filenames[case_id],
            "previous_label": previous["label"],
            "label_changed": (
                previous["label"]
                != classification["proposed_label"]
            ),
            "controller_sha256": case["controller_sha256"],
            "spec_sha256": case["spec_sha256"],
            "php_lint_label": (
                lint_rows[case_id]["proposed_label"]
            ),
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            **classification
        }

        results.append(row)

        print(
            f"{case_id}: "
            f"{previous['label']} -> "
            f"{row['proposed_label']} "
            f"[{row['reference_status']}]"
        )

    for path, expected_hash in tracked_hashes.items():

        require(
            sha256(path) == expected_hash,
            f"Research source modified: {path}"
        )

    counts = Counter(
        row["proposed_label"]
        for row in results
    )

    changed = sum(
        row["label_changed"]
        for row in results
    )

    skipped = sum(
        row["reference_status"]
        == "SKIPPED_INVALID_SYNTAX"
        for row in results
    )

    errors = sum(
        row["reference_status"] == "ERROR"
        for row in results
    )

    require(
        len(results) == 45
        and skipped == 1,
        "Incomplete Pint verification results."
    )

    fixer_counts = Counter(
        fixer
        for row in results
        if row["reference_status"] == "FAILED_STYLE"
        for fixer in row["fixers"]
    )

    evidence = {
        "corpus_id": corpus["corpus_id"],
        "corpus_version": corpus["corpus_version"],
        "profile": corpus["profile"],
        "rule_id": "LV-G01",
        "status": (
            "REFERENCE_VERIFICATION_COMPLETED"
            if errors == 0
            else "REFERENCE_VERIFICATION_WITH_ERRORS"
        ),
        "verified_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "reference_tool": "Laravel Pint",
        "reference_execution_mode": "single_container_batch",
        "pint_version": version,
        "preset": "laravel",
        "arguments": PINT_ARGUMENTS,
        "docker_image": IMAGE,
        "docker_image_id": EXPECTED_IMAGE_ID,
        "case_count": len(results),
        "controllers_checked": len(batch),
        "skipped_invalid_syntax": skipped,
        "tool_errors": errors,
        "changed_labels": changed,
        "label_counts": {
            label: counts[label]
            for label in (
                "COMPLIANT",
                "VIOLATED",
                "UNDETERMINED"
            )
        },
        "fixer_counts": dict(
            sorted(fixer_counts.items())
        ),
        "source_corpus_sha256": sha256(
            ROOT / "corpus.json"
        ),
        "source_annotation_sha256": sha256(
            IMPORTED / "ai-audited-labels.json"
        ),
        "source_lint_evidence_sha256": sha256(
            LINT_EVIDENCE
        ),
        "batch_command": command,
        "batch_stderr": batch_stderr,
        "candidate_execution": False,
        "candidate_modified": False,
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

    with PINT_EVIDENCE.open(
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
    print("LARAVEL PINT REFERENCE SUMMARY")
    print("=" * 60)

    print("Total corpus controllers:", len(results))
    print("Controllers checked:", len(batch))
    print("Skipped invalid syntax:", skipped)
    print("COMPLIANT:", counts["COMPLIANT"])
    print("VIOLATED:", counts["VIOLATED"])
    print("UNDETERMINED:", counts["UNDETERMINED"])
    print("Changed labels:", changed)
    print("Tool errors:", errors)

    print()
    print("Pint fixer occurrences:")

    for fixer, count in fixer_counts.most_common():

        print(f"  {fixer}: {count}")

    print()

    print(
        "Reference verification:",
        "PASS" if errors == 0 else "INCOMPLETE"
    )

    print("Original annotations modified: 0")
    print("Corpus files modified: 0")
    print("Ground truth finalized: NO")
    print("Evidence file:", PINT_EVIDENCE)
    print("Evidence SHA256:", sha256(PINT_EVIDENCE))


if __name__ == "__main__":

    try:

        verify_pint()

    except subprocess.TimeoutExpired as error:

        raise SystemExit(
            f"Docker command timed out: {error.timeout} seconds."
        ) from None

    except KeyboardInterrupt:

        raise SystemExit(
            "\nPint verification interrupted."
        ) from None

    except (OSError, ValueError) as error:

        raise SystemExit(
            f"Pint verification failed: {error}"
        ) from None
