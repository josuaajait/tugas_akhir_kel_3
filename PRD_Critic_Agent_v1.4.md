# PRD: Rancang Bangun Mekanisme Critic Agent untuk Self-Debugging pada Kode Program yang Dihasilkan oleh Qwen2.5-7B-Instruct

**Jenis dokumen:** Product Requirements Document (prototipe Tugas Akhir D-III)  
**Versi:** 1.4 — **DRAF revisi rekonsiliasi T2 dan sinkronisasi T3.2, belum disahkan sebagai PRD final**

**Tanggal draf:** 6 Desember 2026; revisi rekonsiliasi T2 dan sinkronisasi pembekuan rubrik T3.2: 7 Desember 2026. Draf awal disusun Claude (asisten AI) atas permintaan pemilik repo dari PRD v1.3, `docs/addendum-prd-standar-laravel.md`, dan audit 6 Desember 2026. Revisi T2 disusun berbantuan AI berdasarkan keputusan tim yang dilaporkan dan dokumen repository; pengesahan PRD secara keseluruhan belum dilakukan. Pengesahan dan pembekuan rubrik v4 pada T3.2 dicatat terpisah; keduanya tidak berarti PRD final atau protokol evaluasi telah disahkan. PRD v1.3 tetap berlaku sebagai acuan definisi lama dan tidak diubah.

**Penulis:** Tim peneliti — Mikhael Josua Roganda; Johannes Christian Pratama Sitorus; Joys Lamlam Dominiq Christy Tampubolon (sesuai proposal)

**Dokumen acuan:** Proposal Tugas Akhir `Prop_TA_TA_2526_16_revisi6_FPR (5) (7).docx`, khususnya bagian Tujuan, Research Questions, Lingkup, Metodologi Penelitian, dan Risiko. PRD ini menerjemahkan proposal menjadi kebutuhan implementasi dan evaluasi. Pilihan teknis yang belum ditetapkan proposal dinyatakan sebagai keputusan implementasi atau parameter yang harus dibekukan sebelum evaluasi akhir.

**Catatan perubahan v1.4 (draf):**

- **Tujuan kedua.** Kode harus sesuai spesifikasi **dan** memenuhi aturan standar Laravel (profil `laravel-12-v*`) serta Laravel Pint. Perubahan arah ini disetujui pembimbing (dilaporkan tim 4 Desember 2026; nama dan tanggal dicatat tim).
- **LOLOS (draf awal 6 Desember; historis v1–v3):** tanpa temuan yang menggagalkan profil dan seluruh test internal lulus. Ketentuan ini direvisi untuk rancangan profil v4 pada rekonsiliasi T2 (bagian 10).
- **Prompt awal tidak menyebut standar Laravel.** Signature mengikuti stub resmi `make:controller --api` (bagian 9.1.1).
- **Ruleset berversi** (FR-21) dan **Pint** (FR-22). Nomor FR-15/FR-16 pada addendum bentrok dengan FR yang sudah ada, jadi diganti menjadi FR-21/FR-22.
- **Bagian 12.9 baru:** penilaian independen kepatuhan, tiga panel hasil yang tidak boleh dicampur, dan batas klaim. Isinya mengikuti audit 6 Desember 2026 (V-01–V-07).
- **Hal yang belum diputuskan** dicatat pada 14.2. Status pertanyaan diperbarui berdasarkan rekonsiliasi T2 dan pembekuan rubrik T3.2; pembekuan protokol, corpus, label dan artefak evaluasi akhir tetap belum dilakukan.

**Rekonsiliasi metodologi T2 — 7 Desember 2026:**

- Dasar perubahan: review T2 atas 22 aturan dan keputusan K-1–K-9 serta P-10 yang dilaporkan tim dalam `evaluation/laravel-rubric/rapat-keputusan-rubrik-v3.md` dan `notulen-keputusan-rubrik-v3.md` (direktori yang sama), serta `rubrik-laravel-12-v4.md`. Keputusan T2 telah direkonsiliasi pada decision record T2 dan digabungkan melalui PR #8. Status pengesahan dan pembekuan rubrik diperbarui pada catatan T3.2 di bawah.
- Profil `spec-v1` dan `laravel-12-v1/v2/v3` dipertahankan sebagai profil historis dengan definisi, implementasi, fingerprint dan hasil masing-masing. Perubahan kebijakan penerimaan diterapkan hanya pada versi baru.
- K-5 dan K-8: rancangan `laravel-12-v4` membedakan aturan wajib dan saran. Aturan wajib yang applicable dan seluruh test perilaku internal menentukan LOLOS; temuan saran tetap diperiksa dan dilaporkan. Temuan wajib diprioritaskan sebelum saran dalam feedback bila revisi diperlukan. Definisi ini menggantikan keputusan 4 Desember untuk profil baru, bukan untuk data historis.
- K-1–K-4: satu cacat dicatat pada aturan yang paling tepat; prioritas S → V/I → E → R → G sesuai rubrik v4 yang disahkan. Cacat yang berbeda dapat melanggar aturan berbeda. LV-R01 menilai struktur respons pada action yang tersedia; debugging ditangani LV-R02; method hilang ditangani LV-S04. Validator yang tidak pernah dijalankan merupakan pelanggaran inti LV-V01, bukan pelanggaran tambahan LV-V04 untuk cacat yang sama.
- K-7: return type tidak menjadi kriteria LV-S07; kegagalan runtime akibat return type tetap dapat dinilai melalui test perilaku. K-8: dasar LV-S02/LV-S03 adalah kontrak harness/spesifikasi, bukan kewajiban universal Laravel; LV-S06 menjadi saran.
- LV-V05: kontrak historis yang seluruh field-nya required dan tidak nullable tetap N/A. Jalur spesifikasi bertipe tambahan telah tersedia pada source main (`f9a32b5`); definisi v4 berdasarkan izin nilai null, bukan sekadar field optional, disetujui pada T3.2. Applicability tetap ditentukan dari kontrak terikat setiap kasus.
- K-9: review perubahan kepatuhan memakai kode awal bersama, akhir A, dan akhir B; dua pasangan per spesifikasi, stratifikasi per spesifikasi dan seed `20261207`; penanganan label khusus dan penggantian sampel mengikuti 12.9.
- P-10: B tetap generik; ablasi mengukur manfaat seluruh paket informasi feedback spesifik, bukan efek rincian diagnosis saja.
- K-6: rubrik v4 telah disahkan dan dibekukan pada T3.2. Profil detektor v4 belum diimplementasikan; konfigurasi, label dan protokol final belum dibekukan. P-08, P-11 dan ambang K2 serta pertanyaan lain yang masih terbuka tetap dicatat pada 14.2.

**Sinkronisasi T3.2 — 7 Desember 2026:**

- Berdasarkan konfirmasi Johannes Sitorus, rapat berlangsung pada 7 Desember 2026 dengan Mikhael Josua Roganda (Project Manager) dan Johannes Sitorus (anggota); seluruh tim menyetujui rubrik dan tiga klarifikasi tambahan T3.2. Contoh K-8 telah disusun sebagai ilustrasi baru di catatan rapat, bukan sebagai data corpus.
- LV-V05: field yang menurut spesifikasi boleh bernilai null harus memakai aturan `nullable`; optional tidak otomatis nullable. LV-R01: jika tidak ada action yang dapat dinilai, gunakan `UNDETERMINED`, bukan `COMPLIANT` otomatis. LV-V01/LV-V04: validasi tidak efektif dicatat pada bagian inti LV-V01; penanganan respons validasi manual yang efektif diatribusikan ke LV-V04 apabila merujuk cacat yang sama dengan bentuk validasi. Cacat berbeda tetap dinilai terpisah.
- Pembekuan rubrik berhasil melalui `freeze_rubric.py` pada `2026-12-07T16:01:45+00:00` (23.01.45 WIB). Manifest `evaluation/laravel-rubric/rubrik-laravel-12-v4.freeze.json` mencatat identitas rubrik dan catatan rapat. Kedua SHA-256 diverifikasi secara independen menggunakan PowerShell `Get-FileHash` dengan hasil True/True (lihat bagian 15).
- Rubrik v4 yang dibekukan tidak ditimpa; perubahan kriteria berikutnya harus memakai versi baru (misalnya v4.1), dengan riwayat dan alasan yang terdokumentasi. Pengesahan rubrik tidak menetapkan penilai independen, tidak mengunci reference label/corpus, tidak membekukan protokol evaluasi, dan tidak mengesahkan PRD ini secara keseluruhan.
- Integrasi T3 pada commit `549b082` mencatat 52/52 tooling test lulus tanpa failure/error dan corpus tetap utuh. Ini merupakan verifikasi kompatibilitas tooling, bukan ketepatan deteksi atau kelulusan keseluruhan produk. Enam failure fingerprint historis belum diverifikasi ulang. Pengembangan typed specification dan harness MySQL pada main `81c503f` telah terintegrasi; sinkronisasi T3.2 ini tidak mengubah kontrak historis SQLite atau menetapkan perluasan tersebut sebagai ruang lingkup evaluasi final. Kesesuaian implementasi baru dengan kontrak dan suite evaluasi perlu divalidasi terpisah.

Catatan ini merupakan perubahan kebutuhan penelitian berdasarkan evaluasi formatif dan pencatatan pembekuan rubrik, bukan klaim implementasi v4, hasil evaluasi sumatif atau persetujuan pembimbing atas semua rincian teknis baru.

**Catatan perubahan v1.3:**

- Addendum 12 November 2026 menambahkan command `start` yang menanyakan spesifikasi CRUD, mengonfirmasi ringkasan, menyimpan JSON, menyiapkan harness Docker dan menjalankan loop otomatis. FR-01/02/05/14 diperjelas untuk alur ini. Kontrak JSON v1 dan protokol evaluasi tetap menjadi acuan.

- Menambahkan ablasi umpan balik spesifik versus generik dari kandidat awal yang sama, dengan anggaran maksimum dan kebijakan berhenti yang sama.
- Menetapkan uji pendahuluan suhu, seed, keragaman kandidat, biaya eksekusi, dan frekuensi penghentian `identical_code` sebelum pembekuan.
- Membekukan kontrak route/signature controller, header JSON, serta pemeriksaan kesiapan Laravel sebelum menilai kandidat.
- Memisahkan evaluasi komponen sintetis, keluaran Qwen asli, dan kasus di luar cakupan deteksi; analisis utama bersifat deskriptif dengan hitungan mentah.
- Memperjelas pembatasan proses PHP, penggunaan dependensi bersama yang bersyarat, tahapan MVP/evaluasi, peninjau, serta definisi operasional agent.
- Memusatkan kebijakan pelaporan pada bagian 12.8; diagram PRD tetap menjadi acuan pengganti Gambar 2 proposal.

**Riwayat versi:** v1.3 (12 November 2026) menambahkan input interaktif, ablasi spesifik/generik, dan pembekuan kontrak. v1.2 menyelaraskan istilah self-debugging, metrik deteksi, evaluasi kode awal/akhir, dan pembekuan eksperimen dengan proposal. v1.1 memperbaiki diagram arsitektur dan lokasi temuan dinamis.

## 1. Ringkasan

Prototipe ini adalah alat CLI berbasis Python bernama **Critic Agent**. Alat ini memverifikasi dan membantu memperbaiki kode fungsi CRUD *controller* Laravel yang dihasilkan oleh model bahasa lokal **Qwen2.5-7B-Instruct** (Ollama, kuantisasi 4-bit).

Critic Agent **tidak memakai LLM**. Ia bekerja dengan **analisis statis** dan **pengujian dinamis** di sandbox, lalu mengirim umpan balik terstruktur (lokasi, penjelasan, bukti) kepada Qwen untuk merevisi kode. Siklus berulang sampai kode lolos, batas 3 revisi tercapai, kode hasil revisi identik dengan kode sebelumnya, atau terjadi ERROR sistem.

Self-debugging didefinisikan sebagai pemeriksaan dan perbaikan kode secara otomatis tanpa intervensi manusia selama loop. Bukti pemeriksaan berasal dari alat eksternal; Qwen berperan sebagai pembangkit dan perevisi kode. Critic Agent sendiri tidak merevisi kode dengan LLM.

Yang dioptimasi adalah **kesesuaian kode terhadap spesifikasi permintaan user dan kepatuhan terhadap standar Laravel** menurut dokumentasi resmi Laravel 12.x dan profil penelitian `laravel-12-v*`, bukan performa (kecepatan/memori). Tidak semua aturan profil merupakan kewajiban Laravel: sebagian berasal dari kontrak harness/spesifikasi, prasyarat runtime, atau pilihan proyek. Rancangan v4 membedakan aturan wajib dan saran (rubrik beku `evaluation/laravel-rubric/rubrik-laravel-12-v4.md`); versi historis tetap memakai definisi masing-masing. Evaluasi memisahkan ketepatan deteksi Critic, perubahan kode awal–akhir, dan perbedaan hasil umpan balik spesifik–generik. LOLOS merupakan putusan internal profil, bukan jaminan lulus test acuan atau tidak adanya temuan saran.

**Definisi operasional agent:** Critic adalah komponen otomatis berbasis aturan yang menerima kode dan spesifikasi, menjalankan alat pemeriksaan, menggabungkan bukti menjadi penilaian, lalu memilih temuan untuk umpan balik dalam loop yang dikelola orkestrator. Istilah agent tidak mengandaikan LLM, pembelajaran, atau perencanaan umum di dalam Critic. Analisis statis memeriksa sintaks, kontrak struktur, dan aturan standar Laravel berbasis token (validasi, input, Eloquent, respons, runtime). Gaya kode diperiksa Laravel Pint. Bukti kesesuaian perilaku terutama berasal dari test dinamis. Kontribusi yang dievaluasi adalah integrasi pemeriksaan dan umpan balik otomatis, bukan kebaruan algoritma analisis statis.

## 2. Masalah

- Model 7B terkuantisasi sering menghasilkan kode yang tampak benar tetapi menyimpang dari spesifikasi: validasi kurang, kode status salah, method tidak lengkap, atau sintaks/pemanggilan model keliru.
- Memeriksa kode secara manual lambat dan tidak konsisten.
- Jika Qwen disuruh menilai kodenya sendiri, hasil penilaian tidak dapat diandalkan dan tidak memberi bukti objektif.
- Dibutuhkan mekanisme verifikasi **deterministik dan dapat diulang** yang memberi umpan balik spesifik. Dugaan bahwa rincian umpan balik membantu revisi diuji melalui pembanding generik pada bagian 12.2; manfaat tersebut tidak diasumsikan sudah terbukti.

## 3. Tujuan dan Non-Tujuan

### 3.1 Tujuan

- **T1.** Membangun Critic Agent CLI yang memeriksa kode CRUD controller Laravel dari Qwen terhadap spesifikasi terstruktur dan profil kepatuhan Laravel yang memiliki dasar terdokumentasi; membedakan kewajiban framework/PHP, kontrak penelitian, dan rekomendasi.
- **T2.** Menghasilkan umpan balik yang spesifik (lokasi, penjelasan, bukti) agar Qwen dapat merevisi.
- **T3.** Menjalankan loop generate → periksa → revisi dengan generasi awal dan maksimal 3 iterasi revisi.
- **T4.** Mengukur perubahan kesesuaian fungsional kode awal dan akhir pada test acuan independen yang sama, termasuk perbaikan dan regresi, **serta perubahan kepatuhan standar Laravel yang dinilai secara independen dari Critic (bagian 12.9)**.
- **T5.** Mengukur ketepatan deteksi Critic terhadap ground truth per contoh kode melalui precision, recall, dan FPR. Ground truth mencakup pelanggaran aturan LV-*. Hasil dilaporkan per kategori (spesifikasi, aturan wajib, aturan saran dan gaya); metrik per aturan/temuan bersifat tambahan, tidak menggantikan metrik tingkat kode.
- **T6.** Membandingkan hasil revisi dengan umpan balik spesifik dan generik pada kandidat awal yang sama. Sesuai P-10, pada profil Laravel manfaat seluruh paket informasi feedback spesifik diuji terhadap pesan generik, dengan kesempatan revisi maksimum yang sama; bukan mengisolasi efek rincian diagnosis saja.

T1–T3 mendukung RQ1 proposal tentang rancangan mekanisme dan umpan balik. T4 mendukung RQ2 tentang perubahan kesesuaian fungsional. T5 mendukung evaluasi komponen Critic secara terpisah dari evaluasi mekanisme self-debugging. T6 adalah penguatan rancangan evaluasi dalam PRD, bukan RQ baru atau perbandingan antarmodel.

### 3.2 Non-Tujuan (di luar lingkup)

- Antarmuka grafis (GUI).
- Autentikasi/otorisasi.
- Uji keamanan dan uji beban.
- Deployment.
- Fine-tuning model.
- Perbandingan antar model.
- Optimasi performa kode.
- Pembuatan route, model, migration, atau proyek dasar oleh Qwen (disiapkan peneliti).
- Penggunaan LLM di dalam Critic Agent.
- Anjuran Laravel yang memerlukan file selain controller (Form Request, API Resource, `$fillable` di model) dan panduan gaya tidak resmi.

## 4. Pengguna dan Skenario

**Pengguna utama:** peneliti (mahasiswa TA) yang menjalankan eksperimen. Pembimbing/penguji dapat melihat hasil lewat log dan riwayat.

| Skenario | Deskripsi |
| --- | --- |
| S1 – Kode lolos pada percobaan awal | Peneliti memasukkan spesifikasi `products`. Kode percobaan ke-0 memenuhi kriteria profil pada bagian 10; status LOLOS, jumlah revisi 0. Pada rancangan v4, temuan saran dapat tetap ada. |
| S2 – Kode diperbaiki | Pemeriksaan pertama gagal (mis. `store` mengembalikan 200, seharusnya 201). Critic memberi umpan balik, Qwen merevisi, lolos di iterasi ke-2. |
| S3 – Batas revisi tercapai | Setelah revisi ke-3 kandidat masih tidak memenuhi kriteria kelulusan profil. Status BELUM LOLOS dengan alasan `max_revisions`; riwayat tersimpan. |
| S4 – Error sistem | Ollama tidak aktif atau sandbox gagal dijalankan. Status ERROR dengan pesan penyebab. |
| S5 – Evaluasi akhir | Setelah loop selesai, peneliti menjalankan evaluator terpisah pada kode awal dan akhir dengan test acuan identik serta kondisi awal data yang sama. |
| S6 – Kode tidak berubah | Revisi menghasilkan kode PHP identik dengan kandidat sebelumnya yang belum lolos. Berhenti dini dengan status BELUM LOLOS dan alasan `identical_code`. |
| S7 – Pengujian komponen | Peneliti menjalankan Critic pada korpus kode berlabel, lalu menghitung TP/FP/TN/FN dan precision, recall, FPR tanpa memanggil Qwen saat penilaian. |
| S8 – Pembanding umpan balik | Satu kandidat awal disalin ke kondisi spesifik dan generik; masing-masing menjalankan loop dengan batas maksimum 3 revisi dan aturan berhenti yang sama. |
| S9 – Input interaktif | Pengguna menjalankan `python -m critic_agent start`, menjawab pertanyaan resource/model/controller/field, mengonfirmasi ringkasan, lalu sistem menyimpan JSON, menyiapkan harness, memeriksa readiness dan menjalankan generate–periksa–revisi. |

## 5. Kebutuhan Fungsional

| ID | Kebutuhan | Tahap pemenuhan |
| --- | --- | --- |
| FR-01 | CLI menyediakan `start` untuk menanyakan spesifikasi CRUD secara interaktif serta menerima berkas JSON melalui command berbasis file. Spesifikasi yang dikonfirmasi disimpan dan dapat dipakai ulang sesuai skema/jalur validator yang digunakan; kontrak historis v1 tetap dipertahankan. | MVP (M1), addendum input interaktif |
| FR-02 | Critic memvalidasi spesifikasi (field wajib, tipe, kode status dan batas harness) sebelum proses dimulai. Input interaktif invalid ditanyakan ulang dengan pesan jelas. Ringkasan dikonfirmasi pengguna sebelum spesifikasi disimpan dan persiapan eksekusi dimulai. | MVP (M1) |
| FR-03 | Sistem membangun *prompt* untuk Qwen dari spesifikasi dan memanggil Qwen2.5-7B-Instruct lokal lewat Ollama. Prompt awal **tidak** menyebut "standar Laravel"; Qwen mengetahui aturan hanya lewat umpan balik. Signature di prompt mengikuti bagian 9.1.1. | MVP (M1); profil Laravel v1.4 |
| FR-04 | Qwen hanya diminta menulis satu berkas controller berisi fungsi CRUD (`index`, `store`, `show`, `update`, `destroy`). Sistem mengekstrak kode PHP dari respons. | MVP (M1) |
| FR-05 | Critic menyiapkan area kerja Laravel per run dan memasang controller Qwen. Route, model, migration, fixture, dan kontrak signature berasal dari paket tetap. Pada `start`, sistem menyiapkan image dasar bila belum tersedia, membangun harness resource dari spesifikasi dan memeriksa readiness sebelum memanggil model. Dependensi disiapkan menurut bagian 11.1; jangan menyalin seluruh vendor pada setiap revisi jika workspace bersih dapat dipulihkan secara terverifikasi. | MVP (M1) |
| FR-06 | Critic membuat ulang database SQLite pada setiap pengujian (migrasi dari nol). | MVP (M1) |
| FR-07 | Analisis statis memeriksa sintaks dan struktur (LV-S01–LV-S07) serta aturan LV-V, LV-I, LV-E, LV-R dan LV-G05 dari token PHP, tanpa mengeksekusi kandidat. Status HTTP dinilai dinamis (FR-09). Rancangan v4 membedakan bagian wajib/saran dan mencatat applicability serta pemeriksaan yang dilewati; satu cacat dipetakan pada aturan paling tepat sesuai rubrik. Profil historis tetap dipertahankan. | MVP (M1); profil Laravel v4 masih direncanakan |
| FR-08 | Critic membuat **test internal** secara otomatis dari template berdasarkan spesifikasi. | MVP (M1) |
| FR-09 | Critic menjalankan test internal di sandbox dan menguraikan hasilnya. Assertion memeriksa kode status, isi/struktur respons sesuai kontrak, perubahan data target, serta record lain pada kondisi sukses, input tidak valid, dan data tidak ditemukan (bagian 9.1 dan 12.1). | MVP (M1) |
| FR-10 | Critic menyusun feedback terstruktur per temuan: lokasi, penjelasan, bukti, ID aturan dan dasar/tautan dokumentasi bila relevan; Pint memuat nama fixer, penjelasan resmi, dan diff. Pada rancangan v4 temuan wajib diprioritaskan sebelum temuan saran, dengan bagian aturan campuran dibedakan. Batas dan bentuk final mengikuti P-08. | MVP (M1); perubahan prioritas v4 direncanakan |
| FR-11 | Sistem mengirim kode sebelumnya beserta umpan balik ke Qwen untuk revisi, lalu mengulang pemeriksaan. | MVP (M1) |
| FR-12 | Loop berhenti jika memenuhi kriteria profil, revisi ke-3 selesai dan belum lolos, kode revisi identik, atau ERROR. Simpan status dan alasan berhenti (bagian 10). Pada rancangan v4, saran saja tidak menggagalkan LOLOS atau memicu revisi tambahan. | MVP (M1); perubahan v4 direncanakan |
| FR-13 | Sistem menampilkan kode akhir, status (LOLOS / BELUM LOLOS / ERROR), dan ringkasan riwayat di CLI. | MVP (M1) |
| FR-14 | Sistem menyimpan kode awal, kandidat setiap percobaan, kode akhir, respons mentah model, seluruh temuan, hasil test, status pengujian termasuk yang dilewati, waktu, jumlah revisi, dan alasan berhenti. `start` juga menyimpan spesifikasi yang dikonfirmasi, hash, konfigurasi, hasil prasyarat/build/readiness dan kaitan ke arsip loop dalam sesi unik. Kegagalan persiapan dan pembatalan setelah penyimpanan tetap dicatat. Umpan balik yang dipangkas untuk prompt tidak menghapus temuan dari log. Rancangan v4 mencatat jenis wajib/saran, bagian aturan campuran, status pemeriksaan dan temuan terkirim/terpotong secara terpisah. | MVP (M1) |
| FR-15 | Sistem menyediakan perintah evaluasi terpisah untuk menguji **kode awal dan kode akhir** setiap eksekusi pada test acuan yang sama. Setiap versi diuji dari keadaan data awal yang sama. Test acuan dan hasilnya tidak tersedia bagi Qwen, pembuat test internal, atau penyusun umpan balik selama loop. | Evaluasi (M3) |
| FR-16 | Sistem wajib mencatat ID eksekusi, versi/hash prototipe, spesifikasi dan test, identitas/digest model, kuantisasi, prompt aktual, suhu, seed, panjang konteks, batas keluaran, timeout, dan konfigurasi lingkungan. Jika suatu parameter tidak didukung, catat secara eksplisit. | Pencatatan dasar M1; lengkap M3 |
| FR-17 | Perintah pengujian komponen membandingkan prediksi Critic dengan ground truth per contoh kode dan menyimpan TP/FP/TN/FN, precision, recall, serta FPR (12.5). Label independen dikunci sebelum prediksi komponen; label hanya dibaca evaluator, bukan Critic. Analisis per aturan tambahan mencatat N/A, UNDETERMINED, NOT_EVALUATED dan bagian wajib/saran. | Evaluasi (M3) |
| FR-18 | Pelaporan eksperimen menghitung pass rate awal/akhir, uplift, repair rate, regression rate, rata-rata revisi seluruh eksekusi valid, dan status/alasan berhenti. Jumlah ERROR loop serta kegagalan evaluasi dilaporkan terpisah. | Evaluasi (M3) |
| FR-19 | Evaluasi akhir menggunakan manifest kasus, pengulangan, konfigurasi, versi artefak, serta matriks keterlacakan (bagian 12.6); pelaporan mengikuti bagian 12.8. | Evaluasi (M3) |
| FR-20 | Mode eksperimen menjalankan kondisi feedback spesifik dan generik dari kandidat awal yang sama; menyimpan pair_id, kondisi, prompt, biaya aktual dan hasil evaluasi (12.2). Adapter profil Laravel terbaru belum tersedia; P-10 menetapkan B tetap generik, dengan batas klaim seluruh informasi spesifik. | Ablasi (M3) |
| FR-21 | Critic memuat ruleset berversi dan mencatat hash pada manifest run. Profil `laravel-12-v1/v2/v3` dipertahankan; `laravel-12-v4` adalah rancangan baru dengan kebijakan wajib/saran. Perubahan definisi/implementasi diberi identitas versi baru. Fingerprint lama tidak diganti. | Profil Laravel v1.4; v4 direncanakan |
| FR-22 | Critic menjalankan Laravel Pint (versi dikunci, preset `laravel`, tanpa konfigurasi tambahan) dengan `--test` di container terisolasi khusus file controller kandidat. Setiap fixer yang dilanggar menjadi temuan LV-G01. Pada rancangan v4 pelanggaran gaya bersifat saran, tetapi kegagalan alat berjalan tetap `environment_error` sesuai bagian 10. | Profil Laravel v1.4; kebijakan v4 direncanakan |

FR-01–14 membentuk **MVP loop**, belum cukup untuk menyatakan penelitian selesai. FR-15–19 wajib tersedia sebelum evaluasi akhir, tetapi dapat berupa perintah/skrip terpisah tanpa membangun aplikasi pelaporan baru. FR-16 dimulai dengan pencatatan dasar pada MVP agar data formatif tidak kehilangan asal-usul. FR-20 menjadi rencana utama; penghilangan ablasi hanya mengikuti keputusan dan batas klaim pada bagian 12.2. Jadwal dan gerbang penyelesaian ada pada bagian 16.

## 6. Kebutuhan Non-Fungsional

| ID | Kebutuhan |
| --- | --- |
| NFR-01 | **Reprodusibilitas:** pada versi alat, spesifikasi, kode, konfigurasi, dan keadaan awal data yang sama, Critic menghasilkan temuan yang sama. Suhu, seed, dan konfigurasi Qwen dicatat; pengulangan tetap dilakukan karena keluaran model tidak diasumsikan selalu identik. |
| NFR-02 | **Pembatasan eksekusi:** direktori sementara dan subprocess bukan batas isolasi keamanan. Proses kandidat menggunakan profil PHP terbatas, workspace/data yang dipulihkan, timeout eksternal, serta izin akses sesuai bagian 11.1. Docker/VM merupakan pilihan isolasi tambahan; batas perlindungan konfigurasi aktual wajib dinyatakan. |
| NFR-03 | **Batas waktu:** setiap eksekusi test dan pemanggilan Qwen memiliki *timeout* (usulan: 120 detik per test run, 300 detik per panggilan Qwen). |
| NFR-04 | **Ketertelusuran:** semua umpan balik menyertakan bukti (potongan kode, keluaran test) sehingga dapat diverifikasi manual. |
| NFR-05 | **Kesederhanaan:** berjalan di satu laptop/PC tanpa layanan cloud. Kebutuhan perangkat keras mengikuti kemampuan menjalankan model 7B 4-bit. |
| NFR-06 | **Keterbacaan:** keluaran CLI jelas dan ringkas; log lengkap tersedia di berkas. |
| NFR-07 | **Modularitas:** komponen (generator, analisis statis, penguji dinamis, penyusun umpan balik) dipisah agar mudah diuji dan dijelaskan di laporan TA. |
| NFR-08 | **Independensi evaluasi:** test acuan, ground truth, dan hasil evaluasi disimpan di luar masukan loop. Tidak ada aliran balik dari evaluator ke prompt, Critic, atau revisi pada evaluasi akhir. |
| NFR-09 | **Integritas eksperimen:** ikuti kebijakan pelaporan tunggal bagian 12.8 dan pembekuan artefak bagian 12.6. |

## 7. Arsitektur

Komponen sistem:

| Komponen | Peran |
| --- | --- |
| **CLI / Orkestrator** | Titik masuk; membaca spesifikasi, mengatur loop, menyimpan riwayat. |
| **Qwen Client** | Memanggil Ollama (API lokal), membangun prompt generasi dan revisi, mengekstrak kode PHP. |
| **Spec Validator** | Memvalidasi spesifikasi input. |
| **Sandbox Runner** | Menyiapkan salinan proyek Laravel, memasang controller, membuat ulang SQLite, menjalankan test dengan batas waktu. |
| **Static Analyzer** | Memeriksa sintaks, kontrak struktur/signature, dan aturan standar Laravel berbasis token (ruleset berversi). Tidak menilai kode status secara semantik. |
| **Style Checker (Pint)** | Menjalankan Laravel Pint terkunci di container pada file controller kandidat dan mengubah setiap fixer menjadi temuan LV-G01. |
| **Test Generator** | Membuat test internal dari template spesifikasi. |
| **Dynamic Tester** | Menjalankan test dan menguraikan hasil (JUnit XML). |
| **Feedback Builder** | Menggabungkan temuan statis, dinamis dan gaya menjadi feedback berbukti; rancangan v4 memprioritaskan temuan wajib sebelum saran. |
| **Reference Evaluator** | Menguji pasangan kode awal dan akhir pada test acuan identik, di luar loop, lalu menyimpan hasil per test dan metrik per eksekusi. |
| **Component Evaluator** | Menjalankan Critic pada contoh kode, membandingkan hasilnya dengan ground truth per contoh, lalu menghitung metrik deteksi. |
| **Experiment Reporter** | Menggabungkan hasil seluruh pengulangan, menghitung metrik agregat, dan melaporkan ERROR serta penyebut setiap metrik. |

Diagram arsitektur:

```mermaid
flowchart LR
    P([Peneliti]) -->|"spesifikasi JSON/YAML"| O["CLI / Orkestrator"]

    O -->|"spesifikasi"| SV["Spec Validator"]
    O <-->|"prompt generasi/revisi<br/>kode PHP"| Q["Qwen Client"]
    Q <-->|"REST API lokal"| OL[("Ollama<br/>Qwen2.5-7B-Instruct")]

    subgraph CA["Critic Agent (tanpa LLM)"]
        SR["Sandbox Runner"]
        SA["Static Analyzer"]
        SC["Style Checker (Pint)"]
        TG["Test Generator"]
        DT["Dynamic Tester"]
        FB["Feedback Builder"]
        SR -->|"kode terpasang"| SA
        SR -->|"sandbox + SQLite baru"| DT
        TG -->|"test internal"| DT
        SA -->|"temuan statis"| FB
        SR -->|"controller"| SC
        SC -->|"temuan gaya"| FB
        DT -->|"hasil test (JUnit XML)"| FB
    end

    O -->|"kode controller"| SR
    O -->|"spesifikasi"| TG
    FB -->|"umpan balik terstruktur"| O

    subgraph EV["Evaluasi terpisah (di luar loop Qwen dan Critic)"]
        RT[("Test acuan<br/>dibuat peneliti")]
        RE["Reference Evaluator"]
        RT --> RE
    end

    O -.->|"arsip kode awal dan akhir<br/>perintah terpisah (FR-15)"| RE
    RE -.->|"hasil acuan awal dan akhir"| P
```

Orkestrator mengirim kode ke Critic dan menerima umpan balik. Reference Evaluator membaca arsip setelah loop selesai dan tidak mengirim hasil ke Qwen atau Critic. Diagram ini berfokus pada loop dan evaluasi pasangan kode; Component Evaluator serta Experiment Reporter dijalankan terpisah untuk pengujian komponen dan pelaporan penelitian.

## 8. Alur dan Diagram Teks

### 8.1 Definisi percobaan dan revisi

- **Percobaan ke-0** adalah respons generasi awal, sebelum revisi. Jumlah revisinya 0.
- **Revisi** adalah satu respons model yang diterima untuk memperbaiki kandidat berdasarkan umpan balik. Respons revisi ke-1 sampai ke-3 mengisi percobaan ke-1 sampai ke-3. Respons tanpa kode PHP yang dapat diekstrak tetap memakai satu kesempatan revisi; percobaan awal yang tidak valid tidak menambah jumlah revisi.
- Pemeriksaan dilakukan pada kandidat awal dan setiap revisi yang berbeda, sehingga paling banyak ada **4 pemeriksaan kandidat** dan **3 revisi**. Respons tidak valid menghasilkan temuan format; pengujian kode dilewati.
- Retry komunikasi model karena kegagalan layanan bukan revisi tambahan. Jika retry gagal, eksekusi berakhir ERROR.
- Revisi yang menghasilkan kode identik tetap dihitung sebagai revisi yang telah dilakukan. Pemeriksaan ulang boleh dilewati karena kode dan konteks uji sama; riwayat wajib menunjuk hasil pemeriksaan kandidat sebelumnya, bukan mencatat test baru seolah dijalankan.
- Kode awal berasal dari percobaan ke-0; kode akhir berasal dari percobaan terakhir. Keduanya tidak diganti dengan kandidat terbaik. Jika respons pada posisi tersebut tidak menghasilkan kode yang dapat diekstrak, tandai artefaknya tidak tersedia dan simpan respons mentah; perlakuan evaluasinya mengikuti bagian 12.3.

### 8.2 Langkah proses

1. Pengguna menjawab pertanyaan `start` atau memberikan berkas spesifikasi JSON. Sistem memvalidasi spesifikasi dan menyimpan konfigurasi eksekusi. Alur interaktif menampilkan ringkasan untuk dikonfirmasi, menyimpan spesifikasi, menyiapkan image Docker dan memeriksa readiness sebelum generasi awal.
2. Qwen menghasilkan kandidat awal. Sistem menyimpan respons mentah dan hasil ekstraksi sebagai percobaan ke-0.
3. Jika ekstraksi gagal, simpan temuan format dan lewati pemeriksaan kode. Jika berhasil, jalankan pemeriksaan sintaks dan struktur. Profil historis mempertahankan prasyaratnya. Pada rancangan v4, jalankan aturan token, test internal di SQLite baru dan Pint sejauh prasyarat teknis memungkinkan; temuan saran tidak menjadi alasan tunggal untuk melewati test dinamis. Catat pemeriksaan yang dilewati beserta alasannya.
4. Tentukan status berdasarkan profil dan bagian 10. Pada rancangan v4, aturan wajib yang applicable dan seluruh test internal harus lulus; saran tetap dilaporkan. Jika kriteria terpenuhi, berhenti LOLOS. Jika belum terpenuhi dan revisi ke-3 sudah diperiksa, berhenti BELUM LOLOS.
5. Jika belum lolos dan kesempatan revisi masih tersedia, susun feedback berbukti; pada rancangan v4, prioritaskan temuan wajib (termasuk kegagalan test perilaku) sebelum saran. Kirim kandidat/respons sebelumnya dan feedback kepada Qwen, simpan respons revisi dan tambahkan penghitung revisi. Pada kondisi B eksperimen, kirim pesan generik sesuai 12.2.
6. Jika kode revisi berhasil diekstrak dan identik dengan kode pada percobaan sebelumnya yang belum lolos, berhenti BELUM LOLOS dengan alasan `identical_code`. Jika berbeda atau ekstraksi gagal, kembali ke langkah 3.
7. ERROR sistem pada tahap mana pun menghentikan loop dan mencatat penyebab. Sistem menampilkan status, alasan berhenti, jumlah revisi, artefak yang tersedia, dan riwayat.
8. Setelah loop selesai, perintah evaluasi independen menguji kode awal dan akhir. Hasilnya tidak memicu revisi lanjutan.

### 8.2.1 Input interaktif melalui `start`

Pengguna menjalankan `python -m critic_agent start` tanpa menyiapkan JSON terlebih dahulu. CLI menanyakan resource/tabel, model, controller, dan field. Kontrak historis v1 menerima string/integer dengan aturan required serta batas/unique sesuai validator lama. Pada source main `f9a32b5`, jalur spesifikasi bertipe tambahan dipisahkan melalui `typed_spec.py` dan `typed_resources.py`, mencakup decimal, boolean, date, email, enum dan nullable sesuai batas implementasi. Dukungan tipe baru bukan bukti bahwa seluruh test acuan, readiness atau aturan v4 telah tervalidasi. Kelima operasi CRUD dan status HTTP mengikuti kontrak yang dipilih; ID dan timestamp disiapkan scaffold.

Nama, tipe, field duplikat/dicadangkan dan domain fixture diperiksa sesuai validator jalur yang digunakan. Pada kontrak historis, panjang string yang dideklarasikan dibatasi 0–256 dengan nilai valid nonkosong, dan integer unique berbatas dua sisi membutuhkan sekurangnya lima nilai untuk fixture. Input invalid ditanyakan ulang. Ringkasan menampilkan JSON serta model/suhu/seed/batas revisi sebelum konfirmasi. Penolakan konfirmasi, EOF atau Ctrl+C menghasilkan CANCELLED. Pembatalan sebelum konfirmasi tidak membuat sesi.

Setelah konfirmasi, sistem membuat folder unik `runs/..._interactive_UUID/` dengan `spec.json` dan `session.json`, memeriksa prasyarat, memakai image dasar internal yang tersedia atau membangunnya dengan tag sesi baru, lalu membangun harness resource dengan tag UUID. Build pertama dapat memerlukan jaringan. Kegagalan prasyarat/build/readiness menghasilkan ERROR beserta arsip penyebab sebelum model dipanggil. Sistem tidak memasang perangkat lunak sistem atau mengubah konfigurasi keamanan global. Kandidat diuji dalam Docker dengan profil yang berlaku.

Loop memakai spesifikasi yang dikonfirmasi dan image ID hasil readiness. Arsip lengkap ada pada subfolder `runs/` sesi, dan ringkasan akhir memuat lokasi kode akhir serta hasil setiap percobaan. Image baru dipertahankan agar hasil dapat diaudit. JSON tersimpan dapat dipakai ulang melalui command berbasis file. `start` memakai harness generik, termasuk untuk nama resource products; hasilnya merujuk fingerprint harness generik tersebut. Pengujian acuan memerlukan paket independen yang sesuai kontrak dan tetap dijalankan terpisah.

Kriteria penerimaan input interaktif mencakup input valid, input invalid yang ditanyakan ulang, konfirmasi/batal, EOF/Ctrl+C, kegagalan persiapan yang menghentikan alur sebelum pemanggilan model, penyimpanan spesifikasi/hasil tahap, dan penerusan status LOLOS/BELUM LOLOS/ERROR dari loop. Pembatalan saat loop berlangsung mempertahankan lokasi arsip dan menghasilkan sesi CANCELLED; arsip loop yang terinterupsi dicatat ERROR dengan alasan user_cancelled agar pengujian parsial dapat dikecualikan dari hasil valid.

### 8.3 Diagram alur

Diagram berikut mempertahankan alur PRD sebelumnya dengan cabang yang dilengkapi. Diagram ini menjadi acuan pengganti **Gambar 2 Alur Sistem** pada proposal.

```text
[Mulai] -> [Input dan validasi spesifikasi]
                       | tidak valid -> [ERROR]
                       v valid
              [Qwen: generasi awal, revisi = 0]
                       |
                       v
         +--> [Simpan respons dan ekstrak kode]
         |             |
         |       kode tersedia? --tidak--> [Temuan format; test dilewati] --+
         |             | ya                                             |
         |             v                                                |
         |   [Revisi dengan kode identik?] --ya--> [BELUM LOLOS]          |
         |             | tidak                    identical_code         |
         |             v                                                |
         |   [Pasang kode; analisis statis]                              |
         |             |                                                |
         |       sintaks valid? --tidak--> [Test dinamis dilewati] ------+
         |             | ya                                             |
         |             v                                                |
         |   [Aturan token, Pint, test internal; sesuai prasyarat] ----------------------+
         |                                                              |
         |                                                              v
         |                          [Simpan hasil; kriteria profil terpenuhi?]
         |                                      | ya -> [LOLOS]
         |                                      v tidak
         |                              [Jumlah revisi sudah 3?]
         |                                      | ya -> [BELUM LOLOS]
         |                                      |        max_revisions
         |                                      v tidak
         |                              [Susun umpan balik]
         |                                      |
         +------------------- [Qwen: revisi; jumlah revisi + 1]

ERROR sistem pada setiap tahap -> [ERROR; simpan penyebab dan artefak tersedia]
Semua status akhir -> [Tampilkan hasil dan riwayat] -> [Selesai loop]

Perintah terpisah setelah loop:
[Arsip kode awal dan akhir] -> [Test acuan independen] -> [Laporan evaluasi]
```

Pemeriksaan kode identik hanya berlaku pada revisi dengan kode yang berhasil diekstrak pada kedua percobaan berurutan. Kondisi dan prioritas status dijelaskan pada bagian 10. Pada ablasi, loop ini dijalankan per kondisi; hanya isi umpan balik yang dibedakan sesuai bagian 12.2.

## 9. Format Input, Umpan Balik, dan Output

### 9.1 Spesifikasi input (contoh, JSON)

```json
{
  "spec_id": "products_basic",
  "spec_version": "1.0",
  "resource": "products",
  "model": "Product",
  "controller": "ProductController",
  "fields": [
    {"name": "name",  "type": "string",  "rules": ["required", "string", "max:100"]},
    {"name": "price", "type": "integer", "rules": ["required", "integer", "min:0"]},
    {"name": "sku",   "type": "string",  "rules": ["required", "string", "unique:products,sku"]}
  ],
  "operations": {
    "index":   {"success_status": 200},
    "store":   {"success_status": 201, "validation_error_status": 422},
    "show":    {"success_status": 200, "not_found_status": 404},
    "update":  {"success_status": 200, "validation_error_status": 422, "not_found_status": 404},
    "destroy": {"success_status": 204, "not_found_status": 404}
  }
}
```

Nama method, route, model, dan migration disiapkan peneliti. Spesifikasi menjadi acuan perilaku bagi prompt dan test internal. Test acuan ditulis secara independen berdasarkan kontrak yang sama, tanpa menyalin hasil generasi test internal.

**Kontrak perilaku dasar untuk skema spesifikasi v1 (historis):**

| Operasi | Respons dan keadaan data yang diperiksa |
| --- | --- |
| `index` | GET koleksi mengembalikan status yang ditetapkan dan objek JSON dengan `data` berupa array record; record yang disiapkan tampil dengan nilai sesuai. Urutan bebas bila tidak ditetapkan. Tidak mengubah database. |
| `store` | POST valid mengembalikan status yang ditetapkan dan `data` berupa record dengan ID serta field sesuai masukan; tepat satu record baru tersimpan, record lain tidak berubah. Input tidak valid ditolak tanpa menambah/mengubah data. |
| `show` | GET berdasarkan ID mengembalikan record target dalam `data`; ID tidak ditemukan menghasilkan status yang ditetapkan. Tidak mengubah database. |
| `update` | PUT valid mengembalikan record target yang telah diperbarui dalam `data`; hanya record target berubah. Pada versi dasar, semua field `required` wajib dikirim. Nilai unik milik record target sendiri boleh dipertahankan, tetapi tidak boleh menduplikasi record lain. Input tidak valid atau ID tidak ditemukan tidak mengubah data. |
| `destroy` | DELETE valid menghapus record target, menghasilkan 204 dengan body kosong, dan tidak mengubah record lain. ID tidak ditemukan menghasilkan status yang ditetapkan tanpa mengubah data. |

Respons validasi 422 memuat objek `errors` dengan nama field yang bermasalah; teks pesan tidak harus sama persis. Respons 404 berbentuk objek JSON; teks pesan tidak diuji kecuali diwajibkan spesifikasi. Pemeriksaan field sukses mencakup ID dan field yang ditetapkan; field tambahan seperti timestamp tidak menyebabkan gagal kecuali kontrak kasus melarangnya. Untuk `update`, uji ID tidak ditemukan memakai payload valid agar tidak ambigu dengan kegagalan validasi.

Kontrak dasar ini adalah keputusan implementasi PRD, dimasukkan ke prompt dan dokumentasi skema. Variasi format respons, metode update, atau aturan lain wajib dinyatakan eksplisit sebelum pembekuan. Spec Validator menolak aturan yang tidak didukung skema atau test acuan. Aturan yang sah tetapi belum dicakup test internal diberi label `reference_only` dalam matriks cakupan, bukan dianggap telah diperiksa. Setiap kasus memiliki ID aturan yang dipetakan pada bagian 12.6.

Pada jalur spesifikasi bertipe tambahan, kontrak nilai null, field wajib, tipe, batas, fixture, dan perilaku POST/PUT harus dinyatakan sesuai skema dan suite yang digunakan. Optional (boleh tidak dikirim) tidak sama dengan nullable (boleh bernilai null). Dukungan tipe baru tidak otomatis memperluas cakupan evaluasi historis. Applicability LV-V05 mengikuti definisi yang disahkan pada rubrik v4 dan bagian 12.9; gunakan kontrak nilai null yang terikat pada kasus.

### 9.1.1 Kontrak integrasi Laravel

Paket dasar menggunakan **ID skalar tanpa route model binding** untuk membuat tanggung jawab pencarian record dan 404 eksplisit. Nama model berbeda per resource, tetapi struktur kontrak berikut sama dan dimasukkan ke prompt. Semua method bersifat `public`, namespace `App\Http\Controllers`, dan class mengikuti nama controller dalam spesifikasi.

| Method | Parameter dalam urutan yang ditetapkan | Route contoh |
| --- | --- | --- |
| `index` | Tanpa parameter | GET `/api/products` |
| `store` | `Illuminate\Http\Request $request` | POST `/api/products` |
| `show` | `string $id` | GET `/api/products/{id}` |
| `update` | `Illuminate\Http\Request $request, string $id` | PUT `/api/products/{id}` |
| `destroy` | `string $id` | DELETE `/api/products/{id}` |

Pada v1.4, signature acuan mengikuti `controller.api.stub` Laravel 12.70.2 (`make:controller --api`): `$id` bertipe `string`, parameter tidak opsional, dan tidak ada parameter tambahan. Return type bebas dalam penilaian LV-S07 untuk rancangan v4 (K-7); ketidakcocokan return type yang menimbulkan kegagalan runtime tetap dapat terdeteksi melalui pengujian fungsional. Import alias `Request` yang merujuk class yang sama diterima. Kontrak v1.3 (`$id` tanpa tipe) tetap berlaku untuk `spec-v1` dan final-v1/v2. Route tidak memasang model binding eksplisit/implisit; middleware, exception handling, constraint route dan versi framework dibekukan. Controller bertanggung jawab mencari record, misalnya `findOrFail`, atau mengembalikan 404 eksplisit. ID tidak ditemukan pada test adalah ID numerik valid yang belum tersimpan sehingga 404 bukan akibat penolakan pola route. Ketentuan return type v4 tidak mengubah fingerprint, hasil atau kontrak historis.
Pada profil laravel-12-v4, kesesuaian daftar
parameter terhadap stub Laravel merupakan aturan
saran LV-S07. Kegagalan integrasi route atau
pemanggilan controller tetap dinilai melalui
aturan wajib yang relevan dan pengujian perilaku.

Ketentuan ini tidak mengubah kontrak maupun hasil
evaluasi profil historis.

Pilihan ini disengaja: Laravel dapat menghasilkan 404 sebelum badan method pada implicit model binding. Bila binding hendak diteliti, buat varian kontrak tersendiri dan jangan campur hasilnya dengan paket dasar. Lihat [dokumentasi route model binding Laravel](https://laravel.com/docs/12.x/routing#route-model-binding).

Semua test internal dan acuan mengirim **`Accept: application/json`**; POST/PUT mengirim JSON dengan **`Content-Type: application/json`**. Gunakan helper JSON atau header eksplisit secara konsisten dan jangan otomatis mengikuti redirect. Laravel mengembalikan kesalahan validasi 422 dalam format JSON saat request mengharapkan JSON. Lihat [format error validasi Laravel](https://laravel.com/docs/12.x/validation#validation-error-response-format).

Untuk profil historis v3, controller kesiapan harness memenuhi seluruh aturan LV-* dan Pint; `readiness-v3` (`critic_agent/readiness_v3.py`) terverifikasi 6 Desember 2026 untuk products 21/21, books 27/27, inventory_items 46/46. Readiness ini **bukan** standar acuan kepatuhan dan bukan bukti kesiapan profil v4 atau spesifikasi bertipe tambahan. Sebelum kandidat diuji, verifikasi route menuju class/file yang tepat, seluruh operasi normal, JSON 404/422 dan pemulihan fixture dengan controller kesiapan sesuai kontrak. Bila gagal, catat ERROR lingkungan dan perbaiki harness; jangan menilai Qwen. Pada rancangan v4, verifikasi kesiapan harus sesuai aturan wajib dan test perilaku profil, sementara saran tetap dicatat. Detail readiness v4 memerlukan implementasi dan validasi sebelum evaluasi final. Versi Laravel final dikunci pada M1; tautan dokumentasi 12.x menjelaskan mekanisme, bukan menentukan versi eksperimen secara otomatis.

### 9.2 Umpan balik Critic ke Qwen (contoh, JSON)

```json
{
  "iteration": 1,
  "status": "FAIL",
  "findings": [
    {
      "id": "F-01",
      "source": "dynamic",
      "location": {"method": "store"},
      "explanation": "store seharusnya mengembalikan status 201, tetapi mengembalikan 200.",
      "evidence": "POST /api/products dengan data valid -> expected 201, actual 200"
    },
    {
      "id": "F-02",
      "source": "dynamic",
      "location": {"method": "store"},
      "explanation": "Request tanpa field 'name' seharusnya ditolak dengan status 422, tetapi diterima dengan status 201.",
      "evidence": "POST /api/products tanpa 'name' -> expected 422, actual 201"
    }
  ]
}
```

Field `iteration` menunjuk nomor percobaan yang diperiksa, yaitu 0–3. `source` bernilai `static`, `dynamic`, atau `format` untuk respons tanpa kode PHP yang dapat diekstrak.

Aturan `location`: sertakan `line` untuk temuan statis jika alat menyediakan lokasi yang dapat dibuktikan. Untuk class/method yang tidak ada, jangan membuat nomor baris fiktif: sebut `class`/`method` yang diharapkan dan alasan lokasi baris tidak tersedia. Untuk temuan dinamis, `line` opsional; sebut method dan buktikan dengan respons API atau keadaan data. Untuk temuan format, gunakan lokasi pada respons model. Bukti harus membedakan pengujian yang dijalankan, dilewati, atau hasilnya dirujuk dari percobaan identik sebelumnya.

Pada profil historis Laravel, urutan temuan adalah struktur, test dinamis gagal, aturan LV-* token, lalu Pint. Feedback memuat `total_findings`. **Rancangan v4 (K-5):** temuan wajib dan kegagalan test perilaku diprioritaskan sebelum temuan saran; saran dapat dikirim ketika revisi masih diperlukan, menurut anggaran yang ditetapkan. Pemisahan wajib/saran tidak sama dengan urutan atribusi cacat K-1. **Batas dan bentuk feedback belum diputuskan (P-08):** T5 mencatat 41/108 temuan T1 terkirim dengan batas 5, sedangkan 14/14 temuan dinamis terkirim. Batas historis 5 tetap dicatat, bukan diasumsikan menjadi batas final v4. Hanya temuan berbukti dikirim; isi test acuan tidak disertakan, dan isi test internal tidak disalin utuh. Catat seluruh temuan, temuan yang dikirim, dan yang terpotong secara terpisah.

### 9.3 Output akhir CLI (contoh)

```
=== HASIL CRITIC AGENT ===
Resource : products
Status   : LOLOS
Alasan   : all_checks_passed
Revisi   : 2 dari maks. 3

--- Kode akhir: ProductController.php ---
<kode>

--- Riwayat ---
Iterasi 0 : 7/12 test lolos, 2 temuan statis
Iterasi 1 : 11/12 test lolos, 1 temuan
Iterasi 2 : 12/12 test lolos, 0 temuan -> LOLOS

Log lengkap: runs/2026-11-02_products_001/
```

Berkas keluaran per eksekusi:

- `initial_controller.php` dan `final_controller.php`, jika kode pada posisi awal/akhir tersedia.
- `attempts/`: respons mentah, kode hasil ekstraksi, hasil analisis statis, hasil test internal, dan umpan balik setiap percobaan.
- `history.json`: nomor percobaan, seluruh temuan, status test (`passed`, `failed`, `skipped`, atau `reused`), referensi hasil yang digunakan ulang, durasi, jumlah revisi, status akhir, serta `stop_reason`.
- `run_manifest.json`: konfigurasi FR-16, versi kontrak, template/suite, proyek dasar, seed awal/revisi, `pair_id`, `condition`, profil PHP/izin proses, serta hasil pemeriksaan kesiapan. Hash kode awal identik pada dua kondisi dipastikan sebelum loop.
- `run.log`: kejadian dan penyebab ERROR yang dapat ditelusuri.

Perintah evaluasi terpisah menulis `reference_results.json` berisi hasil per test pada kode awal/akhir, pass rate, uplift, status evaluasi, dan alasan kegagalan. Evaluator memakai suite serta fixture identik untuk kedua versi. Jika kode awal dan akhir identik, kedua posisi tetap dilaporkan sebagai pasangan dengan identitas artefak yang jelas. Hasil acuan tidak digabung ke berkas umpan balik untuk Qwen.

Laporan agregat dan komponen mengikuti bagian 12.8. Setiap proporsi disertai pembilang/penyebut mentah, kondisi, dan jumlah spesifikasi yang menyumbang data.

## 10. Stopping Criteria dan Penanganan Error

### 10.1 Status akhir

| Status | Kondisi |
| --- | --- |
| **LOLOS** | Untuk profil spec-v1 dan laravel-12-v1/v2/v3, gunakan definisi historis masing-masing. Untuk rancangan laravel-12-v4, seluruh aturan wajib yang applicable dan seluruh test internal harus lulus. Temuan saran tetap dicatat, tetapi tidak menggagalkan kelulusan. LOLOS merupakan putusan internal profil, bukan jaminan kelulusan evaluator acuan. |
| **BELUM LOLOS** | Kandidat belum memenuhi kriteria kelulusan profil yang digunakan setelah revisi ke-3, menghasilkan kode identik sebelum batas tercapai, atau tetap gagal menghasilkan format kode yang valid setelah kesempatan revisi habis. Kandidat terakhir tetap menjadi keluaran akhir. |
| **ERROR** | Proses tidak dapat diverifikasi karena masalah sistem (bukan kesalahan kode Qwen). Pint gagal berjalan atau keluarannya tidak terbaca termasuk `environment_error`. |

**Pemetaan status aturan rancangan v4 (K-5; rubrik telah disahkan dan dibekukan):**

| Status | Aturan atau bagian aturan |
| --- | --- |
| Wajib | LV-S01, LV-S02, LV-S03, LV-S05 (public), LV-V01 (inti: validasi efektif sebelum simpan), LV-V02, LV-V03, LV-V05 (bila applicable menurut kontrak nullable), LV-R02, LV-R03, seluruh test perilaku internal sesuai spesifikasi. |
| Saran | LV-S04, LV-S05 (non-static), LV-S06, LV-S07, LV-V01 (cara validasi), LV-V04, LV-I01, LV-I02, LV-E01, LV-E02, LV-E03, LV-R01, LV-G01 (Pint), LV-G05. |

Inventaris tetap 22 ID aturan; LV-S05 dan LV-V01 masing-masing memiliki bagian wajib dan saran, bukan ID tambahan. Method wajib yang hilang tetap dapat menyebabkan kegagalan test perilaku meskipun LV-S04 berstatus saran. Dasar aturan (E/C/P/K atau prasyarat runtime) dicatat terpisah dari status wajib/saran. Pemetaan ini adalah kebutuhan rancangan v4, bukan perilaku yang sudah diimplementasikan.

### 10.2 Kriteria berhenti

| Kondisi | Status | `stop_reason` |
| --- | --- | --- |
| Seluruh kriteria kelulusan profil yang digunakan telah terpenuhi sesuai bagian 10.1 | LOLOS | `all_checks_passed` |
| Pemeriksaan percobaan ke-3 selesai atau responsnya tidak valid, dan belum lolos | BELUM LOLOS | `max_revisions` |
| Kode revisi identik dengan kode pada percobaan tepat sebelumnya yang belum lolos | BELUM LOLOS | `identical_code` |
| Input tidak valid atau kendala sistem menghentikan proses | ERROR | `invalid_spec`, `model_error`, atau `environment_error`, dengan rincian penyebab |

Pada rancangan laravel-12-v4, temuan saran tidak
memicu revisi tambahan apabila seluruh aturan
wajib dan test internal telah lulus.

Pemeriksaan wajib yang diperlukan tetapi tidak
dapat diselesaikan tidak dianggap lulus.
Kegagalan lingkungan tetap diproses sesuai
kebijakan ERROR.

Laravel Pint tetap dijalankan dan dilaporkan.
Status Pint sebagai saran tidak menghilangkan
kewajiban mencatat kegagalan eksekusi alat.

Kode identik ditentukan melalui kesamaan persis byte kode PHP hasil ekstraksi, setelah penghapusan pembungkus Markdown oleh ekstraktor yang sama. Simpan hash SHA-256 dan nomor percobaan pembanding; jangan menghapus komentar, merapikan kode, atau menganggap dua implementasi yang berbeda sebagai identik secara semantik.

Pemeriksaan identik dilakukan segera setelah ekstraksi respons revisi. Jika revisi ke-3 identik, alasan utama tetap `identical_code`; jumlah revisi tetap 3. Untuk kandidat berbeda, LOLOS diperiksa sebelum batas revisi, sehingga kandidat ke-3 yang lulus tetap berstatus LOLOS. Respons tidak valid tidak dibandingkan sebagai kode identik. Penghentian karena kode identik tidak menjamin bahwa revisi berikutnya mustahil memperbaiki kode; aturan ini merupakan kebijakan penghentian eksperimen yang dilaporkan sebagai keterbatasan.

### 10.3 Penanganan kesalahan

| Situasi | Perlakuan |
| --- | --- |
| Spesifikasi tidak valid | ERROR, tampilkan field yang bermasalah; Qwen tidak dipanggil. |
| Ollama/model tidak tersedia atau timeout | Coba ulang 1 kali; jika gagal, ERROR. |
| Respons Qwen tidak berisi kode PHP yang dapat diekstrak | Dihitung sebagai temuan ("format keluaran tidak valid") dan diminta ulang pada iterasi berikutnya; bukan ERROR. |
| Kode PHP berisi *syntax error* | Bukan ERROR sistem; menjadi temuan statis dan umpan balik. Pengujian dinamis dilewati pada iterasi itu. |
| Sandbox gagal dibuat, migrasi proyek dasar gagal, atau PHP/Composer tidak ditemukan | ERROR (masalah lingkungan peneliti). |
| Test melebihi timeout (mis. kode berulang tak terbatas) | Run pengujian tidak dapat dinyatakan lolos; simpan bukti timeout, test yang selesai dan yang tidak selesai. Hasilkan umpan balik untuk revisi selama anggaran tersedia. |
| Evaluator acuan gagal karena lingkungan/alat | Catat sebagai `evaluation_error`, terpisah dari status loop. Jangan mengubahnya menjadi kegagalan fungsional kode. Laporkan pasangan yang tidak dapat dinilai dan alasan pengecualiannya dari metrik berpasangan. |

## 11. Rekomendasi Tools

| Kebutuhan | Rekomendasi | Catatan |
| --- | --- | --- |
| Bahasa Critic dan CLI | Python 3.11+, `argparse` atau `typer` | `typer` lebih ringkas. |
| Menjalankan model | Ollama + `qwen2.5:7b-instruct` (4-bit, mis. q4\_K\_M) | Panggil lewat REST API lokal atau library `ollama`. |
| Proyek Laravel dasar | Laravel versi stabil yang dikunci, PHP yang memenuhi `composer.lock`/platform check, Composer | Pada verifikasi integrasi T2, dependency aktual memerlukan PHP >= 8.3; PHP 8.3.37 digunakan pada host. Versi eksperimen final tetap harus dikunci. |
| Database uji | SQLite (berkas atau `:memory:`) | Dibuat ulang tiap pengujian dengan `migrate:fresh`. |
| Pengujian dinamis | Pest atau PHPUnit (Laravel Feature Test) | Keluaran JUnit XML (`--log-junit`) diurai dengan Python. |
| Analisis statis | `php -l` dan tokenizer PHP (`token_get_all`, hanya tokenisasi) | Sintaks, struktur, signature bagian 9.1.1, dan aturan LV-* berbasis token; bukan pembuktian semantik. |
| Gaya kode | Laravel Pint 1.32.3 (preset `laravel`, `composer.lock` terkunci) dalam image Docker sendiri | Hanya file controller kandidat yang di-mount read-only; tanpa jaringan. |
| Pembuatan test dari template | Jinja2 | Template per operasi: sukses, validasi gagal, tidak ditemukan. |
| Sandbox | Subprocess dengan profil PHP khusus, timeout eksternal, workspace terkendali, dan izin proses terbatas | Bukan isolasi penuh; rincian dan opsi Docker/VM pada bagian 11.1. |
| Penyimpanan riwayat | Berkas JSON + log teks | Cukup untuk lingkup prototipe. |

### 11.1 Pembatasan proses dan dependensi

**Batas perlindungan.** Istilah sandbox pada prototipe berarti lingkungan uji terkendali dengan pembatasan tambahan. `open_basedir` membatasi akses path PHP tetapi bukan pengamanan menyeluruh; `disable_functions` juga bukan batas keamanan lengkap. Path symlink diselesaikan ke targetnya, sehingga target dependensi harus diperhitungkan dalam daftar path yang diizinkan. Dasar batasan ini: [direktif inti PHP](https://www.php.net/manual/en/ini.core.php). Tidak ada klaim bahwa konfigurasi ini setara container/VM atau mencegah semua akses jaringan.

**Profil eksekusi yang direncanakan:**

1. Orkestrator Python menjalankan kandidat dengan `php.ini` khusus melalui `php -c ...`, bukan konfigurasi PHP pengguna. Catat file konfigurasi yang benar-benar dimuat serta nilainya. Jalankan PHPUnit langsung melalui PHP; jangan mengandalkan pembungkus yang membutuhkan subprocess PHP tambahan.
2. Gunakan `open_basedir` dengan path absolut workspace aktif dan target dependensi yang diperlukan. Arahkan file temporer, SQLite, log, cache, dan storage ke area per run; jangan mengizinkan seluruh Downloads atau direktori pengguna. Pada Windows, gunakan pemisah path yang sesuai PHP Windows. Nilai final diuji pada M1 dan dibekukan.
3. Kandidat daftar fungsi yang dinonaktifkan: `exec`, `system`, `shell_exec`, `passthru`, `popen`, `proc_open`. Validasi kompatibilitas dengan runner yang dipilih sebelum pembekuan; perubahan tidak dilakukan khusus untuk kandidat tertentu. Composer, penyiapan dependensi, dan pekerjaan administrasi berjalan pada tahap tepercaya terpisah, bukan dari kode kandidat.
4. Orkestrator menerapkan timeout eksternal dan batas memori PHP. Jangan menyalurkan token/kredensial host ke proses kandidat. Gunakan identitas proses dengan hak minimum dan ACL yang membatasi penulisan; profil PHP tidak menggantikan izin sistem operasi.
5. Jaringan kandidat tidak dianggap terblokir oleh dua direktif tersebut. Bila penelitian memerlukan batas tanpa jaringan yang dapat ditegakkan, gunakan pembatasan jaringan sistem operasi atau profil Docker/VM yang diverifikasi; akses Ollama berada pada orkestrator, bukan proses controller.
6. Sebelum eksperimen, verifikasi controller acuan, upaya baca/tulis ke file uji di luar area, upaya memanggil fungsi yang dinonaktifkan, dan pemulihan fixture. Catat keterbatasan serta kegagalan konfigurasi sebagai hasil pemeriksaan kesiapan. Ini pemeriksaan konfigurasi harness, bukan penelitian keamanan kode yang memperluas ruang lingkup TA.

**Pengelolaan `vendor/`:** instal dependensi yang dikunci sekali, ukur waktu penyiapan pada M1, dan jalankan eksperimen secara serial sebagai default. Buat workspace bersih per run; pertahankan dependensi selama revisi dalam run, sambil memulihkan controller, database, storage, cache, dan file lain yang dapat berubah. Verifikasi manifest file agar perubahan kandidat tidak terbawa ke percobaan berikutnya.

Symlink/junction ke dependensi bersama adalah **optimasi bersyarat**, bukan prasyarat MVP. Target bersama harus tidak dapat ditulis oleh proses kandidat melalui ACL; `open_basedir` sendiri tidak membuatnya read-only. Jangan membagikan SQLite, cache, storage, atau kode kandidat. Composer membangkitkan peta autoload untuk namespace/class; implementasi berbagi dependensi harus memastikan pemetaan `App\` dan `Tests\` menunjuk workspace aktif, bukan proyek sumber. Lihat [autoload Composer](https://getcomposer.org/doc/04-schema.md#autoload). Jalankan dua controller dengan keluaran berbeda pada dua workspace untuk memastikan file yang dimuat benar sebelum mengaktifkan optimasi. Jangan menulis ulang metadata autoload global saat run berlangsung.

Jika jalur bersama, ACL, atau autoload belum lolos pemeriksaan, gunakan salinan dependensi per run dari cache tepercaya. Salinan ini dapat dipakai ulang selama revisi dalam run; jangan mengklaim junction mempercepat eksekusi sebelum diukur. Cleanup hanya menghapus workspace/link yang diverifikasi, tidak mengikuti link untuk menghapus target dependensi bersama.

## 12. Rencana Pengujian dan Kriteria Keberhasilan

Evaluasi mengikuti proposal: penelitian menggunakan Design Science Research (DSR). Pengujian formatif dilakukan selama pengembangan; pengujian sumatif dilakukan setelah prototipe dibekukan. Keduanya berlangsung dalam lingkungan terkontrol (artifisial), sesuai rancangan evaluasi FEDS yang dirujuk proposal. PRD mengoperasionalkan evaluasi tersebut melalui pengujian komponen dan evaluasi pasangan kode awal/akhir.

### 12.1 Dua jenis test

| Aspek | Test internal | Test acuan |
| --- | --- | --- |
| Pembuat | Critic, otomatis dari template spesifikasi | Peneliti, disusun dan ditinjau secara independen |
| Cakupan | Kasus sukses, field wajib, kode status, struktur/isi respons dasar, perubahan data target dan record lain, serta data tidak ditemukan | Seluruh aturan kontrak kasus, termasuk nilai batas, tipe data, keunikan, respons, kasus tepi, dan urutan operasi |
| Penggunaan | Di dalam loop untuk pemeriksaan dan umpan balik | Setelah loop, untuk membandingkan kode awal dan akhir |
| Akses Qwen | Hanya temuan ringkas; bukan isi test | Tidak ada |
| Akses Critic saat loop | Menghasilkan dan menjalankan test internal | Tidak ada akses ke test maupun hasil acuan |

Test internal tidak boleh hanya menilai HTTP status. Operasi sukses, input wajib yang hilang, dan ID tidak ditemukan diuji sesuai kontrak, termasuk perubahan database. Fixture memuat record target dan pembanding; pembacaan serta permintaan yang ditolak tidak boleh merusak data. Setiap test memulihkan fixture, kecuali satu skenario yang memang menguji urutan operasi.

**Batas cakupan dasar:** test internal mencakup field wajib dan perilaku CRUD dasar; pengujian khusus keunikan, nilai batas `min/max`, tipe input yang salah, dan urutan kompleks disediakan pada test acuan, bukan diasumsikan otomatis ada di test internal. Matriks `rule_id → internal_test_ids / reference_test_ids` menyatakan cakupan final sebelum pembekuan. Semua aturan kontrak tetap dimasukkan ke prompt, tetapi aturan `reference_only` tidak menghasilkan umpan balik terarah bila tidak memicu kegagalan internal lain.

Keterbatasan itu mengurangi kemampuan Critic mendeteksi dan mengarahkan perbaikan, serta memungkinkan LOLOS palsu terhadap kontrak penuh. Ini **bukan batas matematis uplift**: perubahan kode dapat memperbaiki atau merusak aturan yang tidak diuji secara tidak langsung. Laporkan hasil acuan terpisah menurut aturan yang dicakup internal dan `reference_only`; jangan mengklaim recall menyeluruh berdasarkan kasus yang sengaja cocok dengan template.

Test acuan dapat mengungkap kode yang LOLOS pemeriksaan internal tetapi belum sesuai kontrak. Status loop dan hasil test acuan selalu dilaporkan terpisah.

### 12.2 Rancangan eksperimen dan pembanding

**Rencana utama:** 5–8 spesifikasi × 3–5 pengulangan kandidat awal, dengan dua kondisi per kandidat. Jumlah akhir serta konfigurasi diputuskan pada uji pendahuluan (12.7) dan dibekukan. Foreign key tidak termasuk paket dasar. Setiap `pair_id` menghubungkan satu spesifikasi, satu indeks pengulangan, dan satu kandidat awal yang disalin byte-identik ke kedua kondisi.

| Kondisi | Informasi revisi yang diterima Qwen |
| --- | --- |
| A — Spesifik | Spesifikasi/kontrak, kode atau respons sebelumnya, dan temuan berbukti dari Critic. Batas historis sekitar 5; bentuk dan batas untuk v4 mengikuti P-08 yang belum dibekukan. |
| B — Generik | Spesifikasi/kontrak dan kode atau respons sebelumnya yang sama jenisnya; hanya pesan tetap: “Keluaran ini belum lolos pemeriksaan. Periksa dan perbaiki agar sesuai spesifikasi. Kembalikan satu berkas controller PHP.” Tanpa lokasi, alasan, jumlah temuan, status HTTP aktual, atau hasil test. |

Pada setiap cabang, jalankan Critic internal yang sama untuk menentukan lulus/gagal dan berhenti. Kondisi B menyembunyikan isi temuannya dari Qwen; keputusan belum lolos tetap merupakan sinyal generik. Karena itu, perbandingan menguji **nilai tambahan informasi umpan balik**, bukan Critic versus tanpa pemeriksaan sama sekali.

**Catatan profil Laravel (v1.4; P-10):** tim memilih (a), yaitu B tetap generik. B tidak menerima rubrik umum tambahan atau diagnosis Critic. Selisih A–B mencakup manfaat seluruh paket informasi spesifik, termasuk pengungkapan persyaratan yang tidak tertulis dalam spesifikasi dan diagnosis kesalahan. Tidak boleh diklaim sebagai efek rincian diagnosis yang terisolasi. Pilihan dicatat sebelum pembekuan; protokol dan adapter final masih harus diselesaikan.

Konfigurasi model, spesifikasi, prompt pembungkus, seed awal, jadwal seed revisi per pasangan, batas keluaran, timeout, suite internal/acuan, serta maksimum 3 revisi sama. Perbedaan utama hanya konten feedback; panjang token aktual dicatat dan tidak diklaim identik. Tiap panggilan membawa konteks cabangnya sendiri tanpa riwayat lintas kondisi. Urutan A/B diseimbangkan atau diacak dengan seed yang dicatat sebelum eksekusi. Kode awal yang sudah LOLOS tetap dicatat pada kedua kondisi dengan 0 revisi; analisis kasus yang membutuhkan revisi dilaporkan terpisah.

Aturan berhenti LOLOS, `max_revisions`, dan `identical_code` berlaku pada kedua cabang. Dengan demikian **anggaran maksimum sama, penggunaan aktual dapat berbeda**. Catat panggilan, revisi, token, waktu, dan frekuensi berhenti dini; hasil merepresentasikan kebijakan loop secara keseluruhan, bukan efek pada jumlah panggilan aktual yang dipaksakan sama. Jangan mengubah aturan berhenti setelah melihat hasil.

Sesudah kedua loop selesai, evaluator independen menguji kode awal dan kedua kode akhir dengan suite/fixture sama. Kode awal identik cukup diuji sekali per pasangan dan hasilnya dirujuk oleh kedua kondisi. Perbedaan yang dilaporkan adalah `pass_rate_akhir_A − pass_rate_akhir_B`, setara dengan selisih uplift karena awalnya sama. Bila satu cabang ERROR, pasangan tidak masuk perbandingan lengkap A/B, tetapi hasil cabang dan penyebab kehilangan pasangan tetap dicatat menurut 12.8.

**Anggaran kerja:** maksimal 1 generasi awal + 3 revisi A + 3 revisi B = 7 respons model per pasangan, di luar retry komunikasi. Kisaran 15–40 pasangan berarti maksimal 105–280 respons; jumlah aktual diukur pada pilot sebelum menetapkan jadwal akhir. Ini menambah cabang revisi tanpa mengganti model atau menggandakan generasi awal.

**Jika ablasi tidak dilaksanakan:** keputusan harus dicatat sebelum pembekuan dengan alasan waktu/sumber daya dan dampaknya terhadap FR-20. Evaluasi awal–akhir tetap menjawab perubahan setelah penerapan loop, tetapi tidak dapat memisahkan kontribusi rincian Critic dari kesempatan revisi tambahan. Hapus klaim bahwa feedback spesifik terbukti lebih efektif atau lebih terarah. Jangan membatalkan ablasi karena hasilnya tidak menguntungkan.

### 12.3 Metrik evaluasi mekanisme

**Unit pelaporan** adalah satu eksekusi per kondisi dengan kode awal/akhir; untuk ablasi, satu pasangan A/B berbagi kandidat awal. Hitung `N_valid` dan `N_pair` **terpisah per kondisi**: `N_valid` adalah eksekusi LOLOS/BELUM LOLOS, sedangkan `N_pair` adalah eksekusi valid dengan hasil acuan awal/akhir yang dapat dinilai tanpa kegagalan lingkungan. `N_AB` adalah pasangan dengan kedua cabang serta hasil acuan yang lengkap. Kandidat awal bersama tidak dihitung sebagai dua sampel independen.

| Metrik | Definisi dan penyebut |
| --- | --- |
| Pass rate test internal | Jumlah test internal lulus / jumlah test internal yang direncanakan × 100%, per percobaan. Jika seluruh run dilewati, laporkan N/A dan alasannya; jika sebagian tidak selesai, tampilkan rinciannya dan jangan menghitungnya sebagai lulus. |
| Pass rate test acuan | Jumlah test acuan lulus / jumlah test acuan yang ditetapkan untuk kasus × 100%, dihitung terpisah untuk kode awal dan akhir. Suite dan penyebut sama untuk kedua posisi. |
| Peningkatan (uplift) | Pass rate acuan akhir dikurangi pass rate awal, dalam **poin persentase**. Rata-rata uplift memakai pasangan dalam `N_pair`. |
| Repair rate | Jumlah pasangan yang awalnya belum lulus seluruh test acuan tetapi akhirnya lulus seluruhnya / jumlah pasangan dalam `N_pair` yang awalnya belum lulus seluruh test acuan × 100%. |
| Regression rate | Jumlah pasangan yang awalnya lulus seluruh test acuan tetapi akhirnya gagal pada setidaknya satu test / jumlah pasangan dalam `N_pair` yang awalnya lulus seluruh test acuan × 100%. |
| Rata-rata jumlah revisi | Total revisi yang dilakukan pada seluruh eksekusi valid / `N_valid`. Mencakup LOLOS, batas revisi, dan berhenti karena kode identik. Kode yang langsung lolos menyumbang 0; revisi identik tetap dihitung. |
| Tingkat LOLOS | Jumlah eksekusi berstatus LOLOS / `N_valid` × 100%. Ini metrik operasional tambahan, bukan pengganti hasil test acuan. |
| Jumlah ERROR | Jumlah ERROR loop dan evaluator, per kondisi dan penyebab; laporkan `N_valid`, `N_pair`, dan `N_AB`. |
| Selisih hasil A/B | `pass_rate_akhir_A − pass_rate_akhir_B` dalam poin persentase, per pasangan lengkap; ringkas per spesifikasi sebelum ringkasan lintas spesifikasi. |
| Frekuensi `identical_code` | Jumlah penghentian identik / `N_valid` × 100%, serta jumlah penghentian identik / jumlah eksekusi valid yang menjalani sedikitnya satu revisi × 100%; per kondisi dan spesifikasi. |
| Keragaman kode awal | Jumlah hash byte kode awal unik / jumlah keluaran awal yang dapat diekstrak, per spesifikasi; respons invalid dihitung terpisah. Ukuran ini bukan keragaman semantik. |
| Penggunaan anggaran | Jumlah revisi, panggilan termasuk retry, token yang tersedia dari layanan, serta durasi aktual per cabang. Catat parameter/angka yang tidak tersedia, jangan menaksir sebagai pengukuran. |

Setiap proporsi ditulis dengan **hitungan mentah dan persen**, misalnya repair rate `3/4 (75%)`; contoh ini ilustrasi, bukan hasil penelitian. Penyebut 0 ditulis `0/0 (N/A)`, bukan 0%. Untuk precision, recall, dan FPR, sertakan confusion matrix serta pembilang/penyebutnya juga.

**Analisis utama deskriptif.** Pengulangan dalam spesifikasi yang sama saling terkait; A/B juga berpasangan. Jangan memperlakukan seluruh run sebagai observasi independen atau mengklaim signifikansi populasi dari sampel kecil. Ringkas dahulu per spesifikasi, lalu tampilkan rata-rata lintas spesifikasi dengan bobot sama, rentang hasil, jumlah spesifikasi/pasangan, serta distribusi pembilang dan penyebut. Rata-rata per run atau proporsi gabungan boleh menjadi tambahan berlabel jelas, dengan keterbatasan pengelompokan. Tidak ada uji signifikansi atau interval presisi tinggi yang diwajibkan dalam TA ini. Bila penyebut repair/regression kecil, jelaskan langsung; `0/2` tidak membuktikan risiko regresi nol secara umum.

**Penanganan artefak kode yang gagal:** jika respons model tidak menghasilkan kode yang dapat diekstrak, atau kode tidak dapat dimuat karena kesalahan sintaks, posisi awal/akhir tetap tercatat sebagai kegagalan keluaran model, bukan ERROR lingkungan. Tidak ada test acuan yang terbukti lulus; pass rate posisi tersebut 0% terhadap jumlah test yang ditetapkan. Tandai test tidak dapat dijalankan beserta penyebabnya, bukan mencatat seolah assertion telah dieksekusi. Untuk crash/timeout yang disebabkan kandidat, test yang belum terbukti lulus tidak masuk pembilang; semua hasil parsial dan alasan dicatat. Aturan ini dibekukan sebelum evaluasi.

ERROR akibat layanan model, proyek dasar, alat, atau lingkungan tidak langsung dikategorikan sebagai kegagalan fungsional. ERROR loop tidak masuk `N_valid`; kegagalan lingkungan evaluator tidak masuk `N_pair`. Laporkan setiap pengecualian dan bukti penyebabnya. Jika penyebab belum dapat dipastikan, tandai belum dapat dinilai, jangan memberi label fungsional secara spekulatif. Bila pengujian diulang untuk memulihkan kegagalan lingkungan, gunakan artefak kandidat dan konfigurasi beku yang sama serta simpan jejak kegagalan awal.

### 12.4 Kriteria keberhasilan prototipe

- **K1 — Implementasi:** seluruh alur spesifikasi → generate → periksa → umpan balik → revisi → output dapat berjalan otomatis pada paket kasus yang ditetapkan. Penghentian LOLOS, batas revisi, kode identik, dan ERROR tercatat benar. Kode BELUM LOLOS bukan otomatis kegagalan implementasi prototipe.
- **K2 — Ketepatan deteksi:** pengujian komponen menghasilkan ground truth, confusion matrix, precision, recall, dan FPR yang dapat ditelusuri. Ambang penerimaan numerik ditetapkan bersama pembimbing setelah evaluasi formatif dan sebelum pembekuan; tidak ditentukan setelah melihat hasil sumatif.
- **K3 — Efektivitas yang diharapkan:** nilai pass rate awal/akhir dan A/B dianalisis secara deskriptif. Uplift positif dan hasil A lebih baik dari B merupakan hipotesis/harapan yang diuji, bukan syarat memilih hasil. Batas klaim tanpa ablasi mengikuti 12.2; pelaporan mengikuti 12.8.
- **K4 — Validitas evaluasi:** paket evaluasi, konfigurasi, peninjau, dan manifest dibekukan sesuai 12.6; kelengkapan laporan diperiksa terhadap 12.8.
- **K5 — Determinisme Critic:** spesifikasi, kode, versi alat, fixture, dan konfigurasi yang sama menghasilkan temuan yang sama pada pemeriksaan berulang.

Target lama berupa 50–70% eksekusi LOLOS dan 80% sampel temuan benar tidak menjadi persyaratan wajib versi ini karena proposal tidak menetapkannya. Bila diperlukan target operasional tambahan, tetapkan sebelum evaluasi akhir dan bedakan dari precision/recall/FPR berbasis contoh kode.

### 12.5 Pengujian komponen Critic

Saat penilaian, Critic menerima kode dan spesifikasi tanpa memanggil Qwen. Gunakan korpus berlabel dengan asal-usul berikut dan jangan mencampur hasilnya tanpa pemisahan:

| Korpus | Isi dan penggunaan |
| --- | --- |
| Sintetis terkontrol | Controller benar dengan beberapa gaya implementasi yang sah serta kesalahan sengaja: sintaks, signature/method, status HTTP, field wajib hilang, data tidak ditemukan, atau perubahan record yang salah. Setiap mutasi utama dipetakan ke pemeriksaan internal yang memang tersedia. |
| Keluaran Qwen formatif | Respons Qwen asli dari pilot, disimpan tanpa diperbaiki manual dan dilabeli. Jika pernah dipakai menyetel Critic/template, hasilnya hanya analisis formatif/diagnostik; bukan bukti generalisasi sumatif. |
| Keluaran Qwen yang disisihkan | Bila korpus pilot mencukupi, sisihkan bagian berdasarkan manifest sebelum penyetelan Critic, dengan pemisahan per spesifikasi. Korpus ini tidak dilihat pengembang untuk memperbaiki mekanisme. Jika pemisahan sudah tidak mungkin, kumpulkan kasus tambahan setelah pembekuan tanpa penyetelan ulang; bila tidak tersedia, laporkan ketiadaan korpus Qwen independen. |

Ambil keluaran asli menurut aturan yang ditetapkan sebelum seleksi, misalnya semua keluaran dari daftar kasus/seed pilot atau sampel terjadwal, bukan hanya error yang mudah dideteksi. Simpan hash, prompt, konfigurasi, respons, asal korpus, dan status pernah dipakai untuk pengembangan. Duplikat kode ditandai; jangan menghitung duplikat sebagai variasi kesalahan baru. Distribusi jenis error dan jumlah contoh ditetapkan sebelum pengujian sumatif.

**Pelabelan:** tiap contoh memiliki `case_id`, spesifikasi, label benar/bermasalah terhadap kontrak penuh, daftar pelanggaran, bukti respons/data, dan kategori `internal_covered` atau `reference_only` per pelanggaran. Penetapan label tidak bersumber dari prediksi Critic yang sedang dievaluasi. Gunakan pembacaan kode dan eksekusi independen terhadap kontrak; peninjau kedua menilai sebelum melihat hasil Critic. Nama penulis/peninjau dan penyelesaian perbedaan label dicatat menurut 12.6. Label yang belum disepakati ditandai belum dapat dinilai. Untuk korpus komponen, dua penilai menyelesaikan label independen dan mengunci label sebelum prediksi Critic dijalankan. Korpus development T3 (45 controller × 22 aturan) belum menjadi ground truth final; perubahan label hanya berdasarkan rubrik dan bukti, bukan prediksi Critic.

**Unit klasifikasi utama adalah satu contoh kode**, bukan satu temuan. Pada profil historis, gunakan definisi positif/negatif sesuai protokol historis. Untuk rancangan v4, bedakan prediksi kegagalan syarat kelulusan (aturan wajib dan test perilaku) dari keberadaan temuan saran. Ground truth dan prediksi harus memakai target klasifikasi yang sama; temuan saran saja tidak otomatis berarti BELUM LOLOS. Analisis deteksi seluruh aturan, termasuk saran dan bagian aturan campuran, dilaporkan terpisah sebagai pelengkap. Definisi operasional target tingkat kode dan agregasi final harus ditetapkan sebelum pembekuan protokol evaluasi terkait (P-11); jangan mengubah definisi setelah melihat hasil.

| Ground truth | Prediksi Critic | Kategori |
| --- | --- | --- |
| Bermasalah | Bermasalah | True positive (TP) |
| Bermasalah | Tidak bermasalah | False negative (FN) |
| Sesuai spesifikasi | Bermasalah | False positive (FP) |
| Sesuai spesifikasi | Tidak bermasalah | True negative (TN) |

- **Precision** = TP / (TP + FP) × 100%.
- **Recall** = TP / (TP + FN) × 100%.
- **FPR** = FP / (FP + TN) × 100%.

Sajikan confusion matrix terpisah per asal korpus. Bedakan kemampuan pada mutasi dalam cakupan dari kemampuan terhadap kontrak penuh. Dalam penilaian kontrak penuh, kode dengan satu-satunya pelanggaran `reference_only` yang lolos Critic tetap **FN**, bukan dihapus untuk memperbesar recall. Analisis subset dalam cakupan boleh dilaporkan dengan definisi/penyebut eksplisit, tanpa mengklaimnya sebagai recall keseluruhan. Pada contoh dengan banyak pelanggaran, audit kecocokan alasan deteksi karena TP tingkat kode tidak membuktikan semua kesalahan ditemukan.

Penilaian per aturan/temuan bersifat tambahan dan tidak menggantikan metrik tingkat kode. `NOT_APPLICABLE` dan `UNDETERMINED` pada reference label dikecualikan dari confusion matrix biner, dengan jumlah dan alasan dilaporkan. `NOT_EVALUATED` adalah status pemeriksaan Critic, bukan label acuan dan tidak otomatis TN. Untuk pasangan acuan C/V yang tidak diperiksa Critic, laporkan coverage serta alasan; perlakuan agregasi akhir ditetapkan sebelum pembekuan protokol evaluasi terkait (P-11). Bila tidak ada kasus applicable, metrik per aturan dilaporkan N/A. Syntax error yang dikonfirmasi lint melanggar LV-S01; aturan lain tidak otomatis melanggar atau patuh. K-1–K-4, K-7 dan applicability mengikuti rubrik yang disahkan. ERROR lingkungan dan label belum pasti dilaporkan terpisah; aturan pembilang/penyebut mengikuti 12.3 dan kelengkapan pelaporan mengikuti 12.8.

### 12.6 Persiapan dan pembekuan evaluasi

1. **Keterlacakan:** buat matriks `spec_id`, versi, `rule_id`, kondisi/fixture, `internal_test_ids`, `reference_test_ids`, label cakupan, expected result/assertion, dan status peninjauan. Daftar internal kosong diberi label `reference_only`; jangan mengasumsikan aturan tersebut diperiksa Critic.
2. **Peninjauan:** proposal mencantumkan tiga anggota tim (lihat metadata). Gunakan peninjauan silang: pembuat spesifikasi/test/label tidak menjadi satu-satunya peninjau artefaknya. Daftar penugasan mencatat nama pembuat, nama peninjau, artefak, tanggal, dan hasil; keberadaan anggota tim tidak otomatis berarti peninjauan sudah dilakukan. Konfirmasikan penugasan pada M2 dan lengkapi bukti sebelum M3. Bila peninjau kedua tidak tersedia, cari pengganti yang disepakati tim/pembimbing atau tunda pembekuan; jangan menyebut pemeriksaan sendiri sebagai peninjauan independen.
3. **Validasi test:** jalankan suite pada implementasi acuan yang sesuai kontrak serta contoh pelanggaran target. Test harus menerima implementasi acuan dan mendeteksi pelanggaran yang dituju. Catat hasil validasinya.
4. **Pemisahan:** simpan kasus pengembangan dan evaluasi akhir sebagai paket berbeda. Jangan menyempurnakan prompt, template Critic, atau prototipe menggunakan hasil paket akhir.
5. **Pembekuan:** simpan versi/hash prototipe, ruleset dan pemetaan wajib/saran, hash rubrik, kebijakan label khusus, kontrak Laravel, skema/spesifikasi, matriks cakupan, template internal, suite acuan, korpus/label, fixture, proyek dasar, profil PHP/ACL, model/digest, prompt kedua kondisi, daftar seed dan urutan A/B, suhu, timeout, batas revisi, aturan kode identik, metrik, serta pengulangan. Catat hasil pilot, peninjau, status FR-20, perangkat RTX 4060 VRAM 8 GB yang disebut proposal, dan perangkat aktual.
6. **Pelaksanaan:** jalankan seluruh manifest evaluasi. Simpan bukti setiap eksekusi, kegagalan, dan pengujian ulang akibat lingkungan. Perbaikan ruleset berdasarkan bukti development dilakukan sebelum freeze final dengan versi baru. Setelah freeze, jangan menyetel ulang ruleset, rubrik, label, prompt, atau evaluator untuk run final yang sama. Kekurangan dilaporkan; bila eksperimen harus diulang dengan perubahan substansial, perlukan keputusan formal dan paket versi baru yang dilaporkan terpisah. Pemulihan environment memakai artefak dan konfigurasi beku yang sama serta menyimpan bukti kegagalan awal.
7. **Pelaporan:** gunakan bagian 12.8 sebagai satu-satunya daftar kelengkapan laporan. Kekurangan cakupan yang ditemukan setelah pembekuan dicatat sebagai keterbatasan, bukan diperbaiki diam-diam dalam hasil paket yang sama.

### 12.7 Uji pendahuluan suhu dan anggaran

Jangan membekukan suhu 0–0,2 sekaligus mengasumsikan seed berbeda menjamin variasi. Pengaruh suhu dan seed diverifikasi pada model, versi Ollama, serta perangkat penelitian. Dokumentasi [parameter Ollama](https://docs.ollama.com/modelfile#valid-parameters-and-values) menjelaskan kendali suhu dan seed; keragaman aktual tetap diukur pada pilot.

Rencana pilot kecil: 2–3 spesifikasi pengembangan × 3 seed × kandidat suhu 0, 0,2, dan 0,5. Rentang ini usulan uji, bukan klaim suhu optimum. Pada tiap konfigurasi, ukur proporsi respons dapat diekstrak, hash kode awal unik, pola kegagalan internal, hasil formatif pada test pengembangan, `identical_code`, serta waktu/token kedua cabang. Gunakan seed revisi berjadwal yang sama untuk A/B pada setiap pasangan.

Pilih konfigurasi berdasarkan kompromi validitas kode, keragaman yang teramati, dan biaya dalam batas waktu TA; alasan pemilihan dicatat. Jangan memilih suhu berdasarkan hasil test acuan final atau sekadar memperbesar selisih A/B. Jika suhu rendah menghasilkan banyak duplikat, naikkan suhu yang diuji secara terbatas atau prioritaskan tambahan spesifikasi. Jika tetap memilih konfigurasi hampir deterministik, sebut pengulangan sebagai pemeriksaan kestabilan, bukan sampel kandidat independen; batasi klaim sesuai jumlah spesifikasi dan kode unik.

Ukur `identical_code` pada pilot dan evaluasi akhir memakai penyebut bagian 12.3. Pertahankan aturan byte-identik yang disetujui; jangan melonggarkan pembandingan atau mengubah penghentian demi memperbaiki angka hasil. Estimasi durasi penuh dari biaya pilot untuk menetapkan P-01 dan P-05 sebelum M3.

### 12.8 Kebijakan tunggal pelaporan dan batas klaim

**Tambahan v1.4:** setiap aturan LV-* dilaporkan menurut dasar historis T2 (E: eksplisit, C: mekanisme terdokumentasi, P: prasyarat teknis PHP, K: penanda ketentuan penelitian), diselaraskan dengan kategori kontrak/prasyarat runtime pada rubrik v4. Dasar aturan bukan severity maupun status wajib/saran. Laporan membedakan pelanggaran ketentuan Laravel/PHP, kontrak harness/spesifikasi, prasyarat runtime dan ketidaksesuaian profil/saran; jangan menyebut semua saran sebagai pelanggaran Laravel. Pint adalah alat ukur gaya versi/preset tertentu. Hasil fungsi, aturan token dan gaya dilaporkan terpisah, termasuk temuan wajib/saran, yang terkirim dan yang terpotong.

Seluruh eksekusi yang tercantum pada manifest wajib memiliki baris laporan, termasuk LOLOS, BELUM LOLOS, kode identik, tidak membaik, regresi, ERROR, serta pengulangan pemulihan lingkungan. Jangan memilih kandidat terbaik, membuang hasil tidak menguntungkan, atau mengisi data yang hilang sebagai keberhasilan. Setiap pengecualian dari penyebut metrik dijelaskan dengan ID dan alasan.

Laporan minimum mencakup:

- Jumlah spesifikasi, kandidat awal, kode unik/duplikat, run per kondisi, pasangan A/B lengkap, dan kasus yang memerlukan revisi; asal serta pemisahan korpus komponen.
- Hasil per run/pasangan dan ringkasan per spesifikasi, termasuk hash kandidat, status, `stop_reason`, revisi, biaya aktual, pass rate awal/akhir, uplift, dan selisih A/B.
- Hitungan mentah di samping seluruh proporsi, penyebut kecil atau nol, confusion matrix tiap korpus, serta kesalahan menurut cakupan internal dan `reference_only`.
- ERROR loop/evaluator, label belum pasti, pasangan hilang, retry, konfigurasi akhir, peninjau, dan perubahan protokol bila ada.
- Batas generalisasi: sampel kecil dan terkelompok, kebijakan penghentian dini, cakupan test internal, bias mutasi sintetis, penggunaan korpus formatif, batas pembatasan proses, dan perangkat yang diuji.

Kesimpulan awal–akhir hanya menggambarkan perubahan setelah loop. Sesuai P-10, A/B menilai manfaat seluruh paket informasi spesifik dibandingkan pesan generik, dengan jumlah panggilan aktual yang dapat berbeda; tidak mengisolasi efek rincian diagnosis. Bila ablasi tidak dilakukan, keterbatasan atribusi pada 12.2 wajib masuk kesimpulan. Pernyataan manfaat yang belum didukung hasil tetap ditulis sebagai hipotesis.

### 12.9 Kepatuhan standar Laravel: penilaian independen dan panel hasil (v1.4)

**Masalah melingkar.** Critic menetapkan aturan dan juga menyatakan LOLOS. Jika pemeriksa yang sama dipakai sebagai bukti kebenaran akhir, pelanggaran yang luput akan luput dua kali. Karena itu LOLOS dilaporkan sebagai **putusan profil**, dan ketepatannya diukur terpisah:

| Dimensi | Alat ukur akhir |
| --- | --- |
| Fungsi | Suite acuan, seperti v1.3. |
| Aturan LV-* token | Review manusia independen memakai `evaluation/laravel-rubric/rubrik-laravel-12-v4.md`, yang disahkan dan dibekukan pada 7 Desember 2026 (manifest `.freeze.json`, bagian 15). Rubrik v3 dipertahankan sebagai riwayat. Penilai tidak melihat prediksi Critic. |
| Gaya | Pint terkunci. Untuk klaim sempit "lolos Pint versi dan preset X", Pint adalah alat ukur yang tepat. |

**Prosedur penilaian independen.**

1. Rubrik disahkan dan dibekukan sebelum pelabelan independen; gerbang pembekuan rubrik v4 telah terpenuhi pada T3.2 (lihat bagian 15). Verifikasi hash sebelum penggunaan; penugasan dan paparan penilai independen masih harus dicatat, demikian pula keputusan protokol yang masih terbuka. Jangan mendistribusikan notulen atau contoh korpus yang mengungkap label kepada penilai.
2. Paket memakai ID acak, menyamarkan identitas awal/akhir dan cabang A/B, dan tidak berisi prediksi Critic atau saran AI.
3. Dua penilai berbeda yang bukan pembuat aturan/kasus. Paparan sebelumnya dicatat.
4. Label, alasan, perbedaan, dan penyelesaiannya disimpan.
5. Untuk evaluasi komponen, prediksi Critic dijalankan setelah label dikunci. Untuk review perubahan awal–akhir A/B, prediksi/log sudah dihasilkan selama loop, tetapi disembunyikan dari penilai dan tidak dipakai untuk menetapkan label. Hasil dibuka untuk perbandingan setelah penilaian independen dikunci.

**Perubahan kepatuhan awal–akhir (tujuan T4; K-9).** Nilai satu kode awal bersama, satu akhir A dan satu akhir B per `pair_id`, dengan rubrik identik dan posisi disamarkan. Target dua pasangan per spesifikasi. Setelah run final selesai, sebelum siapa pun membuka hasil Critic, hasil test acuan atau kode akhir untuk seleksi, urutkan `pair_id` per spesifikasi, acak dengan seed `20261207` dan ambil dua teratas. Pemilihan mencakup semua pasangan, termasuk yang salah satu cabangnya ERROR. Pasangan yang tidak dapat dinilai dilaporkan dengan alasan; pengganti diambil dari urutan acak berikutnya pada spesifikasi yang sama dan dicatat. Bila tidak cukup pasangan, laporkan penyebut aktual. Algoritma pengacakan dan urutan spesifikasi dicatat pada protokol sebelum eksekusi.

Laporkan per aturan jumlah melanggar→patuh, patuh→melanggar dan tetap, disertai test acuan dan Pint; `NOT_APPLICABLE` dan `UNDETERMINED` dikeluarkan dari penyebut kepatuhan, dengan jumlahnya dilaporkan. Transisi dari/ke UNDETERMINED dilaporkan tersendiri; alat yang tidak dijalankan menghasilkan reference UNDETERMINED bila tidak ada bukti sah, bukan otomatis patuh. `NOT_EVALUATED` tetap dibedakan sebagai status detektor. Jangan membandingkan label manusia pada akhir dengan skor Critic pada awal. Bila hanya kode akhir dapat dinilai, klaim turun menjadi tingkat kepatuhan akhir pada sampel. Jika lima spesifikasi dipakai, target 10 pasangan × 3 controller × 22 aturan = 660 keputusan per penilai sebelum rekonsiliasi; jumlah ini ilustrasi beban, bukan hasil review.

**Kapasitas review.** Dua penilai atas seluruh korpus T3 (45 × 22) berarti 1.980 keputusan awal sebelum rekonsiliasi. Sampel terjadwal yang mencakup kasus patuh, melanggar, dan keluaran Qwen baru, dengan penyebut yang dilaporkan jujur, diperbolehkan. Simpan kedua keputusan awal, perselisihan, dan jumlah kasus yang benar-benar selesai.

Satu contoh patuh dan satu melanggar per aturan memberi bukti cakupan awal, **bukan** estimasi akurasi yang stabil. Pada kontrak historis dengan semua field `required` dan tanpa izin null (termasuk spesifikasi T3 yang telah diidentifikasi), LV-V05 berstatus `NOT_APPLICABLE`; verifikasi spesifikasi terikat tiap kasus. Tidak adanya temuan bukan bukti akurasi LV-V05. Jalur bertipe tambahan telah mendukung nullable pada source main `f9a32b5`. Definisi v4 yang disahkan dan dibekukan: field yang menurut spesifikasi boleh bernilai null memakai validasi `nullable`, sedangkan optional tidak otomatis nullable. Applicability ditentukan dari kontrak input tiap kasus, termasuk perilaku field default bila relevan. Jangan menyimpulkan bahwa dukungan field default selalu sama dengan izin nilai null tanpa memeriksa kontrak. Jangan menyatakan LV-V05 selalu N/A pada semua spesifikasi baru.

**Atribusi cacat (K-1–K-4, K-7, K-8):** gunakan satu cacat pada aturan paling tepat, dengan prioritas S → V/I → E → R → G sesuai keputusan tim pada rubrik v4 yang telah disahkan. Cacat berbeda dapat dinilai pada aturan berbeda. LV-R01 menilai struktur respons pada action yang tersedia, bukan keterjangkauan runtime; debugging dinilai LV-R02. Method hilang dihitung LV-S04; LV-R01 tidak otomatis melanggar karena action hilang, dan patuh hanya bila bagian yang dapat dinilai memenuhi kriteria. Bila tidak ada action yang dapat dinilai, gunakan `UNDETERMINED`, bukan kelulusan otomatis. Validator yang dibuat tanpa menjalankan validasi efektif melanggar LV-V01 inti, bukan LV-V04 untuk cacat yang sama. Pemeriksaan `fails()`/`passes()` yang tidak digunakan untuk mengendalikan penyimpanan tidak membuktikan validasi efektif. Untuk validasi yang efektif dengan penanganan respons manual, atribusikan cacat yang sama ke LV-V04 (saran), bukan kembali ke bagian cara LV-V01; cacat independen tetap dapat dinilai terpisah. LV-S07 menilai daftar parameter, bukan return type. LV-S02/LV-S03 berasal dari kontrak integrasi; LV-S06 adalah saran. Selisih perilaku detektor historis dengan definisi rubrik dicatat sebagai keterbatasan/temuan empiris, bukan alasan mengubah label agar sesuai prediksi.

**Tiga panel hasil yang tidak boleh dicampur:**

| Panel | Isi |
| --- | --- |
| Historis `spec-v1` | Hasil fungsional development, matriks komponen lama, validasi teknis final-v1/v2, satu pasangan A/B development. Definisi LOLOS lama. |
| Development profil Laravel | T1 (`laravel-12-v1`), penghitungan ulang dengan v2/v3, T4 (`readiness-v3`), T5 offline. Versi ruleset dicantumkan di setiap tabel. |
| Sumatif paket `final-v3` | **Belum tersedia.** Rancangan profil v4 dan evaluator `final-v3` harus diimplementasikan, divalidasi dan dibekukan bersama review, protokol, model, suite, image dan manifest sebelum run final; identitas rubrik v4 yang telah dibekukan diverifikasi dan diikat pada paket tersebut. |

Membandingkan persentase LOLOS lintas definisi mencampurkan kualitas kode, syarat penerimaan, prompt signature, dan kesempatan umpan balik. Hal ini dilarang tanpa penjelasan. Penghitungan ulang temuan versi baru pada kode lama tidak menunjukkan apa yang akan dihasilkan Qwen seandainya menerima umpan balik versi baru.

**Istilah:** `final-v1`/`final-v2` = paket evaluator historis; `laravel-12-v1/v2/v3` = profil/ruleset yang tersedia; `laravel-12-v4` = profil/ruleset yang direncanakan; `readiness-v3` = controller kesiapan harness; `final-v3` = nama paket evaluator yang direncanakan, bukan ruleset Laravel v3. Nomor versi evaluator dan ruleset berbeda. ID T1–T6 pada bagian 3.1 adalah tujuan PRD; ID tahap kerja development pada dokumentasi repository merujuk workstream implementasi/evidence, bukan penomoran tujuan yang identik.

**Pemisahan data dan evaluator.** Spesifikasi held-out disisihkan di tingkat **kontrak** (kombinasi aturan dan kondisi batas), bukan sekadar nama resource. Fixture/ekspektasi tersembunyi dipegang anggota yang tidak menyetel Critic. Paket final-v3 memakai logika assertion acuan yang ditulis terpisah dari assertion internal (final-v2 berbagi `Assertions.php` yang byte-identik). Bila lima soal final-v2 dipakai ulang, riwayat paparannya diungkapkan.

**A/B pada profil Laravel (P-10).** Tim memilih opsi (a): manfaat seluruh informasi yang dibuka feedback spesifik, dengan B tetap generik. Opsi (b), yaitu memberi rubrik umum kepada kedua kondisi untuk mengisolasi diagnosis, bukan rancangan yang dipilih. Catat keputusan tersebut pada protokol beku sebelum eksekusi; isi feedback A (P-08), outcome utama dan aturan keputusan (P-11), serta gerbang evaluasi lain tetap harus diselesaikan.

## 13. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
| --- | --- | --- |
| Qwen 7B 4-bit tidak mampu memperbaiki kesalahan meski umpan balik jelas | Tingkat LOLOS rendah | Umpan balik singkat dan konkret; sertakan kode sebelumnya; catat sebagai temuan penelitian, bukan kegagalan sistem. |
| Umpan balik terlalu panjang sehingga melebihi konteks efektif model | Revisi buruk | Batasi jumlah temuan dan panjang bukti per iterasi. |
| Test internal atau test acuan tidak mencakup aturan penting | Kode tampak sesuai meskipun masih salah | Matriks keterlacakan, peninjauan assertion, implementasi acuan, contoh pelanggaran target, dan pembekuan suite; laporkan perbedaan hasil internal/acuan serta keterbatasan cakupan. |
| *False positive* pada analisis statis | Revisi yang tidak diperlukan | Batasi pemeriksaan pada kontrak struktur eksplisit; terima alias tipe yang ekuivalen; uji variasi implementasi sah dan keluaran Qwen menurut 12.5. |
| Test internal bocor ke Qwen lewat umpan balik detail (Qwen "menghafal" test) | Evaluasi bias | Umpan balik berupa perilaku yang salah, bukan isi test; test acuan sepenuhnya terpisah. |
| Keluaran Qwen terlalu seragam atau sangat bervariasi | Pengulangan kurang informatif atau hasil tidak stabil | Pilot suhu/seed bagian 12.7, konfigurasi beku, serta pelaporan bagian 12.8. |
| Kode kandidat mengakses area lain atau mengubah dependensi bersama | Gangguan host atau kontaminasi hasil | Profil PHP/ACL, batas waktu, verifikasi pemulihan dan autoload, serta opsi container/VM menurut 11.1. |
| Ketidakstabilan lingkungan (versi PHP/Laravel/Composer) | ERROR tidak terkait penelitian | Kunci versi; skrip penyiapan terdokumentasi. |
| Waktu eksekusi lambat di perangkat terbatas | Eksperimen memakan waktu | Atur jumlah spesifikasi dan pengulangan sesuai waktu TA. |
| Lingkup melebar | TA tidak selesai | Pegang daftar non-tujuan; fitur tambahan dicatat sebagai pekerjaan lanjutan. |
| Kode identik memicu penghentian sebelum anggaran habis | Potensi perbaikan pada revisi berikutnya tidak diamati | Laporkan jumlah penghentian `identical_code` dan jumlah revisinya; gunakan aturan yang sama pada seluruh eksperimen dan nyatakan keterbatasannya. |
| Kasus pengembangan bercampur dengan evaluasi akhir | Hasil terlalu menyesuaikan kasus uji | Pisahkan paket, bekukan prototipe dan suite, serta simpan versi/hash dan riwayat perubahan. |
| Tidak ada pembanding atau jumlah pasangan sedikit | Manfaat feedback spesifik tidak dapat diatribusikan dengan kuat | Ablasi 12.2, analisis deskriptif 12.3, dan batas klaim 12.8. |
| Route, header, signature, atau autoload salah | Error harness disalahartikan sebagai error Qwen | Kontrak 9.1.1 dan pemeriksaan kesiapan controller acuan sebelum kandidat dinilai. |
| Aturan gaya (Pint) sangat ketat | Pada profil historis dapat menambah revisi atau menurunkan LOLOS; pada rancangan v4 temuan gaya adalah saran | Laporkan fungsi/gaya terpisah; pertahankan definisi historis dan jangan membandingkan LOLOS lintas profil tanpa penjelasan. |
| Nama aturan Pint sulit dipahami Qwen 7B | Revisi tidak memperbaiki pelanggaran | Tabel penjelasan resmi per fixer dalam umpan balik. |
| Aturan berbasis token salah tangkap atau luput | FP/FN kepatuhan | Ruleset berversi; korpus per aturan (T3); review independen 12.9. Contoh luput nyata yang sudah diperbaiki: LV-R01 `response()->status(204)` lolos di v1/v2, ditangkap v3. |
| Evaluasi melingkar | Klaim kepatuhan terlalu kuat | LOLOS sebagai putusan profil; review independen dan Pint terkunci (12.9). |
| Batas umpan balik memotong temuan | Qwen tidak pernah menerima sebagian pelanggaran | Laporkan temuan terkirim/terpotong; putuskan P-08 sebelum pembekuan. |

## 14. Asumsi dan Pertanyaan Terbuka

### 14.1 Asumsi

- Peneliti menyiapkan proyek Laravel dasar yang berjalan, termasuk route API, model, dan migration yang cocok dengan spesifikasi.
- Qwen hanya menghasilkan satu berkas controller; namespace, class, method, dan signature mengikuti kontrak 9.1.1 yang diberikan dalam prompt.
- Aplikasi yang diuji berupa API JSON (tanpa tampilan/Blade).
- Perangkat peneliti mampu menjalankan Qwen2.5-7B 4-bit lewat Ollama serta PHP dan Composer; Docker bersifat opsional.
- Spesifikasi cukup sederhana: satu resource per eksekusi, field skalar, tanpa autentikasi.
- Test acuan, spesifikasi, dan prototipe dibekukan sebelum evaluasi akhir; hasil akhir tidak dipakai untuk menyesuaikan test atau mekanisme.
- Pembatasan keluaran Qwen ke satu controller merupakan keputusan implementasi untuk mengoperasionalkan lingkup CRUD REST API proposal; route, model, migration, dan fixture adalah prasyarat tetap dari peneliti.
- Penyimpanan riwayat menggunakan JSON dan log teks. SQLite digunakan untuk data aplikasi uji yang dibuat ulang, bukan sebagai kewajiban membangun basis data eksperimen. Diagram pada bagian 7–8 adalah arsitektur dan alur, bukan ERD.

### 14.2 Pertanyaan terbuka

| ID | Pertanyaan | Usulan sementara |
| --- | --- | --- |
| P-01 | Berapa jumlah akhir spesifikasi, pengulangan, dan biaya A/B? | Usulan 5–8 spesifikasi × 3–5 kandidat awal × 2 kondisi; tetapkan berdasarkan biaya dan keragaman pilot 12.7, sebelum pembekuan. |
| P-02 | Apakah ada variasi kontrak respons di luar skema dasar? | Kontrak dasar ditetapkan pada bagian 9.1. Variasi hanya masuk jika didokumentasikan dan didukung template sebelum pembekuan. |
| P-03 | Apakah foreign key diperlukan? | Tidak termasuk paket dasar satu resource dengan field skalar. Perluasan harus melalui revisi ruang lingkup dan validasi sebelum pembekuan; bukan tambahan saat evaluasi akhir berjalan. |
| P-04 | Profil pembatasan proses dan dependensi yang dipakai? | Uji profil PHP/ACL dan metode dependensi menurut 11.1 pada M1; pilih container/VM bila kebutuhan isolasi tidak terpenuhi. Catat batas yang masih ada. |
| P-05 | Suhu, seed, dan panjang konteks yang dipakai? | Pilot suhu 0/0,2/0,5 pada kasus pengembangan; pilih berdasarkan validitas, keragaman, dan biaya. Bekukan konfigurasi serta jadwal seed kedua kondisi sesuai 12.7. |
| P-06 | Berapa jumlah contoh kode komponen dan ambang precision/recall/FPR? | Tetapkan distribusi per korpus/cakupan dan ambang bersama pembimbing sebelum sumatif; hasil data formatif tetap dilabeli sebagai formatif. |
| P-07 | Siapa pembuat dan peninjau setiap artefak evaluasi? | Tim mencatat penugasan silang pada M2 dan menyelesaikan bukti peninjauan sebelum M3; jangan mengasumsikan peninjau sudah mengerjakan. |
| P-08 | **Belum diputuskan.** Batas dan bentuk umpan balik profil Laravel: tetap 5 (B01), semua temuan (B05), atau dikelompokkan (G06)? | Bukti offline T5 tersedia. Strategi terpilih diuji dengan Qwen pada data development tambahan sebelum pembekuan. Jangan diubah setelah melihat hasil final. |
| P-09 | Cara evaluasi independen kepatuhan standar? | Rancangan 12.9: rubrik beku, dua penilai manusia independen, Pint terkunci, sampling K-9. Rubrik v4 disahkan dan dibekukan; penugasan penilai independen, bukti review, serta pengesahan protokol evaluasi masih terbuka. |
| P-10 | **Keputusan tim tercatat: (a).** | B tetap generik; ukur manfaat seluruh informasi spesifik, bukan diagnosis saja. Masukkan ke protokol sebelum pembekuan; adapter Laravel belum selesai. |
| P-11 | **Belum diputuskan.** Outcome utama dan aturan keputusan evaluasi sumatif paket `final-v3`? | Tetapkan target tingkat kode, metrik utama, perlakuan status pemeriksaan dan aturan keputusan sebelum run final. |
| P-12 | **Selesai untuk pengesahan dan pembekuan rubrik v4 (T3.2).** | K-1–K-9 dan tiga klarifikasi tambahan telah disetujui tim pada 7 Desember 2026; contoh K-8 dan catatan rapat tersedia, manifest pembekuan dibuat, kedua hash diverifikasi. Penunjukan dan paparan penilai independen tetap terbuka (P-07/P-09); P-11 serta pembekuan protokol dan corpus belum selesai. |
| P-13 | **Belum diputuskan.** Review paket final-v2 (0/401 keputusan): diselesaikan penuh, review sampel dengan penyebut nyata, atau dihentikan sebagai arsip? | Putuskan tim; klaim "final-v2 selesai direview" hanya boleh bila formulir benar-benar selesai. |
| P-14 | **Belum diputuskan.** Ambang K2 (usulan 80/75/20) untuk definisi baru? | Tetapkan bersama pembimbing sebelum sumatif. |

## 15. Keterlacakan Proposal ke PRD

| Acuan proposal | Operasionalisasi dalam PRD |
| --- | --- |
| Tujuan dan RQ1: rancangan Critic dan feedback untuk self-debugging | T1–T3; FR-01–FR-14; arsitektur bagian 7; alur bagian 8; umpan balik bagian 9.2 |
| RQ2: perubahan kesesuaian kode awal dan akhir | T4; FR-15 dan FR-18; evaluasi berpasangan serta metrik bagian 12.2–12.3 |
| Lingkup: Python CLI, CRUD REST API Laravel satu resource, model lokal 4-bit | Bagian 1, 3, 5, 11, dan asumsi bagian 14 |
| Pemeriksaan respons API dan perubahan keadaan data | FR-09; kontrak bagian 9.1; cakupan test bagian 12.1 |
| Evaluasi komponen dengan ground truth, precision, recall, FPR | T5; FR-17; pengujian komponen bagian 12.5 |
| DSR dan evaluasi formatif/sumatif dalam konteks artifisial | Pengantar bagian 12, pemisahan paket dan pembekuan bagian 12.6 |
| Risiko variasi keluaran dan cakupan test | FR-16 dan FR-19; bagian 12.2, 12.6, dan 13 |
| Gambar 2 Alur Sistem | Gunakan diagram alur PRD bagian 8.3 sebagai acuan pengganti; berkas proposal tidak diubah oleh revisi PRD ini |
| Keputusan tambahan yang disetujui: berhenti ketika kode identik | FR-12; definisi revisi 8.1; status 10.2; frekuensi 12.3 dan pilot 12.7 |
| Penguatan evaluasi: manfaat informasi feedback spesifik dibandingkan generik | T6; FR-20; P-10 opsi (a); ablasi 12.2; batas klaim 12.8 |
| Perubahan arah v1.4: spesifikasi dan standar Laravel | T1, T4, T5; FR-03, FR-07, FR-10, FR-21, FR-22; bagian 9.1.1, 10, 12.9 |
| Rekonsiliasi T2: K-1–K-4 dan K-7/K-8 | FR-07, 9.1.1, 12.5, 12.9; kriteria rubrik v4, satu cacat satu aturan, return type bebas, dasar aturan dibedakan. |
| Rekonsiliasi T2: K-5/K-6 dan DEC-T2-003 | FR-10, FR-12, FR-21/22, 10, 12.6, 12.9; wajib/saran, preservasi versi historis, applicability LV-V05 (definisi baru disahkan pada T3.2), pembekuan rubrik; implementasi dan pembekuan profil baru masih diperlukan. |
| Rekonsiliasi T2: K-9 dan P-10 | FR-15/17/20, 12.2, 12.8–12.9, 14.2; review berpasangan, sampling terstratifikasi, B generik. |
| T3.2: pengesahan dan pembekuan rubrik Laravel v4 | FR-07/17/21, 9.1, 10, 12.5–12.6, 12.9 dan P-12; LV-V05, LV-R01, atribusi LV-V01/LV-V04, manifest dan hash di bawah. |
| Pelaksanaan bertahap dalam batas waktu TA | Pembagian FR bagian 5 dan milestone bagian 16 |

**Keterlacakan pembekuan rubrik T3.2 (K-6 / P-12):**

| Artefak | Identitas / SHA-256 |
| --- | --- |
| Rubrik | `evaluation/laravel-rubric/rubrik-laravel-12-v4.md` |
| SHA-256 rubrik | `df9d17b92457ac65fc2605a3501279e3d4c395f52f3794d8f1b22d341ece42a1` |
| Catatan rapat | `evaluation/laravel-rubric/rapat-keputusan-rubrik-v3.md` |
| SHA-256 catatan rapat | `cd00fae7625a59ea24f835a8d15a1fe043dd3032c40cea3ba3b16677f9a03613` |
| Manifest | `evaluation/laravel-rubric/rubrik-laravel-12-v4.freeze.json` |
| Tanggal rapat | 2026-12-07 |
| Peserta yang tercatat | Mikhael Josua Roganda (PM); Johannes Sitorus (anggota) |
| Waktu pembekuan UTC | `2026-12-07T16:01:45+00:00` |
| Verifikasi independen | `Rubric integrity: True`; `Decision record integrity: True` |

Manifest ini mengikat rubrik dan catatan rapat, bukan versi detektor, label corpus atau konfigurasi eksperimen. Pemeriksaan hash membuktikan kecocokan byte berkas terhadap manifest, bukan independensi penilai atau kebenaran seluruh hasil penelitian. P-11, P-08 dan keputusan terbuka lainnya tetap mengikuti 14.2.

## 16. Milestone dan penanggung jawab

Jadwal berikut bersifat relatif selama 8 minggu setelah implementasi dimulai; tanggal kalender ditetapkan tim. Ini rencana kerja PRD, bukan pernyataan bahwa tahap telah selesai. Bila biaya pilot tidak muat, sesuaikan jumlah kasus/pengulangan atau keputusan ablasi sebelum pembekuan dan dokumentasikan alasannya.

| Milestone | Waktu usulan | Luaran dan gerbang selesai |
| --- | --- | --- |
| M1 — MVP dan harness | Minggu 1–3 | FR-01–14, pencatatan dasar FR-16, kontrak Laravel, profil PHP, serta controller acuan lulus. Loop normal, batas revisi, identik, dan ERROR dapat didemonstrasikan. |
| M2 — Uji pendahuluan | Minggu 4 | Pilot suhu/seed dan biaya A/B; korpus Qwen asli; pemisahan kasus/korpus; penugasan peninjau bernama; keputusan metode vendor dan konfigurasi final. |
| M3 — Evaluator dan pembekuan | Minggu 5 | FR-15–19 dan FR-20 sesuai 12.2 tersedia; profil v4 sesuai rubrik disahkan telah diimplementasikan dan diuji; evaluator `final-v3` independen, label/assertion ditinjau, protokol, konfigurasi, test dan manifest dibekukan. Tidak mulai evaluasi akhir sebelum gerbang terpenuhi. |
| M4 — Eksekusi akhir | Minggu 6–7 | Jalankan manifest beku; simpan hasil mentah dan kendala lingkungan menurut 12.8 tanpa menyetel ulang Critic. |
| M5 — Pelaporan | Minggu 8 | Analisis deskriptif per spesifikasi/kondisi/korpus, hitungan mentah, keterbatasan, dan laporan TA. |

**Versi (v1.4):** target CLI 0.6.0 bersamaan dengan paket evaluator `final-v3`; `laravel-12-v4` adalah target profil/ruleset baru, bukan fitur yang sudah selesai. Protokol komponen dan fingerprint suite diberi versi baru. Hash historis tidak diubah.

**Catatan integrasi development T2 (7 Desember 2026):** merge lokal `169a92a` mengintegrasikan main `f9a32b5` tanpa konflik. Verifikasi ruleset v1 mempertahankan hash historis. Setelah pemulihan PHP 8.3.37, suite mencatat 348 test, 341 lulus, 6 failure dan 1 skipped. Enam failure terkait fingerprint paket historis dan protocol binding; penyebab pastinya belum dikonfirmasi. Paket final-v1/v2 tidak berubah pada pemeriksaan Git; bukti ini tidak menetapkan seluruh failure sebagai regresi lama. Expected hash, assertion dan evidence historis tidak diubah. Hasil ini adalah verifikasi development dengan keterbatasan, bukan kelulusan evaluasi final.

Tim menetapkan pemilik implementasi loop, harness/test, serta evaluasi/laporan dari tiga anggota pada metadata. Peran boleh bergilir, tetapi pembuat tidak mengesahkan sendiri label atau assertion yang menjadi acuan evaluasinya. Bukti penugasan dan penyelesaian ditulis dalam manifest; dokumen ini tidak menyatakan ketersediaan atau persetujuan anggota yang belum dikonfirmasi.