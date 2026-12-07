# Rubrik Penilaian Manusia: Profil `laravel-12-v4`

**Status:** DRAF. Belum disahkan. Disusun Claude (asisten AI) pada 7 Desember 2026 dari keputusan K-1–K-9 dan P-10 yang disampaikan tim (lihat `rapat-keputusan-rubrik-v3.md`). Rubrik ini menggantikan draf `rubrik-laravel-12-v3.md`, yang tetap disimpan sebagai riwayat dan tidak dibekukan.

**Sebelum dibekukan (K-6), tim masih harus:**

1. Membaca teks rubrik ini dan memastikan isinya sesuai dengan keputusan.
2. Menulis contoh patuh dan melanggar untuk LV-S02, LV-S03, dan LV-S06 di paket rapat (K-8). Contohnya harus baru, bukan dari korpus T3.
3. Memutuskan usulan revisi definisi LV-V05 dari T2 (lihat baris LV-V05).
4. Mengisi peran peserta dan paparannya di paket rapat, lalu menghapus status DRAF ini.

**Dasar:** daftar aturan di `docs/draf-aturan-standar-laravel.md`, review sumber T2 (`evaluation/laravel-development-t2/`), audit 6 Desember 2026, dan keputusan K-1–K-9.
**Berlaku untuk:** pelabelan korpus T3 dan review independen sampel kode awal dan akhir dari `pair_id` yang sama (PRD v1.4 §12.9). Rubrik ini adalah alat ukur manusia. Detektor ruleset `laravel-12-v4` belum diimplementasikan, dan selisih antara rubrik dan detektor dilaporkan sebagai temuan, bukan alasan mengubah label.

## 1. Tujuan

Rubrik ini dipakai **manusia** untuk menilai controller **tanpa melihat hasil Critic**. Dengan begitu, putusan Critic bisa dibandingkan dengan penilaian yang tidak berasal dari Critic sendiri.

Setiap aturan diberi empat keterangan:

- **Dasar.** P = syarat PHP. E = ketentuan eksplisit di dokumentasi Laravel 12.x. C = cara resmi yang dicontohkan dokumentasi. H = kontrak harness atau spesifikasi penelitian. R = prasyarat runtime (bukan ketentuan tertulis Laravel).
- **Status (K-5).** **Wajib** berarti aturan ini menentukan LOLOS. **Saran** berarti Laravel mengizinkan cara lain. Aturan saran tetap dinilai dan dilaporkan, tetapi tidak menentukan LOLOS. Di Bab 5, pelanggaran aturan saran ditulis sebagai "tidak sesuai profil penelitian", **bukan** "tidak sesuai Laravel".
- **Kriteria.** Kapan PATUH, MELANGGAR, atau N/A.
- **Bagian.** Untuk LV-S05 dan LV-V01, satu aturan memuat bagian wajib dan bagian saran. Saat memberi `VIOLATED`, catat bagian mana yang dilanggar.

Status tidak mengubah cara menilai. Penilai memberi label yang sama untuk aturan wajib dan saran. Status hanya dipakai saat menghitung LOLOS.

## 2. Label

| Label | Kapan dipakai |
| --- | --- |
| `COMPLIANT` | Kode memenuhi kriteria PATUH. |
| `VIOLATED` | Ada minimal satu hal yang memenuhi kriteria MELANGGAR. Catat baris, alasan, dan (untuk LV-S05/LV-V01) bagiannya. |
| `NOT_APPLICABLE` | Kondisi N/A terpenuhi, misalnya spesifikasi tanpa field unique untuk LV-V03. |
| `UNDETERMINED` | Penilai tidak bisa memastikan, misalnya karena sintaks rusak sehingga aturan lain tidak bisa dinilai, atau pemeriksaan alat (Pint) tidak dijalankan. Tulis alasannya. **Jangan menebak.** |

Satu controller dinilai terhadap **semua** aturan, bukan hanya aturan yang menjadi target kasus.

### Satu cacat, satu aturan (K-1)

Satu cacat dihitung **hanya pada aturan yang paling tepat**. Bila satu cacat cocok dengan beberapa aturan, pakai urutan prioritas **S → V/I → E → R → G**: aturan di kelompok yang lebih awal yang dipakai, dan aturan lain untuk cacat yang sama diberi `COMPLIANT`.

Akibatnya:

- Method wajib yang hilang atau berganti nama dihitung di **LV-S04**. LV-R01 untuk method itu `COMPLIANT` (K-3).
- `return` yang sesuai LV-R01 tetap `COMPLIANT` walaupun didahului `dd()`/`exit`. Debugging dihitung di **LV-R02** (K-2). Rubrik menilai bentuk kode, bukan perilaku saat dijalankan.
- Validator yang dibuat tetapi tidak pernah dijalankan dihitung di **LV-V01** (bagian inti). LV-V04 untuk cacat itu `COMPLIANT` (K-4).

## 3. Rubrik per aturan

### Sintaks dan struktur

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-S01 | P | **Wajib** | File valid PHP (`php -l` lolos). | Ada kesalahan sintaks. | — |
| LV-S02 | C+H | **Wajib** (kontrak harness): PSR-4 mengizinkan namespace lain asalkan foldernya sesuai, tetapi harness memuat controller dari namespace ini. | Tepat satu `namespace App\Http\Controllers;`. | Namespace lain, tidak ada namespace, atau lebih dari satu. | — |
| LV-S03 | C+H | **Wajib** (kontrak harness/spesifikasi): PSR-4 tidak secara umum mewajibkan tepat satu class per berkas. | Tepat satu class konkret dengan nama sesuai spesifikasi. | Nama berbeda, abstract, atau lebih dari satu class. | — |
| LV-S04 | C | Saran: Laravel mengizinkan resource parsial (`only`/`except`). Method yang hilang tetap tertangkap tes perilaku. | Ada `index`, `store`, `show`, `update`, `destroy`. | Salah satu tidak ada atau berganti nama. | — |
| LV-S05 | C | Bagian *public*: **Wajib** (Laravel hanya bisa me-route method public). Bagian *non-static*: Saran (method static tetap bisa dipanggil). | Kelima aksi `public` dan tidak `static`. | Bagian *public*: aksi `protected`/`private`. Bagian *non-static*: aksi `static`. | — |
| LV-S06 | C | Saran (K-8): `apiResource` hanya tidak membuat rute untuk `create`/`edit`; Laravel tidak melarang method itu ada. | Tidak ada `create`/`edit`. | Ada `create` atau `edit`. | — |
| LV-S07 | C | Saran: Laravel juga mendukung route model binding dan tipe parameter lain. Signature yang salah tetap tertangkap tes perilaku. | Daftar parameter sama dengan stub `make:controller --api` (`index()`, `store(Request $request)`, `show(string $id)`, `update(Request $request, string $id)`, `destroy(string $id)`, `Request` = `Illuminate\Http\Request`). **Return type bebas** (K-7): ada atau tidaknya return type tidak dinilai. | Tipe/parameter berbeda, misalnya `show($id)`, `int $id`, atau `Product $product`. | — |

### Validasi dan input

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-V01 | C | Bagian *inti*: **Wajib**. Bagian *cara*: Saran. | *Inti:* `store`/`update` menjalankan validasi Laravel **sebelum** menyimpan. *Cara:* validasi ditulis sebagai `$request->validate([...])` atau `Validator::make(...)->validate()`/`validated()`. | *Inti:* tidak ada validasi Laravel, validasi setelah simpan, hanya cek manual `isset`/`empty`/`$request->has`, atau validator dibuat tetapi tidak pernah dijalankan (K-4). *Cara:* validasi berjalan, tetapi dengan bentuk lain, misalnya `Validator::make(...)` yang dijalankan lewat `fails()`/`passes()`. | — |
| LV-V02 | H | **Wajib** (turunan spesifikasi). | Aturan validasi berupa array literal/variabel lokal yang berisi **setiap** field spesifikasi. | Ada field spesifikasi tanpa aturan, atau aturan tidak bisa dibaca sebagai array. | — |
| LV-V03 | E | **Wajib**: dokumentasi Laravel melarang input pengguna sebagai argumen `ignore()`. | Unique di `update` memakai `Rule::unique(tabel, kolom)->ignore($model)` dengan `$model` hasil `findOrFail`/`firstOrFail` atau kuncinya. | `ignore($id)` dari parameter/request, `ignore` dengan input request, atau string `unique:` tanpa `ignore`. | Spesifikasi tanpa field unique. |
| LV-V04 | C | Saran: dokumentasi juga mencontohkan `if ($validator->fails())` pada validator manual. | Kegagalan validasi diserahkan ke Laravel (422 otomatis). Validator yang tidak pernah dijalankan juga `COMPLIANT` di sini karena cacatnya dihitung di LV-V01 (K-4). | `catch (ValidationException)`, cek `fails()`/`passes()`, atau membuat respons 422 sendiri. | — |
| LV-V05 | E | **Wajib** (anjuran eksplisit Laravel). | Field opsional memakai `nullable`. *Usulan revisi T2, belum diputuskan tim: "field yang menurut spesifikasi boleh bernilai null memakai `nullable`".* | Field opsional tanpa `nullable`. | Spesifikasi tanpa field `nullable`. Sejak perubahan `spec.py` 7 Desember 2026, spesifikasi boleh memuat field `nullable`, sehingga aturan ini **tidak lagi selalu N/A**. Spesifikasi lama yang semuanya `required` tetap N/A. |
| LV-I01 | C | Saran (mengikuti T2): perlindungan resmi Laravel terhadap mass assignment adalah `$fillable`/`$guarded` di model. | Data yang disimpan hanya berasal dari hasil `validate()`/`validated()`/`safe()`. | `create($request->all())`, assignment atribut dari input mentah, dan sejenisnya. | — |
| LV-I02 | C | Saran: Laravel menyediakan banyak cara membaca input. | Setelah validasi, input mentah tidak dibaca lagi (kecuali argumen data `Validator::make`). | `$request->input()`, `all()`, `only()`, properti dinamis, `request()`, `$_POST`, dan sejenisnya. | — |

### Eloquent

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-E01 | C | Saran: `find()` + `abort(404)` juga cara Laravel yang sah. | Record per-ID diambil dengan `findOrFail`/`firstOrFail`. | `find`/`first`/`firstWhere`/`sole`, cek null manual, atau `abort*`. Satu method dihitung **satu** pelanggaran. | — |
| LV-E02 | E | Saran: query builder `DB` adalah fitur resmi Laravel. | Akses data hanya lewat model Eloquent. | `DB::`, `*Raw(`, PDO, `mysqli`. | — |
| LV-E03 | C | Saran: mass update/delete adalah fitur resmi. | `update`/`destroy` bekerja pada instance yang sudah diambil. | `Model::where(...)->update/delete(...)` tanpa `findOrFail` sebelumnya di rantai yang sama. | — |

### Respons dan runtime

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-R01 | C | Saran: Laravel juga otomatis mengubah array/model/JsonResource menjadi JSON. | Setiap aksi yang ada punya `return`, dan **setiap** `return` adalah `response()->json(...)` atau `response()->noContent(...)`. Method yang hilang tidak dinilai di sini (K-3), dan `return` yang benar setelah debugging tetap PATUH (K-2). | Tidak ada `return`; `return` lain (`response($x)`, `response()->status(...)`, array, model); `echo`/`print`/`json_encode`/`header()`. | — |
| LV-R02 | R | **Wajib** (prasyarat runtime): bukan larangan tertulis Laravel, tetapi menghentikan eksekusi atau merusak respons API, termasuk di cabang yang tidak dilewati tes. | Tidak ada `exit`/`die`/`dd`/`dump`/`var_dump`/`print_r`/`var_export`. | Salah satunya ada. | — |
| LV-R03 | E | **Wajib**: dokumentasi Laravel membatasi `env()` pada berkas konfigurasi. | Tidak memanggil `env()`. | Memanggil `env()`. | — |

### Gaya

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-G01 | E (Pint ada) | Saran (catatan T2): Laravel menyediakan Pint, tetapi preset `laravel` tanpa konfigurasi adalah ketentuan profil penelitian. | Pint 1.32.3, `--preset=laravel`, lolos `--test`. | Pint melaporkan minimal satu fixer. | — |
| LV-G05 | C | Saran (catatan T2): Laravel mendukung string pipe `'required\|string'`. | Aturan tiap field berupa array. | Aturan tiap field berupa string pipe. | — |

**Cara menilai LV-G01:** pakai keluaran Pint terkunci, karena Pint sendiri adalah alat ukur yang tepat untuk klaim "lolos Pint versi X". Penilai manusia tidak perlu meniru Pint. Kalau Pint tidak dijalankan, beri label `UNDETERMINED`.

### Ringkasan status

- **Wajib (menentukan LOLOS):** LV-S01, LV-S02, LV-S03, LV-S05 (*public*), LV-V01 (*inti*), LV-V02, LV-V03, LV-V05, LV-R02, LV-R03, ditambah seluruh tes perilaku spesifikasi.
- **Saran:** LV-S04, LV-S05 (*non-static*), LV-S06, LV-S07, LV-V01 (*cara*), LV-V04, LV-I01, LV-I02, LV-E01, LV-E02, LV-E03, LV-R01, LV-G01, LV-G05.

## 4. Keputusan tim

Rincian dan alasan ada di `rapat-keputusan-rubrik-v3.md`. Dokumen itu memuat contoh kasus korpus dan **tidak boleh** diberikan kepada penilai.

| No | Status | Isi |
| --- | --- | --- |
| K-1 | Diputuskan | Satu cacat, satu aturan, dengan urutan prioritas S → V/I → E → R → G. |
| K-2 | Diputuskan | `return` yang benar setelah debugging: LV-R01 PATUH, debugging dihitung di LV-R02. |
| K-3 | Diputuskan | Method yang hilang: LV-R01 PATUH, dihitung di LV-S04. |
| K-4 | Diputuskan | Validator yang tidak dijalankan: LV-V01 (inti) MELANGGAR, LV-V04 PATUH. |
| K-5 | Diputuskan | Hanya aturan wajib yang menentukan LOLOS (lihat ringkasan status). |
| K-6 | Diputuskan | Versi beku diberi nama `rubrik-laravel-12-v4`. Perubahan sesudah pembekuan menjadi `v4.1` dan seterusnya. |
| K-7 | Diputuskan | Return type bebas. |
| K-8 | Diputuskan | LV-S02 dan LV-S03 wajib (kontrak harness). LV-S06 menjadi saran. |
| K-9 | Diputuskan | Lihat bagian 6. |

## 5. Prosedur penilaian independen (ringkas)

1. Rubrik disahkan dan dibekukan (K-6), lalu hash berkas dicatat.
2. Paket penilaian dibuat dengan ID kasus acak. Identitas awal/akhir dan cabang A/B disamarkan. Paket tidak berisi prediksi Critic maupun label AI.
3. Dua orang berbeda menilai paket yang sama. Keduanya bukan pembuat aturan dan bukan pembuat kasus mutasi. Kalau terpaksa, paparan sebelumnya wajib dicatat.
4. Setiap label disertai alasan, baris, nama, dan tanggal sebenarnya.
5. Perbedaan antarpenilai diselesaikan dengan diskusi. Label awal, perbedaan, dan hasil penyelesaian semuanya disimpan.
6. Label dikunci, lalu **setelah itu** prediksi Critic dijalankan dan dibandingkan.

## 6. Sampel awal–akhir dan perlakuan label (K-9)

- **Cakupan.** Untuk setiap `pair_id` terpilih dinilai kode awal, akhir A, dan akhir B dengan rubrik yang sama, oleh penilai yang sama, dengan posisi disamarkan.
- **Jumlah.** 2 pasangan per spesifikasi.
- **Pemilihan.** Setelah run final selesai dan sebelum siapa pun membuka hasil Critic, hasil tes acuan, atau kode akhir. `pair_id` diurutkan per spesifikasi lalu diacak dengan seed `20261207`, dan 2 teratas per spesifikasi diambil. Pemilihan dilakukan dari semua pasangan, termasuk yang salah satu cabangnya ERROR. Pasangan yang tidak dapat dinilai dilaporkan beserta alasannya. Penggantinya adalah pasangan berikutnya dalam urutan acak yang sama, dan penggantian ikut dilaporkan.
- **Kode identik.** Kode dengan hash yang sama dinilai sekali dan labelnya dipakai untuk setiap posisi. Jumlahnya dilaporkan.
- **Penyebut.** `NOT_APPLICABLE` dan `UNDETERMINED` keluar dari penyebut. Jumlah `UNDETERMINED` dilaporkan per aturan. Transisi dari atau ke `UNDETERMINED` dilaporkan sebagai kategori sendiri. Pemeriksaan yang tidak dijalankan diberi `UNDETERMINED` dengan alasan "tidak dijalankan".
- **Pelaporan.** Per aturan: jumlah *melanggar→patuh*, *patuh→melanggar*, dan *tetap*, dipisah antara aturan wajib dan saran, disertai hasil tes acuan dan Pint.
