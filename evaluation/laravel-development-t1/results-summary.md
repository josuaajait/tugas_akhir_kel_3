## T1 — Pengujian Nyata Profil Laravel 12

Tanggal pelaksanaan: 4 Desember 2026

Status: Pengujian development selesai; validasi baseline historis masih tertunda.

### Tujuan

Memverifikasi integrasi Qwen2.5-7B-Instruct, pemeriksaan sintaks dan struktur, Laravel Rules, PHPUnit, Laravel Pint, mekanisme feedback, serta loop self-debugging menggunakan profil laravel-12-v1.

### Konfigurasi Pengujian

- Prototype: 0.5.0
- Model: qwen2.5:7b-instruct
- Kuantisasi: Q4_K_M
- Ollama: 0.40.19
- Python: 3.13.7
- PHP host: 8.1.10
- Docker Engine: 29.9.2
- Laravel Pint: 1.32.3
- Preset Pint: laravel
- Temperature: 0.2
- Seed: 42
- Context window: 8192
- Num predict: 4096
- Maksimal revisi: 3
- Feedback limit: 5
- Ruleset: laravel-12-v1

Ruleset SHA-256:

`be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44`

Pint table SHA-256:

`dec22395fc2a1fa5d623743533fd10bce3e1bf1b17fa9cdd54b1723c96474219`

Pint image ID:

`sha256:3f608763fb4d4eb12e7b13bdfe43ab5b8fa9d64512ed323347ea8f704c5fdd80`

### Verifikasi Environment

- Doctor: READY.
- Unit test Laravel Rules: 20 test, 19 lulus, 1 skipped.
- Tidak terdapat failure maupun error pada unit test khusus Laravel Rules.
- Docker image Laravel Pint berhasil dibangun dengan exit code 0.
- Versi Pint berhasil diverifikasi sebagai 1.32.3.

### Hasil Pengujian

| Resource | Internal awal | Internal akhir | Pelanggaran awal | Pelanggaran akhir | Revisi | Status |
|---|---|---|---|---|---|---|
| Products | 14/14 | 10/14 | 18 | 3 | 3 | BELUM LOLOS |
| Books | 12/12 | 12/12 | 14 | 1 | 3 | BELUM LOLOS |
| Inventory Items | 11/16 | 11/16 | 18 | 18 | 1 | BELUM LOLOS |
| Notes | 13/14 | 14/14 | 16 | 2 | 3 | BELUM LOLOS |

Hasil akhir pada percobaan yang berhenti karena kode identik menggunakan hasil pemeriksaan terakhir yang benar-benar dijalankan.

Distribusi status:

- LOLOS: 0
- BELUM LOLOS: 4
- ERROR: 0
- Total run: 4
- Total percobaan yang diperiksa: 12
- Percobaan identik tanpa pengujian ulang: 2

### Analisis Products

Products berhasil mengurangi pelanggaran standar Laravel dari 18 menjadi 3. Akan tetapi, terjadi functional regression dari 14/14 menjadi 10/14 test internal. Empat kegagalan pada operasi update berkaitan dengan class Rule yang tidak berhasil diresolusikan. Loop berhenti dengan alasan identical_code pada revisi ketiga.

### Analisis Books

Books mempertahankan kelulusan seluruh 12 test internal selama proses revisi. Jumlah pelanggaran standar berkurang dari 14 menjadi 1. Pelanggaran terakhir adalah ordered_imports dari Laravel Pint. Loop berhenti karena max_revisions.

### Analisis Inventory Items

Inventory Items memperoleh 11/16 test internal dan 18 pelanggaran standar Laravel. Lima kegagalan fungsional berkaitan dengan operasi update dan validasi field wajib. Seluruh slot feedback digunakan untuk kegagalan dinamis. Model menghasilkan kode identik pada revisi pertama sehingga loop berhenti dengan alasan identical_code.

### Analisis Notes

Pengujian Notes dilakukan melalui interactive mode. Validasi input, pembuatan spesifikasi, build harness, pemeriksaan kesiapan Docker, generasi controller, dan loop self-debugging berhasil dijalankan.

Kelulusan test internal meningkat dari 13/14 menjadi 14/14. Kegagalan awal pada destroy berkaitan dengan pemanggilan method ResponseFactory::status yang tidak tersedia.

Pelanggaran standar berkurang dari 16 menjadi 2. Pelanggaran terakhir adalah ordered_imports dan no_whitespace_in_blank_line. Loop berhenti karena max_revisions.

### Frekuensi Temuan Standar Laravel

| Rule ID | Frekuensi |
|---|---:|
| LV-E01 | 36 |
| LV-G01 | 34 |
| LV-G05 | 23 |
| LV-V03 | 3 |
| LV-V02 | 1 |
| Total | 97 |

Frekuensi menghitung seluruh kemunculan temuan pada percobaan yang benar-benar diperiksa, bukan jumlah aturan unik.

### Frekuensi Temuan Laravel Pint

| Pint fixer | Frekuensi |
|---|---:|
| ordered_imports | 12 |
| blank_line_before_statement | 9 |
| not_operator_with_successor_space | 6 |
| single_blank_line_at_eof | 4 |
| no_whitespace_in_blank_line | 2 |
| concat_space | 1 |
| Total | 34 |

### Temuan Awal untuk T5

| Resource | Total temuan sebelum revisi | Masuk feedback | Terpotong |
|---|---:|---:|---:|
| Products | 39 | 15 | 24 |
| Books | 18 | 9 | 9 |
| Inventory Items | 23 | 5 | 18 |
| Notes | 28 | 12 | 16 |
| Total | 108 | 41 | 67 |

Sebanyak 62,04% kemunculan temuan tidak masuk ke feedback yang diarsipkan karena pembatasan jumlah temuan. Tujuh dari sepuluh percobaan yang menghasilkan feedback memiliki lebih dari lima temuan.

Tiga temuan akhir pada Books dan Notes tidak dimasukkan dalam perhitungan tersebut karena tidak terdapat revisi berikutnya.

Hasil awal menunjukkan bahwa pengelompokan temuan berdasarkan akar masalah layak dipertimbangkan. Beberapa kegagalan pengujian memiliki penyebab yang sama dan menggunakan beberapa slot feedback.

Perubahan feedback limit maupun mekanisme pengelompokan belum diterapkan. Keputusan akhir memerlukan pembahasan kelompok dan pengujian development tambahan. Kesesuaian feedback dengan prompt aktual juga perlu diverifikasi.

### Lokasi Evidence

Products:

`runs/20261204T081134Z_loop_3f500b32b77d48dcb4f44f2c4b8f281e`

Books:

`runs/20261204T083143Z_loop_5213303ac273492690a18055b01438b5`

Inventory Items:

`runs/20261204T084308Z_loop_c6ed6419f2334394b6ff23b987e3745c`

Notes:

`runs/20261204T085356Z_interactive_ab1e4fca5bc74d01a67c57b441bbc0ff/runs/20261204T085513Z_loop_2819430d58b446848fe56dbb069739ce`

Seluruh controller, prompt, respons model, manifest, riwayat percobaan, dan feedback asli dipertahankan.

### Keterbatasan dan Permasalahan Terbuka

- Fingerprint gabungan paket historis final-v1 belum sesuai dengan expected hash.
- Integritas fingerprint final-v2 belum selesai diverifikasi.
- Fingerprint legacy berdasarkan evidence historis telah berhasil dipulihkan.
- Pengujian ulang keseluruhan 297 unit test belum diselesaikan.
- Dependency Composer pada host belum dipulihkan.
- Terdapat perbedaan prototype_source_sha256 antara Products dan resource lainnya yang belum diinvestigasi.
- Pengujian ini menggunakan internal test suite, bukan evaluasi reference suite independen.
- Tidak ada controller yang mencapai kelulusan gabungan fungsi dan standar Laravel.
- Belum terdapat evaluasi formal terhadap akurasi pendeteksian aturan Laravel.
- Jumlah eksperimen masih terbatas sehingga hasil tidak dapat digeneralisasikan.

### Kesimpulan

Integrasi profil laravel-12-v1 telah berhasil diuji menggunakan empat skenario development tanpa status akhir ERROR. Critic Agent mampu menjalankan pemeriksaan statis, pengujian fungsional, pemeriksaan gaya kode, pembuatan feedback, dan penghentian loop.

Meskipun tiga resource mengalami penurunan jumlah pelanggaran standar Laravel, seluruh resource masih berstatus BELUM LOLOS. Hasil pengujian ini digunakan sebagai evidence pengembangan dan dasar pengerjaan T3, T4, serta T5, bukan sebagai hasil evaluasi final penelitian.
