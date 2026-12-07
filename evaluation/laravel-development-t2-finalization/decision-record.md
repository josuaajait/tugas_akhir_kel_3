
# Catatan Keputusan Metodologi T2

## 1. Identitas

- Tanggal: 7 Desember 2026.
- Branch: johannes-t2-evidence.
- Ruleset historis: laravel-12-v1.
- Prototype: 0.5.0.
- Baseline finalisasi: 0ab5bc0.
- Status persetujuan tim: PENDING.

Dokumen ini mencatat usulan keputusan metodologi
berdasarkan review aturan, pemeriksaan source code,
dan ruang lingkup spesifikasi penelitian.

Keputusan yang belum disetujui tim tidak dianggap
sebagai perubahan ruleset yang telah disahkan.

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
- Jangan mengganti expected fingerprint.
- Dokumentasikan keterbatasan implementasi.
- Gunakan identitas versi baru apabila perubahan
  ruleset diperlukan.

### Status

PROPOSED_PENDING_TEAM_APPROVAL.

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

Klasifikasi mengikuti matriks review historis.

Klasifikasi dasar aturan tidak menunjukkan
severity maupun akurasi implementasi.

### Status

PROPOSED_PENDING_TEAM_APPROVAL.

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

Implementasi menetapkan:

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
spesifikasi yang lolos kontrak MVP saat ini.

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

Usulan ini belum diterapkan pada laravel-12-v1.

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

METHODOLOGICAL_APPROVAL_PENDING.


## 5. Penyelesaian Usulan Interpretasi Aturan

### DEC-T2-004 — Return Type LV-S07

Permasalahan:

Implementasi LV-S07 memeriksa signature parameter
tetapi tidak memeriksa return type.

Belum terdapat persyaratan eksplisit bahwa seluruh
action harus memiliki return type tertentu.

Rekomendasi:

- Pertahankan kontrak parameter yang telah ditetapkan.
- Jangan menambahkan kewajiban return type baru.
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

PROPOSED_PENDING_TEAM_APPROVAL.

### DEC-T2-005 — Unreachable Return pada LV-R01

Permasalahan:

SYN-020 memiliki pemanggilan dd() sebelum return
yang secara struktur memenuhi kontrak respons.

Rekomendasi:

LV-R01 dinilai sebagai aturan struktur respons.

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

PROPOSED_PENDING_TEAM_APPROVAL.

### DEC-T2-006 — Applicability pada Action yang Hilang

Permasalahan:

SYN-024 tidak memiliki action index yang diwajibkan
oleh kontrak API resource controller.

Rekomendasi:

Ketidaktersediaan action wajib ditangani melalui
aturan kelengkapan action dan kontrak signature.

LV-R01 menilai bentuk respons pada action API
yang tersedia.

Action yang hilang tidak otomatis menyebabkan
LV-R01 berstatus violation.

Apabila action yang tersedia melanggar kontrak
respons, LV-R01 tetap dinilai violation.

Apabila tidak tersedia action yang dapat dinilai,
label ditetapkan berdasarkan applicability dan
ketersediaan bukti, bukan otomatis compliant.

Dampak terhadap corpus:

- Case: SYN-024.
- Rule: LV-R01.
- Current label: UNDETERMINED.
- Proposed label: COMPLIANT.

Usulan label berlaku apabila seluruh action
yang tersedia memenuhi kontrak respons.

Status:

PROPOSED_PENDING_TEAM_APPROVAL.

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
- Pertahankan 20 label UNDETERMINED.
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

PROPOSED_PENDING_TEAM_APPROVAL.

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

Corpus development dapat digunakan untuk
diagnosis dan pengembangan perbaikan.

Evaluasi generalisasi versi perbaikan memerlukan
data evaluasi terpisah yang sesuai.

Tidak diperbolehkan mengubah reference label
semata-mata agar sesuai dengan prediksi Critic.

Status:

PROPOSED_PENDING_TEAM_APPROVAL.

### DEC-T2-009 — Delegasi Validasi pada LV-V04

Permasalahan:

EDGE-005 membuat objek validator tetapi tidak
menjalankan validasi sebelum menggunakan data.

Tidak terdapat mekanisme yang benar-benar
mendelegasikan kegagalan validasi kepada Laravel.

Rekomendasi:

LV-V04 tidak hanya mensyaratkan ketiadaan
penanganan manual yang dilarang.

Controller juga harus menggunakan mekanisme
validasi yang memungkinkan kegagalan validasi
ditangani oleh framework sesuai kontrak.

Pembuatan objek validator tanpa pelaksanaan
validasi tidak cukup untuk memenuhi LV-V04.

Pelanggaran LV-V01 dan LV-V04 dapat terjadi
secara bersamaan karena kedua aturan menilai
aspek berbeda.

Dampak terhadap corpus:

- Case: EDGE-005.
- Rule: LV-V04.
- Current label: UNDETERMINED.
- Proposed label: VIOLATED.

Status:

PROPOSED_PENDING_TEAM_APPROVAL.

### Ringkasan Interpretasi Corpus

| Case | Rule | Current | Proposed |
| --- | --- | --- | --- |
| SYN-020 | LV-R01 | U | C |
| SYN-024 | LV-R01 | U | C |
| EDGE-005 | LV-V04 | U | V |

Proyeksi distribusi setelah penerapan ketiga
usulan tersebut, tanpa perubahan label lainnya:

| Label | Current | Projected |
| --- | ---: | ---: |
| COMPLIANT | 846 | 848 |
| VIOLATED | 68 | 69 |
| NOT_APPLICABLE | 53 | 53 |
| UNDETERMINED | 23 | 20 |
| Total | 990 | 990 |

Proyeksi tersebut bukan distribusi label aktual
yang telah disahkan.

Tidak dilakukan perubahan label corpus pada T2.

### Status Keputusan

- Decision records: 9.
- Technical applicability LV-V05: confirmed.
- Team approval: PENDING.
- Pending corpus interpretations: 3.
- Applied corpus interpretations: 0.
- Ground truth finalized: False.
- Corpus frozen: False.
- Production source changes: NONE.

Seluruh usulan memerlukan persetujuan metodologi
sebelum diterapkan pada corpus T3.


## 6. Persetujuan

- Review historis manusia: tercatat.
- Penelaahan historis berbantuan AI: tercatat.
- Pemeriksaan teknis applicability LV-V05: selesai.
- Persetujuan akhir tim: PENDING.
- Pembekuan ruleset: belum dilakukan.
- Perubahan implementasi: tidak ada.

## 7. Referensi

- evaluation/laravel-development-t2/rule-review.md
- evaluation/laravel-development-t2/rule-matrix.json
- evaluation/laravel-development-t2/review-decisions.md
- critic_agent/spec.py
- critic_agent/laravel_rules.py
- rule-definition.md
- rule-classification.md

Referensi LV-V05:

https://laravel.com/docs/12.x/validation#a-note-on-optional-fields

Referensi tersebut berasal dari dokumentasi
review historis T2.
