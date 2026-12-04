# Protokol Pelabelan Korpus T3

## 1. Ruang Lingkup

Evaluasi mencakup 22 aturan profil laravel-12-v1
berdasarkan dokumentasi aturan dan hasil review T2.

LV-V05 belum dapat dievaluasi dengan spesifikasi MVP
karena seluruh field wajib menggunakan required.

LV-V03 tidak berlaku pada spesifikasi tanpa field unique.

## 2. Ground Truth

Setiap pasangan kasus dan aturan menggunakan label:

- COMPLIANT: memenuhi aturan.
- VIOLATED: melanggar aturan.
- NOT_APPLICABLE: aturan tidak relevan.
- UNDETERMINED: label belum dapat dipastikan.

Setiap label harus mempunyai alasan, referensi,
identitas pelabel, dan tanggal pemeriksaan sebenarnya.

## 3. Independensi

- Label dibuat sebelum menjalankan prediksi Critic.
- Pelabel membaca controller, spesifikasi, dan sumber aturan.
- Label AI hanya merupakan usulan, bukan ground truth final.
- Kasus sintetis memerlukan pemeriksaan manusia.
- Reviewer independen tidak melihat hasil Critic atau
  usulan label sebelum memberikan labelnya.
- Paket review menggunakan ID kasus netral dan tidak
  menyertakan informasi target mutasi.
- Keluaran Qwen T1 ditinjau oleh anggota tim yang belum
  melihat hasil pemeriksaan T1, jika tersedia.
- Paparan hasil sebelumnya wajib dilaporkan.

## 4. Multi-label

Satu controller dapat melanggar beberapa aturan.
Pelabel tidak boleh hanya memeriksa aturan target.

Jika sintaks tidak valid sehingga aturan lain tidak dapat
ditentukan secara andal, gunakan UNDETERMINED.

## 5. Hasil Prediksi

NOT_EVALUATED digunakan ketika pemeriksaan Critic
dilewati, misalnya akibat kegagalan struktur.

ERROR dicatat terpisah dari hasil prediksi.

NOT_APPLICABLE, UNDETERMINED, NOT_EVALUATED,
dan ERROR tidak otomatis menjadi True Negative.

Jumlah dan alasan pengecualian dilaporkan secara terpisah.

## 6. Metrik

- Precision = TP / (TP + FP).
- Recall = TP / (TP + FN).
- FPR = FP / (FP + TN).

Denominator nol dilaporkan sebagai N/A.

Metrik dihitung per aturan dan per kelompok asal kasus.
Controller identik dengan spesifikasi yang sama tidak
dihitung berulang.

## 7. Pembekuan

Korpus dibekukan setelah pelabelan dan review selesai.
Kode, spesifikasi, label, protokol, dan checksum disimpan
sebelum prediksi Critic untuk evaluasi dijalankan.

Perubahan setelah pembekuan harus menggunakan versi baru.

## 8. Keamanan

Kode kandidat tidak dieksekusi menggunakan PHP host.
Host PHP hanya digunakan untuk lint dan tokenisasi.
Pint dan eksekusi dinamis dilakukan melalui Docker.
