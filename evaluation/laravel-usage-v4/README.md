# Confusion matrix dari run nyata Critic `laravel-12-v4` (8 Desember 2026)

**Status:** development/formatif. Label adalah draf AI (Claude) menurut rubrik v4.1 yang masih DRAF, dan belum direview manusia.

## Data

Semua run memakai qwen2.5:7b-instruct, suhu 0.2, `--max-revisions 3`, dan `--profile laravel-12-v4`. Semua loop diambil utuh, tanpa seleksi hasil.

1. **Pilot v4** (`runs/pilot-v4-2026-12-08/`, rencana `evaluation/laravel-pilot-v4/RUN-PLAN-2026-12-08.md`): books_basic, inventory_items_basic, dan products_basic × seed 42/43/44 = 9 loop.
2. **Northwind v4** (`runs/usage-v4-northwind-2026-12-08/`, rencana `RUN-PLAN-2026-12-08-northwind.md`): categories, customers, products, dan orders × seed 42/43/44 = 12 loop.

Tidak ada ERROR. Ada 45 percobaan; 15 duplikat byte-identik dihitung sekali, sehingga tersisa 30 controller unik.

**Detektor v4 berubah di tengah batch Northwind** karena perubahan dari sesi lain pukul 03:49 UTC. Karena itu, hasil dihitung terpisah per `ruleset_sha256` dan tidak digabung:

| Ruleset | Loop |
| --- | --- |
| `2d62bce4…` | 9 pilot + 5 Northwind pertama (categories ×3, customers s42/s43) |
| `63c9bbc8…` | 7 Northwind sisanya (customers s44, products ×3, orders ×3) |

**Prediksi** adalah keputusan Critic yang benar-benar terjadi saat run (`history.json`). Percobaan dinilai positif jika ada temuan berstatus `wajib` atau test internal gagal. Temuan saran dan Pint tidak dihitung.

**Label positif (bermasalah)** berarti ada minimal satu aturan wajib rubrik v4.1 yang VIOLATED, atau ada pelanggaran kontrak fungsional (`spec:*`). Label ditulis sebelum `critic.json` dibuka. Dasarnya:
- pembacaan kode terhadap spesifikasi dan kontrak harness;
- suite acuan development (`reference-evidence.json`) untuk ketiga spesifikasi pilot.

Northwind **tidak punya suite acuan independen**. Angka 21/84/75/86 yang dilaporkan `resource-build` adalah test kesiapan controller acuan, bukan suite untuk menilai kandidat. Akibatnya, label fungsional Northwind hanya berasal dari pembacaan kode.

## Reproduksi

```powershell
python evaluation/laravel-usage-v4/collect.py
```

```powershell
python evaluation/laravel-usage-v4/evidence.py
```

```powershell
python evaluation/laravel-usage-v4/evaluate.py
```

## Hasil (per ruleset, tidak digabung)

| Ruleset | Unik | TP | FN | FP | TN | Precision | Recall | FPR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `2d62bce4…` | 21 | 19 | 0 | 0 | 2 | 19/19 | 19/19 | 0/2 |
| `63c9bbc8…` | 9 | 4 | 0 | 0 | 5 | 4/4 | 4/4 | 0/5 |

- Kasus berlabel sesuai (TN):
  - books_basic_s42_a0 (suite acuan 35/35);
  - northwind categories s42_a0, orders s42_a0, orders s43_a0;
  - northwind products s42_a1, s43_a0, s44_a0.
- Kecocokan alasan pada 23 TP: 22 cocok dan 1 sebagian (`northwind_customers_s43_a0`).

## Korpus sintetis v4 (pembanding terkontrol)

Korpus: `corpora/development/20261208T040944Z_corpus-laravel-12-v4_9eef51a2c9d645fd805cec7935272388`. Dibentuk oleh `corpora/templates/laravel-12-v4/build_corpus.py`:
- 18 mutasi v3 dilabel ulang dengan rubrik v4.1;
- 5 mutasi baru untuk aturan wajib (R02, S05 *public*, V02, V01 *inti*, S03).

Totalnya 12 controller sesuai dan 11 bermasalah, dengan label draf AI. Prediksi diambil dari `component-runs/20261208T041215Z_component_3e3acb31ce994c4eacc5c2e697aa3e06` (COMPLETE, `ruleset_sha256` `63c9bbc8…`). Laporan provisional tersimpan di `synthetic-component-report-provisional-2026-12-08.json`.

| TP | FN | FP | TN | Precision | Recall | FPR |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 1 | 0 | 12 | 10/10 | 10/11 | 0/12 |

- FN satu-satunya adalah `v4_reference_max` (`reference_only`).
- Delapan controller yang hanya melanggar aturan saran, termasuk Pint, diloloskan Critic.
- Kesepuluh TP punya alasan yang cocok dengan label.

## Temuan

1. **Profil v4 memungkinkan FPR diukur.** Pada v3, ke-37 controller Qwen gagal Pint, sehingga FPR tidak terdefinisi. Pada v4, Pint hanya saran, sehingga ada 7 controller sesuai dan Critic tidak menandai satu pun keliru (FPR 0/7, dengan dua ruleset dilaporkan terpisah).
2. **LV-V03 dilaporkan di luar label pada 8 kasus.** Enam kasus disebabkan `Rule` tidak di-import (inventory s42_a1, products_basic a1 ×3, customers s43_a1/a2). Dua kasus lain (customers s44_a0/a1) punya pola berbeda, dijelaskan di bawah.
   - Kode yang memakai `Rule::unique(...)->ignore($model)` atau `->ignore($model->id)` sudah PATUH menurut v4.1. Masalah sebenarnya adalah import yang hilang, dan test internal sudah menangkapnya.
   - Pada customers s44_a0/a1, update **tidak punya aturan unique sama sekali**. Label mencatatnya sebagai `spec:update_unique`, sedangkan Critic melaporkannya sebagai LV-V03. Atribusinya dapat diperdebatkan, karena kriteria MELANGGAR LV-V03 tidak menyebut kasus ini.
3. **Pilot: kode yang lolos penuh suite acuan tetap bermasalah karena LV-V03 wajib.** Contohnya inventory s42_a0 (57/57) dan products_basic a0 ×3 (33/33), yang memakai string `unique:...,' . $id`.
4. **Catatan pasca-hoc `northwind_customers_s43_a0` (label tidak diubah).** Label mencatat bahwa update gagal karena pengecualian memakai kolom default `id`, padahal primary key-nya `customer_code`. Di MySQL kondisi itu menimbulkan error query. Di SQLite, identifier yang tidak dikenal dibaca sebagai string, sehingga test internal lulus. Klaim fungsional ini tidak diverifikasi dengan eksekusi. Kasus tetap positif karena LV-V03.
5. **Duplikat banyak.** Seed berbeda menghasilkan kode awal yang identik, misalnya products_basic a0 pada seed 42/43/44 dan kategori Northwind. Karena itu jumlah controller unik (30) jauh lebih kecil daripada jumlah percobaan (45).

## Batas klaim

- Data berasal dari 21 loop dengan satu model dan satu suhu, dan kasus-kasusnya saling terkait (revisi dari kode yang sama).
- Label adalah draf AI menurut rubrik v4.1 DRAF. Target klasifikasi tingkat kode (P-11) belum dibekukan.
- Northwind tidak punya suite acuan.
- Penyebut FPR kecil (2 dan 5).
- Detektor v4 masih berubah selama pengambilan data.
- Data ini formatif, bukan held-out, dan tidak digabung dengan hasil v3.
