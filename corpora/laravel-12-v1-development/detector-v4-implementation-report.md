# Implementasi detektor Laravel v4

T3.7.B menambahkan profil pengembangan `laravel-12-v4` sebagai pilihan eksplisit. Registry mempertahankan profil `spec-v1` dan Laravel v1–v3. Profil default tetap `laravel-12-v3`. Implementasi awal dari `5a31a82` digunakan sebagai dasar, dengan 33 tes awal yang tetap dipertahankan. [Rubrik Laravel v4](../../evaluation/laravel-rubric/rubrik-laravel-12-v4.md)

## Audit implementasi awal

Implementasi awal sudah memisahkan tingkat aturan, menginisialisasi hasil per ID, dan memakai lint serta tokenizer PHP. Pemeriksaan struktur, bentuk return, dan binding awal receipt Pint menyediakan dasar yang dapat digunakan kembali. Cakupan yang masih parsial meliputi penugasan ulang sumber data, alias pembangun query, identitas tabel dan kolom pada unique, pemeriksaan flow manual, dan konteks status HTTP. Sebagian cabang awal mengandalkan pola kemunculan pemanggilan tanpa membuktikan urutan menuju operasi penulisan. Pemeriksaan berbasis nama dan pencocokan dangkal memberi risiko FP pada literal atau pemanggilan yang tidak terkait, serta FN pada penugasan ulang dan receiver yang diteruskan lewat variabel lokal.

## Keluaran dan kebijakan

| Kelompok | ID atau bagian |
|---|---|
| Wajib | LV-S01, LV-S02, LV-S03, LV-V02, LV-V03, LV-V05, LV-R02, LV-R03 |
| Saran | LV-S04, LV-S06, LV-S07, LV-V04, LV-I01, LV-I02, LV-E01, LV-E02, LV-E03, LV-R01, LV-G01, LV-G05 |
| Campuran | LV-S05 `public` wajib dan `non-static` saran. LV-V01 `core` wajib dan `method` saran. |

Setiap hasil mencatat ID, kategori, status, alasan, dan temuan. Aturan campuran menyimpan status komponen. Pemeriksaan semantik tambahan menyimpan observasi tindakan, baris, dan alasan yang dapat ditelusuri. Fakta positif yang diperlukan harus terbukti dalam konstruksi yang didukung. Ketiadaan temuan saja tidak menghasilkan `COMPLIANT`. Kode yang tidak dapat diperiksa secara meyakinkan dapat menghasilkan `NOT_EVALUATED`. `NOT_APPLICABLE` mengikuti spesifikasi, termasuk LV-V03 untuk spesifikasi tanpa field unique dan LV-V05 untuk spesifikasi tanpa field yang menerima null. Galat lingkungan dicatat dengan `ERROR`.

| Modul | Tanggung jawab |
|---|---|
| `laravel_rules_v4.py`, `laravel_policy_v4.py` | Gate lint dan tokenisasi, struktur, return, runtime, serta agregasi aturan campuran dan kebijakan wajib. |
| `laravel_checks_v4.py` | Pemeriksaan validasi efektif, provenance data dan model, aturan unique dan nullable, atribusi pembacaan input, akses basis data dan penerapan mutasi. |
| `laravel_profile.py`, `laravel_profile_v4.py` | Registry dan fingerprint v4, perakitan hasil produk, serta feedback yang menyertakan kebijakan komponen. |
| `pint_v4.py` | Verifikasi image, executable dan preset, penggunaan ID image immutable, pemeriksaan hash dan pelestarian kandidat. Runner historis menjalankan Pint dalam container terisolasi. |
| `cli.py`, `interactive.py`, `orchestrator.py` | Pemilihan eksplisit, integrasi analisis dan Pint, penyimpanan temuan, serta alur revisi. |

Untuk LV-V01, pembuatan `Validator::make()` dibedakan dari pemanggilan validasi dan guard manual yang benar-benar menghentikan jalur gagal. `LV-V04` memeriksa posisi status respons dan guard terkait, sedangkan cacat inti yang sama ditangani oleh `LV-V01`. Pemeriksaan input melacak assignment lokal, membatalkan provenance setelah nilai diganti, serta membedakan pembacaan mentah independen sesudah validasi dari pelanggaran provenans operasi simpan. `LV-E03` membedakan instance model dan query yang tersimpan pada variabel. `LV-V03` memeriksa tabel, kolom dan sumber argumen `ignore()` saat deklarasinya dapat dinilai. Field yang absen ditemukan melalui LV-V02 dan status LV-V03 dapat tetap terbuka. Interpretasi atribusinya masih perlu ratifikasi.

Pada loop v4, LOLOS mensyaratkan aturan wajib lengkap dan lulus serta tes internal lulus. Temuan saran dan galat Pint tetap tercatat. Prompt revisi menggunakan temuan wajib yang terbukti dan kegagalan tes internal. Ketika tes internal lulus dan pemeriksaan wajib tidak tuntas tanpa temuan yang dapat dikirim, loop berhenti dengan `mandatory_checks_incomplete`. Batas revisi dan penghentian kode identik tetap berlaku.

## Batas analisis

Implementasi menggunakan token PHP dengan model pernyataan dan alur lokal. Pola validasi, status HTTP, serta asal receiver yang melibatkan percabangan umum, helper eksternal, Form Request khusus, tipe atau alias dinamis, efek samping lintas metode, serta keputusan runtime dapat berada di luar subset. Hasil struktur dan Pint tidak menilai semantik runtime. Integrasi ini berstatus pengembangan dan `production_ready` bernilai `false`. [Reproduksi dan serah terima](detector-v4-reproducibility.md)
