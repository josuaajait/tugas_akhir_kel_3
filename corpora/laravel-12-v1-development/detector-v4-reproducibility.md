# Reproduksi dan serah terima teknis T3.7.B–F

Seluruh perintah berikut dijalankan dari root repository pada Windows PowerShell. Gunakan Python 3.13.7, PHP CLI 8.3.37, Docker Engine Linux, serta Pint 1.32.3 preset `laravel` dengan image ID `sha256:3f608763fb4d4eb12e7b13bdfe43ab5b8fa9d64512ed323347ea8f704c5fdd80`. Arsip kerja mengikat versi, hash executable PHP, konfigurasi yang terdeteksi, identitas Docker, fingerprint sumber profil, dan matriks sumber. Docker image tidak disertakan dalam ZIP.

```powershell
$python = 'D:/python.exe'
$php = 'D:/tools/php-8.3.37-nts-Win32-vs16-x64'
$env:Path = "$php;$env:Path"
$env:PHPRC = $php
$env:PYTHONPATH = (Get-Location).Path + ';D:/Lib/site-packages'
$env:DOCKER_CONFIG = Join-Path (Get-Location) 'work/laravel-t3-review/docker-config-empty'
$tools = 'corpora/laravel-12-v1-development/tools'
& $python -m critic_agent analyze examples/products.json tests/fixtures/laravel/ProductController.php --profile laravel-12-v4 --pint-image critic-pint:dev --json
& $python "$tools/run_component_detector_v4.py" --check-only
```

Untuk membangun bukti, gunakan direktori output yang belum ada. Opsi `--run`, `--output`, `--evaluation`, dan `--comparison` menghubungkan keluaran dari setiap tahap. Untuk audit ulang dengan fingerprint run lama, gunakan salinan checkout commit yang tercatat, lalu tambahkan sumber dan artefak dari arsip run yang sesuai. Validasi ulang checksum sebelum eksekusi.

```powershell
& $python "$tools/run_component_detector_v4.py"
& $python "$tools/evaluate_component_detector_v4.py"
& $python "$tools/evaluate_component_detector_v4.py" --audit
& $python "$tools/compare_component_detectors_v3_v4.py"
& $python "$tools/compare_component_detectors_v3_v4.py" --audit
```

Perbandingan membutuhkan prediksi, manifest dan evaluasi v3 yang dikunci. Direktori baseline tetap `component-baseline-v3/` dan `component-baseline-v3-evaluation/` di bawah `work/laravel-t3-review/`. Program membandingkan hash hasil dengan identitas terdokumentasi dan menghitung ulang baseline. [Laporan baseline](baseline-v3-report.md)

Analisis sumber yang ditambahkan sesudah evaluasi memakai `--reviews` dan SHA-256 prediksi run terkait. Untuk audit hasil, gunakan input analisis yang sama. ZIP dikumpulkan melalui daftar berkas yang dibatasi pada sumber, alat uji dan keluaran teknis.

```powershell
$reviews = 'work/laravel-t3-review/component-detector-v4-testing/technical-discrepancy-reviews.json'
& $python "$tools/analyze_component_errors_v4.py" --reviews $reviews
& $python "$tools/analyze_component_errors_v4.py" --reviews $reviews --audit
& $python "$tools/archive_component_detector_v4.py" --reviews $reviews
& $python "$tools/archive_component_detector_v4.py" --verify
```

Untuk run selanjutnya, gunakan folder baru dan simpan fingerprint dan manifest baru apabila sumber, konfigurasi, atau implementasi berubah. Manifest failure dan bukti parsial tetap berada di folder percobaan terkait. Audit `--verify` memeriksa SHA-256 ZIP dan manifest, CRC, inventaris, ukuran dan hash setiap payload. `verification.json` berisi hasil verifikasi. Arsip penelitian berada di `work/` dan dikecualikan dari Git.

Arsip run utama berada pada `work/laravel-t3-review/component-detector-v4-reproducibility/`. ZIP berisi 444 payload ditambah manifest. SHA-256 ZIP `e5d94fa11b2341469219f69429b34c871a44b1a8af35f66827c9be0c132dafc1` dan SHA-256 manifest `7fda7020b619c9113238a61ddb08758fe5169acb0fde31913264eecb972bf2ad`.

## Audit pada working tree iterasi 02

```powershell
$work = 'work/laravel-t3-review'
$run = "$work/component-detector-v4-iteration-02"
$evaluation = "$work/component-detector-v4-evaluation-iteration-02"
$comparison = "$work/component-detector-v3-v4-comparison-iteration-02"
$analysis = "$work/component-detector-v4-error-analysis-iteration-02"
$reviews = "$work/component-detector-v4-testing/technical-discrepancy-reviews-iteration-02.json"
& $python "$tools/evaluate_component_detector_v4.py" --run $run --output $evaluation --audit
& $python "$tools/compare_component_detectors_v3_v4.py" --run $run --evaluation $evaluation --output $comparison --audit
& $python "$tools/analyze_component_errors_v4.py" --run $run --evaluation $evaluation --comparison $comparison --reviews $reviews --output $analysis --audit
& $python "$tools/archive_component_detector_v4.py" --output "$work/component-detector-v4-reproducibility-iteration-02" --verify
```

Jalur run utama dan iterasi 02 memakai fingerprint sumber yang berbeda. Audit komponen menolak checkout yang tidak cocok. Untuk mereproduksi prediksi dengan Docker, gunakan `--output` baru. Log main suite pertama tersedia dalam ZIP awal. Ringkasan derivasi yang mengoreksi pembacaan satu skip berada dalam ZIP iterasi 02.

Audit ulang run utama dari ZIP memakai impor historis commit c37b434 pada direktori bersih. Percobaan awal dengan impor paket Python saja berhenti pada dependensi tooling historis. Percobaan selanjutnya menyertakan tooling tersebut dan berhasil mengaudit 990 pasangan, komparasi, dan 67 rekaman ketidaksesuaian. Kedua log percobaan tersedia dalam bukti iterasi 02.

## Status metodologis

`EXPLORATORY_EVALUATION_ONLY`. Snapshot preliminary terkunci dan empat rekonsiliasi masih menunggu ratifikasi. Independent human review, ground truth final, corpus freeze, held-out, evaluasi sumatif, dan persetujuan P-11 seluruhnya bernilai `false`. Evaluasi komponen menggunakan lint dan tokenisasi PHP serta Pint tanpa mengeksekusi controller atau menjalankan tes dinamis. Kesesuaian LV-S01 dan LV-G01 menggunakan alat yang juga membentuk acuan. Evaluasi ini membatasi klaim pada data pengembangan dan tidak mengestimasi akurasi independen untuk controller baru.
