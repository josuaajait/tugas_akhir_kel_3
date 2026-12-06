# Rubrik Penilaian Manusia: Profil `laravel-12-v3`

**Status:** DRAF untuk rapat tim. Belum disahkan. Disusun Claude (asisten AI) atas permintaan pemilik repo pada 6 Desember 2026.
**Dasar:** daftar aturan di `docs/draf-aturan-standar-laravel.md`, review sumber T2 (`evaluation/laravel-development-t2/`), dan audit 6 Desember 2026 (temuan V-01).
**Berlaku untuk:** pelabelan korpus T3 dan review independen sampel kode akhir.

## 1. Tujuan

Rubrik ini dipakai **manusia** untuk menilai controller **tanpa melihat hasil Critic**. Dengan begitu, putusan Critic bisa dibandingkan dengan penilaian yang tidak berasal dari Critic sendiri.

Setiap aturan diberi tiga keterangan:

- **Dasar.** P = syarat PHP. E = ketentuan eksplisit di dokumentasi Laravel 12.x. C = cara resmi yang dicontohkan dokumentasi.
- **Pilihan proyek.** "Ya" berarti dokumentasi Laravel mengizinkan cara lain, tetapi profil penelitian ini sengaja memilih satu cara. Pelanggaran aturan seperti ini **bukan** berarti kode "tidak sesuai Laravel". Artinya kode tidak sesuai profil penelitian. Bab 5 harus membedakan keduanya.
- **Kriteria.** Kapan PATUH, MELANGGAR, atau N/A.

## 2. Label

Sama dengan protokol T3:

| Label | Kapan dipakai |
| --- | --- |
| `COMPLIANT` | Kode memenuhi kriteria PATUH. |
| `VIOLATED` | Ada minimal satu hal yang memenuhi kriteria MELANGGAR. Catat baris dan alasannya. |
| `NOT_APPLICABLE` | Kondisi N/A terpenuhi, misalnya spesifikasi tanpa field unique untuk LV-V03. |
| `UNDETERMINED` | Penilai tidak bisa memastikan, misalnya karena sintaks rusak sehingga aturan lain tidak bisa dinilai. Tulis alasannya. **Jangan menebak.** |

Satu controller dinilai terhadap **semua** aturan, bukan hanya aturan yang menjadi target kasus.

## 3. Rubrik per aturan

### Sintaks dan struktur

| ID | Dasar | Pilihan proyek | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-S01 | P | Tidak | File valid PHP (`php -l` lolos). | Ada kesalahan sintaks. | — |
| LV-S02 | E | Tidak | Tepat satu `namespace App\Http\Controllers;`. | Namespace lain, tidak ada namespace, atau lebih dari satu. | — |
| LV-S03 | E | Tidak | Tepat satu class konkret dengan nama sesuai spesifikasi. | Nama berbeda, abstract, atau lebih dari satu class. | — |
| LV-S04 | C | **Ya**: Laravel mengizinkan resource parsial (`only`/`except`). | Ada `index`, `store`, `show`, `update`, `destroy`. | Salah satu tidak ada atau berganti nama. | — |
| LV-S05 | C | Tidak | Kelima aksi `public` dan tidak `static`. | Aksi `protected`/`private`/`static`. | — |
| LV-S06 | E | Tidak | Tidak ada `create`/`edit`. | Ada `create` atau `edit`. | — |
| LV-S07 | C | **Ya**: Laravel juga mendukung route model binding dan tipe parameter lain. | Signature sama dengan stub `make:controller --api` (`show(string $id)`, `update(Request $request, string $id)`, `destroy(string $id)`, tanpa return type, `Request` = `Illuminate\Http\Request`). | Tipe/parameter berbeda, misalnya `show($id)`, `int $id`, atau `Product $product`. | — |

### Validasi dan input

| ID | Dasar | Pilihan proyek | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-V01 | C | **Ya**: Form Request di luar cakupan karena hanya controller yang dinilai. | `store`/`update` memvalidasi lewat `$request->validate([...])` atau `Validator::make(...)->validate()`/`validated()` **sebelum** menyimpan. | Tidak ada validasi, validasi setelah simpan, atau cek manual `isset`/`empty`/`$request->has`. | — |
| LV-V02 | C | Tidak (turunan spesifikasi) | Aturan validasi berupa array literal/variabel lokal yang berisi **setiap** field spesifikasi. | Ada field spesifikasi tanpa aturan, atau aturan tidak bisa dibaca sebagai array. | — |
| LV-V03 | E | Tidak | Unique di `update` memakai `Rule::unique(tabel, kolom)->ignore($model)` dengan `$model` hasil `findOrFail`. | `ignore($id)`, `ignore` dengan input request, atau string `unique:` tanpa `ignore`. | Spesifikasi tanpa field unique. |
| LV-V04 | C | **Ya**: dokumentasi juga mencontohkan `if ($validator->fails())` pada validator manual. | Kegagalan validasi **benar-benar** diserahkan ke Laravel (422 otomatis). | `catch (ValidationException)`, cek `fails()`/`passes()`, membuat respons 422 sendiri. **Menunggu keputusan tim (EDGE-005):** validator dibuat tetapi tidak pernah dijalankan. | — |
| LV-V05 | E | Tidak | Field opsional memakai `nullable`. | Field opsional tanpa `nullable`. | **Selalu N/A pada kontrak saat ini**, karena `spec.py` mewajibkan `required` untuk semua field. |
| LV-I01 | E | Tidak | Data yang disimpan hanya berasal dari hasil `validate()`/`validated()`/`safe()`. | `create($request->all())`, assignment atribut dari input mentah, dan sejenisnya. | — |
| LV-I02 | C | **Ya**: Laravel menyediakan banyak cara membaca input. | Setelah validasi, input mentah tidak dibaca lagi (kecuali argumen data `Validator::make`). | `$request->input()`, `all()`, `only()`, properti dinamis, `request()`, `$_POST`, dan sejenisnya. | — |

### Eloquent

| ID | Dasar | Pilihan proyek | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-E01 | C | **Ya**: `find()` + `abort(404)` juga cara Laravel yang sah. | Record per-ID diambil dengan `findOrFail`/`firstOrFail`. | `find`/`first`/`firstWhere`/`sole`, cek null manual, atau `abort*`. Satu method dihitung **satu** pelanggaran (sejak v2). | — |
| LV-E02 | E | **Ya**: query builder `DB` adalah fitur resmi Laravel. | Akses data hanya lewat model Eloquent. | `DB::`, `*Raw(`, PDO, `mysqli`. | — |
| LV-E03 | C | **Ya**: mass update/delete adalah fitur resmi. | `update`/`destroy` bekerja pada instance yang sudah diambil. | `Model::where(...)->update/delete(...)` tanpa `findOrFail` sebelumnya di rantai yang sama. | — |

### Respons dan runtime

| ID | Dasar | Pilihan proyek | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-R01 | C | **Ya**: Laravel juga otomatis mengubah array/model/JsonResource menjadi JSON. | Setiap aksi punya `return`, dan **setiap** `return` adalah `response()->json(...)` atau `response()->noContent(...)`. | Tidak ada `return`; `return` lain (`response($x)`, `response()->status(...)`, array, model); `echo`/`print`/`json_encode`/`header()`. **Menunggu keputusan tim (SYN-020, SYN-024)**, lihat bagian 4. | — |
| LV-R02 | C | Tidak | Tidak ada `exit`/`die`/`dd`/`dump`/`var_dump`/`print_r`/`var_export`. | Salah satunya ada. | — |
| LV-R03 | E | Tidak | Tidak memanggil `env()`. | Memanggil `env()`. | — |

### Gaya

| ID | Dasar | Pilihan proyek | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-G01 | E (Pint ada) | **Ya** (catatan T2): mewajibkan preset `laravel` tanpa konfigurasi adalah ketentuan profil penelitian. | Pint 1.32.3, `--preset=laravel`, lolos `--test`. | Pint melaporkan minimal satu fixer. | — |
| LV-G05 | C | **Ya** (catatan T2): Laravel mendukung string pipe `'required\|string'`. | Aturan tiap field berupa array. | Aturan tiap field berupa string pipe. | — |

**Cara menilai LV-G01:** pakai keluaran Pint terkunci, karena Pint sendiri adalah alat ukur yang tepat untuk klaim "lolos Pint versi X". Penilai manusia tidak perlu meniru Pint. Kalau Pint tidak dijalankan, beri label `UNDETERMINED`.

## 4. Keputusan yang harus diambil tim sebelum pelabelan

| No | Pertanyaan | Usulan (draf AI, belum disetujui) |
| --- | --- | --- |
| K-1 | **Satu kesalahan, satu aturan?** Apakah satu cacat hanya dihitung pada aturan yang paling tepat? | Ya. Contoh: method `index` yang hilang dihitung di LV-S04/S07 saja, bukan juga di LV-R01. |
| K-2 | SYN-020: `return` yang benar setelah `dd()`. Patuh LV-R01? | COMPLIANT. `dd()` sudah dihitung di LV-R02. |
| K-3 | SYN-024: `index` hilang, diganti `listing`. LV-R01 untuk method yang hilang? | COMPLIANT (mengikuti K-1). |
| K-4 | EDGE-005: `Validator::make(...)` tanpa `validate()`. Melanggar LV-V04? | VIOLATED. Kegagalan validasi tidak pernah diserahkan ke Laravel. |
| K-5 | Aturan berstatus "pilihan proyek" tetap wajib untuk LOLOS? | Ya (keputusan 4 Desember). Tetapi laporan Bab 5 memisahkan "melanggar ketentuan Laravel" dari "melanggar pilihan profil penelitian". |
| K-6 | Rubrik ini dibekukan sebagai versi `rubrik-laravel-12-v3`, dan perubahan berikutnya menjadi versi baru? | Ya. Bekukan **sebelum** pelabelan dimulai. |

## 5. Prosedur penilaian independen (ringkas)

1. Rubrik disahkan dan dibekukan (K-6), lalu hash file dicatat.
2. Paket penilaian dibuat dengan ID kasus acak. Identitas awal/akhir dan cabang A/B disamarkan. Paket tidak berisi prediksi Critic maupun label AI.
3. Dua orang berbeda menilai paket yang sama. Keduanya bukan pembuat aturan dan bukan pembuat kasus mutasi. Kalau terpaksa, paparan sebelumnya wajib dicatat.
4. Setiap label disertai alasan, baris, nama, dan tanggal sebenarnya.
5. Perbedaan antarpenilai diselesaikan dengan diskusi. Label awal, perbedaan, dan hasil penyelesaian semuanya disimpan.
6. Label dikunci, lalu **setelah itu** prediksi Critic dijalankan dan dibandingkan.
