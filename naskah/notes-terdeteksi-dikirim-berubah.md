# Notes T1: terdeteksi, dikirim, berubah pada revisi berikutnya

**Status:** analisis development, disusun Claude (asisten AI) 7 Desember 2026 untuk temuan R-04 tinjauan ulang. Sumber: `evaluation/laravel-development-t1/notes/attempts/{0..3}/result.json` (semua temuan) dan `feedback.json` (yang dikirim ke Qwen). Profil saat run: `laravel-12-v1`, batas 5. Tanpa generasi Qwen baru.

**Cara menghitung.** Temuan dikelompokkan per (sumber, aturan atau nama test, method). *Dikirim* = jumlah temuan kelompok itu yang ada di `feedback.json`. *Berikutnya* = jumlah kelompok yang sama pada `result.json` percobaan berikutnya. "Hilang" berarti tidak ditemukan lagi, bukan bukti bahwa pesannya yang menyebabkan perubahan.

| Percobaan | Kelompok temuan | Terdeteksi | Dikirim | Percobaan berikutnya |
| --- | --- | ---: | ---: | --- |
| 0 (17 temuan, 5 dikirim) | dinamis `destroy` (HTTP 500, `ResponseFactory::status`) | 1 | 1 | hilang |
| | LV-G05 `store` | 3 | 3 | hilang |
| | LV-G05 `update` | 3 | 1 | hilang (2 yang tidak dikirim ikut hilang) |
| | LV-E01 `show` / `update` / `destroy` | 2 / 2 / 2 | 0 | tetap |
| | LV-G01 (Pint) | 4 | 0 | 3 (berkurang tanpa dikirim) |
| 1 (9 temuan, 5 dikirim) | LV-E01 `show` / `update` | 2 / 2 | 2 / 2 | hilang |
| | LV-E01 `destroy` | 2 | 1 | hilang (1 yang tidak dikirim ikut hilang) |
| | LV-G01 (Pint) | 3 | 0 | 2 (berkurang tanpa dikirim) |
| 2 (2 temuan, 2 dikirim) | LV-G01 (Pint) | 2 | 2 | tetap 2 |
| 3 (akhir) | LV-G01 (Pint) | 2 | — | — |

**Baris rekonstruksi v3 (bukan run nyata).** LV-R01 `destroy` (`return response()->status(204)`) pada percobaan 0: terdeteksi hanya oleh v3; dikirim **tidak** (urutan 11 dari 15 menurut rekonstruksi seleksi pada tinjauan ulang R-04); berikutnya tidak dapat diketahui tanpa run v3.

**Bacaan.** Setiap pesan yang dikirim diikuti hilangnya kelompok terkait, tetapi temuan yang tidak dikirim juga ikut hilang atau berkurang (LV-G05 `update`, LV-E01 `destroy`, LV-G01). Revisi Qwen jadi tidak bisa dipetakan satu-satu ke pesan. Run ini tidak memisahkan efek isi pesan dari efek revisi biasa. Itu tugas A/B (PRD v1.4 P-10).
