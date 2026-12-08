
import argparse
import json
import subprocess

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from validate_annotations import (
    ROOT,
    REPO,
    WORK,
    require,
    sha256,
    load_json,
)

from component_detector_adapter_v3 import (
    PROFILE,
    run_detector,
)

from component_evaluator_v4 import (
    RULE_IDS,
    PREDICTION_STATUSES,
    index_rows,
)

from critic_agent.laravel_profile import profile_manifest
from critic_agent.pint import PintRunner


CORPUS = ROOT / "corpus.json"

PINT_IMAGE = "critic-pint:dev"

EXPECTED_IMAGE_ID = (
    "sha256:"
    "3f608763fb4d4eb12e7b13bdfe43ab5b8"
    "fa9d64512ed323347ea8f704c5fdd80"
)

OUTPUT_ROOT = WORK / "component-baseline-v3"


def command_output(command):
    return subprocess.check_output(
        command,
        cwd=REPO,
        text=True,
        timeout=30,
    ).strip()


def write_json(path, data):
    path.write_bytes(
        (
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False,
                allow_nan=False,
            ) + "\n"
        ).encode("utf-8")
    )


def validate_corpus():
    corpus = load_json(CORPUS)

    require(
        corpus["corpus_id"]
        == "laravel-12-v1-development",
        "Unexpected corpus identity.",
    )

    require(
        corpus["frozen"] is False
        and corpus["held_out"] is False,
        "Unexpected corpus research status.",
    )

    cases = corpus["cases"]
    rules = corpus["rule_ids"]

    require(
        len(cases) == 45,
        "Unexpected controller count.",
    )

    require(
        len({case["case_id"] for case in cases}) == 45,
        "Duplicate case identifiers.",
    )

    require(
        len(rules) == 22
        and set(rules) == RULE_IDS,
        "Unexpected rule scope.",
    )

    for case in cases:
        controller = ROOT / case["controller"]
        specification = ROOT / case["spec"]

        require(
            controller.is_file()
            and specification.is_file(),
            f"Missing source: {case['case_id']}",
        )

        require(
            sha256(controller)
            == case["controller_sha256"],
            f"Controller checksum mismatch: {case['case_id']}",
        )

        require(
            sha256(specification)
            == case["spec_sha256"],
            f"Specification checksum mismatch: {case['case_id']}",
        )

    return corpus


def preflight(php):
    corpus = validate_corpus()

    php_version = command_output(
        [php, "-v"]
    ).splitlines()[0]

    require(
        php_version.startswith("PHP 8.3.37 "),
        "Unexpected PHP version.",
    )

    docker_version = command_output([
        "docker", "info",
        "--format", "{{.ServerVersion}}",
    ])

    image_id = command_output([
        "docker", "image", "inspect",
        "--format", "{{.Id}}",
        PINT_IMAGE,
    ])

    require(
        image_id == EXPECTED_IMAGE_ID,
        "Pint image fingerprint mismatch.",
    )

    git_commit = command_output([
        "git", "rev-parse", "HEAD",
    ])

    tracked_changes = command_output([
        "git", "status", "--porcelain",
        "--untracked-files=no",
        "--", "critic_agent",
    ])

    require(
        not tracked_changes,
        "Detector contains uncommitted changes.",
    )

    print("Corpus sources: 45/45 PASS")
    print("Rule scope: 22/22 PASS")
    print("PHP:", php_version)
    print("Docker:", docker_version)
    print("Pint image:", image_id)
    print("Detector:", PROFILE)
    print("Git commit:", git_commit)

    return corpus, {
        "git_commit": git_commit,
        "php_version": php_version,
        "docker_version": docker_version,
        "pint_image_id": image_id,
        "corpus_sha256": sha256(CORPUS),
        "runner_sha256": sha256(Path(__file__)),
        "profile_manifest": profile_manifest(PROFILE),
    }


def run_baseline(php="php"):
    corpus, environment = preflight(php)

    require(
        not OUTPUT_ROOT.exists(),
        "Output directory already exists.",
    )

    OUTPUT_ROOT.mkdir(
        parents=True,
        exist_ok=False,
    )

    results_dir = OUTPUT_ROOT / "cases"
    results_dir.mkdir()

    pint_runner = PintRunner(
        image=environment["pint_image_id"],
        output_root=OUTPUT_ROOT / "pint",
    )

    predictions = []

    for number, case in enumerate(
        corpus["cases"], start=1
    ):
        case_id = case["case_id"]

        result = run_detector(
            case_id,
            ROOT / case["controller"],
            ROOT / case["spec"],
            php=php,
            pint_runner=pint_runner,
        )

        require(
            result["controller_sha256"]
            == case["controller_sha256"]
            and result["spec_sha256"]
            == case["spec_sha256"],
            f"Input fingerprint mismatch: {case_id}",
        )

        require(
            result["profile_manifest"]
            == environment["profile_manifest"],
            "Detector profile changed during execution.",
        )

        require(
            result["reference_labels_used"] is False
            and result["candidate_execution"] is False
            and result["dynamic_tests_executed"] is False,
            "Unexpected evaluation behavior.",
        )

        require(
            len(result["predictions"]) == 22,
            f"Incomplete prediction set: {case_id}",
        )

        pint_result = result["pint_result"]

        if (
            pint_result is not None
            and pint_result["status"] != "ERROR"
        ):
            require(
                pint_result["image_id"]
                == environment["pint_image_id"],
                f"Pint image mismatch: {case_id}",
            )

        for row in result["predictions"]:
            require(
                row["case_id"] == case_id,
                "Prediction case mismatch.",
            )

            require(
                row["status"] in PREDICTION_STATUSES,
                "Invalid prediction status.",
            )

            predictions.append({
                **row,
                "controller_sha256":
                    result["controller_sha256"],
                "spec_sha256":
                    result["spec_sha256"],
            })

        write_json(
            results_dir / f"{case_id}.json",
            result,
        )

        distribution = dict(Counter(
            row["status"]
            for row in result["predictions"]
        ))

        print(
            f"[{number:02d}/45] "
            f"{case_id}: {distribution}",
            flush=True,
        )

    expected_pairs = {
        (case["case_id"], rule)
        for case in corpus["cases"]
        for rule in corpus["rule_ids"]
    }

    index_rows(
        predictions,
        expected_pairs,
        "status",
    )

    require(
        len(predictions) == 990,
        "Incomplete prediction matrix.",
    )

    validate_corpus()

    require(
        sha256(CORPUS)
        == environment["corpus_sha256"],
        "Corpus manifest changed during execution.",
    )

    require(
        sha256(Path(__file__))
        == environment["runner_sha256"],
        "Runner changed during execution.",
    )

    distribution = dict(Counter(
        row["status"]
        for row in predictions
    ))

    predictions_path = (
        OUTPUT_ROOT / "predictions-v3.json"
    )

    write_json(predictions_path, {
        "corpus_id": corpus["corpus_id"],
        "detector_profile": PROFILE,
        "comparison_target_rubric": "laravel-12-v4",
        "predictions": predictions,
    })

    manifest = {
        "status": (
            "PREDICTIONS_GENERATED_WITH_ERRORS"
            if distribution.get("ERROR", 0)
            else "PREDICTIONS_GENERATED"
        ),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "corpus_id": corpus["corpus_id"],
        "detector_profile": PROFILE,
        "comparison_target_rubric": "laravel-12-v4",
        "case_count": 45,
        "rule_count": 22,
        "prediction_count": len(predictions),
        "distribution": distribution,
        "environment": environment,
        "predictions_sha256": sha256(predictions_path),
        "case_result_checksums": {
            path.name: sha256(path)
            for path in sorted(results_dir.glob("*.json"))
        },
        "reference_labels_used": False,
        "candidate_execution": False,
        "dynamic_tests_executed": False,
        "ground_truth_finalized": False,
        "summative_evaluation": False,
    }

    write_json(
        OUTPUT_ROOT / "run-manifest.json",
        manifest,
    )

    print("\nBaseline prediction generation complete.")
    print("Cases:", manifest["case_count"])
    print("Rules:", manifest["rule_count"])
    print("Predictions:", manifest["prediction_count"])
    print("Distribution:", distribution)
    print("Status:", manifest["status"])
    print("Reference labels used: NO")
    print("Output:", OUTPUT_ROOT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--php",
        default="php",
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
    )

    args = parser.parse_args()

    if args.check_only:
        preflight(args.php)
        print("Preflight: PASS")
    else:
        run_baseline(args.php)
