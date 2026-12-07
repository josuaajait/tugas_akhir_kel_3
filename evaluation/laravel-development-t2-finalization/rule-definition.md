
# Definisi Operasional Aturan Laravel

## 1. Identitas

- Ruleset historis: laravel-12-v1.
- Prototype: 0.5.0.
- Framework acuan: Laravel 12.70.2.
- Baseline evidence T2: d88cbe6.
- Baseline finalisasi: 0ab5bc0.
- Jumlah aturan: 22.
- Status: DRAFT_PENDING_TEAM_APPROVAL.

Dokumen ini merupakan rancangan definisi operasional
untuk pengujian aturan pada corpus T3.

Dokumen tidak mengubah implementasi maupun identitas
ruleset historis laravel-12-v1.

## 2. Tujuan

Definisi operasional digunakan untuk:

- Menentukan kondisi penerapan setiap aturan.
- Menentukan kondisi compliant dan violation.
- Menghindari pelabelan berdasarkan output Critic Agent.
- Membedakan aturan penelitian dengan ketentuan umum Laravel.
- Menjadi dasar evaluasi empiris pada T3.

## 3. Ruang Lingkup

Ruang lingkup mengikuti controller REST API CRUD
dalam spesifikasi MVP penelitian.

Controller menggunakan lima action API resource,
Eloquent ORM, validasi Laravel, dan respons JSON.

Spesifikasi MVP saat ini menggunakan field string
dan integer yang bersifat required.

Pembatasan tersebut tidak dimaksudkan sebagai
definisi universal controller Laravel yang benar.

## 4. Definisi Label

| Label | Pengertian |
| --- | --- |
| C | Compliant: memenuhi aturan yang berlaku |
| V | Violation: melanggar aturan yang berlaku |
| NA | Not Applicable: aturan tidak berlaku pada kasus |
| U | Unknown: bukti tidak cukup untuk menentukan label |

Label NA tidak boleh digunakan hanya karena
Critic Agent tidak menemukan pelanggaran.

Label U tidak boleh otomatis dianggap compliant
atau violation.

Reference label harus ditentukan secara independen
dari hasil prediksi Critic Agent.

## 5. Sintaks dan Struktur

### LV-S01 — Sintaks PHP valid

Definisi:
Controller harus memiliki sintaks PHP yang valid.

Applicability:
Seluruh kandidat controller.

Compliant:
PHP lint berhasil tanpa syntax error.

Violation:
PHP lint menunjukkan syntax error.

Unknown:
PHP lint tidak dapat dilakukan karena kendala
environment atau kegagalan alat pemeriksaan.

Dasar referensi:
PHP CLI syntax checking.

### LV-S02 — Namespace controller

Definisi:
Controller harus mendeklarasikan tepat satu
namespace App\Http\Controllers.

Applicability:
Controller yang dapat dianalisis strukturnya.

Compliant:
Namespace sesuai dengan kontrak harness.

Violation:
Namespace tidak tersedia, salah, atau terdapat
lebih dari satu deklarasi namespace.

Dasar:
Kontrak penelitian dan pemetaan PSR-4.

### LV-S03 — Class sesuai spesifikasi

Definisi:
Controller harus memiliki tepat satu class konkret
dengan nama sesuai spesifikasi resource.

Compliant:
Nama dan bentuk class memenuhi spesifikasi.

Violation:
Nama class salah, class bersifat abstract,
tidak tersedia, atau terdapat class tambahan
yang melanggar kontrak penelitian.

Dasar:
Struktur controller dan kontrak harness.

### LV-S04 — Lima action CRUD

Definisi:
Controller harus menyediakan action index, store,
show, update, dan destroy.

Compliant:
Kelima action tersedia.

Violation:
Satu atau lebih action wajib tidak tersedia.

Dasar:
API resource controller.

### LV-S05 — Public non-static

Definisi:
Action API resource harus berupa method public
dan non-static.

Compliant:
Seluruh action yang diperiksa memenuhi ketentuan.

Violation:
Action memiliki visibility yang tidak sesuai
atau dideklarasikan static.

Ketidaktersediaan action ditangani melalui LV-S04.
Applicability pada action yang hilang perlu
ditetapkan secara konsisten dalam protokol T3.

### LV-S06 — Tanpa create dan edit

Definisi:
Controller API resource tidak boleh memiliki
action HTML create dan edit.

Compliant:
Tidak terdapat kedua action tersebut.

Violation:
Terdapat action create atau edit.

Ketentuan ini merupakan pembatasan profil penelitian.

### LV-S07 — Signature API controller

Definisi:
Action harus mengikuti kontrak parameter:

- index()
- store(Request $request)
- show(string $id)
- update(Request $request, string $id)
- destroy(string $id)

Compliant:
Parameter, tipe, nama, dan urutan parameter
sesuai dengan kontrak penelitian.

Violation:
Signature parameter tidak memenuhi kontrak.

Penggunaan alias Request yang sah dapat diterima
apabila merujuk pada class Request yang benar.

Return type belum ditetapkan sebagai persyaratan
tambahan pada rancangan ini.

Perlu keputusan tim apabila pemeriksaan return
type ingin dimasukkan ke ruleset berikutnya.

## 6. Gaya Kode

### LV-G01 — Laravel Pint

Definisi:
Controller harus memenuhi pemeriksaan Pint
menggunakan preset laravel yang ditetapkan.

Compliant:
Pint dengan versi dan konfigurasi terkunci
menyatakan controller tidak memiliki pelanggaran.

Violation:
Pint melaporkan pelanggaran gaya kode.

Unknown:
Pint tidak tersedia, gagal dijalankan, atau
controller tidak dapat diperiksa secara sah.

Penggunaan Pint secara wajib merupakan keputusan
profil penelitian, bukan kewajiban universal Laravel.

### LV-G05 — Array validation

Definisi:
Aturan validasi setiap field ditulis menggunakan
bentuk array, bukan string dengan pemisah pipe.

Contoh bentuk yang diterima:

    'name' => ['required', 'string']

Contoh bentuk yang ditolak dalam profil penelitian:

    'name' => 'required|string'

Laravel mendukung kedua bentuk tersebut.
Penelitian memilih bentuk array.

Applicability:
Action yang memiliki deklarasi aturan validasi.

## 7. Validasi

### LV-V01 — Validasi sebelum penyimpanan

Definisi:
Action store dan update harus menjalankan validasi
Laravel sebelum operasi penyimpanan data.

Compliant:
Validasi benar-benar dijalankan sebelum persistence
menggunakan mekanisme yang diterima profil.

Violation:
Validasi tidak dijalankan atau data disimpan
sebelum validasi.

Keberadaan Validator::make saja tidak cukup
untuk membuktikan validasi telah dijalankan.

### LV-V02 — Kelengkapan validasi field

Definisi:
Setiap field dalam spesifikasi resource harus
memiliki aturan validasi pada store dan update.

Compliant:
Seluruh field spesifikasi memiliki aturan
validasi yang dapat diidentifikasi.

Violation:
Satu atau lebih field tidak memiliki aturan
validasi yang diperlukan.

Ketepatan perilaku setiap constraint juga perlu
diperiksa melalui functional testing.

### LV-V03 — Unique validation update

Definisi:
Field unique pada action update menggunakan
Rule::unique dengan ignore terhadap identitas
record yang tepercaya.

Compliant:
Aturan unique mengacu pada tabel dan kolom
yang sesuai serta mengabaikan record yang benar.

Violation:
Identitas ignore berasal langsung dari input
pengguna yang tidak tepercaya, identitas record
salah, atau mekanisme unique update tidak
memenuhi kontrak penelitian.

Not Applicable:
Spesifikasi tidak memiliki field unique
yang relevan dengan action update.

Catatan keamanan:
Input request yang dikendalikan pengguna tidak
boleh langsung diberikan kepada ignore.

### LV-V04 — Automatic validation response

Definisi:
Kegagalan validasi diserahkan kepada mekanisme
Laravel untuk menghasilkan respons JSON 422
pada request yang mengharapkan JSON.

Compliant:
Kegagalan validasi ditangani melalui mekanisme
ValidationException sesuai profil.

Violation:
Kegagalan validasi ditangani menggunakan pola
manual yang dilarang oleh profil penelitian,
termasuk penanganan manual ValidationException,
fails/passes, atau respons validasi 422 buatan.

Angka 422 yang tidak berkaitan dengan penanganan
kegagalan validasi bukan bukti pelanggaran aturan.

Ketidaktersediaan validasi juga diperiksa melalui
LV-V01.

### LV-V05 — Nullable field

Definisi historis:
Field opsional harus memiliki aturan nullable.

Temuan review:
Field opsional tidak selalu berarti field tersebut
boleh bernilai null.

Usulan definisi:
Field yang menurut spesifikasi boleh bernilai null
harus menggunakan aturan nullable.

Applicability pada MVP:
Tidak berlaku karena seluruh field yang didukung
pada spesifikasi saat ini bersifat required.

Label yang diusulkan pada corpus MVP:
NA.

Status:
PENDING_TEAM_APPROVAL.

Definisi historis tetap dipertahankan.
Usulan definisi tidak diterapkan sebagai perubahan
implementasi pada tahap ini.

## 8. Pengolahan Input

### LV-I01 — Penggunaan data tervalidasi

Definisi:
Data yang disimpan harus berasal dari hasil
validasi atau pengolahan data tervalidasi yang sah.

Compliant:
Data persistence dapat ditelusuri ke hasil
validate, validated, atau safe yang sesuai.

Violation:
Persistence menggunakan data mentah atau data
yang tidak melewati validasi sebagaimana
dipersyaratkan profil.

Keberadaan variabel dengan nama validated saja
tidak membuktikan asal data tersebut.

### LV-I02 — Pembatasan input mentah

Definisi:
Pembacaan ulang input mentah yang dilarang
oleh profil penelitian tidak boleh dilakukan.

Compliant:
Controller menggunakan data tervalidasi dan
tidak membaca ulang input mentah secara terlarang.

Violation:
Controller mengambil kembali input mentah
melalui all, input, only, except, atau mekanisme
lain yang dilarang dalam kontrak penelitian.

Pengecualian:
Pembacaan data untuk argumen masukan validator
dapat diterima sesuai kebutuhan validasi.

Pengecualian tidak memberikan izin umum
menggunakan data mentah untuk persistence.

## 9. Eloquent dan Akses Data

### LV-E01 — Pengambilan record

Definisi:
Action show, update, dan destroy menggunakan
findOrFail atau firstOrFail untuk mengambil
record yang relevan.

Compliant:
Record diambil dengan mekanisme yang diterima
oleh profil penelitian.

Violation:
Pengambilan record menggunakan mekanisme
yang dilarang atau tidak memenuhi kontrak.

Perilaku terhadap ID yang tidak tersedia
diperiksa pula melalui functional testing.

### LV-E02 — Penggunaan Eloquent ORM

Definisi:
Akses data controller menggunakan Eloquent
sesuai kontrak penelitian.

Compliant:
Akses data menggunakan mekanisme model Eloquent
yang diterima.

Violation:
Controller menggunakan DB facade, raw SQL,
PDO, mysqli, atau mekanisme akses data lain
yang dilarang profil.

Query Builder merupakan fitur resmi Laravel.
Larangan pada aturan ini merupakan pembatasan
ruang lingkup penelitian.

### LV-E03 — Update dan delete instance model

Definisi:
Operasi update dan delete dilakukan terhadap
instance model yang telah diambil.

Compliant:
Perubahan atau penghapusan record dilakukan
melalui instance model yang relevan.

Violation:
Operasi menggunakan mass update atau mass delete
yang tidak memenuhi kontrak penelitian.

Pelabelan harus mempertimbangkan asal objek
dan tidak hanya nama method update atau delete.

## 10. Respons dan Runtime

### LV-R01 — HTTP response eksplisit

Definisi:
Action mengembalikan respons secara eksplisit
melalui response()->json(...) atau
response()->noContent().

Compliant:
Bentuk respons action yang diperiksa memenuhi
kontrak respons penelitian.

Violation:
Action menggunakan bentuk respons yang
dilarang atau tidak memiliki return yang
dipersyaratkan.

Ketepatan status HTTP dan isi respons juga
diperiksa melalui functional testing.

Action yang hilang dan return yang tidak dapat
dicapai perlu memiliki kebijakan pelabelan
yang konsisten dalam protokol T3.

### LV-R02 — Larangan debugging

Definisi:
Controller tidak menggunakan fungsi debugging
atau penghentian runtime yang dilarang.

Compliant:
Tidak terdapat pemanggilan fungsi debugging
dan penghentian eksekusi yang dilarang.

Violation:
Terdapat penggunaan dd, dump, var_dump,
print_r, var_export, exit, atau die
yang melanggar kontrak penelitian.

Teks dalam komentar dan string tidak otomatis
dianggap sebagai pemanggilan fungsi.

### LV-R03 — Penggunaan config

Definisi:
Controller tidak memanggil env() secara langsung.

Compliant:
Controller tidak menggunakan env() untuk
membaca konfigurasi secara langsung.

Violation:
Controller memanggil env() secara langsung.

Konfigurasi aplikasi dapat diakses melalui config()
sesuai kebutuhan.

Controller yang tidak membutuhkan konfigurasi
tidak diwajibkan menambahkan pemanggilan config().

## 11. Kebijakan Pelabelan

Usulan kebijakan untuk T3:

- Penilaian dilakukan terhadap setiap pasangan
  controller dan aturan.
- Applicability ditentukan sebelum compliance.
- Satu controller dapat melanggar beberapa aturan.
- Ketidaktersediaan bukti menghasilkan label U.
- Sintaks PHP yang tidak valid tidak otomatis
  membuktikan pelanggaran seluruh aturan lain.
- Kegagalan satu aturan tidak otomatis menentukan
  label aturan lain.
- Temuan Critic Agent bukan sumber reference label.
- Pemeriksaan PHP lint dan Pint sebagai alat
  referensi perlu dilaporkan terpisah apabila
  menggunakan mekanisme yang sama dengan Critic.
- Kasus ambigu harus melalui adjudikasi sebelum
  pembekuan corpus.

## 12. Hubungan dengan Implementasi

Definisi operasional menggambarkan kondisi
kepatuhan yang ingin diperiksa.

Kemampuan implementasi berbasis token belum
tentu mencakup seluruh kondisi tersebut.

Perbedaan antara reference label dan hasil
Critic Agent harus diperiksa melalui T3.

Definisi tidak boleh dipersempit semata-mata
agar hasil pengujian Critic Agent terlihat baik.

## 13. Keputusan yang Masih Terbuka

- Finalisasi klasifikasi dasar E/C/P dan penanda K.
- Persetujuan applicability LV-V05 pada MVP.
- Kebijakan LV-S07 mengenai return type.
- Pelabelan LV-R01 pada action yang hilang dan
  return yang tidak dapat dicapai.
- Kebijakan dependensi antarrule pada kandidat
  dengan syntax error.
- Persetujuan akhir tim terhadap definisi.

## 14. Referensi

Dokumen ini disusun berdasarkan:

- evaluation/laravel-development-t2/rule-review.md
- evaluation/laravel-development-t2/rule-matrix.json
- evaluation/laravel-development-t2/references.md
- evaluation/laravel-development-t2/review-decisions.md
- critic_agent/laravel_rules.py
- critic_agent/laravel_profile.py

Referensi resmi Laravel yang telah dicatat pada
evidence historis tetap menjadi dasar penelaahan.

Tidak ada klaim independent human review baru
pada penyusunan rancangan ini.