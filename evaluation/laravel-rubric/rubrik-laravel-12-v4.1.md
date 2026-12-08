# Rubrik Penilaian Manusia: Profil `laravel-12-v4` — Revisi `v4.1`

**Status:** DRAF. Belum disahkan. Disusun Claude (asisten AI) pada 8 Desember 2026 atas keputusan P-1 dari Mikhael Josua Roganda dalam sesi Claude Code. Revisi ini hanya mengubah kriteria LV-V03 (lihat bagian 0). Semua bagian lain sama persis dengan `rubrik-laravel-12-v4.md` yang beku (`rubric_sha256 df9d17b9…`). Versi v4 dan berkas freeze-nya tetap disimpan dan tidak diubah.

**Sebelum dibekukan, tim masih harus:** (1) mengonfirmasi perubahan LV-V03 dalam rapat atau persetujuan tertulis yang dicatat; (2) menghapus status DRAF; (3) menjalankan `freeze_rubric.py --rubric evaluation/laravel-rubric/rubrik-laravel-12-v4.1.md` dengan tanggal dan peserta sebenarnya.

## 0. Perubahan dari v4

| Aturan | v4 (beku) | v4.1 | Alasan |
| --- | --- | --- | --- |
| LV-V03 | `$model` harus hasil `findOrFail`/`firstOrFail` atau kuncinya. | `$model` adalah record Eloquent yang dimuat di method `update` (misalnya `find`, `findOrFail`, `first`, `firstOrFail`), atau kuncinya. | Dokumentasi Laravel 12 (`validation#rule-unique`) hanya melarang input yang dikendalikan pengguna masuk ke `ignore()` dan menganjurkan ID buatan sistem dari instance model Eloquent. Cara memuat model diatur terpisah oleh LV-E01 (saran). Tanpa revisi ini, LV-E01 praktis menjadi wajib pada spesifikasi yang punya field unique. |

**Dasar:** daftar aturan di `docs/draf-aturan-standar-laravel.md`, review sumber T2 (`evaluation/laravel-development-t2/`), audit 6 Desember 2026, dan keputusan K-1–K-9.
**Berlaku untuk:** pelabelan korpus T3 dan review independen sampel kode awal dan akhir dari `pair_id` yang sama (PRD v1.4 §12.9). Rubrik ini adalah alat ukur manusia. Detektor ruleset `laravel-12-v4` (`critic_agent/laravel_rules_v4.py`) mengikuti revisi v4.1, dan selisih antara rubrik dan detektor dilaporkan sebagai temuan, bukan alasan mengubah label.

## 1. Tujuan

Rubrik ini dipakai **manusia** untuk menilai controller **tanpa melihat hasil Critic**. Dengan begitu, putusan Critic bisa dibandingkan dengan penilaian yang tidak berasal dari Critic sendiri.

Setiap aturan diberi empat keterangan:

- **Dasar.** P = syarat PHP. E = ketentuan eksplisit di dokumentasi Laravel 12.x. C = cara resmi yang dicontohkan dokumentasi. H = kontrak harness atau spesifikasi penelitian. R = prasyarat runtime (bukan ketentuan tertulis Laravel).
- **Status (K-5).** **Wajib** berarti aturan ini menentukan LOLOS. **Saran** berarti Laravel mengizinkan cara lain. Aturan saran tetap dinilai dan dilaporkan, tetapi tidak menentukan LOLOS. Di Bab 5, pelanggaran aturan saran ditulis sebagai "tidak sesuai profil penelitian", **bukan** "tidak sesuai Laravel".
- **Kriteria.** Kapan PATUH, MELANGGAR, atau N/A.
- **Bagian.** Untuk LV-S05 dan LV-V01, satu aturan memuat bagian wajib dan bagian saran. Saat memberi `VIOLATED`, catat bagian mana yang dilanggar.

Status tidak mengubah cara memberi label. Untuk aturan campuran, catat bagian dan alasan pelanggaran secara terpisah; VIOLATED pada bagian saran saja tidak menggagalkan LOLOS v4. Semua test perilaku internal dan seluruh bagian wajib yang applicable menentukan kelulusan internal menurut PRD. Rubrik manusia tidak menggantikan hasil test internal/acuan, serta tidak menyatakan LOLOS detektor aktual. Pemeriksaan wajib yang tidak dapat diselesaikan tidak dianggap lulus.

## 2. Label

| Label | Kapan dipakai |
| --- | --- |
| `COMPLIANT` | Kode memenuhi kriteria PATUH. |
| `VIOLATED` | Ada minimal satu hal yang memenuhi kriteria MELANGGAR. Catat baris, alasan, dan (untuk LV-S05/LV-V01) bagiannya. |
| `NOT_APPLICABLE` | Kondisi N/A terpenuhi, misalnya spesifikasi tanpa field unique untuk LV-V03. |
| `UNDETERMINED` | Penilai tidak bisa memastikan, misalnya karena sintaks rusak sehingga aturan lain tidak bisa dinilai, atau pemeriksaan alat (Pint) tidak dijalankan. Tulis alasannya. **Jangan menebak.** |

Satu controller dinilai terhadap **semua** aturan, bukan hanya aturan yang menjadi target kasus. Tentukan applicability dari spesifikasi terikat, bukan dari ada/tidaknya temuan Critic. Jika syntax error dikonfirmasi melalui lint, LV-S01 VIOLATED; aturan yang tidak dapat dinilai menjadi UNDETERMINED, sedangkan N/A yang dapat dibuktikan dari spesifikasi tetap NOT_APPLICABLE. Tidak ada inferensi patuh atau melanggar secara otomatis. `NOT_EVALUATED` adalah status detektor, bukan pilihan label manusia. NA/U tidak menjadi TN dan dikeluarkan dari confusion matrix biner; untuk acuan C/V tanpa prediksi, catat coverage dan alasan. Perlakuan agregasi final untuk acuan C/V tanpa prediksi dan target klasifikasi tingkat kode ditetapkan pada protokol evaluasi (P-11) sebelum protokol tersebut dibekukan dan prediksi evaluasi dijalankan. Pembekuan rubrik ini tidak mengesahkan P-11.

### Satu cacat, satu aturan (K-1)

Satu cacat dihitung **hanya pada aturan yang paling tepat**. Bila satu cacat cocok dengan beberapa aturan, pakai urutan prioritas **S → V/I → E → R → G**: aturan di kelompok yang lebih awal yang dipakai, dan jangan menghitung ulang cacat yang sama pada aturan lain. Aturan lain hanya diberi `COMPLIANT` bila kriteria lain yang applicable dapat dinilai dan terpenuhi, dengan perlakuan khusus K-2–K-4 di bawah. Jika ada cacat berbeda, aturan lain tetap dapat VIOLATED; jika bukti tidak cukup, gunakan UNDETERMINED. Urutan prioritas ini tidak menggantikan penilaian test perilaku.

Akibatnya:

- Action CRUD yang hilang atau berganti nama dihitung di **LV-S04**. Ketiadaan action tidak dihitung ulang pada LV-R01 (K-3); nilai action lain yang masih ada. LV-R01 `COMPLIANT` jika semua action yang dapat dinilai memenuhi kriteria. Jika tidak ada action yang dapat dinilai, beri `UNDETERMINED`, bukan kelulusan otomatis (keputusan tambahan T3.2).
- `return` yang sesuai LV-R01 tetap `COMPLIANT` walaupun didahului `dd()`/`exit`. Debugging dihitung di **LV-R02** (K-2). LV-R01 menilai bentuk return, bukan ketercapaian eksekusi atau kebenaran perilaku saat dijalankan.
- Validator yang dibuat tetapi tidak pernah dijalankan, atau pemeriksaan yang hasilnya diabaikan sehingga input invalid tetap diteruskan, dihitung di **LV-V01** (bagian inti, wajib). LV-V04 untuk cacat itu `COMPLIANT`, bukan N/A (K-4), selama tidak ada cacat penanganan respons lain yang berdiri sendiri.
- Jika validasi berjalan efektif tetapi respons kegagalan ditangani manual, atribusikan cacat penanganan manual tersebut pada **LV-V04** (saran), bukan sekaligus pada LV-V01 bagian cara untuk cacat yang sama (keputusan tambahan T3.2). LV-V01 bagian inti tetap dinilai berdasarkan efektivitas validasi. Bila tidak ada cacat lain pada LV-V01 dan seluruh kriteria lain yang dapat dinilai terpenuhi, beri LV-V01 `COMPLIANT`. Cara validasi berbeda yang merupakan cacat tersendiri tetap dinilai pada LV-V01 bagian cara; cacat independen lainnya dinilai menurut K-1. Jika bukti tidak cukup, gunakan `UNDETERMINED` dan catat alasannya.

## 3. Rubrik per aturan

### Sintaks dan struktur

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-S01 | P | **Wajib** | File valid PHP (`php -l` lolos). | Ada kesalahan sintaks. | — |
| LV-S02 | C+H | **Wajib** (kontrak harness): PSR-4 mengizinkan namespace lain asalkan foldernya sesuai, tetapi harness memuat controller dari namespace ini. | Tepat satu `namespace App\Http\Controllers;`. | Namespace lain, tidak ada namespace, atau lebih dari satu. | — |
| LV-S03 | C+H | **Wajib** (kontrak harness/spesifikasi): PSR-4 tidak secara umum mewajibkan tepat satu class per berkas. | Tepat satu class konkret dengan nama sesuai spesifikasi. | Nama berbeda, abstract, atau lebih dari satu class. | — |
| LV-S04 | C | Saran: Laravel mengizinkan resource parsial (`only`/`except`). Method yang hilang tetap tertangkap tes perilaku. | Ada `index`, `store`, `show`, `update`, `destroy`. | Salah satu tidak ada atau berganti nama. | — |
| LV-S05 | C | Bagian *public*: **Wajib** (Laravel hanya bisa me-route method public). Bagian *non-static*: Saran (method static tetap bisa dipanggil). | Aksi yang tersedia dan dapat dinilai `public` dan tidak `static`; ketiadaan aksi tidak dihitung ulang (LV-S04). | Bagian *public*: aksi `protected`/`private`. Bagian *non-static*: aksi `static`. | — |
| LV-S06 | C | Saran (K-8): `apiResource` hanya tidak membuat rute untuk `create`/`edit`; Laravel tidak melarang method itu ada. | Tidak ada `create`/`edit`. | Ada `create` atau `edit`. | — |
| LV-S07 | C | Saran: Laravel juga mendukung route model binding dan tipe parameter lain. Signature yang salah tetap tertangkap tes perilaku. | Daftar parameter sama dengan stub `make:controller --api` (`index()`, `store(Request $request)`, `show(string $id)`, `update(Request $request, string $id)`, `destroy(string $id)`, `Request` = `Illuminate\Http\Request`). **Return type bebas** (K-7): ada atau tidaknya return type tidak dinilai. | Tipe/parameter berbeda, misalnya `show($id)`, `int $id`, atau `Product $product`. | — |

### Validasi dan input

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-V01 | C | Bagian *inti*: **Wajib**. Bagian *cara*: Saran. | *Inti:* `store`/`update` menjalankan validasi Laravel secara efektif **sebelum** menyimpan, sehingga input invalid tidak diteruskan ke penyimpanan. *Cara:* validasi ditulis sebagai `$request->validate([...])` atau `Validator::make(...)->validate()`/`validated()`. | *Inti:* tidak ada validasi Laravel, validasi setelah simpan, hanya cek manual `isset`/`empty`/`$request->has`, atau validator dibuat tetapi tidak pernah dijalankan (K-4), termasuk pemeriksaan hasil validasi yang diabaikan sehingga input invalid tetap diteruskan. *Cara:* validasi efektif berjalan tetapi menggunakan bentuk lain yang merupakan cacat tersendiri terhadap profil. Jangan mengatribusikan kembali cacat inti sebagai pelanggaran cara. Untuk validasi efektif dengan penanganan respons manual (`fails()`/`passes()` yang ditangani), atribusikan cacat manual yang sama pada LV-V04 saja, sesuai bagian 2 (T3.2). | — |
| LV-V02 | H | **Wajib** (turunan spesifikasi). | Aturan validasi berupa array literal/variabel lokal yang berisi **setiap** field spesifikasi. | Ada field spesifikasi tanpa aturan, atau aturan tidak bisa dibaca sebagai array. | — |
| LV-V03 | E | **Wajib**: dokumentasi Laravel melarang input pengguna sebagai argumen `ignore()`. | Unique di `update` memakai `Rule::unique(tabel, kolom)->ignore($model)` dengan `$model` record Eloquent yang dimuat di method itu (misalnya `find`, `findOrFail`, `first`, `firstOrFail`), atau kuncinya (`$model->id`). Cara memuatnya dinilai di LV-E01. | `ignore($id)` dari parameter/request, `ignore` dengan input request, atau string `unique:` tanpa `ignore`. | Spesifikasi tanpa field unique. |
| LV-V04 | C | Saran: dokumentasi juga mencontohkan `if ($validator->fails())` pada validator manual. | Kegagalan validasi diserahkan ke Laravel (422 otomatis). Untuk cacat validasi tidak efektif yang sudah dihitung pada LV-V01, beri `COMPLIANT` di sini bila tidak ada cacat penanganan respons yang independen (K-4, T3.2). | Penanganan kegagalan validasi yang efektif secara manual, misalnya `catch (ValidationException)`, cek `fails()`/`passes()` dengan penanganan hasil, atau membuat respons 422 sendiri; jangan hitung ulang cacat yang sama pada LV-V01 bagian cara. | — |
| LV-V05 | E (bersyarat) | **Wajib bila applicable.** | Setiap field yang menurut spesifikasi terikat boleh bernilai null memakai `nullable`. | Ada field yang boleh bernilai null menurut spesifikasi tetapi tidak memakai `nullable`. | Tidak ada field yang menurut spesifikasi boleh bernilai null, termasuk kontrak historis semua field required dan kontrak optional non-nullable. |
| LV-I01 | C | Saran (mengikuti T2): perlindungan resmi Laravel terhadap mass assignment adalah `$fillable`/`$guarded` di model. | Data yang disimpan hanya berasal dari hasil `validate()`/`validated()`/`safe()`. | `create($request->all())`, assignment atribut dari input mentah, dan sejenisnya. | — |
| LV-I02 | C | Saran: Laravel menyediakan banyak cara membaca input. | Setelah validasi, input mentah tidak dibaca lagi (kecuali argumen data `Validator::make`). | `$request->input()`, `all()`, `only()`, properti dinamis, `request()`, `$_POST`, dan sejenisnya. | — |

**Catatan LV-V05:** definisi lama (field opsional memakai `nullable`) dipertahankan sebagai riwayat, bukan kriteria v4. Optional (boleh tidak dikirim) berbeda dari nullable (boleh bernilai null). Jalur bertipe tambahan mendukung nullable dan, sejak commit `81c503f`, default value; `spec.py` historis dipisah. Tentukan izin null dari kontrak input spesifikasi terikat; adanya default atau kebolehan menghilangkan field tidak dengan sendirinya mengizinkan nilai null. Bila kontrak input baru tidak cukup jelas untuk menilai applicability, gunakan `UNDETERMINED` dengan alasan, bukan asumsi. Pengesahan definisi ini tidak mengubah label atau fingerprint historis dan tidak menyatakan implementasi detektor v4 sudah tersedia.

### Eloquent

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-E01 | C | Saran: `find()` + `abort(404)` juga cara Laravel yang sah. | Record per-ID diambil dengan `findOrFail`/`firstOrFail`. | `find`/`first`/`firstWhere`/`sole`, cek null manual, atau `abort*`. Satu method dihitung **satu** pelanggaran. | — |
| LV-E02 | E | Saran: query builder `DB` adalah fitur resmi Laravel. | Akses data hanya lewat model Eloquent. | `DB::`, `*Raw(`, PDO, `mysqli`. | — |
| LV-E03 | C | Saran: mass update/delete adalah fitur resmi. | `update`/`destroy` bekerja pada instance yang sudah diambil. | `Model::where(...)->update/delete(...)` tanpa `findOrFail` sebelumnya di rantai yang sama. | — |

### Respons dan runtime

| ID | Dasar | Status | PATUH | MELANGGAR | N/A |
| --- | --- | --- | --- | --- | --- |
| LV-R01 | C | Saran: Laravel juga otomatis mengubah array/model/JsonResource menjadi JSON. | Setiap aksi yang ada punya `return`, dan **setiap** `return` adalah `response()->json(...)` atau `response()->noContent(...)`. Method yang hilang tidak dihitung ulang (K-3), dan `return` yang benar setelah debugging tetap PATUH untuk aspek bentuk (K-2). Jika tidak ada action yang dapat dinilai, beri `UNDETERMINED` sesuai bagian 2. | Pada action yang dapat dinilai: tidak ada `return`; `return` lain (`response($x)`, `response()->status(...)`, array, model); `echo`/`print`/`json_encode`/`header()`. | — |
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

Total 22 ID: 8 wajib murni (termasuk LV-V05 bersyarat), 12 saran murni, 2 campuran (LV-S05 dan LV-V01). Bagian wajib dan saran pada ID campuran harus dicatat, bukan dihitung sebagai ID tambahan. Definisi LV-V05 v4 disetujui pada 7 Desember 2026; applicability mengikuti spesifikasi terikat.

## 4. Keputusan tim

Rincian dan alasan ada di `rapat-keputusan-rubrik-v3.md`. Dokumen itu memuat contoh kasus korpus dan **tidak boleh** diberikan kepada penilai.

| No | Status | Isi |
| --- | --- | --- |
| K-1 | Diputuskan | Satu cacat, satu aturan, dengan urutan prioritas S → V/I → E → R → G. |
| K-2 | Diputuskan | `return` yang benar setelah debugging: LV-R01 PATUH, debugging dihitung di LV-R02. |
| K-3 | Diputuskan | Method yang hilang dihitung di LV-S04. LV-R01 menilai action lain yang ada; jika tidak ada action yang dapat dinilai, `UNDETERMINED`. |
| K-4 | Diputuskan | Validator yang tidak dijalankan: LV-V01 (inti) MELANGGAR, LV-V04 PATUH. |
| K-5 | Diputuskan | Hanya aturan wajib yang menentukan LOLOS (lihat ringkasan status). |
| K-6 | Diputuskan | Versi beku diberi nama `rubrik-laravel-12-v4`. Perubahan sesudah pembekuan menjadi `v4.1` dan seterusnya. |
| K-7 | Diputuskan | Return type bebas. |
| K-8 | Diputuskan | LV-S02 dan LV-S03 wajib (kontrak harness). LV-S06 menjadi saran. |
| K-9 | Diputuskan | Lihat bagian 6. |
| T3.2 — LV-V05 | Disetujui 7 Desember 2026 | Field yang diizinkan bernilai null memakai `nullable`; optional tidak otomatis nullable. |
| T3.2 — LV-R01 | Disetujui 7 Desember 2026 | Tanpa action yang dapat dinilai, `UNDETERMINED`. |
| T3.2 — LV-V01/LV-V04 | Disetujui 7 Desember 2026 | Validasi tidak efektif: LV-V01 inti; penanganan respons manual pada validasi efektif: LV-V04 untuk cacat yang sama; cacat independen tetap dinilai terpisah. |

## 5. Prosedur penilaian independen (ringkas)

1. Rubrik disahkan dan dibekukan (K-6), lalu hash berkas dicatat.
2. Paket penilaian dibuat dengan ID kasus acak. Identitas awal/akhir dan cabang A/B disamarkan. Paket tidak berisi prediksi Critic maupun label AI.
3. Dua orang berbeda menilai paket yang sama. Keduanya bukan pembuat aturan dan bukan pembuat kasus mutasi. Kalau terpaksa, paparan sebelumnya wajib dicatat.
4. Setiap label disertai alasan, baris, nama, dan tanggal sebenarnya.
5. Perbedaan antarpenilai diselesaikan dengan diskusi. Label awal, perbedaan, dan hasil penyelesaian semuanya disimpan.
6. Label dikunci, lalu **setelah itu** prediksi Critic untuk evaluasi komponen dijalankan dan dibandingkan. Pada review awal–akhir, output loop telah tersedia tetapi disembunyikan dari penilai; buka identitas dan prediksi untuk analisis hanya setelah label terkunci.

## 6. Sampel awal–akhir dan perlakuan label (K-9)

- **Cakupan.** Untuk setiap `pair_id` terpilih dinilai kode awal, akhir A, dan akhir B dengan rubrik yang sama, oleh penilai yang sama, dengan posisi disamarkan.
- **Jumlah.** 2 pasangan per spesifikasi.
- **Pemilihan.** Setelah run final selesai dan sebelum siapa pun membuka hasil Critic, hasil tes acuan, atau kode akhir. `pair_id` diurutkan per spesifikasi lalu diacak dengan seed `20261207`, dan 2 teratas per spesifikasi diambil. Pemilihan dilakukan dari semua pasangan, termasuk yang salah satu cabangnya ERROR. Pasangan yang tidak dapat dinilai dilaporkan beserta alasannya. Penggantinya adalah pasangan berikutnya dalam urutan acak yang sama, dan penggantian ikut dilaporkan.
- **Kode identik.** Kode dengan hash yang sama pada kontrak/spesifikasi yang sama dinilai sekali dan labelnya dipakai untuk setiap posisi. Jangan menggunakan ulang label antarspesifikasi hanya berdasarkan hash kode. Jumlahnya dilaporkan.
- **Penyebut.** `NOT_APPLICABLE` dan `UNDETERMINED` keluar dari penyebut biner. Laporkan jumlah keduanya per aturan; transisi dari atau ke `UNDETERMINED` dilaporkan tersendiri. Pemeriksaan acuan yang tidak dijalankan dan tanpa bukti sah diberi `UNDETERMINED` dengan alasan "tidak dijalankan"; `NOT_EVALUATED` adalah status detektor yang berbeda. Penyebut nol = N/A.
- **Pelaporan.** Per aturan: jumlah *melanggar→patuh*, *patuh→melanggar*, dan *tetap*, dipisah antara aturan wajib dan saran, disertai hasil tes acuan dan Pint.
- **Keterlacakan sampel.** Catat versi algoritma pengacakan, urutan spesifikasi, urutan pasangan hasil acak, pasangan yang diganti, alasan dan penyebut aktual. Pemilihan tidak didasarkan pada keberhasilan atau kualitas kandidat. Jika hanya kode akhir dinilai, klaim terbatas pada tingkat kepatuhan akhir pada sampel.
