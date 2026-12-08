# Analisis ketidaksesuaian detektor Laravel v4

Run utama menghasilkan 67 prediksi tidak terperiksa pada pasangan dengan acuan biner. Tujuh di antaranya adalah pelanggaran preliminary. Tingkat aturan mencatat nol FP, nol FN, dan nol galat lingkungan. Laporan JSON memuat setiap pasangan tersebut, sumber, metode dan baris sejauh bukti dapat ditelusuri, observasi, temuan, kategori sebab, program terkait, dan batas interpretasi. Kategori awal berasal dari diagnostik detektor. Tujuh pelanggaran yang belum terperiksa diperiksa langsung pada sumber.

| Kasus / aturan | Metode dan lokasi | Penyebab | Penanganan |
|---|---|---|---|
| EDGE-005 / LV-I01 | store, L30 | Write memakai `getData()`, sedangkan pemeriksaan awal menghentikan pelacakan sebelum menilai sumber argumen. | Periksa provenans penulisan secara independen dari efektivitas validasi. |
| SYN-016 / LV-I01 | store, L24 | `create($request->all())` terjadi sebelum validasi. Jalur cek urutan melewati penilaian argumen mentah. | Rekam hasil pemeriksaan provenans ketika urutan validasi gagal. |
| QWN-001 / LV-V03 | update, L44–51 | Guard 404 menghentikan inferensi sebelum deklarasi unique berbentuk konkatenasi. | Modelkan guard terminal dan evaluasi bentuk deklarasi yang didukung. |
| QWN-002 / LV-V03 | update, L44–51 | Guard 404 membatasi pemeriksaan. Ekspresi unique memakai nama Rule yang belum terikat pada impor Laravel. | Tangani guard terminal dan perluas diagnostik resolusi nama. |
| QWN-003 / LV-V03 | update, L43 | Nama Rule tanpa impor menghasilkan abstensi. Ekspresi juga tanpa argumen kolom eksplisit. | Uji resolusi nama dan parameter dengan fixture positif dan negatif. |
| QWN-008 / LV-V02 | update, L45–53 | Guard 404 mendahului array validasi yang tidak memuat `warehouse_code`. | Lanjutkan analisis setelah guard yang mengembalikan respons secara terminal. |
| QWN-008 / LV-V03 | update, L45–53 | Aturan applicable, tetapi guard membatasi cakupan dan deklarasi unique untuk `warehouse_code` absen. Atribusi juga bergantung pada REC-007. | Ratifikasi pemisahan atribusi antara LV-V02 dan LV-V03. |

## Delapan temuan baseline

| Pasangan | v3 → v4 | Hasil | Terkait rekonsiliasi provisional |
|---|---|---|---|
| EDGE-004 / LV-V04 | FP → TN | Terkoreksi. Literal filter basis data 422 tidak diperlakukan sebagai respons validasi. | Tidak |
| SYN-006 / LV-I02 | FP → TN | Terkoreksi. Pembacaan raw yang menjadi argumen simpan diatribusikan ke LV-I01. | Ya, REC-001 |
| SYN-016 / LV-I02 | FP → TN | Terkoreksi. Pembacaan sebelum validasi berada di luar kriteria pascavalidasi. | Kasus terkait REC-002, rule ini tidak menunggu ratifikasi. |
| EDGE-001 / LV-E03 | FN → TP | Terkoreksi. Alias query builder tetap dikenali sebagai mutasi melalui query. | Tidak |
| EDGE-003 / LV-I01 | FN → TP | Terkoreksi. Assignment ulang mengganti provenans variabel tervalidasi. | Tidak |
| EDGE-005 / LV-V01 | FN → TP | Terkoreksi. Membuat validator tidak membuktikan validasi berjalan. | Ya, REC-004 |
| EDGE-007 / LV-V03 | NOT_EVALUATED → TP | Baru diperiksa. Kolom unique salah terdeteksi. | Tidak |
| QWN-008 / LV-V03 | NOT_EVALUATED → NOT_EVALUATED | Tetap belum terperiksa. | Ya, REC-007 |

Pada tingkat controller, EDGE-004, SYN-001, SYN-014 dan SYN-018 memiliki acuan COMPLIANT dan prediksi NOT_EVALUATED. Pemetaan applicability untuk aturan individual menghasilkan prediksi nonbiner dan aturan agregasi baseline mengharuskan prediksi biner lengkap untuk menyatakan controller COMPLIANT apabila tidak ada pelanggaran. Cakupan tingkat controller tetap eksploratif dengan P-11 terbuka.

Bukti berada di `work/laravel-t3-review/component-detector-v4-error-analysis/error-analysis-v4.json` dan manifest yang mengikat hasil evaluasi, perbandingan serta catatan pemeriksaan sumber. Snapshot preliminary tetap terkunci. Pemeriksaan teknis berbantuan AI tidak menetapkan acuan manusia independen atau ratifikasi.

## Hasil analisis setelah iterasi formatif 02

EDGE-005/LV-I01 dan SYN-016/LV-I01 terdeteksi sebagai pelanggaran pada iterasi 02. Provenans argumen simpan kini diperiksa sesudah mencatat urutan penulisan. Empat fixture terpisah meliputi write mentah, data dari validator yang belum dijalankan, sumber yang tidak dapat dibuktikan, dan kontrol tervalidasi. Status dan bukti iterasi disimpan terpisah.

Lima pelanggaran yang belum diperiksa berasal dari empat controller Qwen. Tiga melibatkan guard 404 sebelum deklarasi validasi update, sedangkan QWN-003 menggunakan nama Rule tanpa impor Laravel dan tanpa argumen kolom eksplisit. QWN-008 memuat dua baris keputusan preliminary yang terkait deklarasi field unik absen dan atribusi REC-007. Seluruh 65 abstensi dengan acuan biner dan delapan tindak lanjut baseline tersimpan di `component-detector-v4-error-analysis-iteration-02/error-analysis-v4.json` dengan SHA-256 `f608a891a1dadc9c456dff6dd9b1ec692291541ea3e79e72754ec81019cda7c3`. Klasifikasi delapan pasangan baseline dan empat abstensi tingkat controller sama pada kedua run.
