# Confusion matrix dari run nyata Critic `laravel-12-v3` — 7 Desember 2026

**Status:** development/formatif, label draf AI (Claude), belum direview manusia.

## Data

Dua sumber run nyata, semuanya qwen2.5:7b-instruct, suhu 0.2, `ruleset_sha256` `a8d7f960…`, diambil utuh tanpa memilih berdasarkan hasil:

1. **Sesi `start`**: seluruh 4 loop `laravel-12-v3` sampai 7 Desember 2026 (books dengan `page_count`, mahasiswa, siswa, minuman; seed 42). 15 percobaan, 13 unik.
2. **Batch terencana** (`RUN-PLAN-2026-12-07.md`, ditetapkan sebelum eksekusi): `examples/books.json`, `inventory_items.json`, `products.json` × seed 42/43/44 = 9 loop, `runs/usage-v3-2026-12-07/`. Semua selesai tanpa ERROR, semuanya BELUM LOLOS (5 `identical_code`, 4 `max_revisions`). 34 percobaan, 24 unik.

Total 49 percobaan; 12 duplikat byte-identik (sama spesifikasi dan kode, termasuk lintas seed) dihitung sekali, sehingga 37 kasus unik masuk matriks.

**Prediksi** adalah keputusan Critic yang benar-benar terjadi saat run (`history.json` per percobaan), bukan prediksi ulang. Positif berarti percobaan memiliki temuan atau test internal gagal.

**Label** (`labels.json`) ditulis dari pembacaan `controller.php` + `spec.json` terhadap teks aturan v3 dan kontrak, ditambah Pint terkunci (`pint-evidence.json`) untuk LV-G01, sebelum keputusan Critic dibuka. Untuk 24 kasus batch, label fungsional juga didukung suite acuan development terpisah (`reference-evidence.json`). Sesi `start` tidak punya suite acuan, jadi pelanggaran fungsionalnya berasal dari pembacaan kode.

## Reproduksi

```powershell
python evaluation/laravel-usage-v3/collect.py
python evaluation/laravel-usage-v3/evidence.py
python evaluation/laravel-usage-v3/evaluate.py
```

`collect.py` membutuhkan folder `runs/` asli (diabaikan Git). Salinan kode/spec yang dinilai ada di `cases/`, dan keputusan Critic di `critic.json`, sehingga `evaluate.py` dapat dijalankan tanpa `runs/`.

## Hasil

| Label acuan ↓ / Prediksi → | Bermasalah | Sesuai |
| --- | --- | --- |
| Bermasalah | TP 37 | FN 0 |
| Sesuai | FP 0 | TN 0 |

- Precision 37/37 (100%), recall 37/37 (100%), FPR 0/0 (N/A).
- Kecocokan alasan (berdasarkan ID aturan; kegagalan test internal mewakili label `spec:*`): 35 cocok, 2 sebagian (`mahasiswa_a0`, `mahasiswa_a1`).

| Sumber | Unik | TP | FN | FP | TN |
| --- | --- | --- | --- | --- | --- |
| Sesi `start` | 13 | 13 | 0 | 0 | 0 |
| Batch books_basic | 5 | 5 | 0 | 0 | 0 |
| Batch inventory_items_basic | 10 | 10 | 0 | 0 | 0 |
| Batch products_basic | 9 | 9 | 0 | 0 | 0 |

## Temuan

1. **Tidak ada controller Qwen yang sesuai.** Ke-37 kasus gagal Pint terkunci (LV-G01). Bahkan controller yang lolos penuh suite acuan (books 35/35, inventory s42 57/57, products a0 33/33) tetap bermasalah menurut v3 karena gaya. Yang paling dekat adalah `books_basic_s43_a3`, yang hanya gagal `ordered_imports`. Akibatnya FP dan TN tidak bisa terjadi dan FPR tidak terdefinisi. Recall 100% sebagian besar mencerminkan bahwa setiap kasus melanggar Pint.
2. **LV-V03 terlewat pada mahasiswa.** Qwen menambahkan `unique:mahasiswas,nim,' . $id` padahal spesifikasi tidak meminta unique. Critic hanya memeriksa LV-V03 untuk field yang unique di spesifikasi (`critic_agent/laravel_rules.py`, blok LV-V03). Penambahan unique itu sendiri juga tidak dilaporkan sebagai temuan; kasus tetap positif karena pelanggaran lain.
3. **Penjelasan LV-V03 salah sasaran ketika `Rule` tidak di-import** (siswa_a1/a2, products a1/a2 pada ketiga seed). Masalah aslinya adalah import yang hilang; test internal juga menangkapnya sebagai kegagalan update.
4. **Regresi akibat revisi (di luar matriks, relevan untuk evaluasi perbaikan).** Pada products, ketiga seed menghasilkan kode awal yang lolos 33/33 suite acuan. Setelah umpan balik LV-V03, Qwen beralih ke `Rule::unique(...)` tanpa import, dan suite acuan turun ke 20/33 sampai loop berhenti. Import `Rule` yang hilang juga muncul pada siswa setelah revisi (tanpa suite acuan untuk mengukur penurunannya). Inventory s42 bergerak sebaliknya (gaya membaik, fungsi tetap 57/57), sedangkan inventory s43/s44 tidak pernah memperbaiki `required` pada update.

## Batas klaim

37 kasus berasal dari 13 loop dan saling terkait (revisi dari kode yang sama; seed berbeda dapat menghasilkan kode awal identik), satu model dan satu suhu. Label belum direview dua manusia; sesi `start` tidak didukung suite acuan. Data ini formatif, bukan held-out. Matriks ini tidak dapat mengukur false positive karena tidak ada kasus sesuai.
