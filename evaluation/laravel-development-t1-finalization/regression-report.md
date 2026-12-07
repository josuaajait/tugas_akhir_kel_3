
# Laporan Pengujian Regresi T1

## 1. Identitas Pengujian

- Tanggal: 7 Desember 2026.
- Branch: johannes-t1-finalization.
- Snapshot: 2a3bc3a40e2d3ef9dff62b7d22380d4e26608a7f.
- Prototype: 0.5.0.
- Profile: laravel-12-v1.
- Python: 3.13.7.
- PHP: 8.3.37.
- Laravel: 12.70.2.
- PHPUnit: 11.5.57.
- Composer: 2.9.1.

## 2. Tujuan

Pengujian regresi dilakukan untuk memeriksa kompatibilitas
implementasi Critic Agent setelah pemulihan environment,
mengidentifikasi penyebab kegagalan pengujian, serta
memverifikasi bahwa evidence historis tetap terpelihara.

Pengujian tidak bertujuan mengubah definisi keberhasilan
controller atau melakukan eksperimen A/B final.

## 3. Cakupan Pengujian

Test suite pada direktori tests/ terdiri atas 34 modul
Python dengan total 297 test case.

Cakupan pengujian meliputi:

- Fondasi sistem dan model client.
- CLI dan terminal presentation.
- Static analysis.
- Laravel compliance rules.
- Pint integration.
- Dynamic testing dan sandbox.
- Revision dan feedback.
- Resource harness.
- Reference evaluator.
- Pilot experiment tooling.
- A/B protocol, execution, dan reporting.
- Final evaluation package.
- Provenance dan integritas artefak.
- Atomic JSON writing.

Audit source dilakukan secara mendalam terhadap 22 modul.
Sebanyak 12 modul lainnya diperiksa melalui screening
pola eksekusi dan operasi file.

Audit tersebut bukan pembuktian keamanan runtime
seluruh implementasi.

## 4. Baseline Sebelum Pemulihan

| Indikator | Hasil |
| --- | ---: |
| Total tests | 297 |
| Passed | 258 |
| Failures | 16 |
| Errors | 17 |
| Skipped | 6 |
| Pass rate | 86.87% |

Environment sebelumnya menggunakan PHP host 8.1.10
dan belum memiliki dependency Laravel yang diperlukan.

## 5. Regression Setelah Environment Recovery

Pengujian dilakukan pada repository utama setelah
pemulihan PHP, SQLite, Composer, dan Laravel vendor.

| Indikator | Hasil |
| --- | ---: |
| Total tests | 297 |
| Passed | 290 |
| Failures | 6 |
| Errors | 0 |
| Skipped | 1 |
| Pass rate | 97.64% |
| Durasi | 126.551 detik |
| Exit code | 1 |

Sebanyak 17 error tidak lagi muncul setelah environment
berhasil dipulihkan.

Sebanyak 1569 tracked file dalam cakupan pemeriksaan
memiliki fingerprint identik sebelum dan sesudah
pengujian.

Enam failure tersisa berkaitan dengan fingerprint
historis final-v1 dan A/B protocol integrity.

## 6. Investigasi Fingerprint Final-v1

Fingerprint paket yang tercatat pada manifest historis:

    f2b648aeb042f4edcbb46b1b0160c87f93c326d084009cbc6de2f0f121e4a9b7

Fingerprint aktual pada repository utama:

    a69933e39b8f904a719dc030679ceae769eecd1161f4cbd57a88f305bf9377f9

Pemeriksaan terhadap 640 tracked file pada direktori
evaluation/final-v1 tidak menemukan perbedaan byte
terhadap Git HEAD.

Manifest historis menyediakan dua inventaris:

- source_hashes.
- canonical_source_hashes.

Masing-masing memiliki 650 entri yang meliputi
file paket serta dependency eksternal.

Hasil pemeriksaan:

| Indikator | Jumlah |
| --- | ---: |
| Historical raw matches | 622 |
| Historical raw mismatches | 28 |
| Canonical matches | 650 |
| Canonical mismatches | 0 |
| Missing files | 0 |
| Reconstructable mismatches | 28 |
| Unresolved mismatches | 0 |

Seluruh 28 mismatch dapat direkonstruksi melalui
konversi LF menjadi CRLF tanpa mengubah isi lainnya.

## 7. Akar Permasalahan

Implementasi package_manifest menghitung fingerprint
individual menggunakan raw file bytes.

Canonical fingerprint dihitung dengan melakukan
normalisasi CRLF menjadi LF.

Namun, package fingerprint historis diturunkan dari
inventaris raw fingerprint, bukan canonical fingerprint.

Akibatnya, perubahan representasi line ending dapat
mengubah package fingerprint meskipun canonical
content tetap identik.

Internal dan reference suite fingerprint juga diturunkan
dari package fingerprint tersebut.

Perbedaan raw fingerprint menyebabkan A/B protocol
integrity gate menolak binding historis.

Waktu dan proses pasti terjadinya normalisasi line
ending pada paket historis belum dapat ditentukan.

## 8. Rekonstruksi Worktree Terisolasi

Rekonstruksi dilakukan menggunakan detached Git worktree
berbasis snapshot 2a3bc3a.

Direktori lokal:

    D:\Perkuliahan\t1-finalv1-replay-20261207-093313

Repository utama tidak digunakan sebagai target
perubahan representasi byte.

Sebanyak 28 file direkonstruksi, terdiri atas:

| Kelompok file | Jumlah |
| --- | ---: |
| Control catalogs | 5 |
| Internal dan reference suites | 2 |
| Profiles | 5 |
| Review files | 5 |
| Specifications | 5 |
| Traceability files | 5 |
| final_validation.py | 1 |
| Total | 28 |

Setiap file diverifikasi terhadap fingerprint historis
sebelum dan sesudah rekonstruksi.

Tidak dilakukan perubahan expected hash, manifest,
test assertion, atau protocol integrity gate.

Hasil rekonstruksi:

- Historical raw fingerprint: 650/650.
- Historical package fingerprint: MATCH.
- Package verification: 5/5 resource.
- Protocol binding: 20/20 MATCH.

## 9. Pemulihan Evidence dan Dependency

Direktori docs/ termasuk dalam Git ignore sehingga
evidence lokal tidak ikut dibuat saat worktree checkout.

Evidence disalin dari repository utama dengan
verifikasi SHA-256.

Dependency Laravel disalin dari vendor yang sebelumnya
telah dipulihkan dan diverifikasi.

| Komponen | Jumlah file | Perbedaan |
| --- | ---: | ---: |
| Laravel vendor | 7498 | 0 |
| Local evidence | 26 | 0 |

Tidak dilakukan Composer update atau pengubahan
composer.lock pada worktree.

## 10. Verifikasi Historical A/B Protocol

| Indikator | Hasil |
| --- | --- |
| Binding matches | 20/20 |
| Integrity | VERIFIED |
| Status | BLOCKED |
| Ready for final | False |
| Planned pairs | 20 |
| Pending requirements | 13 |
| Exit code | 0 |

Status BLOCKED merupakan hasil yang sesuai karena
protokol masih membutuhkan independent human review,
keputusan metodologi, konfigurasi final, dan freeze.

Keberhasilan integrity verification tidak memberikan
otorisasi pelaksanaan eksperimen final.

## 11. Targeted Regression

Enam pengujian yang gagal pada repository utama
dijalankan ulang pada worktree rekonstruksi.

| ID | Pengujian | Hasil |
| --- | --- | --- |
| REG-01 | Package fingerprint preservation | PASS |
| REG-02 | Draft status and review gate | PASS |
| REG-03 | Configuration and review separation | PASS |
| REG-04 | Draft protocol integrity | PASS |
| REG-05 | External review fixture | PASS |
| REG-06 | Original package fingerprint | PASS |

Hasil:

- Total: 6.
- Passed: 6.
- Failures: 0.
- Errors: 0.
- Durasi: 15.401 detik.
- Exit code: 0.

Hasil tersebut mendukung kesimpulan bahwa enam
kegagalan awal disebabkan oleh ketidakcocokan
representasi byte historis.

## 12. Full Regression Replay Pertama

| Indikator | Hasil |
| --- | ---: |
| Total tests | 297 |
| Passed | 295 |
| Failures | 1 |
| Errors | 0 |
| Skipped | 1 |
| Pass rate | 99.33% |
| Durasi | 252.333 detik |
| Exit code | 1 |

Satu failure baru ditemukan pada:

    test_final_package.FinalPackageTests.
    test_legacy_fingerprints_unchanged

File terkait:

    evaluation/resource-reference/ResourceReferenceTest.php

Expected SHA-256:

    3d47593df91cf90d90472c2a8922eb4528f1f216bd0ab2725a39b314eb022413

Actual SHA-256 pada worktree:

    c060ed6c9eaa27e3c7b1137f170aa3691e9d03a317334d4e624292093565e4ea

File repository utama menggunakan CRLF dan cocok
dengan expected fingerprint.

File worktree menggunakan LF.

Canonical bytes kedua file terbukti identik.

## 13. Pemulihan Legacy Fingerprint

File legacy dipulihkan pada worktree menggunakan
representasi byte dari repository utama yang telah
diverifikasi terhadap expected fingerprint.

File tersebut tidak termasuk dalam inventaris
650 source final-v1.

Total file yang direkonstruksi pada worktree
menjadi 29 file.

Pengujian ulang test_final_package.py menghasilkan:

- Total: 5.
- Passed: 5.
- Failures: 0.
- Errors: 0.
- Durasi: 16.768 detik.
- Exit code: 0.

## 14. Full Regression Confirmation

Sebelum pengujian akhir, dilakukan verifikasi:

- Final-v1 historical sources: 650/650.
- Legacy historical sources: 5/5.
- Historical fingerprint mismatches: 0.

Hasil pengujian akhir:

| Indikator | Hasil |
| --- | ---: |
| Total tests | 297 |
| Passed | 296 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 1 |
| Overall pass rate | 99.66% |
| Non-skipped pass rate | 100% |
| Durasi | 411.876 detik |
| Exit code | 0 |

Seluruh hasil tersebut diperoleh melalui satu
pelaksanaan full regression suite.

Hasil tidak diperoleh dengan menggabungkan test
yang lulus dari beberapa pelaksanaan berbeda.

## 15. Skipped Test

Satu pengujian yang dilewati:

    test_laravel_rules.LocalPintCrossCheck.
    test_fixture_is_pint_clean

Pengujian memerlukan environment variable
CRITIC_LOCAL_PINT yang menunjuk pada executable
Pint dengan versi yang telah dipastikan.

Local Pint cross-check tidak diaktifkan.

Pengujian Pint lainnya dalam test suite tetap
dijalankan sesuai hasil regression.

Skipped test tidak dihitung sebagai passed test.

## 16. Perbandingan Hasil

| Tahap | Passed | Failures | Errors | Skipped |
| --- | ---: | ---: | ---: | ---: |
| Sebelum recovery | 258 | 16 | 17 | 6 |
| Setelah recovery | 290 | 6 | 0 | 1 |
| Replay pertama | 295 | 1 | 0 | 1 |
| Confirmation | 296 | 0 | 0 | 1 |

Peningkatan pass rate keseluruhan dari baseline
ke confirmation adalah sekitar 12.79 poin persentase.

## 17. Integritas Setelah Pengujian

| Pemeriksaan | Jumlah file | Perbedaan |
| --- | ---: | ---: |
| Tracked files pada worktree | 1796 | 0 |
| Local evidence pada worktree | 26 | 0 |

Pemeriksaan dilakukan melalui perbandingan path
dan SHA-256 sebelum dan sesudah pengujian.

Pemeriksaan Git repository utama tidak menemukan
perubahan source produksi pada direktori:

- critic_agent.
- harness.
- tests.

Stash historis tetap dipertahankan.

File untracked yang tidak berkaitan dengan finalisasi
tidak disertakan dalam perubahan.

## 18. Evidence Pengujian

Arsip evidence:

    evidence/regression-evidence.zip

Arsip berisi log pengujian dan manifest pemeriksaan
integritas sebelum serta sesudah regression.

Log utama:

- full-regression-initial.log.
- final-v1-targeted-regression.log.
- full-regression-replay.log.
- full-regression-confirmation.log.

SHA-256 log confirmation:

    136f8a99ce864cb798cd4da15e6ea61f864db50faa7a81453ba13bbdf33d1acd

SHA-256 log replay pertama:

    3ad81aea0bd6c85db47f4bcd4db8885787c96175ae1c7fde7e5e7ede68c4964f

SHA-256 targeted regression log:

    668d913a88f2ab866d415d1839ffec8aab552315987c561f085e3fa569447d90

Output targeted legacy regression tercatat dalam
transkrip terminal, bukan log mentah terpisah.

## 19. Keterbatasan

- Full regression confirmation dilakukan pada
  worktree dengan representasi byte historis
  yang telah direkonstruksi.
- Repository utama masih memiliki enam failure
  terkait kompatibilitas raw fingerprint final-v1.
- Belum diterapkan solusi kompatibilitas permanen
  terhadap perubahan line ending lintas environment.
- Evidence lokal berada pada direktori yang
  diabaikan oleh Git dan membutuhkan penyediaan
  terpisah saat checkout baru.
- Satu local Pint cross-check belum dijalankan.
- Environment PHP berbeda dari environment
  pada pelaksanaan historis sebelumnya.
- Regression testing tidak membuktikan efektivitas
  perbaikan controller oleh LLM.
- Kelulusan unit test dan integration test tidak
  menggantikan validasi fungsional paket evaluasi
  melalui eksperimen terkontrol.
- Independent human review dan eksperimen final
  tetap belum diselesaikan.

## 20. Kesimpulan

Pemulihan environment dan rekonstruksi fingerprint
historis berhasil memulihkan pengujian regresi
Critic Agent pada worktree terisolasi.

Full regression confirmation menghasilkan
296 passed, 0 failures, 0 errors, dan 1 skipped
dari total 297 test case.

Seluruh tracked file dan evidence dalam cakupan
pemeriksaan tetap identik selama pengujian akhir.

Status regression repository utama:
FAIL - known historical fingerprint incompatibility.

Status historical regression replay:
PASS - 296 passed, 1 skipped.

Tidak dilakukan perubahan terhadap expected hash
atau pelonggaran mekanisme validasi.

Tahap selanjutnya:
T1.6 - Verifikasi kompatibilitas final-v1 dan final-v2.