# Evaluasi Baseline Detector Laravel v3

## 1. Identitas Evaluasi

- Tahap: T3.7.A
- Tanggal evaluasi: 8 Desember 2026
- Corpus: laravel-12-v1-development
- Profil detector: laravel-12-v3
- Rubrik acuan: laravel-12-v4
- Branch: johannes-t3-corpus
- Status: EXPLORATORY_EVALUATION_ONLY
- Jenis evaluasi: CROSS_VERSION_DEVELOPMENT_BASELINE
- Ground truth finalized: False
- Independent review completed: False
- Held-out corpus: False
- Summative evaluation: False

## 2. Tujuan

Evaluasi bertujuan mengukur kesesuaian hasil deteksi Critic Agent Laravel v3 terhadap preliminary labels berdasarkan rubrik Laravel v4.

Evaluasi digunakan untuk mengidentifikasi kelemahan implementasi detector, keterbatasan cakupan pemeriksaan, dan kebutuhan pengembangan detector v4.

Evaluasi tidak dimaksudkan sebagai pengukuran akurasi independen atau evaluasi sumatif penelitian.

## 3. Lingkungan Pengujian

| Komponen | Versi |
|---|---|
| Python | 3.13.7 |
| PHP | 8.3.37 |
| Docker | 29.9.2 |
| Laravel Pint | 1.32.3 |
| Pint preset | laravel |
| Detector | laravel-12-v3 |

Commit batch runner:

`bd3b1009201b4d3ae183de9c8533c83f1477e2b0`

Commit evaluator:

`90fc8c07a8435937c263187064f5497317ec418e`

Docker image fingerprint:

`sha256:3f608763fb4d4eb12e7b13bdfe43ab5b8fa9d64512ed323347ea8f704c5fdd80`

## 4. Komposisi Corpus

| Origin | Controller | Pasangan aturan |
|---|---:|---:|
| Synthetic | 25 | 550 |
| Edge case | 8 | 176 |
| Qwen | 12 | 264 |
| Total | 45 | 990 |

Seluruh controller diperiksa berdasarkan 22 aturan.

Source code controller dan spesifikasi dipertahankan tanpa perubahan. Integritas sumber diverifikasi melalui SHA-256.

## 5. Distribusi Label Acuan dan Prediksi

| Status | Label acuan | Prediksi |
|---|---:|---:|
| COMPLIANT | 855 | 678 |
| VIOLATED | 62 | 60 |
| NOT_APPLICABLE | 53 | - |
| UNDETERMINED | 20 | - |
| NOT_EVALUATED | - | 252 |
| ERROR | - | 0 |
| Total | 990 | 990 |

Label acuan berasal dari preliminary review berbantuan AI yang telah dikunci sebelum baseline dijalankan.

Prediksi dihasilkan tanpa memberikan label acuan kepada detector. Controller tidak dieksekusi dan pengujian perilaku dinamis tidak dilakukan.

## 6. Metode Evaluasi

Pelanggaran aturan ditetapkan sebagai kelas positif.

Confusion matrix complete-case menggunakan pasangan dengan label acuan dan prediksi biner.

- True Positive: acuan VIOLATED dan prediksi VIOLATED.
- False Positive: acuan COMPLIANT dan prediksi VIOLATED.
- True Negative: acuan COMPLIANT dan prediksi COMPLIANT.
- False Negative: acuan VIOLATED dan prediksi COMPLIANT.

Label NOT_APPLICABLE dan UNDETERMINED dikecualikan dari confusion matrix.

Prediksi NOT_EVALUATED dan ERROR tidak dianggap sebagai COMPLIANT atau True Negative.

Full reference recall dihitung dengan membagi True Positive dengan seluruh pelanggaran acuan, termasuk pelanggaran yang tidak memperoleh prediksi biner.

Prediction coverage dihitung berdasarkan jumlah pasangan yang masuk confusion matrix dibagi jumlah acuan biner.

Overall scored coverage dihitung berdasarkan jumlah pasangan yang masuk confusion matrix dibagi seluruh pasangan.

Metrik dengan denominator nol dinyatakan sebagai N/A.

## 7. Hasil Rule-Level Evaluation

### Confusion Matrix

| Acuan | Prediksi VIOLATED | Prediksi COMPLIANT |
|---|---:|---:|
| VIOLATED | 57 | 3 |
| COMPLIANT | 3 | 675 |

### Metrik

| Metrik | Numerator/Denominator | Nilai |
|---|---|---:|
| Precision | 57/60 | 95.0000% |
| Recall | 57/60 | 95.0000% |
| Full reference recall | 57/62 | 91.9355% |
| FPR | 3/678 | 0.4425% |
| F1-score | 114/120 | 95.0000% |
| Accuracy | 732/738 | 99.1870% |
| Prediction coverage | 738/917 | 80.4798% |
| Overall scored coverage | 738/990 | 74.5455% |

### Pengecualian

| Kategori | Jumlah |
|---|---:|
| Reference NOT_APPLICABLE | 53 |
| Reference UNDETERMINED | 20 |
| Binary reference NOT_EVALUATED | 179 |
| Binary reference ERROR | 0 |
| Total | 252 |

Sebanyak 738 pasangan masuk confusion matrix.

Dari 62 pelanggaran acuan, 57 terdeteksi, tiga diprediksi COMPLIANT, dan dua berstatus NOT_EVALUATED.

Dengan demikian, lima pelanggaran acuan tidak berhasil diidentifikasi sebagai VIOLATED.

## 8. Hasil Code-Level Evaluation

Target klasifikasi eksploratif adalah keberadaan minimal satu pelanggaran pada seluruh aturan dalam cakupan evaluasi.

Target ini belum merupakan kebijakan evaluasi final P-11 dan tidak menentukan kelulusan controller berdasarkan seluruh aturan wajib serta pengujian perilaku.

### Confusion Matrix

| Acuan | Prediksi VIOLATED | Prediksi COMPLIANT |
|---|---:|---:|
| VIOLATED | 38 | 0 |
| COMPLIANT | 1 | 0 |

### Metrik

| Metrik | Numerator/Denominator | Nilai |
|---|---|---:|
| Precision | 38/39 | 97.4359% |
| Recall | 38/38 | 100.0000% |
| Full reference recall | 38/41 | 92.6829% |
| FPR | 1/1 | 100.0000% |
| F1-score | 76/77 | 98.7013% |
| Accuracy | 38/39 | 97.4359% |
| Prediction coverage | 39/45 | 86.6667% |
| Overall scored coverage | 39/45 | 86.6667% |

Sebanyak 39 controller masuk confusion matrix dan enam controller berstatus NOT_EVALUATED.

FPR sebesar 100% berasal dari satu false positive dengan denominator satu. Nilai ini harus ditafsirkan dengan mempertimbangkan ukuran sampel negatif yang sangat kecil.

Recall complete-case sebesar 100% tidak mencakup tiga controller dengan pelanggaran acuan yang berstatus NOT_EVALUATED.

## 9. Evaluasi Per Aturan

| Rule | TP | FP | TN | FN | Uncovered violations | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| LV-S01 | 1 | 0 | 44 | 0 | 0 | 100.00% |
| LV-S02 | 1 | 0 | 43 | 0 | 0 | 100.00% |
| LV-S03 | 1 | 0 | 43 | 0 | 0 | 100.00% |
| LV-S04 | 1 | 0 | 42 | 0 | 0 | 97.73% |
| LV-S05 | 1 | 0 | 41 | 0 | 0 | 95.45% |
| LV-S06 | 1 | 0 | 42 | 0 | 0 | 97.73% |
| LV-S07 | 1 | 0 | 41 | 0 | 0 | 95.45% |
| LV-V01 | 1 | 0 | 36 | 1 | 0 | 86.36% |
| LV-V02 | 2 | 0 | 0 | 0 | 0 | 4.55% |
| LV-V03 | 4 | 0 | 0 | 0 | 2 | 11.11% |
| LV-V04 | 1 | 1 | 36 | 0 | 0 | 86.36% |
| LV-V05 | 0 | 0 | 0 | 0 | 0 | N/A |
| LV-I01 | 3 | 0 | 34 | 1 | 0 | 86.36% |
| LV-I02 | 1 | 2 | 35 | 0 | 0 | 86.36% |
| LV-E01 | 7 | 0 | 31 | 0 | 0 | 86.36% |
| LV-E02 | 1 | 0 | 37 | 0 | 0 | 86.36% |
| LV-E03 | 1 | 0 | 36 | 1 | 0 | 86.36% |
| LV-R01 | 3 | 0 | 35 | 0 | 0 | 86.36% |
| LV-R02 | 1 | 0 | 37 | 0 | 0 | 86.36% |
| LV-R03 | 1 | 0 | 37 | 0 | 0 | 86.36% |
| LV-G01 | 19 | 0 | 25 | 0 | 0 | 100.00% |
| LV-G05 | 5 | 0 | 0 | 0 | 0 | 11.36% |
| Total | 57 | 3 | 675 | 3 | 2 | 80.48% |

Coverage keseluruhan dihitung secara micro-aggregation, bukan rata-rata coverage setiap aturan.

## 10. Analisis False Positive

### FP-01 — EDGE-004 / LV-V04

Source controller menggunakan `Product::where('price', 422)` pada method index.

Nilai 422 merupakan nilai filter database, bukan status HTTP untuk kegagalan validasi.

Implementasi pada critic_agent/laravel_rules.py mendeteksi literal integer 422 tanpa memastikan konteks semantiknya sebagai status respons.

Perbaikan v4 perlu membatasi deteksi pada penanganan kegagalan validasi dan posisi argumen status respons yang relevan.

### FP-02 — SYN-006 / LV-I02

Source controller menyimpan `$request->all()` setelah validasi.

Detector v3 mencatat pelanggaran LV-I01 dan LV-I02. Preliminary review mengatribusikan cacat yang sama pada LV-I01 berdasarkan kebijakan K-1.

Perbaikan v4 membutuhkan atribusi cacat yang konsisten agar satu operasi penyimpanan input mentah tidak dihitung berulang.

Interpretasi preliminary pada kasus ini masih membutuhkan ratifikasi tim.

### FP-03 — SYN-016 / LV-I02

Source controller menjalankan `Product::create($request->all())` sebelum pemanggilan validasi.

Implementasi v3 memeriksa pembacaan input mentah tanpa membatasi pemeriksaan pada posisi setelah validasi efektif.

Perbaikan v4 perlu memperhatikan urutan eksekusi serta membedakan pembacaan input mentah, efektivitas validasi, dan sumber data yang disimpan.

Interpretasi preliminary pada kasus ini masih membutuhkan ratifikasi tim.

## 11. Analisis False Negative

### FN-01 — EDGE-001 / LV-E03

Record dicari menggunakan findOrFail, tetapi operasi delete dilakukan melalui query builder terpisah:

`$query = Product::whereKey($id);`

`$query->delete();`

Detector v3 memeriksa rantai pemanggilan statis secara langsung dan belum melacak asal variabel query builder.

Perbaikan v4 memerlukan pelacakan provenance receiver untuk membedakan instance model dengan query builder.

### FN-02 — EDGE-003 / LV-I01

Variabel `$validated` awalnya berasal dari hasil validasi, kemudian ditimpa dengan array literal sebelum digunakan pada Product::create.

Implementasi v3 mengenali nama variabel tervalidasi tanpa membatalkan statusnya setelah penugasan ulang.

Perbaikan v4 memerlukan pelacakan provenance data dan invalidasi status variabel setelah reassignment.

### FN-03 — EDGE-005 / LV-V01

Validator dibuat menggunakan Validator::make, tetapi input disimpan melalui getData tanpa memastikan validasi telah dijalankan.

Detector v3 mengenali keberadaan pemanggilan Validator::make sebagai entry point validasi.

Perbaikan v4 harus membedakan pembuatan validator dengan pelaksanaan validasi efektif sebelum operasi penyimpanan.

## 12. Analisis Uncovered Violations

### UV-01 — EDGE-007 / LV-V03

Field sku menggunakan Rule::unique dengan argumen kolom name.

Detector v3 memeriksa bentuk ignore dan provenance model, tetapi belum memverifikasi kesesuaian tabel dan kolom terhadap spesifikasi.

Tidak adanya temuan LV-V03 menyebabkan adapter memberi NOT_EVALUATED karena penyelesaian pemeriksaan kondisional tidak dapat dipastikan.

Perbaikan v4 memerlukan validasi tabel, kolom, sumber argumen ignore, dan status penyelesaian pemeriksaan.

### UV-02 — QWN-008 / LV-V03

Field warehouse_code yang memiliki ketentuan unique pada spesifikasi tidak dimasukkan dalam aturan validasi update.

Detector v3 hanya memeriksa unique field yang tersedia dalam array validasi. Field yang hilang tercatat melalui LV-V02, tetapi tidak menghasilkan temuan LV-V03.

Perbaikan v4 harus menentukan applicability dan cakupan pemeriksaan berdasarkan spesifikasi terikat.

Pemisahan atribusi pelanggaran LV-V02 dan LV-V03 pada kasus ini masih memerlukan ratifikasi tim.

## 13. Code-Level Disagreements

| Case | Reference | Prediction | Category |
|---|---|---|---|
| EDGE-001 | VIOLATED | NOT_EVALUATED | NOT_EVALUATED |
| EDGE-003 | VIOLATED | NOT_EVALUATED | NOT_EVALUATED |
| EDGE-004 | COMPLIANT | VIOLATED | FP |
| EDGE-007 | VIOLATED | NOT_EVALUATED | NOT_EVALUATED |
| SYN-001 | COMPLIANT | NOT_EVALUATED | NOT_EVALUATED |
| SYN-014 | COMPLIANT | NOT_EVALUATED | NOT_EVALUATED |
| SYN-018 | COMPLIANT | NOT_EVALUATED | NOT_EVALUATED |

Agregasi tingkat controller dapat menyembunyikan kesalahan pada tingkat aturan. Controller yang memiliki pelanggaran lain yang terdeteksi dapat tetap menjadi True Positive walaupun terdapat pelanggaran tertentu yang terlewat.

## 14. Analisis Coverage

Coverage terendah terdapat pada LV-V02, LV-V03, dan LV-G05.

Adapter v3 tidak menetapkan status COMPLIANT pada pemeriksaan kondisional yang penyelesaiannya belum dapat dibuktikan dari antarmuka hasil detector.

Coverage yang rendah tidak selalu berarti detector sama sekali tidak menjalankan pemeriksaan. Kondisi tersebut juga dapat berasal dari keterbatasan representasi hasil dan kebijakan normalisasi konservatif.

LV-V05 tidak memiliki pasangan acuan biner yang dapat digunakan dalam evaluasi saat ini. Coverage dan performanya tidak dapat disimpulkan dari corpus tersebut.

Pemeriksaan LV-S01 dan LV-G01 mencapai coverage 100% terhadap acuan biner. Namun, referensi dan detector menggunakan alat PHP lint dan Pint yang sama sehingga hasilnya merupakan kesesuaian alat, bukan bukti akurasi independen.

## 15. Kebutuhan Pengembangan Detector v4

| ID | Kebutuhan | Prioritas teknis |
|---|---|---|
| DEV-V4-01 | Deteksi efektivitas validasi sebelum penyimpanan | High |
| DEV-V4-02 | Pemeriksaan tabel, kolom, dan model pada unique rule | High |
| DEV-V4-03 | Pemeriksaan cakupan seluruh field spesifikasi | High |
| DEV-V4-04 | Applicability nullable berdasarkan kontrak input | High |
| DEV-V4-05 | Pelacakan provenance dan reassignment data | High |
| DEV-V4-06 | Pelacakan receiver instance model dan query builder | Medium |
| DEV-V4-07 | Deteksi respons validasi berdasarkan konteks | Medium |
| DEV-V4-08 | Atribusi cacat dan urutan pembacaan input | Medium |
| DEV-V4-09 | Status penyelesaian pemeriksaan setiap aturan | High |
| DEV-V4-10 | Pelaporan bagian mandatory dan advisory aturan mixed | High |

Prioritas merupakan rekomendasi pengembangan berdasarkan hasil baseline dan kebutuhan rubrik v4, bukan perubahan klasifikasi mandatory/advisory yang sudah disahkan.

Implementasi tidak boleh mengandalkan case ID, nama controller tertentu, atau label acuan untuk menghasilkan prediksi.

## 16. Hasil Pengujian dan Audit

| Pemeriksaan | Hasil |
|---|---|
| Unit testing batch runner | 12/12 PASS |
| Unit testing evaluator | 14/14 PASS |
| Regression testing tooling T3 | 144/144 PASS |
| Integritas controller dan spesifikasi | 45/45 PASS |
| Integritas file hasil deteksi | 45/45 PASS |
| Matriks prediksi | 990/990 PASS |
| Konsistensi pasangan evaluasi | 990/990 PASS |
| Checksum input dan output evaluasi | PASS |
| Checksum source evaluator | PASS |
| Audit metrik rule-level | PASS |
| Audit metrik code-level | PASS |
| Static environment errors | 0 |
| Baseline execution exit code | 0 |
| Evaluation exit code | 0 |
| Audit exit code | 0 |

Pengujian 144/144 mencakup 12 unit test batch runner dan 14 unit test evaluator.

Enam kegagalan historis pada main Python suite belum diselesaikan. Full repository suite belum dijalankan ulang setelah implementasi baseline.

## 17. Lokasi Bukti

Direktori hasil deteksi:

`work/laravel-t3-review/component-baseline-v3/`

- cases/
- pint/
- predictions-v3.json
- run-manifest.json

Direktori hasil evaluasi:

`work/laravel-t3-review/component-baseline-v3-evaluation/`

- evaluation-v3.json
- evaluation-manifest.json

## 18. Fingerprint Bukti

| Artefak | SHA-256 |
|---|---|
| corpus.json | `2c0aa608fca902dbfdddc4c4bc3da28ee5b5737510c14c3cd7b468b40628a006` |
| preliminary-labels.json | `451e0e9888c1f14a1aaa5a27bd96f45e35524f0651ce3f3f41e462f704b72db8` |
| lock-manifest.json | `d1c19b1912c08130e324c2e5979118f72bb73f1836c2238616d1da304d5a5348` |
| predictions-v3.json | `9e7018de937b846dc6effa2d3d06cf1e21422148cf89e62ec2de90c62bbf53a6` |
| run-manifest.json | `d058b55ea68005aa848c4b00248328317a074c21e3c4483c991e3890845b8a7e` |
| evaluation-v3.json | `9c1d5e5d78ab34fde3985f540a5a482eab0271f4b66287dfe147a0b142d02f09` |
| evaluation-manifest.json | `4c2f3998ebc99b13095800ab98e62e9c5c7871861091508f4eebff826392ce49` |
| Batch runner | `ac2d175c4fb85b226374d436bca2501e8a7074979571d709a589dc8f29ef5dc9` |
| Evaluator | `6cfcd6102537cc6946463489a9fdc3694fddb3bf6ff4ca5339a3ed8dfea19984` |

Fingerprint tersebut mengidentifikasi artefak aktual yang digunakan dalam evaluasi baseline.

Penyimpanan fingerprint tidak menggantikan kebutuhan pengarsipan dan backup file bukti.

## 19. Keterbatasan Penelitian

- Corpus merupakan development corpus, bukan held-out corpus.
- Label acuan merupakan preliminary labels berbantuan AI.
- Independent human review belum selesai.
- Empat rekonsiliasi masih membutuhkan ratifikasi tim.
- Detector v3 dibandingkan dengan rubrik v4 yang memiliki perbedaan interpretasi.
- Evaluasi menggunakan complete-case metrics yang harus dibaca bersama coverage dan full reference recall.
- Accuracy rule-level sebesar 99.1870% hanya berlaku pada 738 pasangan yang masuk confusion matrix.
- Distribusi kelas tidak seimbang.
- Kesepakatan PHP lint dan Pint bukan bukti akurasi independen.
- Pengujian perilaku dinamis tidak dilakukan.
- Target agregasi code-level final P-11 belum disahkan.
- Perbaikan detector berdasarkan corpus ini harus diperlakukan sebagai pengembangan formatif, bukan validasi generalisasi.
- Hasil pengujian detector v4 pada corpus yang sama tidak dapat menggantikan evaluasi independen pada data baru.
- Audit metrik utama telah dilakukan, tetapi belum merupakan audit menyeluruh terhadap setiap agregasi per aturan dan seluruh provenance environment.

## 20. Kesimpulan

Detector Laravel v3 menghasilkan 990 prediksi terhadap 45 controller dan 22 aturan.

Evaluasi rule-level menghasilkan 57 True Positive, tiga False Positive, 675 True Negative, dan tiga False Negative. Sebanyak dua pelanggaran acuan tidak memperoleh prediksi biner.

Precision dan recall complete-case mencapai 95%, dengan full reference recall sebesar 91.9355% serta prediction coverage sebesar 80.4798%.

Analisis menemukan keterbatasan pada efektivitas validasi, provenance data, provenance objek Eloquent, pemeriksaan unique, atribusi cacat, konteks respons HTTP, dan pelaporan coverage.

Hasil baseline digunakan sebagai dasar pengembangan detector Laravel v4 dengan mempertahankan source controller, label acuan, dan implementasi detector historis.

Status akhir evaluasi: EXPLORATORY_EVALUATION_ONLY.

Ground truth final, evaluasi independen, dan evaluasi sumatif belum dinyatakan selesai.