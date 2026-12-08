# Evaluasi komponen detektor Laravel v4

Run utama mengevaluasi 45 controller dan 22 ID aturan, dengan 990 prediksi unik dan 990 pasangan evaluasi. SHA-256 ruleset adalah `a480e25a93f307fb586daa2c2642f3bcfd1979ca3eb174fa2508b2d93a1e1438`. SHA-256 lingkungan adalah `e2df43146c9f3d937d74d1da66260d2cd4357e281e385afaeb6ed1f197f2845c`. Label acuan dibaca setelah tahap prediksi. Kandidat tidak dieksekusi dan tes dinamis tidak dijalankan.

## Distribusi dan metrik

| Status internal | Jumlah | Status evaluator |
|---|---:|---|
| COMPLIANT | 795 | COMPLIANT |
| VIOLATED | 55 | VIOLATED |
| NOT_APPLICABLE | 53 | NOT_EVALUATED |
| NOT_EVALUATED | 87 | NOT_EVALUATED |
| ERROR | 0 | ERROR |

Pint mencatat 25 `PASSED_STYLE`, 19 `FAILED_STYLE`, satu `NOT_EXECUTED` karena PHP tidak valid, dan nol `ERROR`. Acuan terkunci berisi 855 COMPLIANT, 62 VIOLATED, 53 NOT_APPLICABLE dan 20 UNDETERMINED.

| Metrik | Tingkat aturan | Tingkat controller |
|---|---:|---:|
| TP / FP / TN / FN | 55 / 0 / 795 / 0 | 41 / 0 / 0 / 0 |
| Precision | 100,0000% (55/55) | 100,0000% (41/41) |
| Recall | 100,0000% (55/55) | 100,0000% (41/41) |
| Full reference recall | 88,7097% (55/62) | 100,0000% (41/41) |
| FPR | 0,0000% (0/795) | N/A (0/0) |
| F1 | 100,0000% (110/110) | 100,0000% (82/82) |
| Accuracy | 100,0000% (850/850) | 100,0000% (41/41) |
| Prediction coverage | 92,6936% (850/917) | 91,1111% (41/45) |
| Overall scored coverage | 85,8586% (850/990) | 91,1111% (41/45) |

Confusion matrix memakai pasangan dengan acuan dan prediksi biner. Sebanyak 140 pasangan dikeluarkan, terdiri dari 53 acuan tidak applicable, 20 acuan undetermined dan 67 acuan biner dengan prediksi tidak terperiksa, termasuk tujuh pelanggaran. Tidak ada pasangan ERROR. Agregasi controller memakai kebijakan eksploratif keberadaan minimal satu pelanggaran aturan. Prediksi tanpa pelanggaran dan dengan status nonbiner tetap tidak terperiksa menurut fungsi agregasi historis. Empat controller acuan patuh berada dalam kondisi tersebut, sehingga FPR tingkat controller tidak terdefinisi.

| Aturan | TP | TN | Acuan biner diperiksa/total | Pelanggaran belum terperiksa |
|---|---:|---:|---:|---:|
| LV-S01 | 1 | 44 | 45/45 | 0 |
| LV-S02 | 1 | 43 | 44/44 | 0 |
| LV-S03 | 1 | 43 | 44/44 | 0 |
| LV-S04 | 1 | 42 | 43/44 | 0 |
| LV-S05 | 1 | 42 | 43/44 | 0 |
| LV-S06 | 1 | 42 | 43/44 | 0 |
| LV-S07 | 1 | 42 | 43/44 | 0 |
| LV-V01 | 2 | 34 | 36/44 | 0 |
| LV-V02 | 1 | 35 | 36/44 | 1 |
| LV-V03 | 2 | 29 | 31/36 | 4 |
| LV-V04 | 1 | 36 | 37/44 | 0 |
| LV-V05 | 0 | 0 | 0/0 | 0 |
| LV-I01 | 2 | 32 | 34/44 | 2 |
| LV-I02 | 1 | 34 | 35/44 | 0 |
| LV-E01 | 7 | 36 | 43/44 | 0 |
| LV-E02 | 1 | 42 | 43/44 | 0 |
| LV-E03 | 2 | 35 | 37/44 | 0 |
| LV-R01 | 3 | 40 | 43/44 | 0 |
| LV-R02 | 1 | 42 | 43/44 | 0 |
| LV-R03 | 1 | 42 | 43/44 | 0 |
| LV-G01 | 19 | 25 | 44/44 | 0 |
| LV-G05 | 5 | 35 | 40/44 | 0 |

| Asal | TP/TN aturan | Cakupan aturan | Pelanggaran belum terperiksa | TP controller | Cakupan controller |
|---|---:|---:|---:|---:|---:|
| Sintetis | 24/458 | 482/505 | 1 | 22 | 22/25 |
| Edge case | 8/158 | 166/168 | 1 | 7 | 7/8 |
| Qwen | 23/179 | 202/244 | 5 | 12 | 12/12 |

FP dan FN bernilai nol di setiap kelompok rule-level yang diperiksa. LV-V05 tidak memiliki acuan biner pada korpus ini. Cakupan LV-S01 dan LV-G01 terhadap acuan biner menggunakan alat yang sama dengan pemeriksaan acuan.

## Jejak integritas

Runner, evaluator dan comparison mengaudit checksum input/output, 45 receipt, binding sumber, dan distribusi. Evaluator dan audit aritmetika terpisah merekonsiliasi 990 baris, 45 controller, confusion matrix, rumus metrik, serta agregasi per aturan dan asal. Artefak utama berada di bawah `work/laravel-t3-review/`.

| Berkas | SHA-256 |
|---|---|
| `component-detector-v4/predictions-v4.json` | `bf8e56664e644e45cbf25b65a163550b125855490ea2e8dbe5928050c526287e` |
| `component-detector-v4/run-manifest.json` | `15bf65deabd53f764cbbf71eeebfa747cdf5bf9bd02e90a9e323f64cd3e46103` |
| `component-detector-v4-evaluation/evaluation-v4.json` | `50c29e566053a60600ecad6d7f454af67f474919d9104905b788943aec813d8c` |
| `component-detector-v4-evaluation/evaluation-manifest.json` | `77858e525fea01485fd2b7a46e77762aa86dce549b5a2f78fa72109119b1d472` |

## Iterasi formatif 02

Setelah run utama, empat fixture independen dari korpus menguji kembali pemeriksaan asal payload sebelum validasi. Perubahan mempertahankan deteksi urutan LV-V01 dan melanjutkan pemeriksaan provenance LV-I01. Sumber, spesifikasi, snapshot preliminary, dan kebijakan agregasi sama pada kedua run. Aturan yang diproses masing-masing berjumlah 22. Kedua run dilaporkan.

| Ukuran | Run utama | Iterasi 02 |
|---|---:|---:|
| COMPLIANT / VIOLATED / NOT_EVALUATED / ERROR evaluator | 795 / 55 / 140 / 0 | 795 / 57 / 138 / 0 |
| NOT_APPLICABLE internal | 53 | 53 |
| TP / FP / TN / FN | 55 / 0 / 795 / 0 | 57 / 0 / 795 / 0 |
| Prediction coverage | 92,6936% (850/917) | 92,9117% (852/917) |
| Overall scored coverage | 85,8586% (850/990) | 86,0606% (852/990) |
| Full reference recall | 88,7097% (55/62) | 91,9355% (57/62) |
| Pelanggaran belum diperiksa | 7 | 5 |
| Pasangan prediksi/evaluasi | 990/990 | 990/990 |

Sebanyak 988 status aturan sama. EDGE-005/LV-I01 dan SYN-016/LV-I01 beralih dari NOT_EVALUATED ke VIOLATED. Tingkat controller dan distribusi Pint sama. Dua perubahan membuat cakupan LV-I01 menjadi 36/44. Cakupan kelompok edge case menjadi 167/168 dan sintetis 483/505. Semua lima pelanggaran yang masih belum diperiksa berasal dari kelompok Qwen (202/244 tercakup).

Fingerprint ruleset iterasi 02 `3312d9762b632618392d5ddd50d177da582c28f5d6871706775ef4a4adf832ad`. Fingerprint lingkungan `fd7b09e2e9f0174d63b830f64735e716f37eb49496f4e4e15f9a62dbdca7e028`.

| Berkas iterasi 02 | SHA-256 |
|---|---|
| `component-detector-v4-iteration-02/predictions-v4.json` | `7e2c26c6a9781bcedf421488fc29065749cee354467cd55b13433fb313dd0083` |
| `component-detector-v4-iteration-02/run-manifest.json` | `e3825d12b428a6ba4e944cd48783878627df92e8a6f7a2cafb7bb2ef1b7241e5` |
| `component-detector-v4-evaluation-iteration-02/evaluation-v4.json` | `08d8e897486f8a7ab8da81327f00b607d26123334f6488e9386802a7b92aedfc` |
| `component-detector-v4-evaluation-iteration-02/evaluation-manifest.json` | `58d24dba8741052f39f7f5614e385ff641c67ca58b85d250063e1a75c4496982` |
