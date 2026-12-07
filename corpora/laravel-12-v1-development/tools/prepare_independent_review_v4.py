
import csv
import random
import shutil
import tempfile
from pathlib import Path

from validate_annotations import (
    ROOT, WORK, require, sha256, load_json
)

from prepare_review_packet import load_corpus

from apply_approved_interpretations import (
    validate_freeze,
    RUBRIC_DIR,
    FREEZE,
    RUBRIC_HASH,
    DECISION_HASH
)

from reconcile_reference_annotations import (
    write_json,
    LINT_EVIDENCE,
    PINT_EVIDENCE,
    EXPECTED_LINT_SHA256,
    EXPECTED_PINT_SHA256
)


OUTPUT = WORK / "independent-review-v4"

FIELDS = [
    "case_id",
    "rule_id",
    "label",
    "violated_part",
    "line_reference",
    "reason",
    "reference",
    "reviewer_name",
    "reviewed_at"
]


def load_tool_evidence(path, expected_hash, rule, corpus):

    require(
        sha256(path) == expected_hash,
        f"Evidence checksum mismatch: {path.name}"
    )

    evidence = load_json(path)

    require(
        evidence["rule_id"] == rule
        and evidence["tool_errors"] == 0
        and evidence["candidate_execution"] is False
        and evidence["critic_predictions_used"] is False,
        "Invalid reference evidence metadata."
    )

    require(
        evidence["source_corpus_sha256"]
        == sha256(ROOT / "corpus.json"),
        "Evidence corpus mismatch."
    )

    cases = {
        case["case_id"]: case
        for case in corpus["cases"]
    }

    indexed = {}

    for row in evidence["results"]:

        case_id = row["case_id"]

        require(
            case_id in cases
            and case_id not in indexed,
            "Invalid evidence case mapping."
        )

        case = cases[case_id]

        require(
            row["rule_id"] == rule
            and row["controller_sha256"]
            == case["controller_sha256"]
            and row["spec_sha256"]
            == case["spec_sha256"],
            "Reference evidence source mismatch."
        )

        indexed[case_id] = row

    require(
        set(indexed) == set(cases),
        "Incomplete reference evidence."
    )

    return indexed


def create_reviewer_form():

    return {
        "reviewer_name": "",
        "review_started_at": "",
        "review_completed_at": "",
        "previous_exposure": {
            "rule_author": None,
            "mutation_author": None,
            "seen_corpus_cases": None,
            "seen_mutation_targets": None,
            "seen_ai_labels": None,
            "seen_critic_predictions": None,
            "seen_other_reviewer_labels": None,
            "details": ""
        },
        "attestations": {
            "read_frozen_rubric": None,
            "read_controllers_and_specs": None,
            "did_not_use_ai_labels": None,
            "did_not_use_critic_predictions": None,
            "did_not_use_other_reviewer_labels": None,
            "labels_reflect_own_review": None
        },
        "additional_notes": ""
    }


def write_instructions(packet):

    content = """# Independent Human Review — Laravel v4

## Tujuan

Menilai controller berdasarkan rubrik Laravel v4
yang telah disahkan dan dibekukan.

## Instruksi

- Baca rubrik-laravel-12-v4.md.
- Periksa controller dan spec.json setiap kasus.
- Isi seluruh 990 baris pada labels.csv.
- Gunakan bukti lint dan Pint yang disediakan.
- Tuliskan alasan, referensi, dan lokasi kode.
- Untuk LV-S05 dan LV-V01, catat bagian aturan
  yang dilanggar jika labelnya VIOLATED.
- Gunakan nama dan tanggal penilaian sebenarnya.
- Lengkapi reviewer.json secara jujur.
- Kembalikan labels.csv dan reviewer.json.

## Label

- COMPLIANT
- VIOLATED
- NOT_APPLICABLE
- UNDETERMINED

Untuk violated_part pada aturan campuran:

- LV-S05: public, non-static, atau keduanya.
- LV-V01: core, method, atau keduanya.

Jelaskan setiap bagian yang dilanggar secara terpisah
pada kolom reason.

Jika lokasi baris tidak tersedia, jelaskan alasannya
dan jangan membuat nomor baris fiktif.

## Independensi

- Jangan membuka label AI atau prediksi Critic.
- Jangan membaca catatan target mutasi.
- Jangan melihat penilaian reviewer lain.
- Jangan mendiskusikan label sebelum penilaian
  awal kedua reviewer dikunci.
- Laporkan seluruh paparan sebelumnya.
- Jangan menjalankan controller kandidat.

Bukti lint dan Pint adalah hasil pemeriksaan alat
referensi, bukan prediksi Critic atau label AI.

Gunakan UNDETERMINED jika bukti tidak mencukupi.
"""

    (packet / "README.md").write_bytes(
        content.encode("utf-8")
    )


def create_packet(packet, corpus, lint, pint):

    cases = list(corpus["cases"])

    random.SystemRandom().shuffle(cases)

    mapping = []
    labels = []

    for index, case in enumerate(cases, start=1):

        review_id = f"REV-{index:03d}"

        folder = packet / "cases" / review_id
        folder.mkdir(parents=True)

        controller = ROOT / case["controller"]
        spec = ROOT / case["spec"]

        spec_data = load_json(spec)
        filename = spec_data["controller"] + ".php"

        require(
            Path(filename).name == filename,
            "Invalid controller filename."
        )

        shutil.copyfile(controller, folder / filename)
        shutil.copyfile(spec, folder / "spec.json")

        require(
            sha256(folder / filename)
            == case["controller_sha256"]
            and sha256(folder / "spec.json")
            == case["spec_sha256"],
            "Copied case integrity failure."
        )

        case_id = case["case_id"]

        lint_row = lint[case_id]
        pint_row = pint[case_id]

        # Only expose factual tool observations.
        # Do not copy previous or proposed labels.

        write_json(
            folder / "tool-evidence.json",
            {
                "review_id": review_id,
                "php_lint": {
                    "command": "php -n -l",
                    "exit_code": lint_row["exit_code"]
                },
                "pint": {
                    "version": "1.32.3",
                    "preset": "laravel",
                    "exit_code": pint_row["exit_code"],
                    "executed": (
                        pint_row["exit_code"] is not None
                    ),
                    "fixers": pint_row["fixers"]
                }
            }
        )

        mapping.append({
            "review_id": review_id,
            "original_case_id": case_id,
            "origin": case["origin"],
            "controller_sha256":
                case["controller_sha256"],
            "spec_sha256":
                case["spec_sha256"]
        })

        for rule in corpus["rule_ids"]:

            row = {
                field: "" for field in FIELDS
            }

            row["case_id"] = review_id
            row["rule_id"] = rule

            labels.append(row)

    require(
        len(mapping) == 45
        and len(labels) == 990,
        "Unexpected review packet size."
    )

    with (packet / "labels.csv").open(
        "x",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()
        writer.writerows(labels)

    return mapping


def run():

    require(
        not OUTPUT.exists(),
        "Independent review packet already exists."
    )

    freeze = validate_freeze()
    corpus = load_corpus()

    lint = load_tool_evidence(
        LINT_EVIDENCE,
        EXPECTED_LINT_SHA256,
        "LV-S01",
        corpus
    )

    pint = load_tool_evidence(
        PINT_EVIDENCE,
        EXPECTED_PINT_SHA256,
        "LV-G01",
        corpus
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.TemporaryDirectory(
        prefix="independent-v4-",
        dir=OUTPUT.parent
    ) as temporary:

        staging = Path(temporary) / "payload"
        staging.mkdir()

        packet = staging / "packet"
        packet.mkdir()

        shutil.copyfile(
            RUBRIC_DIR / freeze["rubric"],
            packet / freeze["rubric"]
        )

        require(
            sha256(packet / freeze["rubric"])
            == RUBRIC_HASH,
            "Copied rubric checksum mismatch."
        )

        write_instructions(packet)

        write_json(
            packet / "reviewer.json",
            create_reviewer_form()
        )

        mapping = create_packet(
            packet,
            corpus,
            lint,
            pint
        )

        checksums = {
            path.relative_to(packet).as_posix():
                sha256(path)
            for path in sorted(packet.rglob("*"))
            if path.is_file()
        }

        write_json(
            packet / "SHA256SUMS.json",
            checksums
        )

        archive = Path(
            shutil.make_archive(
                str(staging / "review-packet-v4"),
                "zip",
                root_dir=packet
            )
        )

        # Private metadata is outside the shared archive.

        write_json(
            staging / "private-manifest.json",
            {
                "status": "PENDING_PACKET_AUDIT",
                "corpus_id": corpus["corpus_id"],
                "corpus_sha256":
                    sha256(ROOT / "corpus.json"),
                "review_profile": "laravel-12-v4",
                "rubric_sha256": RUBRIC_HASH,
                "decision_record_sha256":
                    DECISION_HASH,
                "freeze_sha256": sha256(FREEZE),
                "lint_evidence_sha256":
                    EXPECTED_LINT_SHA256,
                "pint_evidence_sha256":
                    EXPECTED_PINT_SHA256,
                "archive_sha256": sha256(archive),
                "packet_checksums": checksums,
                "case_count": 45,
                "rule_count": 22,
                "pairs_per_reviewer": 990,
                "required_reviewers": 2,
                "human_reviewed_pairs": 0,
                "held_out": False,
                "ground_truth_finalized": False,
                "corpus_frozen": False,
                "mapping": mapping
            }
        )

        validate_freeze()
        load_corpus()

        require(
            not OUTPUT.exists(),
            "Destination already exists."
        )

        staging.rename(OUTPUT)

    print("Independent review packet: CREATED")
    print("Controllers: 45")
    print("Rules: 22")
    print("Pairs per reviewer: 990")
    print("Required reviewers: 2")
    print("Total required decisions: 1980")
    print("Human-reviewed pairs: 0")
    print("Packet audit: PENDING")
    print("Distribution authorized: NO")
    print("Output:", OUTPUT)


if __name__ == "__main__":

    try:
        run()

    except (OSError, ValueError, KeyError) as error:

        raise SystemExit(
            f"Packet preparation failed: {error}"
        ) from None