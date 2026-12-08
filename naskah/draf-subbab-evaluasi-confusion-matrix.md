# Draf Subbab: Evaluasi Ketepatan Deteksi Critic Agent Menggunakan Confusion Matrix

**Penanda status isi.** Setiap bagian diberi salah satu penanda berikut:

- **[RENCANA]**: prosedur yang akan dijalankan. Belum ada bukti pelaksanaan.
- **[ILUSTRASI]**: contoh untuk menjelaskan aturan. Bukan observasi eksperimen.
- **[BUKTI]**: hasil yang memiliki arsip atau dokumen bukti di repositori. Sumbernya disebutkan.

---

## X.1 Tujuan dan unit evaluasi [RENCANA]

Evaluasi ini menjawab pertanyaan berikut: *seberapa tepat Critic Agent mengidentifikasi controller yang bermasalah menurut spesifikasi pengguna dan aturan Laravel yang wajib?*

Pengukuran dilakukan pada profil pemeriksaan terbaru, `laravel-12-v4`. Profil ini menerjemahkan rubrik manusia `rubrik-laravel-12-v4` menjadi detektor. Rubrik v4 sudah dibekukan dengan `rubric_sha256 df9d17b9…`. Revisi v4.1 hanya mengubah kriteria LV-V03 dan masih berstatus draf. Setiap aturan diberi status wajib atau saran:

- **Wajib** (menentukan LOLOS):
  - struktur: LV-S01 (sintaks), LV-S02 (namespace), LV-S03 (class), dan LV-S05 bagian *public*;
  - validasi: LV-V01 bagian *inti* (validasi berjalan sebelum simpan), LV-V02 (setiap field punya aturan), LV-V03 (unique pada update memakai `Rule::unique()->ignore($model)`), dan LV-V05 (field nullable memakai `nullable`);
  - runtime: LV-R02 (tanpa `dd`/`dump`/`exit`) dan LV-R03 (tanpa `env()`);
  - seluruh test perilaku spesifikasi.
- **Saran** (dilaporkan sebagai umpan balik, tetapi tidak menentukan LOLOS): LV-S04, LV-S05 bagian *non-static*, LV-S06, LV-S07, LV-V01 bagian *cara*, LV-V04, LV-I01, LV-I02, LV-E01–E03, LV-R01, LV-G05, dan LV-G01 (Laravel Pint).

Pada `laravel-12-v4`, sebuah controller **LOLOS** jika seluruh test perilaku internal lulus dan tidak ada temuan wajib.

Perbedaan utama dengan ruleset sebelumnya (`laravel-12-v1` sampai `v3`) adalah pembagian wajib dan saran tersebut. Pada v1–v3, setiap temuan menggagalkan LOLOS, termasuk Pint dan aturan gaya yang sebenarnya diizinkan oleh dokumentasi Laravel. Ruleset lama tetap tersedia untuk mereproduksi run lama, dan hasilnya disajikan sebagai riwayat (X.6.3).

Setiap tabel hasil wajib mencantumkan versi ruleset dan `ruleset_sha256` yang dipakai. Detektor v4 masih berubah selama pengembangan. Karena itu, hasil dengan `ruleset_sha256` berbeda dilaporkan terpisah dan tidak digabung.

**Unit evaluasi** adalah satu pasangan unik *(kode controller, spesifikasi pengguna)* dalam satu asal korpus. Keunikan kode ditentukan oleh hash SHA-256 byte berkas controller, dan keunikan spesifikasi oleh hash berkas spesifikasinya. Satu berkas kode yang sama dapat muncul dalam dua unit berbeda jika dipasangkan dengan spesifikasi berbeda, dan kedua unit tersebut dapat memperoleh label yang berbeda. Sebagai contoh, controller yang memvalidasi `title` dengan `max:80` sesuai untuk spesifikasi yang menetapkan batas 80 karakter, tetapi bermasalah untuk spesifikasi yang menetapkan batas 100 karakter.

**Kelas positif** adalah *bermasalah* dan **kelas negatif** adalah *sesuai*. Klasifikasi dilakukan pada tingkat controller, bukan pada tingkat temuan. Controller dengan satu pelanggaran dan controller dengan lima pelanggaran sama-sama menyumbang tepat satu observasi pada confusion matrix. Penilaian per temuan dapat dilaporkan sebagai analisis tambahan, tetapi tidak menggantikan metrik tingkat controller (PRD §12.5).

Kasus yang pasangan kode–spesifikasinya byte-identik dengan kasus lain dalam asal korpus dan ruleset yang sama ditandai sebagai **duplikat**. Duplikat tetap disimpan dalam arsip, tetapi hanya kemunculan pertama yang masuk matriks.

## X.2 Penetapan label acuan (ground truth) [RENCANA]

Belum ada bukti pelaksanaan review manusia independen untuk profil `laravel-12-v4`. Prosedur berikut adalah rencana.

### X.2.1 Kriteria penilaian

Penilai memeriksa setiap pasangan kode dan spesifikasi terhadap dua kriteria:

1. **Kesesuaian dengan spesifikasi pengguna (kontrak penuh).** Kriteria ini mencakup:
   - method dan field wajib;
   - aturan validasi seperti `max`, `min`, `unique`, dan `nullable`;
   - tipe data dan kode status HTTP;
   - perubahan pada data target dan pada record lain;
   - penanganan data yang tidak ditemukan.

   Penilaian memakai pembacaan kode dan eksekusi suite acuan independen di Docker. Kandidat tidak pernah dieksekusi pada PHP host.
2. **Kepatuhan terhadap aturan wajib rubrik v4.1.** Aturan yang dinilai adalah LV-S01, S02, S03, S05 *public*, V01 *inti*, V02, V03, V05, R02, dan R03. Aturan yang tidak berlaku pada kontrak dicatat `NOT_APPLICABLE`. Contohnya LV-V03 pada spesifikasi tanpa field unique dan LV-V05 pada spesifikasi tanpa field nullable.

Pelanggaran aturan **saran**, termasuk Pint, tetap boleh dicatat sebagai keterangan. Pelanggaran saran tidak membuat controller berlabel bermasalah, sejalan dengan keputusan K-5 pada rubrik. Bab hasil menyebutnya "tidak sesuai profil penelitian", bukan "tidak sesuai Laravel".

Rubrik yang dipakai adalah `evaluation/laravel-rubric/rubrik-laravel-12-v4.1.md`. Rubrik ini harus disahkan dan dibekukan oleh tim sebelum pelabelan manusia dimulai (PRD §12.9). Sampai saat itu, label yang ada hanya berstatus draf.

### X.2.2 Aturan pemberian label

- Label **bermasalah** diberikan jika penilai dapat menunjukkan **setidaknya satu pelanggaran** terhadap kontrak spesifikasi atau aturan wajib.
- Label **sesuai** diberikan jika tidak ada pelanggaran pada kedua kriteria, dengan setiap aturan yang berlaku telah diperiksa.
- Untuk setiap pelanggaran, penilai mencatat:
  - persyaratan spesifikasi atau ID aturan yang dilanggar, misalnya `field:title max:80` atau `LV-V03`;
  - lokasi kode (method dan nomor baris) atau perilaku yang relevan, misalnya "PUT /items/{id} tanpa `name` mengembalikan 200";
  - bukti pemeriksaan, misalnya ID test acuan beserta hasil JUnit atau kutipan baris kode;
  - kategori cakupan: `internal_covered` jika pemeriksaan internal Critic memang dirancang menguji pelanggaran tersebut, atau `reference_only` jika hanya suite acuan atau rubrik independen yang mengujinya.
- Prinsip "satu cacat, satu aturan" (K-1) berlaku dengan urutan prioritas S → V/I → E → R → G.

### X.2.3 Peran penilai dan penyelesaian perbedaan

1. **Penilai awal** dan **peninjau kedua** adalah dua orang berbeda. Keduanya bukan pembuat aturan Critic maupun pembuat kasus yang dinilai. Paparan sebelumnya terhadap kasus atau prediksi Critic dicatat (PRD §12.6 butir 2, §12.9).
2. Paket penilaian memakai ID kasus acak. Paket hanya berisi kode, spesifikasi, rubrik, dan bukti suite acuan. Paket **tidak** berisi prediksi Critic, umpan balik Critic, maupun usulan label dari AI.
3. Kedua penilai memberi label secara terpisah. Kedua keputusan awal disimpan apa adanya dan tidak ditimpa oleh hasil rekonsiliasi.
4. Jika label berbeda, kedua penilai membahas bukti masing-masing. Hasil pembahasan, alasan, dan nama yang menyetujui dicatat. Jika belum sepakat, kasus dibawa ke pihak ketiga yang disepakati tim dan pembimbing.
5. Kasus yang tetap belum disepakati diberi status **belum dapat dinilai**. Kasus ini dikeluarkan dari matriks, tetapi jumlah dan ID-nya dilaporkan.
6. Label dikunci beserta hash berkas label **sebelum** prediksi Critic dijalankan atau dibuka (PRD §12.9 butir 5).

Semua label yang saat ini ada di repositori adalah draf berbantuan AI dengan `human_author_review_attested=false`. Label tersebut dibuat oleh OpenAI Codex untuk korpus historis dan oleh Claude untuk korpus v3/v4 dan paket run nyata. Label ini tidak memenuhi prosedur di atas dan tidak boleh disebut label manusia independen.

## X.3 Pengambilan prediksi Critic [RENCANA]

### X.3.1 Masukan dan pemisahan informasi

Ada dua cara memperoleh prediksi, dan keduanya memakai profil `laravel-12-v4`:

1. **Prediksi komponen.** `component-run` menjalankan Critic satu kali pada setiap kandidat dalam korpus. Qwen tidak dipanggil.
2. **Keputusan saat run.** Keputusan yang benar-benar diambil Critic pada setiap percobaan loop Qwen dibaca dari `history.json`. Prediksi tidak diulang.

Pada kedua cara, masukan Critic hanya kode controller dan spesifikasi pengguna. Label acuan, suite acuan, dan hasil pemeriksaan independen berada di luar masukan Critic.

Yang dinilai adalah keputusan Critic atas kandidat **sebagaimana adanya**. Setiap percobaan dalam loop merupakan unit sendiri dengan hash kode sendiri.

### X.3.2 Definisi prediksi

| Prediksi | Definisi pada `laravel-12-v4` |
| --- | --- |
| **Positif (bermasalah)** | Test internal gagal, **atau** Critic mengeluarkan setidaknya satu temuan berstatus **wajib**. Jika struktur wajib (S01, S02, S03, S05 *public*) gagal, test dan Pint dilewati dan prediksinya positif. |
| **Negatif (sesuai)** | Struktur wajib lolos, seluruh test internal lulus, dan semua temuan yang ada berstatus **saran** (termasuk Pint). Keputusan ini setara dengan LOLOS pada loop. |
| **ERROR** | Keputusan tidak tersedia karena gangguan alat atau lingkungan. Contohnya Docker Engine tidak tersedia, image harness atau Pint belum dibangun, readiness harness gagal, timeout yang disebabkan infrastruktur, atau JUnit tidak terbaca karena kesalahan harness. |

**Gangguan alat dibedakan dari cacat kandidat.** Kandidat dengan kesalahan sintaks yang terdeteksi lint menghasilkan prediksi **positif** yang sah, bukan ERROR, karena Critic berhasil mengambil keputusan. Crash atau timeout yang disebabkan oleh kode kandidat juga merupakan keputusan positif jika Critic mencatatnya sebagai temuan.

Kasus ERROR dilaporkan dengan ID dan penyebabnya di luar empat sel matriks. Jika pemeriksaan diulang untuk memulihkan gangguan lingkungan, ulangan memakai artefak dan konfigurasi yang sama, dan jejak kegagalan awal tetap disimpan (PRD §12.3).

### X.3.3 Status implementasi [BUKTI]

`component-run` menerima opsi `--profile` dengan pilihan `spec-v1` dan `laravel-12-v1` sampai `laravel-12-v4`. Nilai bawaannya tetap `spec-v1` agar run historis protokol 1.0 dapat direproduksi dengan perintah yang sama. Pada profil `laravel-12-v*`, jalur prediksi komponen mengikuti urutan pemeriksaan loop tanpa memanggil Qwen:

1. aturan struktur. Jika struktur wajib gagal, prediksi positif dan test serta Pint dilewati;
2. test internal di Docker;
3. aturan LV berbasis token sesuai ruleset profil;
4. Laravel Pint preset `laravel` (LV-G01) di Docker.

Sejak 8 Desember 2026, untuk profil `laravel-12-v4` jalur komponen memakai gerbang yang sama dengan loop. Temuan Pint diberi status saran, dan prediksi positif hanya diberikan jika test gagal atau ada temuan yang bukan saran. Perilaku ini diuji dengan unit test (`tests/test_components.py`, 22 test lulus). Hasil Pint yang tidak dapat dinilai dicatat sebagai ERROR, bukan sebagai negatif. Manifest run mencatat `profile`, `ruleset_sha256`, hash tabel Pint, image test internal, dan `pint_image_id`.

```powershell
python -m critic_agent component-run <korpus>/corpus.json --profile laravel-12-v4 --timeout 120
python -m critic_agent component-report <run_directory> --provisional
```

Jalur ini sudah dijalankan di Docker pada korpus sintetis v4 (X.6.2). Kesamaan keputusan antara `component-run` dan loop untuk kode dan spesifikasi yang sama (determinisme, PRD §12.4 K5) belum diperiksa secara sistematis. Opsi `--provisional` hanya dipakai selama label belum disahkan menurut X.2.3.

## X.4 Pencatatan data dan pembentukan confusion matrix [RENCANA]

### X.4.1 Templat tabel per kasus

Satu baris dibuat untuk setiap kasus mentah, termasuk duplikat, ERROR, dan kasus yang belum dapat dinilai, agar penyebut dapat ditelusuri.

| ID kasus | Asal korpus | Ruleset | Hash kode / spesifikasi | Label acuan | Bukti pelanggaran (ID aturan · lokasi · bukti · cakupan) | Prediksi Critic | Alasan Critic (temuan wajib/test) | Kategori | Kecocokan alasan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *contoh-ID* | sintetis / Qwen formatif / Qwen held-out | `63c9…` | `a1b2…` / `c3d4…` | bermasalah / sesuai / belum dapat dinilai | … | bermasalah / sesuai / ERROR | … | TP / FP / TN / FN / dikecualikan (duplikat, ERROR, belum dapat dinilai) | cocok / sebagian / alasan keliru / tidak berlaku |

Isi kolom **kecocokan alasan** ditetapkan sebagai berikut:

- **cocok**: setiap pelanggaran dalam label acuan disebut oleh setidaknya satu temuan wajib Critic atau test yang gagal, yang menunjuk aturan atau perilaku yang sama.
- **sebagian**: sebagian pelanggaran acuan ditemukan. Pelanggaran yang terlewat disebutkan.
- **alasan keliru**: tidak satu pun pelanggaran acuan ditemukan, sedangkan Critic menandai hal lain. Pelanggaran yang terlewat disebutkan.
- **tidak berlaku**: untuk kategori FP, TN, dan FN, tidak ada pasangan temuan dan pelanggaran yang dapat dicocokkan. Untuk FP, temuan Critic yang keliru tetap dicatat pada kolom alasan.

Kolom ini hanya bermakna untuk TP. Temuan wajib Critic yang tidak ada dalam label acuan juga dicatat, berikut penilaian apakah temuan tersebut sah menurut rubrik. Penilaian ini dilakukan setelah label dikunci.

### X.4.2 Confusion matrix

Baris menyatakan label acuan dan kolom menyatakan prediksi Critic. Kedua sumbu diurutkan *bermasalah* lalu *sesuai*.

| Label acuan ↓ / Prediksi Critic → | Bermasalah | Sesuai |
| --- | --- | --- |
| **Bermasalah** | TP | FN |
| **Sesuai** | FP | TN |

Arti setiap sel dalam konteks controller Laravel:

- **TP (true positive):** controller memang melanggar spesifikasi atau aturan wajib, dan Critic menandainya bermasalah.
- **FN (false negative):** controller melanggar, tetapi Critic meloloskannya. Pada loop, controller seperti ini akan berstatus LOLOS palsu dan tidak menerima umpan balik untuk diperbaiki.
- **FP (false positive):** controller sesuai spesifikasi dan aturan wajib, tetapi Critic menandainya bermasalah. Pada loop, hal ini memicu revisi yang tidak perlu dan dapat merusak kode yang sudah benar.
- **TN (true negative):** controller sesuai, dan Critic meloloskannya. Pelanggaran yang hanya berstatus saran, seperti Pint, tidak mengubah TN menjadi FP.

### X.4.3 Keputusan metodologis untuk kasus khusus

**(a) Deteksi benar dengan alasan keliru.** Kategori ditentukan pada tingkat controller. Jika label acuan *bermasalah* dan prediksi Critic *bermasalah*, kasus dihitung **TP** walaupun temuan Critic tidak mengenai pelanggaran yang sebenarnya. Ketidaktepatan alasan dicatat pada kolom kecocokan alasan, tidak dengan memindahkan kasus ke sel lain.

> **[ILUSTRASI]** Peninjau menemukan bahwa method `update` tidak memvalidasi field `name` yang diwajibkan spesifikasi. Ini pelanggaran spesifikasi sekaligus LV-V02. Critic tidak menemukan cacat itu, tetapi menandai LV-R03 pada baris yang sebenarnya tidak memanggil `env()`. Kasus ini dicatat sebagai **satu TP** pada tingkat controller. Kolom kecocokan alasan diisi: *"alasan keliru: validasi `name` pada update (LV-V02) terlewat; temuan LV-R03 tidak sah."* Contoh ini menjelaskan aturan pencatatan, bukan observasi eksperimen.

**(b) Pelanggaran yang hanya terdeteksi pemeriksaan acuan.** Jika satu-satunya cacat controller hanya ditemukan oleh pemeriksaan acuan independen dan Critic meloloskan controller, kasus dihitung **FN terhadap kontrak penuh**. Pelanggarannya ditandai `reference_only` bila pemeriksaan internal memang tidak dirancang mengujinya. Kasus ini tidak dihapus dari matriks untuk memperbesar recall (PRD §12.5). Analisis subset `internal_covered` boleh disajikan sebagai tambahan dengan definisi dan penyebut yang eksplisit, tetapi tidak boleh disebut sebagai recall keseluruhan.

**(c) Pelanggaran saran.** Controller yang hanya melanggar aturan saran (misalnya Pint, string pipe, `find()` dengan 404 manual) berlabel *sesuai*. Jika Critic meloloskannya, kasus dihitung TN. Temuan saran Critic tetap dicatat sebagai umpan balik, tetapi bukan bagian dari prediksi biner.

## X.5 Perhitungan dan interpretasi [RENCANA]

| Metrik | Rumus | Penyebut dalam bahasa sederhana | Pertanyaan yang dijawab |
| --- | --- | --- | --- |
| Precision | TP / (TP + FP) | Semua controller yang **ditandai bermasalah oleh Critic** | Dari seluruh controller yang ditandai Critic bermasalah, berapa yang menurut acuan memang bermasalah? |
| Recall | TP / (TP + FN) | Semua controller yang **menurut acuan memang bermasalah** | Dari seluruh controller yang menurut acuan bermasalah, berapa yang berhasil ditandai Critic? |
| False positive rate (FPR) | FP / (FP + TN) | Semua controller yang **menurut acuan sesuai** | Dari seluruh controller yang sebenarnya sesuai, berapa yang keliru ditandai bermasalah oleh Critic? |

Aturan penulisan:

1. Setiap metrik ditulis sebagai **pembilang/penyebut (persentase)**, misalnya `6/8 (75,0%)`.
2. Jika penyebut nol, tulis `0/0 (N/A)`, bukan 0%.
3. **Pemeriksaan konsistensi:** TP + FP + TN + FN harus sama dengan jumlah kasus unik yang layak dinilai pada korpus dan ruleset tersebut, yaitu jumlah kasus mentah dikurangi duplikat, ERROR, dan kasus belum dapat dinilai. Selisih apa pun harus dijelaskan dengan ID kasus sebelum metrik dilaporkan.
4. Precision dan recall dibaca bersama. Recall tinggi dengan FPR tinggi berarti Critic cenderung menandai hampir semua controller. Precision tinggi dengan recall rendah berarti Critic jarang keliru ketika menandai, tetapi banyak pelanggaran yang lolos.

## X.6 Penyajian hasil dan batas kesimpulan

### X.6.1 Pemisahan korpus [RENCANA]

Matriks disajikan **terpisah** untuk setiap asal korpus dan setiap `ruleset_sha256`. Hasil antarasal tidak digabung (PRD §12.5). Asal korpus yang dipakai:

1. **Sintetis terkontrol**: controller benar dengan beberapa gaya yang sah, serta mutasi sengaja yang dipetakan ke kontrak spesifikasi, aturan wajib, dan aturan saran.
2. **Keluaran Qwen formatif**: keluaran Qwen asli dari pilot atau development, tanpa perbaikan manual. Jika korpus ini pernah dipakai untuk menyetel Critic, hasilnya hanya bersifat diagnostik.
3. **Keluaran Qwen held-out**: hanya jika tersedia korpus yang disisihkan sebelum penyetelan dan tidak dilihat pengembang. Jika tidak tersedia, ketiadaannya dilaporkan.

### X.6.2 Hasil `laravel-12-v4` [BUKTI, label draf]

Label acuan yang disahkan menurut X.2.3 belum tersedia. Semua baris di bawah memakai label draf AI dan berstatus *provisional*. Sel yang belum diukur diisi "belum diukur".

**Tabel X.a Rekapitulasi kasus per korpus (`laravel-12-v4`)**

| Korpus | Ruleset | Kasus mentah | Duplikat | Belum disepakati | ERROR | Masuk matriks |
| --- | --- | --- | --- | --- | --- | --- |
| Sintetis terkontrol | `63c9bbc8…` | 23 | 0 | 0 (label draf) | 0 | 23 |
| Qwen formatif (run nyata) | `2d62bce4…` | 34 | 13 | 0 (label draf) | 0 | 21 |
| Qwen formatif (run nyata) | `63c9bbc8…` | 11 | 2 | 0 (label draf) | 0 | 9 |
| Qwen held-out | – | belum diukur | belum diukur | belum diukur | belum diukur | belum diukur |

**Tabel X.b Confusion matrix dan metrik per korpus (`laravel-12-v4`)**

| Korpus | Ruleset | TP | FN | FP | TN | Precision | Recall | FPR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sintetis terkontrol | `63c9bbc8…` | 10 | 1 | 0 | 12 | 10/10 (100%) | 10/11 (90,9%) | 0/12 (0%) |
| Qwen formatif (run nyata) | `2d62bce4…` | 19 | 0 | 0 | 2 | 19/19 (100%) | 19/19 (100%) | 0/2 (0%) |
| Qwen formatif (run nyata) | `63c9bbc8…` | 4 | 0 | 0 | 5 | 4/4 (100%) | 4/4 (100%) | 0/5 (0%) |
| Qwen held-out | – | belum diukur | belum diukur | belum diukur | belum diukur | belum diukur | belum diukur | belum diukur |

**Sumber baris sintetis.** Korpus yang dipakai adalah `corpora/development/20261208T040944Z_corpus-laravel-12-v4_9eef51a2c9d645fd805cec7935272388`, dibentuk oleh `corpora/templates/laravel-12-v4/build_corpus.py`. Builder ini memakai ulang kode 18 mutasi korpus v3 tanpa perubahan, lalu melabel ulang semuanya dengan rubrik v4.1. Akibatnya, delapan mutasi yang pada v3 bermasalah kini berlabel *sesuai* karena hanya melanggar aturan saran: LV-S07, LV-S06, LV-G05, LV-E01, LV-I01/I02, LV-R01, dan dua mutasi Pint. Builder juga menambahkan lima mutasi untuk aturan wajib yang belum tercakup:

- LV-R02: `dump()` di cabang yang tidak dilewati test;
- LV-S05 *public*: `show` dibuat private;
- LV-V02: aturan `pages` dihapus dari store;
- LV-V01 *inti*: `Validator::make` tidak dijalankan;
- LV-S03: nama class salah.

Hasilnya 12 controller sesuai dan 11 bermasalah. Label disusun oleh Claude dari rubrik dan kontrak books sebelum prediksi dijalankan.

Bukti acuan independen (`component-evidence/20261208T041057Z_reference-evidence_d448136f65ab4d0bb6a7ea53ade765b6`) konsisten dengan label:

- seluruh 12 controller sesuai lolos suite acuan books;
- seluruh mutasi fungsional gagal;
- mutasi sintaks tidak dapat dimuat;
- `v4_wrong_class` tidak dapat dijalankan harness, sehingga labelnya berasal dari pembacaan kode;
- mutasi LV-R02 dan LV-R03 lolos fungsi, sehingga hanya aturan yang dapat menangkapnya.

Prediksi diambil pada run `component-runs/20261208T041215Z_component_3e3acb31ce994c4eacc5c2e697aa3e06` (COMPLETE, 23 kasus, 0 prediction error, `ruleset_sha256` `63c9bbc8…`, `corpus_sha256` `e0d6a029…`). Salinan laporan ada di `evaluation/laravel-usage-v4/synthetic-component-report-provisional-2026-12-08.json`. Pada 10 TP, alasan Critic **cocok**: temuan wajib atau test yang gagal menunjuk aturan atau perilaku yang sama dengan label. Satu-satunya FN adalah `v4_reference_max`, yaitu pelanggaran `reference_only` (`max:80` pada title) yang memang tidak diuji pemeriksaan internal. Kedua belas controller sesuai, termasuk delapan yang melanggar aturan saran, diloloskan Critic, sehingga tidak ada FP.

**Sumber baris Qwen formatif.** Paket `evaluation/laravel-usage-v4/` memakai dua sumber run nyata. Keduanya memakai qwen2.5:7b-instruct, suhu 0,2, seed 42/43/44, dan `--max-revisions 3`, dan keduanya diambil utuh tanpa seleksi hasil:

- pilot v4: books, inventory_items, dan products, 9 loop;
- batch Northwind: empat tabel inti basis data contoh Northwind (categories, customers, products, orders), 12 loop, rencananya ditetapkan sebelum eksekusi.

**Prediksi adalah keputusan Critic yang terjadi saat run** (`history.json`), bukan prediksi ulang. Detektor v4 berubah di tengah batch Northwind, sehingga hasil dilaporkan per `ruleset_sha256`. Label ditulis dari pembacaan kode terhadap rubrik v4.1 dan kontrak harness sebelum keputusan Critic dibuka. Untuk spesifikasi pilot, label juga didukung suite acuan development.

Berbeda dengan v3, run nyata v4 menghasilkan tujuh controller berlabel *sesuai*, sehingga FPR dapat dihitung. Ketujuh controller itu diloloskan Critic. Kecocokan alasan pada 23 TP: 22 cocok dan 1 sebagian.

Ada dua catatan diagnosis:

1. Pada enam kasus yang memakai `Rule::unique(...)->ignore($model)` tanpa import `Rule`, Critic juga melaporkan LV-V03, padahal bentuk tersebut patuh menurut v4.1. Kasus tetap TP karena kegagalan import tertangkap test internal.
2. Pada pilot, controller yang lolos penuh suite acuan tetap bermasalah karena LV-V03 wajib, misalnya `products_basic` seed 42/43/44 (33/33) yang memakai string `'unique:products,sku,' . $id`.

Rincian ada di `evaluation/laravel-usage-v4/README.md`.

**Batas tafsir.**

- Baris sintetis berasal dari mutasi yang dirancang oleh pihak yang mengetahui aturan Critic, dengan satu pelanggaran utama per kasus, pada satu spesifikasi. Angka ini menunjukkan bahwa setiap tahap pemeriksaan v4 bereaksi terhadap pelanggaran yang ditargetkan dan tidak bereaksi terhadap pelanggaran saran. Angka ini **bukan** estimasi ketepatan pada keluaran Qwen.
- Baris Qwen formatif memakai 30 controller dari 21 loop yang saling terkait (revisi dari kode yang sama). Northwind tidak memiliki suite acuan independen, sehingga label fungsionalnya hanya berasal dari pembacaan kode. Penyebut FPR kecil (2 dan 5).
- Rubrik v4.1 dan detektor v4 belum dibekukan, dan target klasifikasi tingkat kode (P-11) belum ditetapkan.
- Baris Qwen held-out tetap "belum diukur".

### X.6.3 Riwayat evaluasi profil lama [BUKTI, label draf]

Hasil berikut dilaporkan sebagai riwayat dan **tidak boleh** digabung atau dibandingkan langsung dengan X.6.2, karena definisi *bermasalah* berbeda.

**(a) `laravel-12-v3` (`ruleset_sha256` `a8d7f960…`).** Pada v3, setiap temuan, termasuk Pint dan aturan gaya, menggagalkan LOLOS.

| Korpus (`laravel-12-v3`) | Mentah / layak | TP/FP/TN/FN | Precision | Recall | FPR |
| --- | --- | --- | --- | --- | --- |
| Sintetis (`20261207T140938Z_corpus-laravel-12-v3_…`) | 18/18 | 13/0/4/1 | 13/13 (100%) | 13/14 (92,9%) | 0/4 (0%) |
| Qwen formatif (`evaluation/laravel-usage-v3/`) | 49/37 (12 duplikat) | 37/0/0/0 | 37/37 (100%) | 37/37 (100%) | 0/0 (N/A) |

Prediksi sintetis diambil dari run `component-runs/20261207T141129Z_component_3e77affbd17941afa1717fea9e27eca6`. Pada data Qwen, ke-37 controller gagal Pint, termasuk controller yang lolos penuh suite acuan. Akibatnya tidak ada controller *sesuai* dan FPR tidak terdefinisi. Recall 37/37 terutama mencerminkan pelanggaran Pint.

Temuan ini menjadi salah satu alasan ditetapkannya profil v4. Aturan yang diizinkan dokumentasi Laravel tidak lagi menggagalkan controller. Jika aturan seperti itu tetap wajib, evaluasi tidak dapat membedakan controller yang benar dari yang bermasalah.

Rincian ada di `evaluation/laravel-usage-v3/README.md`. Uji jalan v3 pada korpus historis 16 kasus (`component-runs/20261207T140342Z_component_303006ffae394e5093da84c419b34864`) hanya membuktikan bahwa jalur prediksi berjalan. Keenam belas kasus tertahan di LV-S07 dengan label `spec-v1`, sehingga angkanya tidak dilaporkan sebagai metrik.

**(b) `spec-v1`.** Run yang dipakai adalah `component-runs/20261105T005526Z_component_4a131234b1c14b5a95421e211dcdf739` (COMPLETE, 16 kasus, 0 prediction error). Pada profil ini definisi *bermasalah* hanya mencakup kesesuaian spesifikasi, tanpa aturan Laravel.

| Korpus (`spec-v1`) | Mentah / layak | TP/FP/TN/FN | Precision | Recall | FPR |
| --- | --- | --- | --- | --- | --- |
| Sintetis | 10/10 | 6/0/2/2 | 6/6 (100%) | 6/8 (75%) | 0/2 (0%) |
| Qwen formatif | 6/5 (1 duplikat) | 3/0/2/0 | 3/3 (100%) | 3/3 (100%) | 0/2 (0%) |
| Qwen held-out | 0/0 | – | N/A | N/A | N/A |

Dua FN sintetis adalah penghilangan `max:80` pada `title` dan `min:1` pada `pages`. Keduanya `reference_only`.

### X.6.4 Pengaruh ukuran sampel dan status review

Penyebut kecil membuat persentase mudah berubah hanya karena satu kasus. Sebagai contoh, FPR `0/2` tidak menunjukkan bahwa Critic tidak pernah menghasilkan positif palsu. Kasus dari spesifikasi yang sama juga saling terkait, sehingga tidak dapat dianggap sebagai sampel independen. Karena itu, hasil disajikan secara deskriptif dengan hitungan mentah, tanpa uji signifikansi maupun klaim populasi (PRD §12.3).

Metrik dari label yang belum melewati review dua penilai independen ditandai *provisional*. Klaim ketepatan deteksi terhadap penilaian manusia baru dapat dibuat setelah:

1. rubrik v4.1 dan detektor v4 dibekukan;
2. label disahkan menurut X.2.3;
3. prediksi dijalankan ulang sesudah label dikunci.

Ambang penerimaan K2 ditetapkan bersama pembimbing sebelum pembekuan, tidak sesudah melihat hasil sumatif (PRD §12.4).

## X.7 Klaim yang dapat didukung

Confusion matrix pada subbab ini mengukur ketepatan **keputusan Critic pada tingkat controller**. Yang diukur adalah apakah Critic menandai controller sebagai bermasalah ketika controller tersebut memang melanggar spesifikasi pengguna atau aturan wajib profil `laravel-12-v4`, dan apakah Critic meloloskan controller yang hanya melanggar aturan saran.

Precision, recall, dan FPR hanya berlaku untuk asal korpus, `ruleset_sha256`, dan status label yang dilaporkan bersamanya. Kolom kecocokan alasan menunjukkan apakah Critic menemukan pelanggaran yang benar. Satu TP dengan alasan keliru tidak membuktikan bahwa diagnosis Critic dapat diandalkan sebagai umpan balik perbaikan.

Pengukuran ini juga tidak menunjukkan bahwa umpan balik Critic membuat Qwen memperbaiki kode. Efektivitas perbaikan memerlukan evaluasi tersendiri, yaitu perbandingan hasil acuan kode awal dan akhir, serta, bila dilaksanakan, ablasi umpan balik spesifik dan generik (PRD §12.2–§12.3).
