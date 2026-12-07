# Laporan Pemulihan Environment T1

## 1. Identitas Pemeriksaan

- Tanggal: 7 Desember 2026.
- Branch: johannes-t1-finalization.
- Baseline: 94a439e.
- Checkpoint investigasi provenance: 225231b.
- Prototype: 0.5.0.
- Profile: laravel-12-v1.

## 2. Tujuan

Pemulihan environment dilakukan untuk mempersiapkan
pengujian regresi Critic Agent tanpa mengubah source
produksi, kontrak dependency, maupun evidence historis.

## 3. Kondisi Awal

| Komponen | Kondisi awal |
| --- | --- |
| Python aktif | 3.14.5 |
| Python historis | 3.13.7 tersedia |
| PHP host | 8.1.10 |
| Composer | 2.9.1 |
| PDO SQLite | Tidak tersedia |
| Laravel vendor | Tidak tersedia |
| PHPUnit | Tidak tersedia |
| Docker Engine | 29.9.2 |
| Ollama | 0.40.19 |
| Model Qwen | Tersedia |

PHP 8.1.10 tidak memenuhi persyaratan PHP ^8.3
yang tercatat pada composer.json dan composer.lock.

Pemeriksaan Composer juga menemukan bahwa extension
pdo_sqlite belum tersedia.

## 4. Standardisasi Python

Interpreter yang digunakan untuk finalisasi T1:

    D:\python.exe

Versi:

    Python 3.13.7

Pemeriksaan standard library berhasil untuk modul:

- unittest
- hashlib
- json
- subprocess
- pathlib
- sqlite3

Pip tidak tersedia pada interpreter tersebut.
Tidak dilakukan instalasi pip karena kebutuhan
tambahan belum teridentifikasi pada tahap diagnosis.

Python 3.14.5 dan interpreter lainnya tetap dipertahankan.

## 5. Pemulihan PHP

PHP 8.3.37 NTS x64 dipasang secara terpisah dari Laragon.

Direktori instalasi:

    D:\tools\php-8.3.37-nts-Win32-vs16-x64

PHP 8.1.10 tetap dipertahankan untuk proyek lainnya.

Konfigurasi extension_dir disesuaikan dengan lokasi
ekstraksi PHP 8.3.37.

Extension yang diaktifkan:

- curl
- fileinfo
- intl
- mbstring
- openssl
- pdo_sqlite
- sqlite3
- zip

Hasil pemeriksaan SQLite:

- PDO SQLite: enabled.
- SQLite3: enabled.
- SQLite library: 3.54.1.
- PDO driver sqlite: tersedia.

PATH dan PHPRC diatur pada sesi PowerShell,
tanpa mengubah konfigurasi permanen sistem.

## 6. Pemulihan Dependency Composer

Dependency dipasang berdasarkan composer.lock.

Instalasi menggunakan:

    composer install --prefer-dist --no-interaction
    --no-scripts --no-plugins --no-progress

Development dependency tetap disertakan.

Tidak dilakukan composer update maupun pengabaian
platform requirements.

### Percobaan pertama

Instalasi pada repository utama gagal pada proses
ekstraksi dan penghapusan direktori sementara.

Delapan paket dilaporkan gagal diinstal.
File vendor/autoload.php tidak terbentuk.

### Percobaan kedua

Vendor yang tidak lengkap dipindahkan ke backup.

Paralelisme HTTP dan proses Composer dibatasi
menjadi satu melalui environment variable.

Instalasi ulang masih gagal pada dua paket:

- nesbot/carbon.
- laravel/framework.

Composer mengindikasikan kemungkinan penguncian file
oleh antivirus atau Windows Search Indexer.

Penyebab spesifik penguncian belum dapat dipastikan.

### Percobaan ketiga

Instalasi dilakukan pada direktori terisolasi
dengan path yang lebih pendek.

Source harness diperoleh menggunakan git archive
dari HEAD.

Fingerprint composer.json dan composer.lock pada
direktori terisolasi cocok dengan file repository.

Hasil instalasi:

| Indikator | Hasil |
| --- | ---: |
| Package installs | 103 |
| Package updates | 0 |
| Package removals | 0 |
| Composer exit code | 0 |
| Perbedaan versi paket | 0 |

Autoloader berhasil dibentuk dan PHPUnit berhasil
menampilkan informasi versi.

## 7. Pemulihan Vendor Repository

Vendor lama yang tidak lengkap dipindahkan ke backup.

Vendor dari instalasi terisolasi disalin menggunakan
Robocopy ke harness/laravel/vendor.

Hasil penyalinan:

| Indikator | Hasil |
| --- | ---: |
| Direktori disalin | 1074 |
| File disalin | 7498 |
| File gagal | 0 |
| File mismatch | 0 |
| Robocopy exit code | 1 |

Exit code 1 menunjukkan adanya file yang berhasil disalin.

Verifikasi lanjutan dilakukan melalui perbandingan
path relatif dan SHA-256 seluruh file vendor.

| Indikator | Hasil |
| --- | ---: |
| File sumber | 7498 |
| File tujuan | 7498 |
| Perbedaan fingerprint | 0 |
| Paket yang diharapkan | 103 |
| Paket yang terinstal | 103 |
| Perbedaan nama dan versi paket | 0 |

## 8. Integritas Kontrak Dependency

SHA-256 composer.json:

    da4aa3041b9aef593b2993bdc6ee1ccdfbaf1138825bec8ad046d431c0cce0f6

SHA-256 composer.lock:

    4079d8f8b5661266455bab3045ae30231b98dc3174b5fb151879e7455a74605e

Kedua fingerprint tetap identik sebelum dan sesudah
pemulihan dependency.

Folder vendor tetap diabaikan oleh Git.

## 9. Docker Image Historis

Seluruh lima image historis masih tersedia dengan
image ID yang identik dengan manifest T1.

| Image | SHA-256 prefix |
| --- | --- |
| Products | 6b75a05376ac |
| Books | f08b2f110c78 |
| Inventory Items | 155e484a9375 |
| Notes | c95fe0c3ec34 |
| Pint | 3f608763fb4d |

Tidak dilakukan build ulang maupun penghapusan image.

## 10. Environment Model

- Ollama: 0.40.19.
- Model: qwen2.5:7b-instruct.
- Architecture: qwen2.
- Parameters: 7.6B.
- Quantization: Q4_K_M.
- Model digest prefix: 845dbda0ea48.
- Model context length: 32768.
- Embedding length: 3584.

Awalan digest dan quantization cocok dengan informasi
historis yang diperiksa.

Konfigurasi historis num_ctx tetap 8192.
Kapasitas context bawaan model tidak digunakan sebagai
pengganti konfigurasi historis eksperimen.

Tidak dilakukan pemanggilan model baru.

## 11. Hasil Verifikasi Akhir

| Komponen | Hasil |
| --- | --- |
| Python 3.13.7 | PASS |
| PHP 8.3.37 | PASS |
| Composer 2.9.1 | PASS |
| PDO SQLite | PASS |
| SQLite 3.54.1 | PASS |
| Laravel 12.70.2 | PASS |
| PHPUnit 11.5.57 | PASS |
| Composer platform requirements | PASS |
| Vendor autoload | PASS |
| Vendor file integrity | PASS |
| Dependency version comparison | PASS |
| Historical Docker images | PASS |
| Critic Agent doctor | READY |
| Composer JSON integrity | PASS |
| Composer Lock integrity | PASS |
| Historical stash preservation | PASS |

Verifikasi PHPUnit pada tahap ini terbatas pada
pemeriksaan versi, bukan pelaksanaan test suite.

## 12. Integritas Repository

Pemeriksaan Git terhadap baseline 94a439e tidak
menemukan perubahan pada direktori:

- critic_agent
- harness
- tests

Source produksi dan kontrak dependency dipertahankan.

Tidak dilakukan perubahan manifest historis,
eksekusi kandidat Qwen, atau pengujian regresi penuh
selama pemulihan environment.

## 13. Keterbatasan

- Penyebab spesifik kegagalan ekstraksi Composer
  pada repository utama belum terkonfirmasi.
- PHP host berbeda dari PHP host pada eksperimen
  historis T1.
- Pip belum tersedia pada interpreter Python 3.13.7.
- Pemeriksaan doctor tidak membuktikan seluruh
  fungsi sistem berjalan dengan benar.
- Pemeriksaan versi PHPUnit bukan pengujian fungsional.
- Ketersediaan Docker image tidak membuktikan seluruh
  pengujian di dalam image akan berhasil.
- Validitas paket final-v1 dan final-v2 belum
  diverifikasi pada tahap ini.

## 14. Kesimpulan

Environment lokal berhasil dipulihkan untuk
mempersiapkan pengujian regresi.

Seluruh 103 dependency sesuai dengan composer.lock.
Sebanyak 7498 file vendor berhasil diverifikasi
tanpa perbedaan fingerprint.

Kontrak dependency dan source produksi tidak berubah.

Status pemulihan environment: PASS.

Status full regression testing: PENDING.

Tahap selanjutnya: T1.5 - Full Regression Testing.
