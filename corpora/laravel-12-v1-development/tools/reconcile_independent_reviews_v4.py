
import csv
import tempfile

from pathlib import Path

import independent_review_results_v4 as review

from validate_annotations import (
    require, sha256, load_json
)

from reconcile_reference_annotations import write_json


RESOLUTION_FIELDS = [
    "case_id",
    "rule_id",
    "reviewer_a_label",
    "reviewer_a_part",
    "reviewer_b_label",
    "reviewer_b_part",
    "resolved_label",
    "resolved_part",
    "resolution_reason",
    "reference",
    "resolved_by",
    "resolved_at"
]


def build_reconciliation(first, second):

    agreement = review.calculate_agreement(
        first, second
    )

    consensus = []
    disagreements = []

    for key in sorted(first):

        a = first[key]
        b = second[key]

        same = (
            a["label"] == b["label"]
            and a["violated_part"]
            == b["violated_part"]
        )

        if same:

            consensus.append({
                "case_id": key[0],
                "rule_id": key[1],
                "label": a["label"],
                "violated_part": a["violated_part"],
                "reviewer_a": dict(a),
                "reviewer_b": dict(b),
                "resolution_method":
                    "initial_agreement"
            })

        else:

            disagreements.append({
                "case_id": key[0],
                "rule_id": key[1],
                "reviewer_a_label": a["label"],
                "reviewer_a_part":
                    a["violated_part"],
                "reviewer_b_label": b["label"],
                "reviewer_b_part":
                    b["violated_part"],
                "resolved_label": "",
                "resolved_part": "",
                "resolution_reason": "",
                "reference": "",
                "resolved_by": "",
                "resolved_at": ""
            })

    require(
        len(consensus) + len(disagreements)
        == len(first),
        "Incomplete reconciliation matrix."
    )

    require(
        len(consensus)
        == agreement["exact_matches"]
        and len(disagreements)
        == agreement["disagreement_count"],
        "Agreement consistency failure."
    )

    return consensus, disagreements


def prepare_reconciliation(root):

    authorization, manifest, pairs = (
        review.review_context(root)
    )

    first = review.read_locked(
        root, "A", authorization,
        manifest, pairs
    )

    second = review.read_locked(
        root, "B", authorization,
        manifest, pairs
    )

    agreement_path = root / "agreement.json"

    require(
        agreement_path.is_file(),
        "Agreement report is unavailable."
    )

    lock_hashes = {
        slot: sha256(
            root / f"locked-review-{slot}"
            / "lock-manifest.json"
        )
        for slot in review.SLOTS
    }

    report = load_json(agreement_path)

    require(
        report["status"]
        == "AWAITING_DISAGREEMENT_RESOLUTION"
        and report["ground_truth_finalized"] is False
        and report["corpus_frozen"] is False,
        "Invalid agreement status."
    )

    require(
        report["source_locks"] == lock_hashes
        and report["rubric_sha256"]
        == review.generator.RUBRIC_HASH
        and report["packet_sha256"]
        == manifest["archive_sha256"],
        "Agreement source binding mismatch."
    )

    require(
        report["metrics"]
        == review.agreement_summary(first, second),
        "Agreement report is inconsistent."
    )

    consensus, disagreements = (
        build_reconciliation(first, second)
    )

    destination = root / "reconciliation"

    require(
        not destination.exists(),
        "Reconciliation already exists."
    )

    with tempfile.TemporaryDirectory(
        prefix="review-reconciliation-",
        dir=root
    ) as temporary:

        staging = Path(temporary) / "payload"
        staging.mkdir()

        write_json(
            staging / "consensus-labels.json",
            {
                "status": "PROVISIONAL_CONSENSUS",
                "count": len(consensus),
                "labels": consensus,
                "ground_truth_finalized": False
            }
        )

        write_json(
            staging / "initial-disagreements.json",
            {
                "count": len(disagreements),
                "disagreements":
                    report["metrics"]["disagreements"]
            }
        )

        with (staging / "resolutions.csv").open(
            "x",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=RESOLUTION_FIELDS
            )

            writer.writeheader()
            writer.writerows(disagreements)

        write_json(
            staging / "reconciliation-manifest.json",
            {
                "status":
                    "AWAITING_HUMAN_RESOLUTION",
                "packet_sha256":
                    manifest["archive_sha256"],
                "rubric_sha256":
                    review.generator.RUBRIC_HASH,
                "agreement_sha256":
                    sha256(agreement_path),
                "source_locks": lock_hashes,
                "pair_count": len(pairs),
                "consensus_count": len(consensus),
                "disagreement_count":
                    len(disagreements),
                "resolved_disagreements": 0,
                "ground_truth_finalized": False,
                "corpus_frozen": False,
                "held_out": False
            }
        )

        checksums = {
            path.name: sha256(path)
            for path in staging.iterdir()
            if path.is_file()
        }

        write_json(
            staging / "SHA256SUMS.json",
            checksums
        )

        require(
            not destination.exists(),
            "Destination already exists."
        )

        staging.rename(destination)

    print("Reconciliation preparation: PASS")
    print("Consensus pairs:", len(consensus))
    print("Disagreements:", len(disagreements))
    print("Resolved disagreements: 0")
    print("Ground truth finalized: NO")
    print("Output:", destination)


if __name__ == "__main__":

    try:

        prepare_reconciliation(
            review.generator.OUTPUT
        )

    except (
        OSError, ValueError, KeyError,
        TypeError, AssertionError
    ) as error:

        raise SystemExit(
            f"Reconciliation failed: {error}"
        ) from None