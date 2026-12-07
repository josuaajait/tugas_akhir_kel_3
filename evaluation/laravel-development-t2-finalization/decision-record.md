
# Catatan Keputusan Metodologi T2

## 1. Identitas

- Tanggal: 7 Desember 2026.
- Branch: johannes-t2-evidence.
- Ruleset historis: laravel-12-v1.
- Prototype: 0.5.0.
- Baseline finalisasi: 0ab5bc0.
- Checkpoint integrasi: `169a92a` (main `f9a32b5`).
- Status keputusan DEC-T2-001–010: APPROVED_AS_REPORTED_BY_TEAM.
- Status naskah rubrik v4: DRAFT_NOT_FROZEN.

Dokumen ini mencatat keputusan metodologi berdasarkan review aturan, pemeriksaan source code, dan keputusan tim yang dilaporkan Johannes pada 7 Desember 2026. K-1–K-9 dan P-10 juga tercatat pada notulen/paket rapat di `../laravel-rubric/`. Tanggal rapat sebenarnya, peran peserta, dan paparan penilai masih harus dilengkapi. Persetujuan prinsip sepuluh keputusan tidak sama dengan pengesahan seluruh teks rubrik, implementasi v4, atau penguncian label. Keputusan baru yang belum disetujui tetap ditandai.

## 2. DEC-T2-001 — Preservasi Ruleset Historis

### Latar Belakang

Ruleset laravel-12-v1 telah digunakan dalam
pelaksanaan baseline pengembangan T1.

Perubahan definisi atau implementasi secara langsung
dapat menyebabkan ketidaksesuaian dengan evidence
dan fingerprint historis.

### Rekomendasi

- Pertahankan seluruh 22 aturan.
- Pertahankan implementasi ruleset historis.
- Fingerprint laravel-12-v1 yang diverifikasi setelah integrasi: `be315ead2a87c3991d170683e91043bc28e5daff1f3e9c19ede415b8bb07fc44`.
- Jangan mengganti expected fingerprint.
- Dokumentasikan keterbatasan implementasi.
- Gunakan identitas versi baru apabila perubahan
  ruleset diperlukan.

### Status

APPROVED_AS_REPORTED_BY_TEAM.

## 3. DEC-T2-002 — Klasifikasi Dasar Aturan

### Latar Belakang

Tidak seluruh aturan dalam laravel-12-v1 merupakan
kewajiban universal dalam pengembangan Laravel.

Sebagian aturan merupakan pembatasan khusus
berdasarkan kontrak penelitian.

### Rekomendasi

Gunakan klasifikasi berikut:

- E: ketentuan atau rekomendasi eksplisit.
- C: mekanisme resmi yang didukung dokumentasi.
- P: prasyarat teknis PHP.
- K: penanda tambahan ketentuan penelitian.

Distribusi klasifikasi:

| Klasifikasi | Jumlah |
| --- | ---: |
| C+K | 18 |
| E/C+K | 1 |
| E bersyarat+K | 1 |
| E | 1 |
| P | 1 |
| Total | 22 |

Klasifikasi mengikuti matriks review historis. K-5/K-8 memperkenalkan pemetaan H (harness/spesifikasi) dan R (runtime) pada rancangan v4 serta status wajib/saran yang terpisah dari dasar historis. Lihat `rule-classification.md` bagian 14. Distribusi historis tidak diganti.

Klasifikasi dasar aturan tidak menunjukkan
severity maupun akurasi implementasi.

### Status

APPROVED_AS_REPORTED_BY_TEAM.

## 4. DEC-T2-003 — Applicability LV-V05

### Aturan Historis

Field opsional harus menggunakan aturan nullable.

### Permasalahan

Field optional tidak selalu merupakan field
yang diperbolehkan bernilai null.

Optional berkaitan dengan apakah field boleh
tidak disertakan dalam request.

Nullable berkaitan dengan apakah field boleh
memiliki nilai null.

Kedua konsep harus dibedakan.

### Bukti Implementasi Spesifikasi

File:

    critic_agent/spec.py

Implementasi historis pada kontrak MVP menetapkan:

- Field hanya mendukung string dan integer.
- Seluruh field wajib memiliki required.
- Field wajib memiliki aturan sesuai tipenya.
- Aturan tambahan dibatasi pada min, max,
  dan unique sesuai format yang didukung.
- Aturan nullable dan sometimes belum didukung.

Dengan demikian, spesifikasi MVP tidak mendukung
field optional atau nullable.

### Bukti Implementasi LV-V05

File:

    critic_agent/laravel_rules.py

LV-V05 memeriksa field spesifikasi yang tidak
memiliki aturan required dan belum menggunakan
nullable pada deklarasi validasinya.

Kondisi tersebut tidak dapat terpenuhi pada
spesifikasi yang lolos kontrak MVP historis.

Tidak adanya temuan LV-V05 tidak membuktikan
akurasi pendeteksian aturan.

### Bukti Spesifikasi Corpus T3

Branch:

    johannes-t3-corpus

File:

    corpora/laravel-12-v1-development/specs/products.json

| Field | Tipe | Required |
| --- | --- | --- |
| name | string | Ya |
| price | integer | Ya |
| sku | string | Ya |

LV-V05 tidak berlaku pada spesifikasi tersebut.

Applicability seluruh kasus corpus harus tetap
diverifikasi terhadap spesifikasi yang terikat
pada masing-masing kasus.

### Alternatif Penyelesaian

Alternatif A:
Menghapus LV-V05 dari ruleset.

Kekurangan:
Mengubah inventaris aturan dan berpotensi
mengganggu kompatibilitas historis.

Alternatif B:
Mengubah langsung definisi dan implementasi.

Kekurangan:
Membutuhkan perubahan kontrak spesifikasi,
harness, aturan, pengujian, dan identitas versi.

Alternatif C:
Mempertahankan LV-V05 dan menetapkan applicability
NA untuk spesifikasi MVP yang tidak mendukung
field optional atau nullable.

Keuntungan:
Mempertahankan kompatibilitas historis dan
menghindari klaim evaluasi yang tidak didukung.

### Rekomendasi

Alternatif C.

- Pertahankan LV-V05 dalam inventaris 22 aturan.
- Jangan mengubah implementasi historis.
- Tetapkan NA pada kasus MVP yang relevan.
- Jangan menganggap tidak adanya temuan sebagai
  bukti compliant.
- Tunda evaluasi nullable sampai kontrak
  spesifikasi mendukungnya.

### Usulan Definisi Versi Berikutnya

Field yang berdasarkan spesifikasi diperbolehkan
bernilai null harus memiliki aturan nullable
sesuai kontrak validasi yang ditetapkan.

Usulan ini belum diterapkan pada laravel-12-v1. Pemisahan `typed_spec.py` dan `typed_resources.py` pada main `f9a32b5` menyediakan jalur spesifikasi bertipe yang mendukung nullable; jangan menggeneralisasi keterbatasan MVP ke seluruh produk terkini. Optional berarti boleh tidak dikirim, bukan otomatis boleh null. Definisi baru, kriteria applicable dan contoh uji nullable v4 masih perlu pengesahan; DEC-T2-003 hanya menetapkan N/A pada spesifikasi historis yang relevan.

### Dampak terhadap Evaluasi T3

Pasangan controller dan aturan berlabel NA
dikecualikan dari confusion matrix biner.

NA tidak dihitung sebagai true negative.

Apabila tidak terdapat kasus applicable pada
LV-V05, precision, recall, FPR, dan F1-score
dilaporkan sebagai N/A.

Jumlah kasus NA tetap dilaporkan untuk
menunjukkan cakupan evaluasi.

Tidak diperbolehkan menyatakan akurasi LV-V05
sebesar 100 persen hanya karena tidak ada temuan.

### Status

TECHNICAL_APPLICABILITY_CONFIRMED.

HISTORICAL_APPLICABILITY_APPROVED_AS_REPORTED_BY_TEAM.

NEW_NULLABLE_DEFINITION_PENDING_APPROVAL.


## 5. Penyelesaian Usulan Interpretasi Aturan

### DEC-T2-004 — Return Type LV-S07

Permasalahan:

Implementasi LV-S07 memeriksa signature parameter
tetapi tidak memeriksa return type.

Belum terdapat persyaratan eksplisit bahwa seluruh
action harus memiliki return type tertentu.

Rekomendasi:

- Pertahankan kontrak parameter yang telah ditetapkan.
- K-7 B: return type bebas, bukan kriteria LV-S07. Revisi formal terhadap ketentuan "tanpa return type" pada draf PRD; kontrak parameter `string $id` dan `Request $request` tetap menjadi acuan versi Laravel yang relevan. LV-S07 merupakan saran pada rancangan v4; ketentuan profil lama tetap berlaku pada reproduksi historis.
- Return type yang berbeda tidak otomatis menjadi
  pelanggaran LV-S07.
- Ketepatan return type terhadap nilai yang
  dikembalikan tetap dapat diperiksa melalui
  functional testing.

Dampak terhadap EDGE-008:

Return type saja tidak cukup untuk menetapkan
label VIOLATED pada LV-S07.

Label akhir harus mempertimbangkan seluruh
signature parameter controller.

Status:

APPROVED_AS_REPORTED_BY_TEAM.

### DEC-T2-005 — Unreachable Return pada LV-R01

Permasalahan:

SYN-020 memiliki pemanggilan dd() sebelum return
yang secara struktur memenuhi kontrak respons.

Rekomendasi:

LV-R01 dinilai sebagai aturan struktur respons (K-2; DEC-T2-010).

Keberadaan return yang memenuhi kontrak tetap
dapat dinilai compliant secara struktural,
meskipun return tersebut tidak dapat dicapai
karena pemanggilan fungsi debugging.

Penggunaan dd() tetap merupakan pelanggaran
LV-R02.

Perilaku runtime dan keterjangkauan respons
tidak dinyatakan benar berdasarkan kelulusan
aturan struktur respons.

Dampak terhadap corpus:

- Case: SYN-020.
- Rule: LV-R01.
- Current label: UNDETERMINED.
- Proposed label: COMPLIANT.

Status:

APPROVED_AS_REPORTED_BY_TEAM.

### DEC-T2-006 — Applicability pada Action yang Hilang

Permasalahan:

SYN-024 tidak memiliki action index yang diwajibkan
oleh kontrak API resource controller.

Rekomendasi:

K-3: action yang hilang atau berganti nama diatribusikan ke LV-S04, tidak dihitung ulang sebagai pelanggaran signature atau respons karena cacat yang sama (DEC-T2-010). Pada v4, LV-S04 adalah saran; test perilaku CRUD tetap menentukan kelulusan.

LV-R01 menilai bentuk respons pada action API
yang tersedia.

Action yang hilang tidak otomatis menyebabkan
LV-R01 berstatus violation.

Apabila action yang tersedia melanggar kontrak
respons, LV-R01 tetap dinilai violation.

Apabila tidak tersedia action yang dapat dinilai,
label tidak otomatis compliant. Usulan U bila tidak ada action yang dapat dinilai masih memerlukan konfirmasi operasional sebelum freeze.

Dampak terhadap corpus:

- Case: SYN-024.
- Rule: LV-R01.
- Current label: UNDETERMINED.
- Proposed label: COMPLIANT.

Usulan label berlaku apabila seluruh action
yang tersedia memenuhi kontrak respons.

Status:

APPROVED_AS_REPORTED_BY_TEAM.

### DEC-T2-007 — Pelabelan pada Syntax Error

Permasalahan:

Syntax error dapat menyebabkan struktur dan
perilaku controller tidak dapat dianalisis
secara andal.

Rekomendasi:

- LV-S01 dinilai VIOLATED apabila PHP lint
  mengonfirmasi syntax error.
- Aturan lain tidak otomatis dinilai VIOLATED.
- Gunakan UNDETERMINED apabila bukti tidak cukup.
- Applicability yang dapat ditentukan secara
  independen dari sintaks tetap dipertahankan.
- LV-V05 tetap NOT_APPLICABLE pada spesifikasi
  MVP yang valid.
- Pemeriksaan Pint yang tidak dapat dilakukan
  secara sah tidak dianggap sebagai pelanggaran
  gaya kode.

Dampak terhadap SYN-023:

- Pertahankan hasil reference PHP lint.
- Pertahankan LV-S01 V, LV-V05 NA, dan 20 label UNDETERMINED.
- Jangan memaksakan label biner pada aturan
  yang tidak dapat dinilai secara andal.

Prediksi Critic yang dilewati harus menggunakan
NOT_EVALUATED.

NOT_EVALUATED berbeda dari UNDETERMINED.

UNDETERMINED merupakan status reference label,
sedangkan NOT_EVALUATED merupakan status
pemeriksaan Critic.

Keduanya tidak otomatis dihitung sebagai
True Negative.

Status:

APPROVED_AS_REPORTED_BY_TEAM.

### DEC-T2-008 — Penanganan Keterbatasan Implementasi

Permasalahan:

Audit source mengidentifikasi tujuh potensi
kelemahan pendeteksian, satu kebutuhan
klarifikasi definisi, dan satu keterbatasan MVP.

Belum terdapat evaluasi empiris yang membuktikan
seluruh hipotesis tersebut.

Rekomendasi:

- Pertahankan implementasi baseline.
- Pertahankan source dan evidence historis.
- Selesaikan definisi serta reference label.
- Lakukan pembekuan corpus sesuai metodologi
  yang disetujui.
- Evaluasi kemampuan baseline pada T3.
- Identifikasi false positive dan false negative
  berdasarkan hasil empiris.
- Prioritaskan perbaikan berdasarkan bukti.
- Gunakan identitas versi baru apabila
  implementasi ruleset mengalami perubahan.

Corpus development dapat digunakan untuk diagnosis dan pengembangan perbaikan setelah label acuan dikunci untuk perbandingan yang relevan. Perubahan detektor harus berdasarkan bukti development T3, menggunakan versi/fingerprint baru dan diselesaikan sebelum freeze paket `final-v3`; tidak ada penyetelan atau versi baru di tengah eksekusi sumatif. Keterbatasan yang ditemukan sesudah freeze dilaporkan, termasuk pada Bab 5.

Evaluasi generalisasi versi perbaikan memerlukan
data evaluasi terpisah yang sesuai.

Tidak diperbolehkan mengubah reference label
semata-mata agar sesuai dengan prediksi Critic.

Status:

APPROVED_AS_REPORTED_BY_TEAM.

### DEC-T2-009 — Delegasi Validasi pada LV-V04

Permasalahan: EDGE-005 membuat objek validator tetapi tidak menjalankan validasi efektif sebelum menggunakan data.

Usulan awal adalah LV-V01 dan LV-V04 sama-sama V. Usulan ini **digantikan** oleh keputusan K-4 B dan DEC-T2-010: cacat tersebut hanya diatribusikan ke LV-V01 bagian inti (V); LV-V04 C untuk cacat itu, bukan NA. Jika terdapat cacat lain yang independen pada LV-V04, nilai berdasarkan bukti. `fails()`/`passes()` yang hasilnya diabaikan tidak membuktikan validasi efektif; bentuk manual yang benar dinilai menurut bagian saran dan kebijakan atribusi. Klarifikasi operasional rinci harus disepakati sebelum freeze.

Dampak terhadap corpus: EDGE-005 LV-V04 U → C, LV-V01 tetap V. Ini interpretasi metodologi, bukan perubahan label aktual. Kemungkinan FN LV-V01 adalah hipotesis audit; buktikan dengan prediksi setelah reference label dikunci, bukan dengan mengubah label agar sesuai hasil detektor.

Status: APPROVED_AS_REPORTED_BY_TEAM (K-4 B).

### DEC-T2-010 — Satu Cacat, Satu Aturan

K-1: satu cacat dicatat pada aturan yang paling tepat. Bila cacat yang sama memenuhi beberapa kriteria, gunakan prioritas S → V/I → E → R → G. Cacat berbeda tetap dapat menghasilkan beberapa V. Jangan memaksakan C pada aturan yang bukti penilaiannya tidak cukup; perlakuan C untuk aspek duplikat mengikuti K-2–K-4, dengan sisa kriteria tetap dinilai. Konflik atribusi dalam kelompok yang sama dan kondisi tanpa action yang dapat dinilai diklarifikasi sebelum freeze. Bukti test perilaku tetap dicatat terpisah.

Pemetaan: DEC-T2-005/K-2 (debugging di LV-R02), DEC-T2-006/K-3 (method hilang di LV-S04), DEC-T2-009/K-4 (validasi tidak efektif di LV-V01). Uji perilaku v3 untuk satu controller sintetis dengan method hilang setelah penguncian label yang relevan atau sebagai diagnosis development terkontrol; catat perbedaan definisi/detektor di Bab 5. Jangan mengklaim hasil sebelum pengujian.

Status: APPROVED_AS_REPORTED_BY_TEAM.

### Ringkasan Interpretasi Corpus

| Case | Rule | Aktual | Interpretasi disetujui secara prinsip (belum diterapkan) |
| --- | --- | --- | --- |
| SYN-020 | LV-R01 | U | C |
| SYN-024 | LV-R01 | U | C, jika action lain yang dapat dinilai memenuhi kriteria |
| EDGE-005 | LV-V04 | U | C untuk cacat validator tidak berjalan (LV-V01 inti V) |

| Label | Aktual checkpoint f90931a | Proyeksi setelah rekonsiliasi |
| --- | ---: | ---: |
| COMPLIANT | 846 | 849 |
| VIOLATED | 68 | 68 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 23 | 20 |
| Total | 990 | 990 |

Proyeksi 917/990 (92,63%) label biner; coverage applicable 917/937 (97,87%). Distribusi aktual tetap 914/990 (92,32%); proyeksi bukan label aktual, bukan ground truth final, dan bukan akurasi Critic. Tidak dilakukan perubahan corpus pada T2.

### Status Keputusan

- Decision records: 10/10 keputusan prinsip dilaporkan disetujui tim.
- Interpretasi terdokumentasi: 3; diterapkan: 0.
- Ground truth finalized: False; corpus frozen: False.
- Pengesahan teks rubrik, definisi baru LV-V05, contoh baru K-8, metadata/paparan penilai dan klarifikasi operasional: pending.

## 6. Persetujuan dan keputusan lintas dokumen

K-5 mengubah kebijakan semua aturan wajib menjadi wajib/saran pada rancangan v4; 8 ID wajib murni (termasuk LV-V05 bersyarat), 12 saran murni, 2 campuran (LV-S05 public/non-static dan LV-V01 inti/cara). Seluruh test perilaku internal wajib lulus; temuan saran dilaporkan, tidak memicu revisi tambahan bila syarat kelulusan terpenuhi. K-6 menetapkan rubrik v4 sebagai versi yang akan dibekukan; belum dilakukan. K-8: LV-S02 dan LV-S03 wajib sebagai kontrak harness, LV-S06 saran. K-9: review awal + akhir A + akhir B, dua pasangan per spesifikasi, stratifikasi, seed `20261207`, seleksi sebelum membuka hasil, termasuk pasangan ERROR dan penggantian sesuai urutan acak yang terdokumentasi. P-10 opsi (a): B generik; A/B menguji manfaat seluruh informasi feedback spesifik, bukan diagnosis terisolasi. P-08, P-11 serta pengesahan/freeze masih terbuka menurut PRD.

Sumber persetujuan: laporan pengguna tentang seluruh DEC-T2 disetujui tim dan `../laravel-rubric/notulen-keputusan-rubrik-v3.md` serta `rapat-keputusan-rubrik-v3.md`. Tidak ada tanda tangan atau bukti pengesahan naskah final baru. Review manusia independen belum dilakukan. Rubrik tidak boleh dibekukan sebelum persyaratannya terpenuhi. Tidak ada perubahan detektor oleh revisi dokumen ini.

## 7. Referensi

- evaluation/laravel-development-t2/rule-review.md
- evaluation/laravel-development-t2/rule-matrix.json
- evaluation/laravel-development-t2/review-decisions.md
- critic_agent/spec.py
- critic_agent/laravel_rules.py
- rule-definition.md
- rule-classification.md
- ../laravel-rubric/notulen-keputusan-rubrik-v3.md
- ../laravel-rubric/rapat-keputusan-rubrik-v3.md
- ../laravel-rubric/rubrik-laravel-12-v4.md (draf)
- ../../PRD_Critic_Agent_v1.4.md

Referensi LV-V05:

https://laravel.com/docs/12.x/validation#a-note-on-optional-fields

Referensi tersebut berasal dari dokumentasi
review historis T2.
