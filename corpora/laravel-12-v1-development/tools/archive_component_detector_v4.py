"""Create or independently verify an allowlisted T3.7.B–F evidence archive."""

import argparse
import hashlib
import zipfile
from pathlib import Path, PurePosixPath

import analyze_component_errors_v4 as errors
import compare_component_detectors_v3_v4 as comparison
import evaluate_component_detector_v4 as evaluator
from component_detector_adapter_v4 import RESEARCH_FLAGS
from run_component_baseline_v3 import write_json
from run_component_detector_v4 import STATUS, now, source_path, validate_corpus
from validate_annotations import REPO, ROOT, WORK, load_json, require, sha256


OUTPUT = WORK / "component-detector-v4-reproducibility"
TESTING = WORK / "component-detector-v4-testing"
BASELINE_ARCHIVE = WORK / "component-baseline-v3-reproducibility"
ARCHIVE_NAME = "laravel-v4-detector-evidence.zip"
MANIFEST_NAME = "archive-manifest.json"
DOCUMENTS = (
    "README.md", "progress.md", "detector-v4-implementation-report.md",
    "detector-v4-evaluation-report.md", "detector-v3-v4-comparison-report.md",
    "detector-v4-error-analysis-report.md", "detector-v4-regression-report.md", "detector-v4-reproducibility.md",
)
PRODUCT = ("cli.py", "interactive.py", "laravel_profile.py", "orchestrator.py", "feedback.py", "prompts.py")
TESTS = (
    "test_laravel_checks_v4.py", "test_laravel_rules_v4_partial.py",
    "test_laravel_v4_integration.py", "test_laravel_v4_semantics.py", "test_laravel_rules.py",
)
PROVENANCE_TEST = "test_laravel_v4_provenance.py"
TOOLS = (
    "analyze_component_errors_v4.py", "archive_component_detector_v4.py", "compare_component_detectors_v3_v4.py",
    "component_detector_adapter_v4.py", "component_evaluator_v4.py", "component_detector_adapter_v3.py",
    "evaluate_component_detector_v4.py", "evaluate_component_baseline_v3.py",
    "reconcile_reference_annotations.py", "run_component_baseline_v3.py", "run_component_detector_v4.py",
    "test_component_detector_v4_batch.py", "validate_annotations.py", "verify_reference_php_lint.py",
    "verify_reference_pint.py",
)
RUBRIC = (
    "rubrik-laravel-12-v4.md", "rubrik-laravel-12-v4.freeze.json", "rapat-keputusan-rubrik-v3.md",
)


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def inventory(directory, suffixes):
    require(directory.is_dir(), f"Evidence directory missing: {directory}")
    return [path for path in directory.rglob("*") if path.is_file() and path.suffix in suffixes]


def select_files(run, evaluation, compare_dir, analysis, testing, reviews, prior_archive):
    report, data = evaluator.verified_evaluation(run, evaluation)
    comparison.verified_comparison(run, evaluation, compare_dir)
    error_path = analysis / "error-analysis-v4.json"
    error_manifest = load_json(analysis / "error-analysis-manifest.json")
    require(error_manifest["report_sha256"] == sha256(error_path)
            and errors.build_analysis(run, evaluation, compare_dir, reviews) == load_json(error_path),
            "Error analysis failed its integrity check.")
    corpus, _ = validate_corpus()
    sources = [REPO / "README.md", ROOT / "corpus.json"]
    sources.extend(REPO / name for name in data["environment"]["profile_manifest"]["detector_sources_sha256"])
    sources.extend(REPO / "critic_agent" / name for name in PRODUCT)
    sources.extend(REPO / "tests" / name for name in TESTS)
    if prior_archive:
        archive_verification(prior_archive)
        sources.append(REPO / "tests" / PROVENANCE_TEST)
        sources.extend(prior_archive / name for name in (MANIFEST_NAME, "SHA256SUMS.txt", "verification.json"))
    sources.extend(REPO / "evaluation" / "laravel-rubric" / name for name in RUBRIC)
    sources.extend(ROOT / "tools" / name for name in TOOLS)
    sources.extend(ROOT / name for name in DOCUMENTS)
    sources.extend(ROOT / "labels" / name for name in ("lock-manifest.json", "preliminary-labels.json",
                                                       "pending-reconciliations.json", "import-manifest.json"))
    for case in corpus["cases"]:
        sources.extend(source_path(ROOT, case[field]) for field in ("controller", "spec"))
    run_manifest = load_json(run / "run-manifest.json")
    sources.extend([run / "run-manifest.json", run / "predictions-v4.json"])
    sources.extend(run / "cases" / name for name in run_manifest["case_result_checksums"])
    sources.extend(run / "pint" / name for name in run_manifest["pint_file_checksums"])
    sources.extend([evaluation / "evaluation-v4.json", evaluation / "evaluation-manifest.json",
                    compare_dir / "comparison-v3-v4.json", compare_dir / "comparison-manifest.json",
                    error_path, analysis / "error-analysis-manifest.json"])
    if reviews:
        sources.append(reviews)
    sources.extend(inventory(testing, {".json", ".log", ".py", ".php"}))
    sources.extend(inventory(WORK / "component-detector-v4-checkpoints", {".json", ".md"}))
    sources.append(WORK / "semantic-v4-checkpoint.md")
    sources.extend([
        comparison.baseline.BASELINE_DIR / "run-manifest.json",
        comparison.baseline.BASELINE_DIR / "predictions-v3.json",
        comparison.baseline.OUTPUT_DIR / "evaluation-manifest.json",
        comparison.baseline.OUTPUT_DIR / "evaluation-v3.json",
        BASELINE_ARCHIVE / "archive-manifest.json",
        BASELINE_ARCHIVE / "SHA256SUMS.txt",
    ])
    return sorted({path.resolve(strict=True) for path in sources}), report


def archive_verification(directory):
    manifest_path = directory / MANIFEST_NAME
    archive_path = directory / ARCHIVE_NAME
    archived_hashes = {
        ARCHIVE_NAME: sha256(archive_path),
        MANIFEST_NAME: sha256(manifest_path),
    }
    expected_sums = "".join(f"{digest}  {name}\n" for name, digest in archived_hashes.items())
    require((directory / "SHA256SUMS.txt").read_text(encoding="utf-8") == expected_sums, "Archive checksum mismatch.")
    manifest = load_json(manifest_path)
    require(manifest["status"] == STATUS and all(manifest[flag] is False for flag in RESEARCH_FLAGS),
            "Archive research status changed.")
    inventory = manifest["files"]
    with zipfile.ZipFile(archive_path) as archive:
        require(len(archive.namelist()) == len(inventory) + 1
                and set(archive.namelist()) == inventory.keys() | {MANIFEST_NAME}, "Archive inventory mismatch.")
        require(archive.testzip() is None, "Archive CRC verification failed.")
        require(archive.read(MANIFEST_NAME) == manifest_path.read_bytes(), "Embedded manifest mismatch.")
        for name, evidence in inventory.items():
            member = PurePosixPath(name)
            require(not member.is_absolute() and ".." not in member.parts, f"Unsafe archive path: {name}")
            contents = archive.read(name)
            require(len(contents) == archive.getinfo(name).file_size == evidence["size_bytes"]
                    and checksum(contents) == evidence["sha256"], f"Archived bytes differ: {name}")
    require(manifest["file_count"] == len(inventory), "Invalid archive file count.")
    return {
        "verified": True, "payload_count": len(inventory), "entry_count": len(inventory) + 1,
        "zip_size_bytes": archive_path.stat().st_size, "manifest_size_bytes": manifest_path.stat().st_size,
        "checksums": archived_hashes,
    }


def build_archive(output, run, evaluation, compare_dir, analysis, testing, reviews, prior_archive=None):
    require(not output.exists(), f"Archive directory already exists: {output}")
    files, report = select_files(run, evaluation, compare_dir, analysis, testing, reviews, prior_archive)
    payload = {}
    for path in files:
        absolute = path.resolve(strict=True)
        require(absolute.is_relative_to(REPO) and absolute.is_file(), f"Evidence outside repository: {path}")
        name = absolute.relative_to(REPO).as_posix()
        require(name not in payload, f"Duplicate evidence path: {name}")
        payload[name] = absolute.read_bytes()
    manifest = {
        "status": STATUS, "created_at": now(), "file_count": len(payload),
        "pair_count": report["pair_count"], "detector_profile": report["detector_profile"],
        "contains_preliminary_labels": True,
        "distribution_authorized_for_independent_reviewers": False,
        "files": {name: {"sha256": checksum(data), "size_bytes": len(data)} for name, data in sorted(payload.items())},
        **RESEARCH_FLAGS,
    }
    output.mkdir(parents=True, exist_ok=False)
    path = output / ARCHIVE_NAME
    manifest_path = output / MANIFEST_NAME
    write_json(manifest_path, manifest)
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(payload.items()):
            archive.writestr(name, data)
        archive.write(manifest_path, MANIFEST_NAME)
    (output / "SHA256SUMS.txt").write_bytes(
        f"{sha256(path)}  {ARCHIVE_NAME}\n{sha256(manifest_path)}  {MANIFEST_NAME}\n".encode("ascii"),
    )
    verified = archive_verification(output)
    write_json(output / "verification.json", verified)
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=evaluator.RUN)
    parser.add_argument("--evaluation", type=Path, default=evaluator.OUTPUT)
    parser.add_argument("--comparison", type=Path, default=comparison.OUTPUT)
    parser.add_argument("--analysis", type=Path, default=errors.OUTPUT)
    parser.add_argument("--testing", type=Path, default=TESTING)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--prior-archive", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    result = archive_verification(args.output) if args.verify else build_archive(
        args.output, args.run, args.evaluation, args.comparison, args.analysis, args.testing, args.reviews, args.prior_archive,
    )
    print(result)


if __name__ == "__main__":
    main()
