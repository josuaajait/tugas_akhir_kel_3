# Draf Bab 5: Kalimat Hasil, Batas Klaim, dan Persiapan Sidang

**Status:** DRAF. Disusun Claude (asisten AI) pada 6 Desember 2026 dari audit 6 Desember 2026 (V-01–V-07) dan bukti di repo. Belum ditinjau tim maupun pembimbing. Semua angka di bawah adalah hasil **development**. Evaluasi sumatif v3 belum ada.

## 1. Putusan umum

TA ini dapat mempertahankan kontribusi **rancang bangun dan evaluasi formatif** Critic Agent dalam lingkungan artifisial (DSR/FEDS). Bukti yang ada belum cukup untuk tiga hal:

1. Critic meningkatkan kepatuhan Laravel menurut penilaian independen.
2. Umpan balik spesifik menyebabkan perbaikan pada profil Laravel.
3. Hasil berlaku di luar kasus pengembangan.

## 2. Kalimat siap pakai per temuan audit

| Temuan | Kalimat untuk Bab 5 |
| --- | --- |
| V-01 Penilaian kepatuhan belum independen | "Kepatuhan yang dilaporkan menunjukkan hasil pemeriksaan profil penelitian. Ketepatan aturan berbasis token terhadap penilaian independen atas kode akhir belum diukur." |
| V-02 Definisi LOLOS berubah | "Hasil sebelum dan sesudah perubahan definisi disajikan menurut versi protokol. Evaluasi sumatif terhadap definisi gabungan fungsi dan kepatuhan belum tersedia." |
| V-03 Isolasi dan pemisahan data | "Rekonstruksi prompt T1 mendukung isolasi test acuan pada jalur model. Independensi desain evaluator terbatas karena sebagian logika assertion digunakan bersama dan kasus pengembangan telah dipakai untuk penyetelan." |
| V-04 A/B | "Perubahan awal–akhir menunjukkan perubahan selama loop. Kontribusi kausal umpan balik spesifik pada profil Laravel belum diestimasi." |
| V-05 Sampel kecil, label draf | "Metrik deteksi bersifat deskriptif untuk korpus development berlabel draf. Akurasi pada keluaran Qwen yang disisihkan dan pada aturan LV belum dapat diestimasi." |
| V-06 Empat lintasan T1 | "Critic menghasilkan diagnosis yang dapat ditelusuri serta merekam perbaikan maupun regresi. Empat run development belum memisahkan pengaruh model, isi umpan balik, dan kebijakan penghentian." |
| V-07 Review manusia dan pengguna | "Penelitian menunjukkan kelayakan teknis dalam lingkungan artifisial. Review manusia atas paket final dan manfaat dalam pekerjaan pengembang sehari-hari belum selesai dievaluasi." |

## 3. Tiga panel hasil (jangan dicampur)

### Panel A: Historis `spec-v1` (definisi LOLOS lama)

| Korpus komponen `spec-v1` | Mentah / layak | TP / FP / TN / FN | Precision | Recall | FPR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sintetis | 10 / 10 | 6 / 0 / 2 / 2 | 6/6 (100%) | 6/8 (75%) | 0/2 (0%) |
| Qwen formatif | 6 / 5 | 3 / 0 / 2 / 0 | 3/3 (100%) | 3/3 (100%) | 0/2 (0%) |
| Qwen held-out | 0 / 0 | — | N/A | N/A | N/A |

- Label masih draf berbantuan AI. Dua FN sintetis adalah pelanggaran `reference_only` (`max:80` pada `title`, `min:1` pada `pages`) dan tetap masuk penyebut recall.
- Satu pasangan A/B development (products): kandidat awal sama dengan skor acuan 31/33. A mencapai 33/33 setelah 1 revisi. B tetap 31/33 dan berhenti `identical_code`. Ini **satu observasi**, bukan bukti efek.

### Panel B: Development profil Laravel

T1 memakai `laravel-12-v1`, suhu 0,2, seed 42: 4 run, 10 revisi, 0 ERROR, **0/4 LOLOS**, `identical_code` 2/4 run.

| Resource | Test internal awal → akhir | Temuan standar v1 awal → akhir | Catatan |
| --- | ---: | ---: | --- |
| Products | 14/14 → 10/14 | 18 → 3 | Regresi: 4 test update gagal terkait `Rule` yang tidak ter-import. Revisi ke-3 identik. |
| Books | 12/12 → 12/12 | 14 → 1 | Tersisa `ordered_imports` (Pint), sudah dikirim dua kali. |
| Inventory | 11/16 → 11/16 | 18 → 18 | 5 kegagalan dinamis mengisi semua slot umpan balik. Revisi ke-1 identik. |
| Notes | 13/14 → 14/14 | 16 → 2 | `destroy` membaik. Tersisa 2 temuan Pint. |

- **Hitung ulang dengan ruleset lebih baru (kode yang sama, tanpa generasi Qwen baru):** temuan token v1 63 → v2 45 (LV-E01 36 → 18) → v3 46. v3 menambah satu temuan LV-R01 nyata, yaitu `return response()->status(204)` di Notes percobaan 0, yang luput di v1/v2. Angka ini **tidak** menunjukkan apa yang akan dihasilkan Qwen jika menerima umpan balik versi baru.
- **T5 (offline):** dengan batas 5, terkirim 41/108 temuan. Semua 14/14 temuan dinamis terkirim. 67 temuan terpotong, semuanya LV/Pint. G06 membawa 108/108 temuan dengan prompt rata-rata 70,16% lebih besar dari baseline.
- **T4:** controller kesiapan `readiness-v3` memenuhi aturan v2, Pint, dan test kesiapan: products 21/21, books 27/27, inventory_items 46/46. Ini membuktikan ketiga syarat **bisa** dipenuhi bersama, bukan bahwa Qwen mampu memenuhinya.

### Panel C: Sumatif v3

**Belum tersedia.** Panel ini menunggu pembekuan rubrik, review, protokol, model, suite, ruleset, image, dan manifest, lalu eksekusi penuh.

## 4. Klaim: aman / perlu dilunakkan / belum boleh

| Status | Rumusan |
| --- | --- |
| **Aman** | "Pada empat run development `laravel-12-v1`, loop selesai tanpa ERROR, seluruh run berakhir BELUM LOLOS, dan dua berhenti karena kode identik." |
| **Aman** | "Tiga controller kesiapan memenuhi aturan `laravel-12-v2`, Pint, dan test kesiapan. T1 dan T5 mengungkap temuan berulang serta informasi yang terpotong dari umpan balik." |
| **Aman** | "Ruleset berversi memungkinkan perbaikan detektor tanpa mengubah hasil lama. Contohnya, LV-E01 tidak lagi dihitung ganda (v2) dan respons non-JSON tertangkap (v3)." |
| **Perlu dilunakkan** | "Critic berguna untuk diagnosis dan keterlacakan pada kasus yang diperiksa." Sertakan Notes yang membaik, Products yang regresi, dan contoh umpan balik. |
| **Perlu dilunakkan** | "Precision teramati 6/6 (sintetis) dan 3/3 (Qwen formatif) untuk profil lama berdasarkan label draf." Selalu sertakan recall, FPR, dan jumlah kontrol benar. |
| **Perlu dilunakkan** | "Evaluator acuan dipisahkan dari prompt dan loop saat menilai kandidat. Sebagian logika assertion dan desain kasus digunakan bersama." |
| **Belum boleh** | "Critic memastikan kepatuhan terhadap semua standar Laravel." / "FPR pada kode Qwen nol." / "Grouped feedback meningkatkan keberhasilan revisi." |
| **Belum boleh** | "A/B membuktikan umpan balik spesifik efektif pada profil baru." / "712/712 membuktikan efektivitas model." / "Evaluasi sumatif v3 telah selesai." |

Untuk aturan yang berstatus **pilihan proyek** di rubrik (mis. LV-G05 array vs string, LV-E01 `findOrFail` vs `find`+`abort`, LV-R01 `json()` vs mengembalikan array), tulis "melanggar profil penelitian", bukan "tidak sesuai Laravel".

## 5. Tiga pertanyaan penguji tersulit: inti jawaban

1. **"Kalau Critic yang menentukan aturan dan juga mengumumkan LOLOS, siapa yang bisa membuktikan Critic salah?"**
   Untuk fungsi, suite acuan bisa membantah putusan internal. Dua FN `reference_only` di korpus lama menunjukkan hal ini. Untuk aturan LV, T2 baru mengonfirmasi dasar rujukannya. LOLOS adalah putusan profil. Ketepatannya diukur lewat label T3 dan review kode akhir yang independen dari prediksi (PRD v1.4 §12.9). Contoh konkret bahwa Critic bisa salah dan bisa dikoreksi: LV-R01 di v1/v2 meloloskan `response()->status(204)`.

2. **"Kalau hasilnya 0/4, apa kontribusi yang tetap berdiri?"**
   Loop nyata berjalan, menghasilkan diagnosis yang bisa diverifikasi, dan memperlihatkan kapan sasaran fungsi dan gaya bergerak berbeda. Notes mencapai 14/14 test internal tetapi gagal Pint. Products kehilangan 4 test saat temuan standarnya turun. Efektivitas perbaikan bersih tetap pertanyaan empiris.

3. **"Apa bukti umpan balik spesifik yang membantu, bukan sekadar kesempatan kedua atau pemberitahuan aturan yang tersembunyi?"**
   Bukti terdekat hanya satu pasangan products lama (A 33/33, B 31/33). Untuk profil baru, tim harus memilih pertanyaan A/B (PRD v1.4 P-10) dan membekukannya sebelum hasil dilihat.
