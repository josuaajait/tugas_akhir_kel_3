"""Run the v4 component detector against source and spec files without labels."""

import argparse
import hashlib
import json
import platform
import re
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from component_detector_adapter_v4 import EXECUTION_FLAGS, PROFILE, RESEARCH_FLAGS, STATUS_MAPPING, run_detector
from component_evaluator_v4 import RULE_IDS, index_rows
from run_component_baseline_v3 import EXPECTED_IMAGE_ID, PINT_IMAGE, command_output, write_json
from validate_annotations import REPO, ROOT, WORK, load_json, require, sha256

from critic_agent.laravel_profile import profile_manifest
from critic_agent.pint_v4 import VerifiedPintRunner
from critic_agent.typed_spec import validate_spec


OUTPUT = WORK / "component-detector-v4"
CORPUS = ROOT / "corpus.json"
STATUS = "EXPLORATORY_EVALUATION_ONLY"


def now():
    return datetime.now(timezone.utc).isoformat()


def object_sha256(data):
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def source_path(root, relative):
    path = (root / relative).resolve(strict=True)
    require(path.is_relative_to(root.resolve()) and path.is_file(), f"Invalid source path: {relative}")
    return path


def validate_corpus(corpus_path=CORPUS):
    raw = corpus_path.read_bytes()
    corpus = json.loads(raw.decode("utf-8-sig"))
    require(corpus["corpus_id"] == "laravel-12-v1-development", "Unexpected corpus.")
    require(corpus["frozen"] is False and corpus["held_out"] is False, "Unexpected corpus research status.")
    cases = corpus["cases"]
    rules = corpus["rule_ids"]
    require(len(cases) == len({case["case_id"] for case in cases}) == 45, "Invalid case scope.")
    require(len(rules) == len(RULE_IDS) and set(rules) == RULE_IDS, "Invalid rule scope.")
    for case in cases:
        case_id = case["case_id"]
        require(re.fullmatch(r"[A-Z]+-[0-9]+", case_id), f"Invalid case identifier: {case_id}")
        for field in ("controller", "spec"):
            path = source_path(corpus_path.parent, case[field])
            data = path.read_bytes()
            require(hashlib.sha256(data).hexdigest() == case[f"{field}_sha256"], f"Changed source: {path}")
            if field == "spec":
                validate_spec(json.loads(data.decode("utf-8-sig")))
            else:
                data.decode("utf-8")
    return corpus, hashlib.sha256(raw).hexdigest()


def tooling_fingerprints():
    names = ("component_detector_adapter_v4.py", "run_component_detector_v4.py",
             "run_component_baseline_v3.py", "component_evaluator_v4.py", "validate_annotations.py")
    return {name: sha256(ROOT / "tools" / name) for name in names}


def preflight(php, runner):
    corpus, corpus_hash = validate_corpus()
    executable = shutil.which(php)
    require(executable, f"PHP executable unavailable: {php}")
    executable = str(Path(executable).resolve())
    php_version = command_output([executable, "-v"]).splitlines()[0]
    require(php_version.startswith("PHP 8.3.37 "), "Unexpected PHP version.")
    docker_server = command_output(["docker", "version", "--format", "{{.Server.Version}} {{.Server.Os}} {{.Server.Arch}}"])
    require(docker_server.split()[1:2] == ["linux"], "A Linux Docker engine is required.")
    environment = {
        "python": sys.version,
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "php_version": php_version,
        "php_executable": executable,
        "php_executable_sha256": sha256(Path(executable)),
        "php_configuration": command_output([executable, "--ini"]),
        "docker_server": docker_server,
        "pint": runner.preflight(),
        "git_commit": command_output(["git", "rev-parse", "HEAD"]),
        "corpus_sha256": corpus_hash,
        "profile_manifest": profile_manifest(PROFILE),
        "tooling_sha256": tooling_fingerprints(),
    }
    return corpus, environment


def file_hashes(directory):
    return {
        path.relative_to(directory).as_posix(): sha256(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def run_batch(output, php, *, image=PINT_IMAGE, expected_image_id=EXPECTED_IMAGE_ID):
    require(not output.exists(), f"Output already exists: {output}")
    runner = VerifiedPintRunner(image=image, expected_image_id=expected_image_id, output_root=output / "pint")
    corpus, environment = preflight(php, runner)
    output.mkdir(parents=True, exist_ok=False)
    results = output / "cases"
    results.mkdir()
    pairs = []
    pint_counts = Counter()
    try:
        for count, case in enumerate(corpus["cases"], start=1):
            result = run_detector(
                case,
                source_path(ROOT, case["controller"]),
                source_path(ROOT, case["spec"]),
                php=environment["php_executable"],
                pint_runner=runner,
            )
            require(result["profile_manifest"] == environment["profile_manifest"], "Profile changed during execution.")
            pint = result["pint_result"]
            if pint["status"] in {"PASSED_STYLE", "FAILED_STYLE"}:
                for key in ("image_id", "pint_version", "pint_preset"):
                    require(pint[key] == environment["pint"][key], f"Pint environment changed: {key}")
            write_json(results / f"{case['case_id']}.json", result)
            pint_counts[pint["status"]] += 1
            pairs.extend(result["predictions"])
            print(f"[{count:02d}/45] {case['case_id']} {pint['status']}", flush=True)

        expected_pairs = {(case["case_id"], rule) for case in corpus["cases"] for rule in corpus["rule_ids"]}
        index_rows(pairs, expected_pairs, "status")
        require(preflight(php, runner)[1] == environment, "Inputs or environment changed during detection.")
        predictions = output / "predictions-v4.json"
        write_json(predictions, {
            "corpus_id": corpus["corpus_id"],
            "detector_profile": PROFILE,
            "comparison_target_rubric": PROFILE,
            "status_mapping": STATUS_MAPPING,
            "predictions": pairs,
        })
        distribution = dict(Counter(row["status"] for row in pairs))
        manifest = {
            "status": "PREDICTIONS_GENERATED_WITH_ERRORS" if distribution.get("ERROR") else "PREDICTIONS_GENERATED",
            "research_status": STATUS,
            "created_at": now(),
            "corpus_id": corpus["corpus_id"],
            "detector_profile": PROFILE,
            "case_count": len(corpus["cases"]),
            "rule_count": len(corpus["rule_ids"]),
            "prediction_count": len(pairs),
            "distribution": distribution,
            "detector_distribution": dict(Counter(row["detector_status"] for row in pairs)),
            "pint_distribution": dict(pint_counts),
            "environment": environment,
            "environment_sha256": object_sha256(environment),
            "predictions_sha256": sha256(predictions),
            "case_result_checksums": file_hashes(results),
            "pint_file_checksums": file_hashes(output / "pint"),
            **EXECUTION_FLAGS,
            **RESEARCH_FLAGS,
        }
        write_json(output / "run-manifest.json", manifest)
    except (Exception, KeyboardInterrupt) as error:
        write_json(output / "run-failure.json", {
            "status": "INCOMPLETE", "created_at": now(), "error_type": type(error).__name__,
            "error": str(error), "completed_pairs": len(pairs), "environment": environment,
        })
        raise
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--php", default="php")
    parser.add_argument("--image", default=PINT_IMAGE)
    parser.add_argument("--image-id", default=EXPECTED_IMAGE_ID)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    if args.check_only:
        runner = VerifiedPintRunner(image=args.image, expected_image_id=args.image_id)
        _, environment = preflight(args.php, runner)
        print(json.dumps(environment, indent=2))
    else:
        manifest = run_batch(args.output, args.php, image=args.image, expected_image_id=args.image_id)
        print(json.dumps({key: manifest[key] for key in ("status", "prediction_count", "distribution")}, indent=2))


if __name__ == "__main__":
    main()
