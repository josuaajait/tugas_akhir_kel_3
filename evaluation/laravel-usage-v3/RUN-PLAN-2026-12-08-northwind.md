# Rencana run Northwind (ditetapkan sebelum eksekusi) — 8 Desember 2026

Tujuan: menambah keluaran Qwen nyata dari spesifikasi yang belum pernah dipakai (`examples/northwind/`), agar confusion matrix tingkat controller punya kasus lebih beragam dan, jika muncul, controller yang sesuai sehingga FP/TN dapat teramati.

- Spesifikasi: `examples/northwind/categories.json`, `customers.json`, `products.json`, `orders.json`.
- Seed: 42, 43, 44 untuk setiap spesifikasi (12 loop). Suhu 0.2, qwen2.5:7b-instruct, `--max-revisions 3`, `--profile laravel-12-v3`.
- Perintah per loop: `run-resource`, output `runs/usage-v3-northwind-2026-12-08/`.
- **Seluruh** percobaan dari seluruh loop masuk paket, termasuk ERROR, duplikat, dan loop yang gagal. Tidak ada loop yang diulang atau dibuang karena hasilnya. Bila sebuah loop ERROR karena lingkungan, loop itu dicatat apa adanya; pengulangan (jika ada) dicatat sebagai baris terpisah.
- Northwind tidak punya suite acuan development terpisah. Label ditulis dari pembacaan kode terhadap spesifikasi dan aturan v3, ditambah Pint terkunci, sebelum keputusan Critic (`critic.json`) dibuka. Batas ini dilaporkan di naskah.
- Hasil dilaporkan sebagai baris sumber tersendiri; data ini formatif/development, bukan held-out.

## Catatan eksekusi (ditambahkan setelah batch pertama, sebelum pengulangan)

- Batch pertama (`runs/usage-v3-northwind-2026-12-08/`, 03:13–03:23 UTC): 11 dari 12 loop berakhir `ERROR environment_error` (`reference_not_ready` / `image_unavailable`) karena image harness `critic-resource-<resource>:dev` untuk Northwind belum dibangun. Satu loop (customers seed 44) tidak memerlukan image karena struktur gagal, lalu berhenti `identical_code`. Batch ini disimpan apa adanya.
- Image dibangun dengan `resource-build` (03:23–03:26 UTC). Kemudian seluruh 12 loop diulang dengan parameter yang sama ke `runs/usage-v3-northwind-2026-12-08-rerun/`. Pengulangan ini dilakukan karena kesalahan lingkungan, bukan karena hasilnya, dan semua loopnya diulang (termasuk customers seed 44).
- Percobaan berstatus ERROR berada di luar matriks dan dilaporkan terpisah. Jika kode pengulangan identik dengan kode percobaan ERROR, kasus pengulangan yang dinilai karena hanya kasus itu yang punya keputusan Critic lengkap.
