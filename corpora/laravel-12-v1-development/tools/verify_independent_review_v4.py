
import csv
import re
import zipfile
from pathlib import Path

import prepare_independent_review_v4 as generator

from validate_annotations import (
    ROOT, require, sha256, load_json
)


LEAK_PATTERN = re.compile(
    r"\b(?:SYN|EDGE|QWEN)-\d+\b"
    r"|mutation|mutasi|intentional|deliberate"
    r"|target_rule|expected_label|proposed_label"
    r"|critic_prediction|ai_annotation"
    r"|synthetic|edge_case",
    re.IGNORECASE
)


def scan_case(path, review_id):

    flags = []

    content = path.read_text(
        encoding="utf-8-sig"
    )

    for number, line in enumerate(
        content.splitlines(), start=1
    ):

        if LEAK_PATTERN.search(line):

            flags.append({
                "review_id": review_id,
                "file": path.name,
                "line": number
            })

    return flags


def verify(root=None):

    root = generator.OUTPUT if root is None else Path(root)

    packet = root / "packet"
    archive = root / "review-packet-v4.zip"

    manifest = load_json(
        root / "private-manifest.json"
    )

    freeze = generator.validate_freeze()
    corpus = generator.load_corpus()

    require(
        corpus["held_out"] is False,
        "Unexpected held-out attribution."
    )

    require(
        manifest["status"] == "PENDING_PACKET_AUDIT",
        "Unexpected packet status."
    )

    require(
        manifest["corpus_id"] == corpus["corpus_id"]
        and manifest["corpus_sha256"]
        == sha256(ROOT / "corpus.json"),
        "Corpus binding mismatch."
    )

    require(
        manifest["review_profile"] == "laravel-12-v4"
        and manifest["rubric_sha256"]
        == generator.RUBRIC_HASH
        and manifest["decision_record_sha256"]
        == generator.DECISION_HASH
        and manifest["freeze_sha256"]
        == sha256(generator.FREEZE),
        "Frozen rubric binding mismatch."
    )

    require(
        manifest["lint_evidence_sha256"]
        == generator.EXPECTED_LINT_SHA256
        and manifest["pint_evidence_sha256"]
        == generator.EXPECTED_PINT_SHA256,
        "Tool evidence binding mismatch."
    )

    require(
        manifest["case_count"] == 45
        and manifest["rule_count"] == 22
        and manifest["pairs_per_reviewer"] == 990
        and manifest["required_reviewers"] == 2
        and manifest["human_reviewed_pairs"] == 0,
        "Invalid packet metadata."
    )

    for field in (
        "held_out",
        "ground_truth_finalized",
        "corpus_frozen"
    ):

        require(
            manifest[field] is False,
            f"Unexpected metadata: {field}"
        )

    checksums = load_json(
        packet / "SHA256SUMS.json"
    )

    require(
        checksums == manifest["packet_checksums"],
        "Packet checksum manifest mismatch."
    )

    require(
        all(
            not path.is_symlink()
            for path in packet.rglob("*")
        ),
        "Unexpected symbolic link."
    )

    actual_files = {
        path.relative_to(packet).as_posix()
        for path in packet.rglob("*")
        if path.is_file()
    }

    require(
        actual_files
        == set(checksums) | {"SHA256SUMS.json"},
        "Unexpected packet files."
    )

    for name, expected in checksums.items():

        require(
            sha256(packet / name) == expected,
            f"Packet checksum mismatch: {name}"
        )

    require(
        sha256(packet / freeze["rubric"])
        == generator.RUBRIC_HASH,
        "Shared rubric checksum mismatch."
    )

    print("Packet checksums: PASS")

    # Validate the exact ZIP contents.

    require(
        sha256(archive) == manifest["archive_sha256"],
        "Archive fingerprint mismatch."
    )

    with zipfile.ZipFile(archive) as zipped:

        members = [
            item.filename
            for item in zipped.infolist()
            if not item.is_dir()
        ]

        require(
            len(members) == len(set(members))
            and set(members) == actual_files,
            "Archive member mismatch."
        )

        require(
            zipped.testzip() is None,
            "Corrupted archive."
        )

        for name in members:

            require(
                zipped.read(name)
                == (packet / name).read_bytes(),
                f"Archive content mismatch: {name}"
            )

    print("ZIP integrity: PASS")

    cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    mapping = manifest["mapping"]

    require(
        len(mapping) == 45,
        "Incomplete private mapping."
    )

    review_ids = {
        item["review_id"]
        for item in mapping
    }

    require(
        review_ids == {
            f"REV-{index:03d}"
            for index in range(1, 46)
        },
        "Invalid randomized review IDs."
    )

    require(
        {
            item["original_case_id"]
            for item in mapping
        } == set(cases),
        "Original case mapping mismatch."
    )

    lint = generator.load_tool_evidence(
        generator.LINT_EVIDENCE,
        generator.EXPECTED_LINT_SHA256,
        "LV-S01",
        corpus
    )

    pint = generator.load_tool_evidence(
        generator.PINT_EVIDENCE,
        generator.EXPECTED_PINT_SHA256,
        "LV-G01",
        corpus
    )

    allowed_files = {
        "README.md",
        "labels.csv",
        "reviewer.json",
        "SHA256SUMS.json",
        freeze["rubric"]
    }

    leakage_flags = []

    for item in mapping:

        review_id = item["review_id"]
        original_id = item["original_case_id"]
        original = cases[original_id]

        folder = packet / "cases" / review_id
        spec = folder / "spec.json"

        filename = (
            load_json(spec)["controller"] + ".php"
        )

        require(
            Path(filename).name == filename,
            "Invalid controller filename."
        )

        controller = folder / filename
        evidence = folder / "tool-evidence.json"

        for field in (
            "origin",
            "controller_sha256",
            "spec_sha256"
        ):

            require(
                item[field] == original[field],
                f"Private mapping mismatch: {review_id}"
            )

        require(
            sha256(controller)
            == original["controller_sha256"]
            and sha256(spec)
            == original["spec_sha256"],
            f"Case integrity failure: {review_id}"
        )

        expected_evidence = {
            "review_id": review_id,
            "php_lint": {
                "command": "php -n -l",
                "exit_code": lint[original_id]["exit_code"]
            },
            "pint": {
                "version": "1.32.3",
                "preset": "laravel",
                "exit_code": pint[original_id]["exit_code"],
                "executed": (
                    pint[original_id]["exit_code"] is not None
                ),
                "fixers": pint[original_id]["fixers"]
            }
        }

        require(
            load_json(evidence) == expected_evidence,
            f"Tool evidence mismatch: {review_id}"
        )

        for path in (controller, spec, evidence):

            allowed_files.add(
                path.relative_to(packet).as_posix()
            )

        leakage_flags.extend(
            scan_case(controller, review_id)
        )

        leakage_flags.extend(
            scan_case(spec, review_id)
        )

    require(
        actual_files == allowed_files,
        "Private or unexpected file detected."
    )

    print("Case mapping: 45/45 PASS")
    print("Controller integrity: 45/45 PASS")
    print("Specification integrity: 45/45 PASS")
    print("Tool evidence integrity: 90/90 PASS")
    print("File allowlist: PASS")

    # Confirm that no annotation is pre-filled.

    with (packet / "labels.csv").open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        require(
            reader.fieldnames == generator.FIELDS,
            "Invalid label form columns."
        )

        rows = list(reader)

    expected_pairs = {
        (review_id, rule)
        for review_id in review_ids
        for rule in corpus["rule_ids"]
    }

    actual_pairs = {
        (row["case_id"], row["rule_id"])
        for row in rows
    }

    require(
        len(rows) == len(actual_pairs) == 990
        and actual_pairs == expected_pairs,
        "Invalid annotation matrix."
    )

    for row in rows:

        require(
            set(row) == set(generator.FIELDS),
            "Invalid annotation columns."
        )

        for field in generator.FIELDS[2:]:

            require(
                row[field] == "",
                "Pre-filled annotation detected."
            )

    require(
        load_json(packet / "reviewer.json")
        == generator.create_reviewer_form(),
        "Reviewer form is not blank."
    )

    print("Blank annotation matrix: 990/990 PASS")
    print("Reviewer form: BLANK")

    print()
    print("Potential source leakage flags:", len(leakage_flags))

    for flag in leakage_flags:

        print(
            flag["review_id"],
            flag["file"],
            "line",
            flag["line"]
        )

    print()
    print("Automated packet verification: PASS")
    print("Manual leakage audit: PENDING")
    print("Distribution authorized: NO")
    print("Human-reviewed pairs: 0")

    return {
        "case_count": 45,
        "pair_count": len(rows),
        "file_count": len(actual_files),
        "leakage_flags": leakage_flags
    }


if __name__ == "__main__":

    try:
        verify()

    except (
        OSError,
        ValueError,
        KeyError,
        AssertionError,
        zipfile.BadZipFile
    ) as error:

        raise SystemExit(
            f"Packet verification failed: {error}"
        ) from None