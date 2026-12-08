
from pathlib import Path
from collections import Counter
import hashlib
import json
import csv
import random
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent.parent

OUTPUT = REPO / "work" / "laravel-t3-review"
PACKET = OUTPUT / "review-packet"

MANIFEST = ROOT / "corpus.json"

RULE_DRAFT = (
    REPO / "docs" / "draf-aturan-standar-laravel.md"
)

PINT_REFERENCE = (
    REPO / "critic_agent" / "data"
    / "pint_laravel_rules.json"
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_bytes(
        (
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            ) + "\n"
        ).encode("utf-8")
    )


def write_text(path, content):
    path.write_bytes(
        (content.strip() + "\n").encode("utf-8")
    )


def load_corpus():
    corpus = json.loads(
        MANIFEST.read_text(encoding="utf-8")
    )

    assert corpus["status"] == "draft"
    assert corpus["frozen"] is False
    assert len(corpus["cases"]) == 45
    assert len(corpus["rule_ids"]) == 22

    counts = Counter(
        case["origin"] for case in corpus["cases"]
    )

    assert counts == {
        "synthetic": 25,
        "edge_case": 8,
        "qwen": 12
    }

    for case in corpus["cases"]:
        controller = ROOT / case["controller"]
        spec = ROOT / case["spec"]

        assert controller.is_file()
        assert spec.is_file()

        assert sha256(
            controller.read_bytes()
        ) == case["controller_sha256"]

        assert sha256(
            spec.read_bytes()
        ) == case["spec_sha256"]

        assert case["label_status"] == "PENDING"
        assert case["human_review_attested"] is False

    return corpus


def load_rule_guide(rule_ids):
    content = RULE_DRAFT.read_text(
        encoding="utf-8-sig"
    )

    rules = {}

    for line in content.splitlines():
        if not re.match(
            r"^\| LV-[A-Z]\d{2} \|", line
        ):
            continue

        cells = [
            cell.strip()
            for cell in line.strip("|").split("|")
        ]

        rule_id = cells[0]

        if rule_id not in rule_ids:
            continue

        if len(cells) != 6:
            raise ValueError(
                f"Unexpected rule format: {rule_id}"
            )

        rules[rule_id] = {
            "definition": cells[1],
            "reference": cells[2]
        }

    assert set(rules) == set(rule_ids)

    return rules


def create_rule_guide(rule_ids, rules):
    lines = [
        "# Panduan Aturan Laravel 12",
        "",
        "Gunakan definisi profil penelitian laravel-12-v1.",
        "",
        "Ketidakpatuhan terhadap profil penelitian tidak "
        "selalu berarti kode tidak valid menurut Laravel.",
        ""
    ]

    for rule_id in rule_ids:
        rule = rules[rule_id]

        lines.extend([
            f"## {rule_id}",
            "",
            rule["definition"],
            "",
            "Referensi:",
            "",
            rule["reference"],
            ""
        ])

    lines.extend([
        "## Ketentuan tambahan",
        "",
        "- LV-V05 tidak berlaku pada kontrak MVP.",
        "- LV-V03 tidak berlaku tanpa field unique.",
        "- Signature LV-S07 mengikuti stub Laravel 12.70.2 "
        "tanpa return type.",
        "- Untuk LV-G01 gunakan referensi preset Pint "
        "yang disertakan.",
        "- Jangan menggunakan hasil pemeriksaan Critic "
        "sebagai dasar pemberian label."
    ])

    write_text(
        PACKET / "rule-guide.md",
        "\n".join(lines)
    )


def create_review_instructions():
    write_text(
        PACKET / "README.md",
        """
# Paket Pelabelan Independen T3

## Tujuan

Menentukan ground truth kepatuhan controller
terhadap profil penelitian laravel-12-v1.

## Instruksi

1. Baca rule-guide.md dan referensi resmi.
2. Buka controller dan spesifikasi setiap kasus.
3. Isi label untuk seluruh pasangan kasus dan aturan.
4. Tuliskan alasan dan referensi yang digunakan.
5. Isi identitas serta tanggal pemeriksaan sebenarnya.
6. Kembalikan labels.csv dan reviewer.json.

## Pilihan label

- COMPLIANT: memenuhi aturan.
- VIOLATED: melanggar aturan.
- NOT_APPLICABLE: aturan tidak relevan.
- UNDETERMINED: label belum dapat dipastikan.

Jangan menebak label yang belum dapat ditentukan.

Jika sintaks atau struktur kode menyebabkan aturan
lain tidak dapat dinilai, gunakan UNDETERMINED.

Untuk pemeriksaan gaya, gunakan pint-reference.json.
Jika kepatuhan terhadap preset tidak dapat dipastikan
secara manual, gunakan UNDETERMINED.

Nama file controller dalam paket mengikuti nama yang
diharapkan oleh spesifikasi. Evaluasi nama class
berdasarkan isi kode dan spesifikasinya.

## Independensi

Jangan membuka hasil Critic Agent, history, feedback,
unit test mutasi, atau catatan target mutasi.

Jangan menjalankan Critic maupun Pint sebelum
pelabelan diselesaikan.

Laporkan apabila pernah melihat kasus, target mutasi,
atau hasil pemeriksaan sebelumnya.

Jangan menjalankan kode kandidat menggunakan PHP host.

## Isi paket

- cases/: controller dan spesifikasi setiap kasus.
- labels.csv: formulir pelabelan.
- reviewer.json: identitas dan pernyataan reviewer.
- rule-guide.md: definisi dan sumber aturan.
- pint-reference.json: referensi aturan gaya.
- SHA256SUMS.json: integritas file awal paket.
"""
    )


def create_reviewer_form():
    write_json(
        PACKET / "reviewer.json",
        {
            "reviewer_name": "",
            "review_started_at": "",
            "review_completed_at": "",
            "previous_exposure": {
                "t1_critic_results": None,
                "mutation_design": None,
                "proposed_labels": None,
                "previous_exposure_details": ""
            },
            "attestations": {
                "read_controllers_and_specs": None,
                "reviewed_rule_references": None,
                "did_not_use_critic_predictions": None,
                "labels_reflect_own_review": None
            },
            "additional_notes": ""
        }
    )


def create_packet(corpus):
    cases = list(corpus["cases"])

    # Randomize case IDs without exposing their origin.
    random.SystemRandom().shuffle(cases)

    mapping = []
    labels = []

    for index, case in enumerate(cases, start=1):
        review_id = f"CASE-{index:03d}"

        destination = PACKET / "cases" / review_id

        destination.mkdir(
            parents=True,
            exist_ok=False
        )

        controller = (
            ROOT / case["controller"]
        ).read_bytes()

        spec = (
            ROOT / case["spec"]
        ).read_bytes()

        spec_data = json.loads(
            spec.decode("utf-8-sig")
        )

        filename = spec_data["controller"] + ".php"

        (destination / filename).write_bytes(
            controller
        )

        (destination / "spec.json").write_bytes(
            spec
        )

        assert sha256(
            (destination / filename).read_bytes()
        ) == case["controller_sha256"]

        assert sha256(
            (destination / "spec.json").read_bytes()
        ) == case["spec_sha256"]

        mapping.append({
            "review_id": review_id,
            "original_case_id": case["case_id"],
            "controller_sha256": case["controller_sha256"],
            "spec_sha256": case["spec_sha256"]
        })

        for rule_id in corpus["rule_ids"]:
            labels.append({
                "case_id": review_id,
                "rule_id": rule_id,
                "label": "",
                "reason": "",
                "reference": "",
                "reviewer_name": "",
                "reviewed_at": ""
            })

    assert len(mapping) == 45
    assert len(labels) == 990

    fields = [
        "case_id",
        "rule_id",
        "label",
        "reason",
        "reference",
        "reviewer_name",
        "reviewed_at"
    ]

    with (PACKET / "labels.csv").open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )
        writer.writeheader()
        writer.writerows(labels)

    # Private mapping must remain outside the shared packet.
    write_json(
        OUTPUT / "private-case-map.json",
        {
            "status": "pending_review",
            "corpus_id": corpus["corpus_id"],
            "total_cases": len(mapping),
            "cases": mapping
        }
    )


def create_checksums():
    checksums = {}

    for path in sorted(PACKET.rglob("*")):
        if path.is_file():
            relative = path.relative_to(
                PACKET
            ).as_posix()

            checksums[relative] = sha256(
                path.read_bytes()
            )

    write_json(
        PACKET / "SHA256SUMS.json",
        checksums
    )


def main():
    if OUTPUT.exists():
        raise SystemExit(
            "ERROR: Review packet already exists."
        )

    corpus = load_corpus()

    rules = load_rule_guide(
        corpus["rule_ids"]
    )

    assert PINT_REFERENCE.is_file()

    PACKET.mkdir(
        parents=True,
        exist_ok=False
    )

    create_rule_guide(
        corpus["rule_ids"],
        rules
    )

    create_review_instructions()
    create_reviewer_form()
    create_packet(corpus)

    shutil.copyfile(
        PINT_REFERENCE,
        PACKET / "pint-reference.json"
    )

    create_checksums()

    archive = shutil.make_archive(
        str(OUTPUT / "review-packet"),
        "zip",
        root_dir=PACKET
    )

    print("Review packet preparation: PASS")
    print("Total cases: 45")
    print("Total rules: 22")
    print("Total label entries: 990")
    print("Filled labels: 0")
    print("Ground truth: PENDING")
    print("Private mapping: PRESERVED")
    print("Review packet:", archive)


if __name__ == "__main__":
    main()
