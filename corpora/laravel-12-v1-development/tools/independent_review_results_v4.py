
import argparse
import csv
import shutil
import tempfile

from collections import Counter
from datetime import date
from pathlib import Path

import prepare_independent_review_v4 as generator
import verify_independent_review_v4 as verifier

from validate_annotations import (
    require, sha256, load_json
)

from reconcile_reference_annotations import write_json


LABELS = (
    "COMPLIANT",
    "VIOLATED",
    "NOT_APPLICABLE",
    "UNDETERMINED"
)

MIXED_PARTS = {
    "LV-S05": {"public", "non-static", "both"},
    "LV-V01": {"core", "method", "both"}
}

TOOL_RULES = {"LV-S01", "LV-G01"}

SLOTS = ("A", "B")


def pair(row):
    return row["case_id"], row["rule_id"]


def normalize_name(name):
    return " ".join(name.split()).casefold()


def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        require(
            reader.fieldnames == generator.FIELDS,
            "Invalid review CSV columns."
        )

        return list(reader)


def validate_review(
    rows, reviewer, expected_pairs,
    expected_name, packet_hash
):

    require(
        normalize_name(reviewer["reviewer_name"])
        == normalize_name(expected_name)
        and bool(expected_name.strip()),
        "Reviewer identity mismatch."
    )

    require(
        reviewer["packet_sha256"] == packet_hash,
        "Reviewer packet fingerprint mismatch."
    )

    template = generator.create_reviewer_form()

    for field in template["previous_exposure"]:

        if field == "details":
            continue

        require(
            reviewer["previous_exposure"][field]
            is False,
            f"Reviewer exposure not cleared: {field}"
        )

    for field in template["attestations"]:

        require(
            reviewer["attestations"][field] is True,
            f"Missing reviewer attestation: {field}"
        )

    started = date.fromisoformat(
        reviewer["review_started_at"]
    )

    completed = date.fromisoformat(
        reviewer["review_completed_at"]
    )

    require(
        started <= completed,
        "Invalid review date range."
    )

    indexed = {}

    for row in rows:

        require(
            set(row) == set(generator.FIELDS),
            "Unexpected review row columns."
        )

        require(
            all(isinstance(value, str)
                for value in row.values()),
            "Incomplete review row."
        )

        key = pair(row)

        require(
            key in expected_pairs
            and key not in indexed,
            f"Invalid or duplicate review pair: {key}"
        )

        require(
            row["label"] in LABELS,
            f"Invalid label: {key}"
        )

        require(
            bool(row["reason"].strip())
            and bool(row["reference"].strip()),
            f"Missing review justification: {key}"
        )

        require(
            normalize_name(row["reviewer_name"])
            == normalize_name(expected_name),
            f"Row reviewer mismatch: {key}"
        )

        reviewed = date.fromisoformat(
            row["reviewed_at"]
        )

        require(
            started <= reviewed <= completed,
            f"Invalid annotation date: {key}"
        )

        part = row["violated_part"].strip()

        if part == "keduanya":
            part = "both"

        if (
            row["rule_id"] in MIXED_PARTS
            and row["label"] == "VIOLATED"
        ):

            require(
                part in MIXED_PARTS[row["rule_id"]],
                f"Invalid mixed-rule part: {key}"
            )

        else:

            require(
                part == "",
                f"Unexpected violated part: {key}"
            )

        indexed[key] = {
            **row,
            "violated_part": part
        }

    require(
        set(indexed) == expected_pairs,
        "Incomplete human review matrix."
    )

    return indexed


def review_context(root):

    authorization_path = (
        root / "distribution-authorization.json"
    )

    require(
        authorization_path.is_file(),
        "Distribution authorization unavailable."
    )

    # Revalidate the original packet.

    verifier.verify(root)

    manifest_path = root / "private-manifest.json"
    manifest = load_json(manifest_path)

    authorization = load_json(
        authorization_path
    )

    require(
        authorization["manual_audit_completed"]
        is True
        and authorization["distribution_authorized"]
        is True
        and bool(authorization["approved_by"].strip()),
        "Manual distribution approval required."
    )

    date.fromisoformat(
        authorization["approved_at"]
    )

    require(
        authorization["archive_sha256"]
        == manifest["archive_sha256"]
        and authorization["private_manifest_sha256"]
        == sha256(manifest_path),
        "Distribution approval binding mismatch."
    )

    reviewers = authorization["reviewers"]

    require(
        set(reviewers) == set(SLOTS),
        "Two reviewer assignments required."
    )

    names = [
        normalize_name(reviewers[slot])
        for slot in SLOTS
    ]

    require(
        all(names)
        and len(set(names)) == 2,
        "Two distinct reviewers required."
    )

    expected_pairs = {
        pair(row)
        for row in read_csv(
            root / "packet" / "labels.csv"
        )
    }

    require(
        len(expected_pairs) == 990,
        "Unexpected review scope."
    )

    return (
        authorization,
        manifest,
        expected_pairs
    )


def lock_review(root, slot, returned):

    require(
        slot in SLOTS,
        "Invalid reviewer slot."
    )

    authorization, manifest, pairs = (
        review_context(root)
    )

    destination = root / f"locked-review-{slot}"

    require(
        not destination.exists(),
        "Review is already locked."
    )

    with tempfile.TemporaryDirectory(
        prefix="review-lock-",
        dir=root
    ) as temporary:

        staging = Path(temporary) / "payload"
        staging.mkdir()

        for name in (
            "labels.csv", "reviewer.json"
        ):

            shutil.copyfile(
                returned / name,
                staging / name
            )

        rows = validate_review(
            read_csv(staging / "labels.csv"),
            load_json(staging / "reviewer.json"),
            pairs,
            authorization["reviewers"][slot],
            manifest["archive_sha256"]
        )

        checksums = {
            name: sha256(staging / name)
            for name in (
                "labels.csv",
                "reviewer.json"
            )
        }

        write_json(
            staging / "lock-manifest.json",
            {
                "status": "INITIAL_REVIEW_LOCKED",
                "reviewer_slot": slot,
                "reviewer_name":
                    authorization["reviewers"][slot],
                "packet_sha256":
                    manifest["archive_sha256"],
                "authorization_sha256": sha256(
                    root
                    / "distribution-authorization.json"
                ),
                "pair_count": len(rows),
                "checksums": checksums,
                "ground_truth_finalized": False
            }
        )

        require(
            not destination.exists(),
            "Destination already exists."
        )

        staging.rename(destination)

    print(f"Reviewer {slot}: LOCKED")
    print("Annotation pairs:", len(rows))
    print("Ground truth finalized: NO")


def read_locked(
    root, slot, authorization,
    manifest, pairs
):

    folder = root / f"locked-review-{slot}"

    require(
        folder.is_dir(),
        f"Reviewer {slot} is not locked."
    )

    lock = load_json(
        folder / "lock-manifest.json"
    )

    require(
        lock["status"] == "INITIAL_REVIEW_LOCKED"
        and lock["reviewer_slot"] == slot
        and lock["reviewer_name"]
        == authorization["reviewers"][slot]
        and lock["packet_sha256"]
        == manifest["archive_sha256"]
        and lock["pair_count"] == len(pairs)
        and lock["ground_truth_finalized"] is False,
        "Review lock metadata mismatch."
    )

    require(
        lock["authorization_sha256"] == sha256(
            root / "distribution-authorization.json"
        ),
        "Review authorization changed."
    )

    require(
        set(lock["checksums"]) == {
            "labels.csv",
            "reviewer.json"
        },
        "Invalid lock checksum manifest."
    )

    for filename, expected in (
        lock["checksums"].items()
    ):

        require(
            sha256(folder / filename) == expected,
            f"Locked review modified: {filename}"
        )

    return validate_review(
        read_csv(folder / "labels.csv"),
        load_json(folder / "reviewer.json"),
        pairs,
        authorization["reviewers"][slot],
        manifest["archive_sha256"]
    )


def calculate_agreement(first, second):

    require(
        set(first) == set(second)
        and bool(first),
        "Agreement matrices do not match."
    )

    total = len(first)

    matrix = {
        label: {
            other: 0 for other in LABELS
        }
        for label in LABELS
    }

    first_counts = Counter()
    second_counts = Counter()

    disagreements = []

    label_matches = 0
    exact_matches = 0

    for key in sorted(first):

        a = first[key]
        b = second[key]

        label_a = a["label"]
        label_b = b["label"]

        require(
            label_a in LABELS
            and label_b in LABELS,
            "Invalid agreement label."
        )

        matrix[label_a][label_b] += 1

        first_counts[label_a] += 1
        second_counts[label_b] += 1

        same_label = label_a == label_b

        same_part = (
            a["violated_part"]
            == b["violated_part"]
        )

        label_matches += int(same_label)

        exact_matches += int(
            same_label and same_part
        )

        if not (same_label and same_part):

            disagreements.append({
                "case_id": key[0],
                "rule_id": key[1],
                "reviewer_a": a,
                "reviewer_b": b
            })

    # Cohen's Kappa using nominal categories.

    expected_numerator = sum(
        first_counts[label]
        * second_counts[label]
        for label in LABELS
    )

    denominator = (
        total ** 2 - expected_numerator
    )

    kappa = (
        (
            label_matches * total
            - expected_numerator
        ) / denominator
        if denominator != 0
        else None
    )

    return {
        "pair_count": total,
        "label_matches": label_matches,
        "exact_matches": exact_matches,
        "label_agreement_percent":
            label_matches / total * 100,
        "exact_agreement_percent":
            exact_matches / total * 100,
        "expected_agreement":
            expected_numerator / total ** 2,
        "cohens_kappa": kappa,
        "matrix": matrix,
        "disagreement_count":
            len(disagreements),
        "disagreements": disagreements
    }


def agreement_summary(first, second):

    result = calculate_agreement(
        first, second
    )

    rules = sorted({
        key[1] for key in first
    })

    groups = {
        rule: {
            key for key in first
            if key[1] == rule
        }
        for rule in rules
    }

    groups["shared_tool_rules"] = {
        key for key in first
        if key[1] in TOOL_RULES
    }

    groups["other_rules"] = {
        key for key in first
        if key[1] not in TOOL_RULES
    }

    breakdown = {}

    for name, keys in groups.items():

        if not keys:
            continue

        metrics = calculate_agreement(
            {key: first[key] for key in keys},
            {key: second[key] for key in keys}
        )

        metrics.pop("disagreements")

        breakdown[name] = metrics

    return {
        **result,
        "breakdown": breakdown
    }


def run_agreement(root):

    authorization, manifest, pairs = (
        review_context(root)
    )

    first = read_locked(
        root, "A", authorization,
        manifest, pairs
    )

    second = read_locked(
        root, "B", authorization,
        manifest, pairs
    )

    result = agreement_summary(
        first, second
    )

    destination = root / "agreement.json"

    require(
        not destination.exists(),
        "Agreement output already exists."
    )

    write_json(
        destination,
        {
            "status":
                "AWAITING_DISAGREEMENT_RESOLUTION",
            "rubric_sha256":
                generator.RUBRIC_HASH,
            "packet_sha256":
                manifest["archive_sha256"],
            "source_locks": {
                slot: sha256(
                    root / f"locked-review-{slot}"
                    / "lock-manifest.json"
                )
                for slot in SLOTS
            },
            "ground_truth_finalized": False,
            "corpus_frozen": False,
            "metrics": result
        }
    )

    print("Inter-rater agreement: COMPUTED")
    print("Pairs:", result["pair_count"])
    print("Kappa:", result["cohens_kappa"])
    print(
        "Disagreements:",
        result["disagreement_count"]
    )
    print("Ground truth finalized: NO")


def main():

    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    lock = commands.add_parser("lock")

    lock.add_argument(
        "slot", choices=SLOTS
    )

    lock.add_argument(
        "returned", type=Path
    )

    commands.add_parser("agreement")

    args = parser.parse_args()

    root = generator.OUTPUT

    if args.command == "lock":

        lock_review(
            root, args.slot, args.returned
        )

    else:

        run_agreement(root)


if __name__ == "__main__":

    try:
        main()

    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        AssertionError
    ) as error:

        raise SystemExit(
            f"Review processing failed: {error}"
        ) from None