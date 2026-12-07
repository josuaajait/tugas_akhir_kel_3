
# Klasifikasi Dasar Aturan Laravel

## 1. Identitas

- Ruleset: laravel-12-v1.
- Prototype: 0.5.0.
- Framework acuan: Laravel 12.70.2.
- Baseline evidence: d88cbe6.
- Baseline finalisasi: 0ab5bc0.
- Jumlah aturan: 22.
- Status: DRAFT_PENDING_TEAM_APPROVAL.

## 2. Tujuan

Klasifikasi dilakukan untuk membedakan dasar
dokumentasi resmi Laravel, prasyarat PHP, dan
pembatasan khusus dalam penelitian.

Klasifikasi tidak menunjukkan tingkat keparahan
pelanggaran maupun tingkat akurasi Critic Agent.

## 3. Definisi Klasifikasi

| Kode | Definisi |
| --- | --- |
| E | Ketentuan atau rekomendasi eksplisit dalam dokumentasi |
| C | Mekanisme atau cara resmi yang didukung dokumentasi |
| P | Prasyarat teknis PHP |
| K | Penanda tambahan untuk ketentuan khusus penelitian |

Penanda K tidak menggantikan klasifikasi E/C/P.

Klasifikasi C tidak berarti seluruh alternatif
implementasi selain yang dipilih penelitian
merupakan implementasi Laravel yang salah.

Klasifikasi E tidak selalu berarti suatu aturan
merupakan kewajiban mutlak seluruh aplikasi.

## 4. Matriks Klasifikasi

| ID | Aturan | Dasar awal | Usulan finalisasi |
| --- | --- | --- | --- |
| LV-S01 | Sintaks PHP valid | P | P |
| LV-S02 | Namespace controller | E | C+K |
| LV-S03 | Class sesuai spesifikasi | E | C+K |
| LV-S04 | Lima method CRUD | C | C+K |
| LV-S05 | Public non-static | C | C+K |
| LV-S06 | Tanpa create dan edit | E | C+K |
| LV-S07 | Signature API controller | C | C+K |
| LV-G01 | Laravel Pint | E | C+K |
| LV-G05 | Array validation | C | C+K |
| LV-V01 | Validasi sebelum penyimpanan | C | C+K |
| LV-V02 | Kelengkapan validasi field | C | C+K |
| LV-V03 | Unique validation update | E | E/C+K |
| LV-V04 | Automatic validation response | C | C+K |
| LV-V05 | Nullable field | E | E bersyarat+K |
| LV-I01 | Penggunaan data tervalidasi | E | C+K |
| LV-I02 | Pembatasan input mentah | C | C+K |
| LV-E01 | Pengambilan record | C | C+K |
| LV-E02 | Penggunaan Eloquent ORM | E | C+K |
| LV-E03 | Update/delete instance model | C | C+K |
| LV-R01 | HTTP response eksplisit | C | C+K |
| LV-R02 | Larangan debugging | C | C+K |
| LV-R03 | Penggunaan config | E | E |

## 5. Alasan Klasifikasi

### Sintaks dan Struktur

- LV-S01: Sintaks yang valid merupakan prasyarat
  PHP sebelum controller dapat digunakan.
- LV-S02: Namespace mengikuti mekanisme autoload
  dan struktur yang ditetapkan oleh harness.
- LV-S03: Nama dan jumlah class merupakan
  kontrak spesifikasi penelitian.
- LV-S04: Lima action mengikuti API resource
  controller dan ruang lingkup CRUD penelitian.
- LV-S05: Public non-static mengikuti pola
  controller dan kebutuhan integrasi harness.
- LV-S06: API resource tidak memerlukan create
  dan edit. Pelarangannya merupakan kontrak
  penelitian.
- LV-S07: Signature mengikuti stub API controller
  dan kontrak parameter ID skalar penelitian.

### Gaya Kode

- LV-G01: Laravel menyediakan Pint dan preset
  laravel. Penggunaan preset tersebut secara
  wajib merupakan keputusan penelitian.
- LV-G05: Laravel mendukung bentuk array dan
  string dengan pemisah pipe untuk validasi.
  Penelitian memilih bentuk array.

### Validasi

- LV-V01: Mekanisme validasi Laravel dipilih
  sebagai kontrak sebelum penyimpanan data.
- LV-V02: Kelengkapan validasi setiap field
  mengikuti spesifikasi resource penelitian.
- LV-V03: Dokumentasi secara eksplisit melarang
  input pengguna sebagai argumen ignore yang
  tidak tepercaya. Bentuk implementasi unique
  update mengikuti mekanisme Laravel dan
  kontrak penelitian.
- LV-V04: Laravel menyediakan respons validasi
  otomatis. Larangan penanganan manual
  merupakan pembatasan penelitian.
- LV-V05: Nullable berkaitan dengan field yang
  diperbolehkan bernilai null. Applicability
  bergantung pada spesifikasi resource.

### Pengolahan Input

- LV-I01: Laravel menyediakan akses terhadap
  data tervalidasi. Penelitian membatasi
  persistence agar menggunakan data tersebut.
- LV-I02: Pembacaan input mentah merupakan fitur
  resmi Laravel. Pembatasan penggunaannya
  merupakan kontrak penelitian.

### Eloquent

- LV-E01: findOrFail dan firstOrFail merupakan
  mekanisme resmi pengambilan record.
  Penelitian memilih mekanisme tersebut.
- LV-E02: Eloquent dipilih sebagai mekanisme
  akses data dalam ruang lingkup penelitian.
  Query Builder tidak dianggap salah secara
  universal.
- LV-E03: Operasi melalui instance model
  mempertahankan mekanisme model events.
  Pembatasan mass update dan mass delete
  mengikuti kontrak penelitian.

### Respons dan Runtime

- LV-R01: Respons JSON eksplisit merupakan
  bentuk respons yang dipilih penelitian.
- LV-R02: Fungsi debugging dan penghentian
  eksekusi dibatasi untuk menjaga alur
  request-response.
- LV-R03: Penggunaan config sebagai pengganti
  pemanggilan env secara langsung mengikuti
  rekomendasi eksplisit dokumentasi mengenai
  configuration caching.

## 6. Distribusi Klasifikasi

| Klasifikasi | Jumlah |
| --- | ---: |
| C+K | 18 |
| E/C+K | 1 |
| E bersyarat+K | 1 |
| E | 1 |
| P | 1 |
| Total | 22 |

Sebanyak 20 aturan memiliki penanda tambahan K.

Hal tersebut menunjukkan bahwa ruleset penelitian
menggabungkan mekanisme resmi Laravel dengan
kontrak implementasi khusus sesuai ruang lingkup.

## 7. Catatan Khusus LV-V03

LV-V03 memiliki dua dasar berbeda:

- E: Larangan memberikan input pengguna yang
  tidak tepercaya sebagai argumen ignore.
- C+K: Pemilihan Rule::unique, identitas model,
  serta kontrak unique update penelitian.

Klasifikasi gabungan E/C+K dipertahankan sesuai
matriks review historis.

## 8. Catatan Khusus LV-G01

Reviewer menyetujui penggunaan Laravel Pint
dengan catatan bahwa kewajiban preset laravel
merupakan ketentuan profil penelitian.

Catatan tersebut dipertahankan dalam finalisasi.

## 9. Catatan Khusus LV-V05

Klasifikasi E bersyarat+K dipertahankan sebagai
usulan klasifikasi historis.

Field optional tidak selalu nullable.

Keputusan definisi dan applicability LV-V05
akan dibahas secara khusus pada T2.5.

Tidak dilakukan perubahan implementasi pada
tahap klasifikasi ini.

## 10. Hubungan dengan Severity

Klasifikasi dasar aturan berbeda dari severity.

Aturan dengan klasifikasi C+K dapat memiliki
dampak fungsional atau keamanan yang penting.

Aturan dengan klasifikasi E tidak otomatis
memiliki severity paling tinggi.

Penentuan prioritas perbaikan membutuhkan
pertimbangan dampak dan hasil pengujian.

## 11. Hubungan dengan Corpus T3

Klasifikasi E/C/P/K menunjukkan dasar aturan.

Label C/V/NA/U pada corpus menunjukkan
kepatuhan suatu controller terhadap aturan.

Kedua sistem klasifikasi tidak boleh dicampur.

Penilaian corpus harus mengikuti definisi
operasional dan applicability setiap aturan,
bukan klasifikasi dasar aturan semata.

## 12. Keputusan dan Status

Seluruh 22 aturan tetap dipertahankan.

Usulan klasifikasi mengikuti evidence historis
dan tidak mengubah identitas ruleset.

Status:

- Historical classification reconciliation:
  COMPLETE.
- Reviewer decision: RECORDED.
- Team approval: PENDING.
- Ruleset implementation changes: NONE.
- Historical evidence changes: NONE.

## 13. Referensi

- evaluation/laravel-development-t2/rule-matrix.json
- evaluation/laravel-development-t2/rule-review.md
- evaluation/laravel-development-t2/review-decisions.md
- evaluation/laravel-development-t2/references.md
- rule-definition.md