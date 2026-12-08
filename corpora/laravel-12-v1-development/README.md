
# Laravel 12 Development Corpus - T3

## Tujuan

Korpus ini digunakan untuk mengevaluasi kemampuan
Critic Agent dalam mendeteksi pelanggaran aturan
controller REST API Laravel 12 pada tahap pengembangan.

Korpus awal menggunakan profil laravel-12-v1 dan
dikembangkan lebih lanjut berdasarkan rubrik
laravel-12-v4 yang telah disetujui pada 7 Desember 2026.

Korpus bukan dataset held-out dan belum menjadi
ground truth final untuk evaluasi penelitian.

## Komposisi Corpus

| Origin | Controller |
|---|---:|
| Synthetic | 25 |
| Edge cases | 8 |
| Qwen | 12 |
| Total | 45 |

Synthetic merupakan controller yang dirancang untuk
menguji kepatuhan dan pelanggaran terhadap aturan.

Edge cases digunakan untuk menguji kasus batas dan
keterbatasan implementasi yang ditemukan pada T2.

Qwen merupakan keluaran asli eksperimen T1 yang
dipertahankan tanpa modifikasi.

Setiap controller memiliki spesifikasi resource dan
fingerprint SHA-256 untuk menjaga keterlacakan.

## Rubrik Penilaian

Rubrik yang digunakan adalah laravel-12-v4.

Jumlah aturan: 22.

- 8 aturan mandatory.
- 12 aturan advisory.
- 2 aturan mixed.

Kategori label anotasi:

- COMPLIANT: aturan terpenuhi.
- VIOLATED: ditemukan pelanggaran aturan.
- NOT_APPLICABLE: aturan tidak berlaku.
- UNDETERMINED: bukti belum mencukupi untuk menentukan label.

Status detector seperti NOT_EVALUATED dan ERROR
tidak disamakan dengan label anotasi referensi.

## Metodologi Pembentukan Corpus

Tahapan pembentukan corpus:

- Inventarisasi controller dan spesifikasi.
- Verifikasi integritas sumber menggunakan SHA-256.
- Penyusunan anotasi awal berbantuan AI.
- Audit anotasi berdasarkan rubrik.
- Verifikasi sintaks menggunakan PHP lint.
- Verifikasi style menggunakan Laravel Pint.
- Rekonsiliasi hasil anotasi dengan bukti alat.
- Penerapan interpretasi aturan yang telah disetujui.
- Penyusunan paket penilaian independen.
- Export workbook untuk validasi awal peneliti.
- Audit dan persetujuan keputusan validasi awal.
- Validasi, import, dan penguncian snapshot.
- Pengarsipan bukti reproduksibilitas.

Validasi awal dilakukan dengan bantuan AI dan
persetujuan peneliti pada 8 Desember 2026.

Validasi tersebut bukan anotasi independen secara blind.

## Hasil Verifikasi Alat

### PHP lint

| Hasil | Controller |
|---|---:|
| Valid syntax | 44 |
| Invalid syntax | 1 |
| Total | 45 |

### Laravel Pint

Laravel Pint versi 1.32.3 dengan preset laravel.

| Hasil | Controller |
|---|---:|
| Compliant | 25 |
| Violated | 19 |
| Excluded due to invalid syntax | 1 |
| Total | 45 |

Bukti PHP lint dan Pint digunakan untuk mendukung
anotasi aturan yang relevan.

Bukti tersebut tidak membuktikan seluruh perilaku
runtime controller maupun kepatuhan semua aturan.

## Hasil Validasi Awal

Jumlah pasangan controller dan aturan:

45 x 22 = 990 anotasi.

| Label | Reference | Preliminary |
|---|---:|---:|
| COMPLIANT | 849 | 855 |
| VIOLATED | 68 | 62 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 20 | 20 |
| Total | 990 | 990 |

| Decision | Count |
|---|---:|
| ACCEPT | 984 |
| REVISE | 6 |
| PENDING | 0 |

Seluruh keputusan validasi awal telah tercatat.

Tingkat penyelesaian anotasi sebesar 100% tidak
menunjukkan akurasi detector sebesar 100%.


## Preliminary Revisions and Reconciliations

Sebanyak enam label direvisi berdasarkan hasil
validasi awal peneliti.

Label referensi sebelumnya tetap dipertahankan
sebagai bagian dari riwayat anotasi.

Empat keputusan interpretasi masih membutuhkan
ratifikasi tim.

Rincian perubahan label dan rekonsiliasi per kasus
tersedia dalam direktori labels/.


## Data Publication Policy

Repository penelitian tetap bersifat public.

Snapshot anotasi awal dipublikasikan untuk mendukung
kolaborasi pengembangan dan evaluasi eksploratif
Critic Agent.

File yang tersedia pada direktori labels/:

- preliminary-labels.json
- pending-reconciliations.json
- import-manifest.json
- lock-manifest.json

Keempat file merupakan salinan snapshot anotasi awal
yang dipertahankan tanpa perubahan isi dan checksum.

Snapshot berisi 990 anotasi dari 45 controller
berdasarkan 22 aturan Laravel v4.

Label tersebut bukan ground truth final dan bukan
hasil penilaian independen secara blind.

Publikasi label sebelum penilaian independen selesai
menimbulkan risiko paparan label acuan kepada reviewer.

Reviewer yang telah melihat label acuan tidak dapat
dikategorikan sebagai reviewer blind untuk corpus ini.

Workbook anotasi dan arsip reproduksibilitas
tetap disimpan secara internal.

## Preliminary Review Tooling

| Tool | Responsibility |
|---|---|
| validate_preliminary_review_v4.py | Validasi workbook dan sumber |
| import_preliminary_review_v4.py | Import keputusan menjadi JSON |
| lock_preliminary_review_v4.py | Penguncian snapshot awal |
| archive_preliminary_review_v4.py | Verifikasi dan pengarsipan bukti |

Tooling menggunakan Python dan openpyxl.

Seluruh proses menjaga data referensi asli dan
menolak overwrite hasil yang telah dibuat.

## Dependencies

- Python 3.11 atau lebih baru.
- openpyxl 3.1.5.

Dependency openpyxl hanya diperlukan untuk tooling
preliminary review dan automated testing terkait.

Instalasi dari root repository:

    python -m pip install -r corpora/laravel-12-v1-development/requirements-review.txt

## Execution

Jalankan dari root repository.

Validasi workbook:

    python corpora/laravel-12-v1-development/tools/validate_preliminary_review_v4.py

Import keputusan:

    python corpora/laravel-12-v1-development/tools/import_preliminary_review_v4.py

Penguncian snapshot:

    python corpora/laravel-12-v1-development/tools/lock_preliminary_review_v4.py

Pengarsipan:

    python corpora/laravel-12-v1-development/tools/archive_preliminary_review_v4.py

Importer, locker, dan archiver menolak overwrite.

Jangan menghapus hasil penelitian hanya untuk
menjalankan kembali program. Gunakan salinan
environment penelitian yang terpisah.

## Automated Testing

    python -m unittest discover -s tests -p "test_preliminary_review*.py" -v

| Component | Passed |
|---|---:|
| Validator | 12 |
| Importer | 5 |
| Locker | 5 |
| Archiver | 9 |
| Total | 31 |

Pengujian menggunakan fixture sintetis dan
temporary directory.

Pengujian meliputi integritas sumber, konsistensi
label, kelengkapan metadata, duplikasi anotasi,
perubahan checksum, dan perlindungan overwrite.

Hasil tersebut merupakan pengujian tooling,
bukan pengukuran akurasi deteksi Critic Agent.

## Evidence Location

Bukti internal disimpan pada:

    work/laravel-t3-review/human-validation/

Direktori utama:

- preliminary-import-v4/
- preliminary-locked-v4/
- reproducibility-v4/

Arsip:

    laravel-v4-preliminary-review-evidence.zip

Jumlah file sumber dalam arsip: 81.

Arsip juga memuat manifest inventaris dan checksum.

## Evidence Fingerprints

Preliminary lock manifest SHA-256:

    d1c19b1912c08130e324c2e5979118f72bb73f1836c2238616d1da304d5a5348

Reproducibility archive SHA-256:

    4e652418f6fe3e0ec35877d21aaf3054d89831fd0c88d72c220301a737f2229e

Arsip dibuat berdasarkan HEAD 44fecce dengan
source code archiver yang disertakan dalam arsip.

Automated test archiver ditambahkan setelah
pembuatan arsip tersebut.

Fingerprint digunakan untuk memverifikasi bahwa
bukti penelitian tidak mengalami perubahan.

## Research Limitations

- Anotasi merupakan validasi awal berbantuan AI.
- Peneliti telah melihat anotasi sebelumnya.
- Penilaian oleh reviewer independen belum selesai.
- Empat rekonsiliasi membutuhkan ratifikasi tim.
- Terdapat 20 label UNDETERMINED.
- Korpus bukan dataset held-out.
- Pengujian tooling bukan evaluasi akurasi detector.
- Arsip tidak memuat seluruh environment penelitian.
- Checksum mendukung verifikasi integritas, bukan
  menjamin bahwa file tidak dapat diubah.
- Evaluasi akurasi final memerlukan ground truth
  dan protokol evaluasi yang telah disahkan.

Arsip internal tidak boleh diberikan kepada
reviewer independen karena mengandung label acuan.

## Current Status

| Item | Status |
|---|---|
| Corpus inventory | COMPLETE |
| Reference annotation | COMPLETE |
| Preliminary researcher review | COMPLETE |
| Preliminary review snapshot | LOCKED |
| Reproducibility archive | CREATED AND VERIFIED |
| Preliminary tooling tests | 31 PASSED |
| Independent review | NOT COMPLETED |
| Team ratification | OUTSTANDING |
| Ground truth finalized | NO |
| Corpus frozen | NO |
| Held-out corpus | NO |

Korpus historis serta evidence T1 dan T2 tetap
dipertahankan tanpa perubahan.

## Regression Testing and Integration

Regression testing pada 8 Desember 2026:

- Total tests: 554.
- Passed: 547.
- Failed: 6.
- Skipped: 1.
- Historical failures reproduced on main: 6/6.

Seluruh pengujian tooling T3 dan T5 berhasil.

Regression testing keseluruhan belum sepenuhnya
lulus karena masalah historis fingerprint dan
binding protokol A/B.

Laporan pengujian lengkap tersedia pada
[regression-report.md](regression-report.md).

Integrasi development corpus tidak berarti
ground truth final atau detector v4 telah
dinyatakan siap produksi.