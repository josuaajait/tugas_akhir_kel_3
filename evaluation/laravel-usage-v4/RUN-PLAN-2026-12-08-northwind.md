# Rencana run Northwind `laravel-12-v4` (ditetapkan sebelum eksekusi), 8 Desember 2026

Tujuan: confusion matrix tingkat controller dari keluaran Qwen nyata pada profil `laravel-12-v4`. Di profil ini Pint dan aturan saran tidak menentukan LOLOS, sehingga controller berlabel sesuai bisa muncul dan FP/TN dapat teramati.

- Spesifikasi: `examples/northwind/categories.json`, `customers.json`, `products.json`, `orders.json`. Image harness `critic-resource-<resource>:dev` sudah dibangun.
- Seed 42, 43, dan 44 untuk setiap spesifikasi (12 loop). Suhu 0.2, qwen2.5:7b-instruct, `--max-revisions 3`, `--profile laravel-12-v4`.
- Perintah per loop: `run-resource`. Output ke `runs/usage-v4-northwind-2026-12-08/`.
- **Seluruh** percobaan dari seluruh loop masuk paket, termasuk ERROR, duplikat, dan loop yang gagal. Tidak ada loop yang diulang atau dibuang karena hasilnya. Pengulangan karena masalah lingkungan dicatat sebagai baris terpisah.
- `ruleset_sha256` dicatat dari manifest run. Bila detektor v4 berubah di tengah batch, run dengan hash berbeda dilaporkan terpisah dan tidak digabung.

## Definisi

- **Unit:** satu controller unik (pasangan hash spesifikasi dan hash kode). Duplikat dihitung sekali. ERROR berada di luar matriks.
- **Positif = bermasalah:** controller melanggar minimal satu aturan **wajib** rubrik v4.1 (LV-S01, S02, S03, S05 *public*, V01 *inti*, V02, V03, V05, R02, R03) **atau** gagal minimal satu test suite acuan. Aturan saran dan Pint dicatat tetapi tidak membuat label positif.
- **Prediksi Critic:** keputusan yang benar-benar terjadi saat run. Positif jika percobaan punya temuan berstatus `wajib` atau test internal gagal (setara dengan "tidak LOLOS" pada percobaan itu).
- **Label:** ditulis dari pembacaan `controller.php` + `spec.json` terhadap `evaluation/laravel-rubric/rubrik-laravel-12-v4.1.md`, ditambah suite acuan dan Pint terkunci, **sebelum** keputusan Critic (`critic.json`) dibuka. Pelanggaran yang hanya tertangkap suite acuan (tidak tercakup test internal atau aturan) tetap dihitung, dan FN-nya tetap masuk matriks.
- Rubrik v4.1 masih DRAF (hanya LV-V03 berbeda dari v4 beku), dan target klasifikasi tingkat kode (P-11) belum dibekukan. Keduanya dilaporkan sebagai batas.
- Label adalah draf AI (Claude), bukan label dua penilai manusia. Data ini formatif/development, bukan held-out.

## Koreksi (8 Desember 2026, sebelum label ditulis dan sebelum `critic.json` dibuka)

- Angka 21/84/75/86 dari `resource-build` adalah test internal ditambah test kesiapan untuk **controller acuan** harness, bukan suite acuan independen untuk menilai kandidat. `evidence.py` mencatat Northwind sebagai `no_reference_suite`. Jadi label fungsional Northwind berasal dari pembacaan kode terhadap kontrak spesifikasi, seperti sesi `start` pada paket v3. Suite acuan development hanya tersedia untuk books_basic, inventory_items_basic, dan products_basic (pilot v4).
- Detektor v4 berubah di tengah batch (`2d62bce4…` untuk 5 loop pertama, `63c9bbc8…` untuk 7 loop sisanya; perubahan dari sesi lain pukul 03:49 UTC). Sesuai rencana, hasil dihitung per `ruleset_sha256`. Pilot v4 (`runs/pilot-v4-2026-12-08/`, 9 loop, `2d62bce4…`) ikut dimasukkan sebagai run lama yang relevan.
