# Paket Rapat: Keputusan K-1–K-9 dan P-10, lalu Pembekuan Rubrik

**Status:** catatan keputusan tim 7 Desember 2026, dilengkapi pada T3.2 untuk pengesahan rubrik v4. Naskah awal disusun Claude (asisten AI); finalisasi dibantu AI. Kolom "Rekomendasi AI" dan contoh ilustratif bukan bukti hasil eksperimen.
**Asal isian keputusan:** keputusan tim disampaikan pengguna repo kepada Claude dalam sesi Claude Code pada 7 Desember 2026, dengan peserta yang disebut pengguna: Mikhael Josua Roganda dan Johannes Sitorus. Claude hanya menyalin keputusan itu. **Tanggal rapat:** 7 Desember 2026, berdasarkan konfirmasi Johannes Sitorus pada T3.2.C. Johannes juga mengonfirmasi peran peserta dan persetujuan seluruh tim atas rubrik serta tiga keputusan tambahan T3.2. Tidak ada bukti tanda tangan atau penilaian manusia baru yang diklaim dari konfirmasi ini.
**Dokumen internal.** Seperti notulen, paket ini memuat contoh kasus korpus. Jangan berikan kepada calon penilai.

## 0. Sebelum rapat (±10 menit)

- Hadirkan minimal pemilik aturan, pemegang korpus T3, dan satu anggota yang **tidak** akan menjadi penilai. Calon penilai sebaiknya **tidak ikut** membahas K-2–K-4, karena contohnya berasal dari korpus yang akan mereka nilai.
- Buka: `rubrik-laravel-12-v3.md`, `notulen-keputusan-rubrik-v3.md`, `evaluation/laravel-development-t2/rule-review.md`, PRD v1.4 §12.2 dan §12.9.
- Tunjuk satu pencatat. Catat nama asli dan tanggal sebenarnya.

## 1. Agenda (±90 menit)

| Urutan | Topik | Waktu | Alasan urutan |
| --- | --- | --- | --- |
| 1 | K-1 (aturan penghitungan) | 10' | K-2 dan K-3 bergantung padanya. |
| 2 | K-2, K-3, K-4 | 15' | Kasus batas yang mengubah label. |
| 3 | K-7, K-8 | 20' | Dasar aturan dan celah detektor. |
| 4 | K-5 | 5' | Sudah diputuskan 4 Desember; cukup dikonfirmasi. |
| 5 | K-9 | 15' | Menentukan apa yang boleh diklaim T4. |
| 6 | P-10 | 15' | Menentukan pekerjaan implementasi A/B. |
| 7 | K-6 dan pembekuan | 10' | Terakhir, setelah semua kriteria final. |

## 2. Keputusan

Format setiap butir: pilihan, konsekuensi, rekomendasi AI, lalu kolom keputusan.

### K-1 — Satu cacat, satu aturan?

**Penjelasan.** Satu kesalahan sering cocok dengan lebih dari satu aturan. Misalnya method `index` tidak ada. Ini jelas melanggar LV-S04 (lima method wajib). Tetapi LV-R01 juga berbunyi "setiap aksi punya `return` JSON", sehingga penilai bisa berpikir `index` "tidak punya return" dan menandai R01 juga.

Kalau tidak ada aturan main, penilai pertama memberi 1 pelanggaran dan penilai kedua memberi 2. Mereka tampak tidak sepakat, padahal sepakat soal cacatnya. Skor kepatuhan juga turun dua kali untuk satu kesalahan.

Keputusan ini menjadi dasar K-2, K-3, dan K-4, jadi diputuskan pertama. Sebelum memutuskan, periksa juga bagaimana detektor Critic menghitung contoh seperti ini. Bila aturan manusia berbeda dari perilaku detektor, perbedaannya dicatat sebagai perbedaan definisi, bukan kesalahan penilai.

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** Ya, cacat dihitung hanya pada aturan yang paling tepat. | Label tidak menghitung ganda. Rubrik wajib menulis urutan prioritas aturan bila satu cacat cocok di dua aturan. |
| **B.** Tidak, setiap aturan dinilai mandiri. | Lebih mudah dinilai, tetapi satu cacat bisa memunculkan beberapa VIOLATED. Penilai lebih mungkin tidak sepakat. |

Rekomendasi AI: **A**, dengan urutan prioritas S → V/I → E → R → G.

- Keputusan tim: **A** · Alasan: lebih mudah mencari kesalahan; satu cacat diberi satu label. Urutan prioritas memakai usulan di atas (S → V/I → E → R → G); dikonfirmasi melalui pengesahan rubrik v4 pada T3.2.C.

### K-2 — `return` yang benar setelah pemanggilan debugging

**Penjelasan.** Contoh buatan (bukan dari korpus):

```php
public function show(string $id)
{
    $item = Item::findOrFail($id);
    dd($item);                         // menghentikan eksekusi
    return response()->json($item);    // tidak pernah dijalankan
}
```

Secara **bentuk kode**, `return`-nya sudah benar sehingga LV-R01 terpenuhi. Secara **perilaku**, `dd()` menghentikan program sebelum `return`, jadi klien tidak pernah menerima JSON. `dd()` sudah pasti melanggar LV-R02 (larangan debugging).

Pertanyaannya: apakah LV-R01 ikut dilanggar? Jawabannya menentukan apakah rubrik menilai bentuk kode atau perilaku saat dijalankan. Rubrik sebaiknya konsisten memakai satu sudut pandang.

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** LV-R01 COMPLIANT; debugging dihitung di LV-R02. | Konsisten dengan K-1A. |
| **B.** LV-R01 VIOLATED, karena eksekusi berhenti sebelum `return`. | Menilai perilaku runtime, bukan bentuk kode. Bertentangan dengan K-1A. |

Rekomendasi AI: **A** bila K-1 = A.

- Keputusan tim: **A** · Alasan: konsisten dengan K-1 = A; `dd()` dihitung di LV-R02.

### K-3 — LV-R01 untuk method wajib yang hilang atau berganti nama

**Penjelasan.** Contoh buatan: controller punya `list()` yang mengembalikan `response()->json(...)`, tetapi tidak punya `index()`. LV-S04 jelas dilanggar karena `index` tidak ada.

Untuk LV-R01 ("setiap aksi punya `return` JSON") ada tiga cara pandang:
- `index` tidak ada, jadi tidak ada yang bisa dinilai: COMPLIANT atau N/A.
- Aksi `index` "tidak mengembalikan JSON": VIOLATED.
- Untuk method lain yang ada, R01 tetap dinilai seperti biasa.

Pilihan ini memengaruhi penyebut. Dengan N/A, jumlah aturan yang dinilai berbeda-beda antar-controller. Dengan VIOLATED, terjadi hitung ganda (lihat K-1).

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** COMPLIANT. Ketiadaan method dihitung di LV-S04. | Konsisten dengan K-1A. |
| **B.** N/A untuk method yang hilang. Method lain tetap dinilai. | Penyebut aturan berbeda-beda per controller. |
| **C.** VIOLATED. | Menghitung ganda. |

Rekomendasi AI: **A** bila K-1 = A.

- Keputusan tim: **A** · Alasan: konsisten dengan K-1 = A; method yang hilang dihitung di LV-S04. Klarifikasi T3.2: LV-R01 hanya menilai action yang ada dan dapat dinilai; jika tidak ada, `UNDETERMINED`.

### K-4 — Validator dibuat tetapi tidak pernah dijalankan

**Penjelasan.** Contoh buatan:

```php
public function store(Request $request)
{
    $validator = Validator::make($request->all(), ['name' => ['required']]);
    $item = Item::create($validator->getData());   // tidak ada validate()/fails()
    return response()->json($item, 201);
}
```

Validator dibuat tetapi tidak pernah dijalankan. Data kosong pun tetap tersimpan. Ada dua aturan yang bisa dipakai:
- **LV-V01** ("validasi dilakukan sebelum menyimpan"). Di sini validasi praktis **tidak terjadi**. Inilah akar masalahnya.
- **LV-V04** ("kegagalan validasi diserahkan ke Laravel sehingga 422 otomatis"). Kegagalan memang tidak pernah diserahkan, tetapi itu akibat, bukan sebab.

Menurut K-1 (satu cacat, satu aturan), sebaiknya dipilih satu saja. T2 juga sudah mencatat bahwa detektor LV-V01 belum memastikan `Validator::make` benar-benar dijalankan. Akibatnya, pilihan mana pun kemungkinan memunculkan perbedaan antara manusia dan Critic, dan perbedaan itu sah dilaporkan.

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** LV-V04 VIOLATED: kegagalan tidak pernah diserahkan ke Laravel. | Cacat dicatat di aturan penanganan kegagalan. |
| **B.** LV-V01 VIOLATED (tidak ada validasi efektif); LV-V04 COMPLIANT/N/A. | Lebih tepat menurut K-1A, karena akar masalahnya adalah validasi tidak berjalan. T2 juga mencatat celah ini pada LV-V01. |

Rekomendasi AI: **B**, karena lebih konsisten dengan K-1A. Ini **berbeda** dari usulan di notulen (VIOLATED LV-V04), jadi tim perlu memilih secara sadar.

- Keputusan tim: **B** · Alasan: akar masalahnya validasi tidak berjalan. LV-V01 dipecah: inti (input divalidasi sebelum disimpan) wajib, caranya saran (lihat K-5). Klarifikasi T3.2: LV-V04 `COMPLIANT`, bukan N/A, untuk cacat validasi tidak efektif yang sama; penanganan respons manual pada validasi efektif diatribusikan pada LV-V04 saja jika cacatnya sama. Cacat independen dinilai terpisah.

### K-5 — Aturan pilihan proyek tetap wajib untuk LOLOS?

**Penjelasan.** "Pilihan proyek" artinya Laravel mengizinkan beberapa cara, tetapi profil penelitian memilih satu. Contohnya, `Item::find($id)` diikuti `abort(404)` adalah cara Laravel yang sah, tetapi profil mewajibkan `findOrFail`. Kode seperti itu tetap BELUM LOLOS.

Konfirmasi ini penting untuk penulisan. Di Bab 5, kode tersebut harus disebut "melanggar profil penelitian", **bukan** "tidak sesuai standar Laravel". Penguji bisa mempersoalkan kalau kedua istilah itu dicampur.

Sudah diputuskan pada 4 Desember: **Ya**. Bab 5 wajib memisahkan "melanggar ketentuan Laravel" dari "melanggar profil penelitian".

- Konfirmasi tim: **ubah** (membatalkan keputusan 4 Desember). Catatan: acuannya standar Laravel. Aturan menentukan LOLOS hanya bila diharuskan dokumentasi Laravel/PHP, kontrak harness, spesifikasi, atau prasyarat runtime. Aturan lain menjadi **saran**: tetap dinilai dan dilaporkan, tetapi tidak menentukan LOLOS.
  - **Wajib:** LV-S01, LV-S02, LV-S03, LV-S05 (bagian *public*), LV-V01 (inti: input divalidasi sebelum disimpan, caranya bebas), LV-V02, LV-V03, LV-V05, LV-R02 (sebagai prasyarat runtime, bukan ketentuan tertulis Laravel), LV-R03, ditambah seluruh tes perilaku spesifikasi.
  - **Saran:** LV-S04, LV-S05 (bagian *non-static*), LV-S06, LV-S07, LV-G01, LV-G05, LV-V01 (cara: `validate()`/`validated()` di controller), LV-V04, LV-I01 (mengikuti klasifikasi T2: perlindungan resmi Laravel adalah `$fillable` di model), LV-I02, LV-E01, LV-E02, LV-E03, LV-R01.
  - **Umpan balik:** temuan saran tetap dikirim ke Qwen, diurutkan setelah temuan wajib. Loop berhenti (LOLOS) begitu semua aturan wajib dan tes perilaku lulus.
  - **Konsekuensi:** definisi LOLOS berubah sehingga perlu profil/ruleset baru `laravel-12-v4`. v1–v3 dan hasilnya tetap utuh dan tidak digabung dengan hasil v4. Keputusan diambil sebelum run final dan data held-out.

### K-7 — LV-S07: apakah return type termasuk kriteria?

**Penjelasan.** Return type adalah tipe hasil yang ditulis setelah tanda kurung parameter:

```php
public function show(string $id): JsonResponse   // dengan return type
public function show(string $id)                 // tanpa return type (bentuk stub)
```

Keduanya berjalan normal di Laravel dan di harness. Masalahnya, rubrik lama menulis "tanpa return type" sebagai syarat PATUH, padahal detektor Critic **tidak memeriksanya**. Akibatnya, pada kode dengan `: JsonResponse`, penilai manusia memberi VIOLATED sementara Critic memberi COMPLIANT.

Tim harus menentukan sikap sebelum pelabelan. Pilihannya: menjadikan perbedaan itu temuan tentang kelemahan detektor (pilihan A), atau menyatakan return type memang tidak dinilai (pilihan B). Yang tidak boleh adalah mengubah rubrik atau detektor **setelah** label dan hasil Critic terlihat.

Fakta: stub `make:controller --api` tidak memakai return type. Detektor `laravel-12-v1` sampai `v3` tidak memeriksa return type, dan T2 §6 sudah mencatat celah ini.

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** Ya, return type harus tidak ada. | Rubrik lebih ketat daripada detektor. Ketidaksepakatan manusia–Critic menjadi FN detektor yang **sah dilaporkan**. Perbaikan hanya lewat ruleset baru, misalnya `laravel-12-v4`. |
| **B.** Tidak, return type bebas. | Rubrik sama dengan detektor. Bab 5 menulis bahwa S07 hanya mencakup daftar parameter. |
| **C.** Return type boleh selama kompatibel, misalnya `JsonResponse`. | Paling dekat dengan praktik Laravel, tetapi paling subjektif bagi penilai. |

Rekomendasi AI: **B**. Alasannya, return type tidak memengaruhi kontrak harness, dan pilihan ini menghindari perubahan ruleset sebelum pembekuan. Kalau tim memilih A, ruleset jangan diubah diam-diam.

- Keputusan tim: **B** · Alasan: Laravel tidak melarang return type; LV-S07 hanya menilai daftar parameter.

### K-8 — Dasar LV-S02, LV-S03, LV-S06

**Penjelasan.** Rubrik lama menandai ketiga aturan ini sebagai "ketentuan eksplisit Laravel". Hasil pembacaan dokumentasi pada T2 menunjukkan sebaliknya:
- **LV-S02 (namespace).** `namespace App\Http\Controllers\Api;` sah di Laravel, asalkan foldernya sesuai. Profil mewajibkan namespace persis karena **harness** memuat controller dari lokasi tertentu.
- **LV-S03 (tepat satu class).** PHP mengizinkan dua class dalam satu berkas. Tepat satu class adalah kebutuhan **kontrak spesifikasi**, bukan larangan Laravel.
- **LV-S06 (tanpa `create`/`edit`).** Route `apiResource` hanya tidak membuat rute untuk kedua method itu. Laravel tidak melarang keberadaannya. Larangannya adalah ketentuan **penelitian**.

Kalau tidak dikoreksi, Bab 5 bisa keliru menulis "kode Qwen melanggar Laravel" padahal yang dilanggar adalah kontrak penelitian. Contoh di tabel bawah membantu penilai membedakan keduanya. Buat contoh baru supaya penilai tidak pernah melihat kasus korpus.

Rubrik sudah diselaraskan dengan T2: S02 adalah kontrak harness, S03 kontrak spesifikasi, dan S06 ketentuan penelitian.

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** Konfirmasi. | Di Bab 5, ketiga aturan ini masuk "melanggar profil/kontrak". |
| **B.** Ubah salah satunya. | Sertakan sumber dokumentasi Laravel yang **mewajibkan** aturan tersebut. |

Untuk setiap aturan, tulis satu contoh patuh alternatif dan satu contoh melanggar. Buat contoh baru, **bukan** dari korpus T3:

| Aturan | Contoh patuh alternatif | Contoh melanggar |
| --- | --- | --- |
| LV-S02 | `namespace App\Http\Controllers;` | `namespace App\Http\Controllers\Api;` |
| LV-S03 | `class SensorReadingController {}` | `class SensorReadingController {} class ReadingHelper {}` |
| LV-S06 | Lima action API (`index`, `store`, `show`, `update`, `destroy`) tanpa `create`/`edit` | Lima action API yang sama ditambah `create()` dan `edit(string $id)` |

Contoh baru berikut disusun dengan bantuan AI pada T3.2.B menggunakan nama ilustratif `SensorReadingController`, bukan salinan controller korpus. Potongan kode hanya mengilustrasikan aturan yang dituju; tidak dinyatakan memenuhi semua 22 aturan atau lulus functional testing.

**LV-S02** — contoh patuh, lalu melanggar kontrak harness:

```php
namespace App\Http\Controllers;
```

```php
namespace App\Http\Controllers\Api;
```

**LV-S03** — asumsi nama class dalam spesifikasi adalah `SensorReadingController`:

```php
class SensorReadingController
{
}
```

```php
class SensorReadingController
{
}

class ReadingHelper
{
}
```

**LV-S06** — contoh patuh:

```php
class SensorReadingController
{
    public function index() {}
    public function store(Request $request) {}
    public function show(string $id) {}
    public function update(Request $request, string $id) {}
    public function destroy(string $id) {}
}
```

Contoh melanggar profil penelitian (aturan saran):

```php
class SensorReadingController
{
    public function index() {}
    public function store(Request $request) {}
    public function show(string $id) {}
    public function update(Request $request, string $id) {}
    public function destroy(string $id) {}

    public function create() {}
    public function edit(string $id) {}
}
```

- Keputusan tim: **A untuk LV-S02 dan LV-S03** (wajib, kontrak harness). **LV-S06 dilonggarkan** menjadi saran, karena Laravel tidak melarang method `create`/`edit`. Contoh K-8 telah dilengkapi pada T3.2.B dengan bantuan AI sebagai ilustrasi, bukan hasil pelabelan. Pengesahan seluruh tim atas rubrik dan keputusan tambahan dikonfirmasi pada T3.2.C.

### K-9 — Cakupan sampel awal–akhir dan perlakuan label khusus

**Penjelasan.** Tujuan T4 di PRD adalah mengukur **perubahan** kepatuhan selama loop. Kalau hanya kode akhir yang dinilai, kita hanya tahu kondisi akhirnya. Contoh: kode akhir patuh LV-E01. Kalau kode awalnya juga sudah patuh, tidak ada perbaikan sama sekali. Perubahan baru terlihat jika kode awal dan akhir **dari pasangan yang sama** dinilai dengan rubrik yang sama oleh orang yang sama.

Ada dua jebakan yang perlu dihindari:
- **Mengganti alat ukur di tengah pasangan.** Membandingkan label manusia pada kode akhir dengan skor Critic pada kode awal tidak sah, karena alat ukurnya berbeda.
- **Memilih kasus setelah melihat hasil.** Pasangan yang dinilai harus ditentukan dulu, dengan seed acak yang dicatat, sebelum hasilnya dibuka. Kalau tidak, sampel bisa bias ke kasus yang "bagus".

Perlakuan label khusus menentukan penyebut. Contoh: dari 22 aturan, 2 berstatus N/A dan 1 UNDETERMINED, sehingga persentase dihitung dari 19 aturan. Jumlah UNDETERMINED tetap dilaporkan supaya pembaca tahu berapa yang tidak bisa dinilai.

Untuk beban kerja, satu pasangan berarti 3 controller × 22 aturan = 66 keputusan per penilai. Pilih ukuran sampel yang **benar-benar bisa diselesaikan**.

**K-9a. Cakupan.**

| Pilihan | Konsekuensi |
| --- | --- |
| **A.** Untuk setiap `pair_id` terpilih: kode awal + akhir A + akhir B. | Bisa mengklaim **perubahan** kepatuhan. Beban: 3 controller × 22 aturan per pasangan. |
| **B.** Hanya kode akhir. | Klaim turun menjadi "tingkat kepatuhan akhir pada sampel". |

**K-9b. Ukuran sampel.** **2 pasangan per spesifikasi**. Contoh beban: 10 pasangan × 3 × 22 = 660 keputusan per penilai.

**K-9c. Perlakuan label** dalam tabel perubahan dan metrik:

| Label | Usulan AI |
| --- | --- |
| `UNDETERMINED` | Keluar dari penyebut. Jumlahnya dilaporkan per aturan. Transisi dari atau ke UNDETERMINED dilaporkan sebagai kategori sendiri. |
| `NOT_APPLICABLE` | Keluar dari penyebut. |
| Pemeriksaan dilewati (mis. Pint tidak jalan) | `UNDETERMINED`, dengan alasan "tidak dijalankan". |

**K-9d. Cara memilih `pair_id`.** Acak dengan seed **`20261207`**, dicatat **sebelum** hasil dibuka. Stratifikasi per spesifikasi: **ya**.

Rekomendasi AI: **A**, sampel kecil dengan penyebut jujur. Ini lebih dapat dipertahankan daripada review penuh yang tidak selesai.

- Keputusan tim: a=**A** (kode awal + akhir A + akhir B) b=**2 pasangan per spesifikasi** c=**setuju usulan AI di tabel K-9c** d=**seed `20261207`, stratifikasi per spesifikasi**, dengan rincian:
  - Pemilihan dilakukan setelah run final selesai, tetapi sebelum siapa pun membuka hasil Critic, hasil tes acuan, atau kode akhir.
  - Urutkan `pair_id` per spesifikasi, lalu acak dengan seed di atas dan ambil 2 teratas.
  - Pilih dari **semua** pasangan, termasuk yang salah satu cabangnya ERROR. Pasangan yang tidak dapat dinilai dilaporkan beserta alasannya. Penggantinya adalah pasangan berikutnya dalam urutan acak yang sama untuk spesifikasi itu, dan penggantian ikut dilaporkan.
  - Kode dengan hash identik (misalnya akhir = awal karena `identical_code` atau 0 revisi) dinilai sekali dan labelnya dipakai untuk setiap posisi. Jumlahnya dilaporkan.

### P-10 — Pertanyaan A/B pada profil Laravel

**Penjelasan.** Eksperimen A/B menyalin satu kode awal yang sama ke dua cabang:
- **A** menerima temuan rinci Critic, misalnya "baris 30: pakai `findOrFail`, bukan `find`".
- **B** hanya menerima pesan tetap: "belum lolos, perbaiki".

Selisih hasil A dan B dipakai untuk menunjukkan manfaat umpan balik spesifik. Ini satu-satunya cara memisahkan efek Critic dari efek "sekadar diberi kesempatan mencoba lagi".

Masalahnya, pada profil Laravel banyak aturan (wajib `findOrFail`, gaya Pint, larangan `create`/`edit`) **tidak tertulis di spesifikasi**. Cabang B tidak tahu aturan itu ada. Analogi: dua mahasiswa mengerjakan soal dengan rubrik tersembunyi. Mahasiswa A diberi koreksi per butir, mahasiswa B hanya diberi tahu "masih salah". A unggul bukan hanya karena koreksinya rinci, tetapi juga karena dari koreksi itu A **mengetahui isi rubrik**.

Karena itu tim harus memilih pertanyaan yang ingin dijawab:
- **(a)** "Apakah seluruh informasi dari Critic membantu?" Ini sederhana, tetapi tidak bisa mengklaim bahwa *rinciannya* yang membantu.
- **(b)** "Apakah rincian diagnosis membantu, di luar sekadar mengetahui aturan?" Kedua cabang diberi rubrik umum yang sama, dan hanya diagnosisnya yang dibedakan. Hasilnya lebih tajam, tetapi perlu pekerjaan tambahan.

Saat ini A/B untuk profil Laravel **belum diimplementasikan** (FR-20). Pilihan mana pun memerlukan implementasi dan pilot sebelum eksekusi final.

| Pilihan | Yang diuji | Pekerjaan implementasi | Klaim yang boleh |
| --- | --- | --- | --- |
| **(a)** B tetap pesan generik §12.2. | Manfaat **seluruh paket informasi** A, termasuk pengungkapan aturan LV/Pint yang tidak tertulis di spesifikasi. | Paling kecil: port FR-20 ke profil Laravel memakai pesan B yang sudah ada. | "Umpan balik Critic membantu dibanding pesan generik." **Tidak boleh** "rincian diagnosis yang membantu". |
| **(b)** A dan B sama-sama menerima rubrik umum; hanya diagnosis yang dibedakan. | Manfaat **rincian diagnosis**. | Lebih besar: teks rubrik untuk prompt dibuat dan dibekukan, prompt kedua cabang diubah, dan harus diuji ulang. Prompt A ikut berubah dibanding T1. | "Diagnosis spesifik membantu melebihi pengetahuan aturan." |

Rekomendasi AI: **(a)** untuk tim dengan waktu terbatas, asalkan batas klaimnya ditulis di Bab 5. Pilih (b) hanya jika kesimpulan yang diinginkan memang khusus tentang diagnosis dan ada waktu untuk implementasi dan pilot ulang.

- Keputusan tim: **(a)** · Alasan: sesuai rekomendasi, karena waktu terbatas. Bab 5 hanya mengklaim "umpan balik Critic membantu dibanding pesan generik", bukan "rincian diagnosis yang membantu".

### K-6 — Pembekuan

**Penjelasan.** Membekukan berarti rubrik tidak boleh diubah lagi selama pelabelan dan evaluasi. Jika rubrik diubah setelah label atau hasil Critic terlihat, perubahan itu bisa (sengaja atau tidak) membuat Critic tampak lebih akurat. Hash SHA-256 adalah "sidik jari" berkas. Kalau satu karakter saja berubah, hash-nya berubah. Dengan mencatat hash, tim bisa membuktikan kepada penguji bahwa rubrik yang dipakai penilai sama dengan rubrik yang disahkan rapat. Kalau kelak perlu perbaikan, buat versi baru (`v4.1`) dan laporkan keduanya, jangan menimpa versi lama.

Lakukan setelah semua butir di atas punya keputusan.

1. Masukkan hasil K-1–K-9 ke kriteria bagian 3 rubrik, **tanpa** ID kasus atau contoh korpus.
2. Ganti tabel bagian 4 rubrik dengan status "diputuskan".
3. Hapus status DRAF dan "menunggu keputusan" dari rubrik.
4. Catat P-10 dan P-11 (bila diputuskan) di PRD §15.
5. Jalankan skrip pembekuan (lihat bagian 3).
6. Commit rubrik, catatan rapat terisi, dan berkas `.freeze.json` dalam **satu commit**.

- Keputusan tim: **ya**, dengan nama versi diganti menjadi **`rubrik-laravel-12-v4`** / profil `laravel-12-v4` karena K-5 mengubah definisi LOLOS. Perubahan sesudah pembekuan menjadi `v4.1` dan seterusnya. `rubrik-laravel-12-v3.md` tetap disimpan sebagai draf historis dan tidak dibekukan.

### Keputusan tambahan T3.2 — 7 Desember 2026

| Topik | Keputusan tim | Ketentuan |
| --- | --- | --- |
| LV-V05 — Nullable field | Setuju | Field yang boleh bernilai null menurut spesifikasi terikat harus memakai `nullable`. Optional tidak otomatis berarti nullable; jika tidak ada field yang boleh null, N/A. Definisi historis tetap diarsipkan. |
| LV-R01 — Tidak ada action yang dapat dinilai | Setuju | `UNDETERMINED`, bukan otomatis `COMPLIANT`. Method yang hilang tetap diatribusikan pada LV-S04; action lain dinilai sesuai K-3. |
| LV-V01 dan LV-V04 — Atribusi cacat validasi | Setuju | Validasi tidak efektif dihitung pada LV-V01 inti. Penanganan respons validasi manual yang efektif diatribusikan pada LV-V04 jika merupakan cacat yang sama, tidak dihitung ulang di LV-V01 cara. Cacat berbeda tetap dinilai terpisah. |

Catatan keputusan tambahan: tidak ada. Sumber: persetujuan Johannes Sitorus pada T3.2.A dan konfirmasi persetujuan seluruh tim pada T3.2.C, tanggal rapat 7 Desember 2026. Contoh K-8 adalah ilustrasi yang disusun dengan bantuan AI.

**Batas pengesahan:** rubrik manusia v4 disetujui menurut konfirmasi tersebut; pembekuan baru terbukti setelah manifest dibuat dan diverifikasi. P-11 mengenai target klasifikasi tingkat kode serta aturan agregasi evaluasi belum diputuskan; selesaikan sebelum pembekuan protokol evaluasi terkait dan eksekusi prediksi. Persetujuan rubrik tidak mengesahkan P-11, tidak membekukan korpus, tidak menyelesaikan review manusia, dan tidak mengubah evidence historis.

## 3. Pembekuan dan hash

Skrip `freeze_rubric.py` menolak membekukan selama rubrik masih memuat penanda draf. Skrip ini mencatat SHA-256 rubrik dan catatan rapat, serta nama dan tanggal yang Anda masukkan sendiri:

```
python evaluation/laravel-rubric/freeze_rubric.py --rubric evaluation/laravel-rubric/rubrik-laravel-12-v4.md --meeting-date 2026-12-07 --participant "Mikhael Josua Roganda" --participant "Johannes Sitorus" --decision-record evaluation/laravel-rubric/rapat-keputusan-rubrik-v3.md
```

Hasilnya `rubrik-laravel-12-v4.freeze.json`. Berkas ini tidak bisa ditimpa. Setiap perubahan rubrik sesudahnya berarti versi baru.

## 4. Peserta (dikonfirmasi pada T3.2.C)

| Nama | Peran | Akan menjadi penilai? | Sudah membaca notulen/rubrik lama? |
| --- | --- | --- | --- |
| Mikhael Josua Roganda | Project Manager (PM) | Belum ditetapkan | Paparan diskusi aturan tercatat dari partisipasi yang dilaporkan; pembacaan dokumen tertentu belum dikonfirmasi. |
| Johannes Sitorus | Anggota | Belum ditetapkan | Terlibat dalam pembahasan aturan dan T3; pembacaan seluruh dokumen tertentu belum dikonfirmasi. |

Tanggal rapat: 7 Desember 2026. Peran dan persetujuan seluruh tim dikonfirmasi oleh Johannes Sitorus. Status penilai independen dan rincian paparan tidak diasumsikan dari peran peserta. Karena kedua peserta terlibat dalam pembahasan metodologi, calon penilai yang tidak terpapar kasus, label, atau prediksi lebih diutamakan. Catat penugasan dan paparan sebenarnya sebelum review; jangan mengklaim independensi atau blind review tanpa bukti.
