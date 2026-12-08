
from pathlib import Path
import hashlib
import json
import csv
import io
import zipfile


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent.parent

OUTPUT = REPO / "work" / "laravel-t3-review"
PACKET = OUTPUT / "review-packet"
ARCHIVE = OUTPUT / "review-packet.zip"
MAPPING = OUTPUT / "private-case-map.json"

MUTABLE_FILES = {
    "labels.csv",
    "reviewer.json"
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def verify_packet():
    assert PACKET.is_dir()
    assert ARCHIVE.is_file()
    assert MAPPING.is_file()

    corpus = load_json(ROOT / "corpus.json")
    mapping = load_json(MAPPING)

    checksums = load_json(
        PACKET / "SHA256SUMS.json"
    )

    assert corpus["status"] == "draft"
    assert corpus["frozen"] is False
    assert len(corpus["cases"]) == 45

    expected_files = set(checksums) | {
        "SHA256SUMS.json"
    }

    actual_files = {
        path.relative_to(PACKET).as_posix()
        for path in PACKET.rglob("*")
        if path.is_file()
    }

    assert actual_files == expected_files

    # Verify original packet checksums.

    for relative, expected in checksums.items():
        path = PACKET / relative

        assert path.is_file(), relative
        assert sha256(path.read_bytes()) == expected, relative

    print(
        f"Packet checksums: PASS "
        f"({len(checksums)}/{len(checksums)})"
    )

    # Verify ZIP content against packet files.

    with zipfile.ZipFile(ARCHIVE, "r") as archive:

        members = [
            item.filename
            for item in archive.infolist()
            if not item.is_dir()
        ]

        assert len(members) == len(set(members))
        assert set(members) == expected_files
        assert archive.testzip() is None

        for relative in members:
            assert archive.read(relative) == (
                PACKET / relative
            ).read_bytes()

    print("ZIP integrity: PASS")

    # Ensure private information is not distributed.

    forbidden_names = {
        "private-case-map.json",
        "design-notes.json",
        "provenance.json",
        "corpus.json",
        "history.json",
        "result.json",
        "feedback.json",
        "run_manifest.json"
    }

    for relative in actual_files:
        assert Path(relative).name not in forbidden_names

    assert not (PACKET / MAPPING.name).exists()

    print("Private metadata exclusion: PASS")

    # Verify case IDs and original controller bytes.

    original_cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    assert len(mapping["cases"]) == 45

    review_ids = {
        item["review_id"]
        for item in mapping["cases"]
    }

    assert len(review_ids) == 45

    assert {
        item["original_case_id"]
        for item in mapping["cases"]
    } == set(original_cases)

    for item in mapping["cases"]:

        original = original_cases[
            item["original_case_id"]
        ]

        folder = PACKET / "cases" / item["review_id"]

        spec = folder / "spec.json"
        spec_data = load_json(spec)

        controller = folder / (
            spec_data["controller"] + ".php"
        )

        assert controller.is_file()

        assert sha256(
            controller.read_bytes()
        ) == original["controller_sha256"]

        assert sha256(
            spec.read_bytes()
        ) == original["spec_sha256"]

        assert item["controller_sha256"] == (
            original["controller_sha256"]
        )

        assert item["spec_sha256"] == (
            original["spec_sha256"]
        )

    print("Case mapping: PASS (45/45)")
    print("Controller integrity: PASS (45/45)")
    print("Specification integrity: PASS (45/45)")

    # Verify blank labeling form.

    csv_content = (
        PACKET / "labels.csv"
    ).read_text(encoding="utf-8-sig")

    rows = list(
        csv.DictReader(io.StringIO(csv_content))
    )

    assert len(rows) == 990

    expected_pairs = {
        (review_id, rule_id)
        for review_id in review_ids
        for rule_id in corpus["rule_ids"]
    }

    actual_pairs = {
        (row["case_id"], row["rule_id"])
        for row in rows
    }

    assert actual_pairs == expected_pairs

    for row in rows:
        for field in (
            "label",
            "reason",
            "reference",
            "reviewer_name",
            "reviewed_at"
        ):
            assert not row[field].strip()

    print("Label matrix: PASS (990/990)")
    print("Filled labels: 0")

    # Verify reviewer form is still blank.

    reviewer = load_json(
        PACKET / "reviewer.json"
    )

    assert reviewer["reviewer_name"] == ""
    assert reviewer["review_started_at"] == ""
    assert reviewer["review_completed_at"] == ""

    assert all(
        value is None
        for value in reviewer["attestations"].values()
    )

    print("Reviewer form: BLANK")

    # Separate mutable forms from immutable evidence.

    immutable = {
        name: digest
        for name, digest in checksums.items()
        if name not in MUTABLE_FILES
    }

    print("Immutable files:", len(immutable))
    print("Mutable reviewer forms:", len(MUTABLE_FILES))

    print()
    print("Review packet verification: PASS")
    print("Ground truth: PENDING")
    print("Packet readiness: READY FOR HUMAN REVIEW")


if __name__ == "__main__":
    verify_packet()
