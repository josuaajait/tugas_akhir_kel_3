
# Laravel V4 Development Corpus Regression Report

## Execution Information

- Date: 2026-12-08
- Branch: johannes-t3-corpus
- Tested commit: 4d531b5
- Baseline main: 4b3bdf4
- Python: 3.13.7
- Openpyxl: 3.1.5

## Objective

Memverifikasi integrasi development corpus dan
tooling evaluasi Laravel v4 serta mengidentifikasi
kemungkinan regresi terhadap implementasi sebelumnya.

## Regression Results

| Suite | Total | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Main Python | 383 | 376 | 6 | 1 |
| T3 tooling | 118 | 118 | 0 | 0 |
| T5 tooling | 53 | 53 | 0 | 0 |
| Total | 554 | 547 | 6 | 1 |

Pass rate: 98.74%, including skipped tests
in the total denominator.

Seluruh 31 preliminary review tests telah tercakup
dalam main Python suite dan tidak dihitung ulang.

T3 tooling dijalankan dua kali dengan hasil identik.
Hanya satu eksekusi yang dihitung dalam total.

## Test Commands

Main Python suite:

    python -m unittest discover -s tests -v

T3 tooling:

    python -m unittest discover -s corpora/laravel-12-v1-development/tools -p "test_*.py" -v

T5 tooling:

    python -m unittest discover -s evaluation/laravel-development-t5/tools -p "test_*.py" -v

## Known Historical Failures

Enam pengujian gagal:

- test_packet_fingerprint_preserved
- test_original_fingerprint_and_new_counts
- test_changing_draft_status_does_not_bypass_config_or_human_review
- test_draft_is_integrity_verified_but_blocked_without_model_construction
- test_complete_configuration_can_pass_gate_but_review_remains_a_separate_check
- test_external_review_fixture_passes_without_editing_packet_or_mocking_reviews

Expected package fingerprint:

    161800f41fcf6601b0e7935fcb2cc01c87506ec420fb0907a6f38262df913a78

Observed package fingerprint:

    4991001cbd19f47ee82133f7c2670d1d12f582977c8ad035703a9391528e67d6

Protocol integrity diagnostic:

    Spec/package/suite binding changed: S1

## Baseline Verification

Baseline testing dilakukan menggunakan detached
Git worktree pada commit 4b3bdf4.

Dua dokumen evidence historis diperlukan untuk
menjalankan pengujian protokol A/B.

Dokumen tersebut disalin dari evidence lokal
dengan verifikasi SHA-256 tanpa modifikasi.

| Test | Baseline | T3 branch |
|---|---|---|
| Packet fingerprint | FAIL | FAIL |
| Original fingerprint | FAIL | FAIL |
| Draft status | FAIL | FAIL |
| Draft integrity | FAIL | FAIL |
| Complete configuration | FAIL | FAIL |
| External review fixture | FAIL | FAIL |

Seluruh enam kegagalan berhasil direproduksi pada
baseline main melalui targeted testing.

Tidak ditemukan perubahan pada delapan file
implementasi dan pengujian yang diperiksa terkait
kegagalan tersebut dalam diff branch terhadap main.

Hasil ini menunjukkan bahwa kegagalan yang diamati
bukan kegagalan baru yang diperkenalkan oleh branch
development corpus.

Baseline tidak menjalankan seluruh test suite.
Akar penyebab perubahan fingerprint belum
ditetapkan secara definitif.

## Whitespace Findings

Pemeriksaan Git menemukan CRLF dan dua trailing
whitespace pada controller asli keluaran Qwen.

Temuan tersebut dipertahankan untuk menjaga
identitas byte, provenance, dan SHA-256 corpus.

Tidak dilakukan normalisasi atau formatting
terhadap sumber penelitian yang telah diikat hash.

## Evidence Integrity

Preliminary lock manifest SHA-256:

    d1c19b1912c08130e324c2e5979118f72bb73f1836c2238616d1da304d5a5348

Reproducibility archive SHA-256:

    4e652418f6fe3e0ec35877d21aaf3054d89831fd0c88d72c220301a737f2229e

Kedua fingerprint telah diverifikasi dan sesuai
dengan hasil penguncian serta pengarsipan sebelumnya.

## Integration Decision

Development corpus dan tooling dapat diajukan
untuk review melalui pull request.

Status regression keseluruhan tetap:

    NOT ALL TESTS PASSED

Enam kegagalan historis tidak dihapus, dilewati,
atau diubah agar menghasilkan status lulus.

Perbaikan package dan binding protokol A/B
direkomendasikan sebagai pekerjaan terpisah.

Merge memerlukan review dan persetujuan tim
terhadap keterbatasan yang telah didokumentasikan.

## Research Status

- Preliminary annotations: 990/990.
- Preliminary snapshot: LOCKED.
- Outstanding team reconciliations: 4.
- Independent review: NOT COMPLETED.
- Ground truth finalized: NO.
- Corpus frozen: NO.
- Held-out evaluation: NO.
- Final detector accuracy: NOT ESTABLISHED.

Label per kasus dan evidence internal tidak
dipublikasikan melalui pull request ini.
## Subsequent Publication Decision

Laporan regression testing ini merekam kondisi
commit 4d531b5 sebelum publikasi snapshot anotasi awal.

Pada tahap integrasi berikutnya, empat file JSON
snapshot anotasi awal dipublikasikan melalui
direktori labels/ untuk mendukung kolaborasi
dan evaluasi eksploratif Critic Agent.

Publikasi tidak mengubah isi, checksum,
atau status metodologis snapshot.

Label tetap berstatus preliminary AI-assisted,
bukan ground truth final atau hasil penilaian
independen secara blind.

Reviewer yang telah melihat label acuan tidak
dapat dikategorikan sebagai reviewer blind.