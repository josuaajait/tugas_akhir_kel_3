# Notulen Keputusan Rubrik `laravel-12-v3` (INTERNAL, JANGAN DIBERIKAN KE PENILAI)

**Status:** DRAF untuk rapat tim. Disusun Claude (asisten AI) atas permintaan pemilik repo, 6–7 Desember 2026.
**Mengapa terpisah:** versi rubrik sebelumnya memuat usulan jawaban AI untuk kasus korpus T3 tertentu (SYN-020, SYN-024, EDGE-005) beserta deskripsi yang tetap dikenali setelah ID diacak. Dokumen ini menyimpan contoh kasus dan usulan tersebut. Rubrik penilai (`rubrik-laravel-12-v3.md`) hanya boleh memuat kriteria umum hasil keputusan.

**Paparan:** belum ada bukti penilai manusia sudah membaca versi rubrik yang memuat usulan. Siapa pun yang sudah membaca dokumen ini atau versi rubrik lama (commit `2d174c4`) wajib mencatat paparannya bila kemudian menjadi penilai.

## Keputusan tertunda beserta usulan draf AI (belum disetujui)

| No | Pertanyaan | Kasus pemicu | Usulan (draf AI) |
| --- | --- | --- | --- |
| K-1 | Satu cacat hanya dihitung pada aturan yang paling tepat? | — | Ya. Method yang hilang dihitung di LV-S04/S07 saja, bukan juga di LV-R01. |
| K-2 | `return` yang benar setelah pemanggilan debugging (`dd()`): patuh LV-R01? | SYN-020 | COMPLIANT. `dd()` sudah dihitung di LV-R02. |
| K-3 | LV-R01 untuk method wajib yang hilang/berganti nama? | SYN-024 | COMPLIANT (mengikuti K-1). |
| K-4 | `Validator::make(...)` yang tidak pernah dijalankan: melanggar LV-V04? | EDGE-005 | VIOLATED. Kegagalan validasi tidak pernah diserahkan ke Laravel. |
| K-5 | Aturan berstatus pilihan proyek tetap wajib untuk LOLOS? | — | Ya (keputusan 4 Desember). Bab 5 memisahkan "melanggar ketentuan Laravel" dari "melanggar profil penelitian". |
| K-6 | Rubrik dibekukan sebagai versi dan perubahan berikutnya menjadi versi baru? | — | Ya. Bekukan sebelum pelabelan. |
| K-7 | LV-S07: apakah "tanpa return type" bagian dari kriteria? Detektor v1–v3 melewati deklarasi setelah parameter dan hanya membandingkan daftar parameter (`laravel_rules.py`, temuan T2 §6). | — | Putuskan sebelum pelabelan. Jika rubrik mempertahankan syarat itu, ketidaksepakatan manusia–Critic pada return type adalah **temuan sah** tentang keterbatasan detektor, bukan alasan mengubah label. Perbaikan detektor hanya lewat versi ruleset baru. |
| K-8 | Klasifikasi dasar LV-S02, LV-S03, LV-S06. T2 mencatat: namespace = kontrak harness; tepat satu class per berkas tidak diwajibkan PSR-4 secara umum; larangan `create`/`edit` = ketentuan penelitian. | — | Rubrik sudah ditandai sesuai T2 (pilihan proyek/kontrak). Tim mengonfirmasi, dengan satu contoh patuh alternatif dan satu contoh melanggar per aturan. |
| K-9 | Penilaian awal–akhir: apakah sampel mencakup kode awal + akhir A + akhir B dari `pair_id` yang sama? Perlakuan `UNDETERMINED`, N/A, dan pemeriksaan yang dilewati dalam tabel perubahan? | — | Lihat PRD v1.4 §12.9 (protokol awal–akhir). Jika hanya kode akhir dinilai, klaim diturunkan menjadi "tingkat kepatuhan akhir pada sampel". |

## Setelah rapat

Masukkan hasil K-1…K-9 ke kriteria umum rubrik **tanpa** ID kasus dan tanpa contoh dari korpus yang akan dinilai. Catat hash rubrik beku, tanggal, dan nama peserta rapat yang sebenarnya.

## Hasil keputusan (disalin 7 Desember 2026)

Keputusan berikut disampaikan pengguna repo kepada Claude dalam sesi Claude Code pada 7 Desember 2026. Peserta menurut pengguna: Mikhael Josua Roganda dan Johannes Sitorus. Tanggal rapat sebenarnya belum dicatat. Rincian dan alasan ada di `rapat-keputusan-rubrik-v3.md`.

| No | Keputusan | Beda dari usulan draf AI di atas? |
| --- | --- | --- |
| K-1 | A: satu cacat dihitung pada satu aturan yang paling tepat. | Tidak |
| K-2 | A: LV-R01 COMPLIANT; debugging dihitung di LV-R02. | Tidak |
| K-3 | A: LV-R01 COMPLIANT; method hilang dihitung di LV-S04. | Tidak |
| K-4 | B: validator yang tidak dijalankan melanggar **LV-V01**, bukan LV-V04. | **Ya** (usulan notulen: LV-V04) |
| K-5 | **Diubah.** Hanya aturan yang diharuskan Laravel/PHP, kontrak harness, spesifikasi, atau prasyarat runtime yang menentukan LOLOS. Sisanya saran. | **Ya** (membatalkan keputusan 4 Desember) |
| K-6 | Ya, dengan nama versi baru `laravel-12-v4`. | Nama versi |
| K-7 | B: return type bebas. | — |
| K-8 | LV-S02 dan LV-S03 wajib (kontrak harness); LV-S06 dilonggarkan menjadi saran. | **Ya** untuk LV-S06 |
| K-9 | Awal + akhir A + akhir B; 2 pasangan per spesifikasi; label sesuai usulan; seed `20261207`, stratifikasi per spesifikasi. | — |
| P-10 | (a): cabang B tetap menerima pesan generik. | — |

Paparan: siapa pun yang ikut membahas K-2–K-4 atau membaca notulen ini sudah melihat kasus pemicunya. Bila salah satu peserta kemudian menjadi penilai, paparan itu wajib dicatat (PRD v1.4 §12.9). Johannes Sitorus juga reviewer aturan T2, sehingga bukan penilai yang ideal.
