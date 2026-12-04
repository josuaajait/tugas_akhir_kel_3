# Laravel Pint untuk aturan LV-G01

Image terpisah yang menjalankan Laravel Pint **1.32.3** (PHP-CS-Fixer 3.95.30) dengan preset `laravel`, dikunci lewat `composer.lock`. Image ini tidak berisi Laravel, test, maupun controller referensi.

```powershell
python -m critic_agent pint-build
```

`PintRunner` (`critic_agent/pint.py`) menjalankan Pint dengan isolasi yang sama seperti kandidat lain: `--network=none`, root read-only, tanpa capability, user 10001, 256 MB RAM. Kandidat dipasang read-only sebagai `/input/<Controller>.php` agar aturan `psr_autoloading` menilai nama class yang sebenarnya. Pint hanya membaca token dan tidak mengeksekusi kandidat. Perintah yang dipakai:

```
pint --test --no-config --preset=laravel --format=json -v --no-ansi /input/<Controller>.php
```

Exit 0 dengan daftar file kosong berarti `PASSED_STYLE`. Exit 1 dengan satu file dan `appliedFixers` berarti `FAILED_STYLE`. Keluaran lain dianggap `ERROR` lingkungan, bukan kesalahan kode.

Tabel penjelasan 135 aturan preset ada di `critic_agent/data/pint_laravel_rules.json`. Isinya diekstrak dari phar Pint 1.32.3: konfigurasi dari `resources/presets/laravel.php` dan ringkasan resmi tiap fixer dari PHP-CS-Fixer. Jika versi Pint dinaikkan, buat ulang tabel dan ruleset baru; jangan mengubah tabel versi ini.

Catatan: Pint 1.32 otomatis berganti ke format keluaran "agent" bila mendeteksi variabel lingkungan agen AI (mis. `AI_AGENT`, `CLAUDECODE`). Container dijalankan tanpa variabel tersebut. Untuk uji lokal, hapus variabel itu atau pakai `--format=json -v` secara eksplisit.
