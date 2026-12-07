
# Investigasi Fingerprint Source Historis T1

## 1. Latar Belakang

Pengujian development T1 menghasilkan empat run untuk
resource Products, Books, Inventory Items, dan Notes.

Seluruh run menggunakan prototype versi 0.5.0 dengan
profile laravel-12-v1.

Namun, terdapat perbedaan prototype_source_sha256
antara run Products dan tiga resource lainnya.

Investigasi dilakukan untuk menentukan apakah perbedaan
tersebut berasal dari perubahan implementasi atau
perbedaan representasi byte source code.

## 2. Tujuan

- Mengidentifikasi fingerprint setiap run historis.
- Memeriksa algoritma penghitungan fingerprint.
- Merekonstruksi snapshot source historis.
- Mengidentifikasi file yang mengalami perubahan.
- Menilai dampak perubahan terhadap keterbandingan eksperimen.
- Mempertahankan seluruh evidence historis.

## 3. Metode Investigasi

Investigasi menggunakan pendekatan read-only terhadap:

- Manifest run historis.
- Working tree.
- Git commit.
- Git index snapshot pada stash.
- Snapshot working tree pada stash.
- Riwayat commit source Critic Agent.

Tidak dilakukan eksekusi kandidat, pemanggilan model baru,
perubahan manifest, atau penerapan stash.

## 4. Algoritma Fingerprint

Fingerprint prototype dihitung oleh fungsi _tree_hash
pada critic_agent/provenance.py.

Algoritma melakukan normalisasi CRLF menjadi LF sebelum
menghitung SHA-256 setiap file.

Fingerprint gabungan dihitung berdasarkan path relatif
dan digest biner setiap file Python yang terlibat.

Algoritma tersebut berbeda dengan engine_manifest pada
critic_agent/ab_archive.py yang menggunakan hash byte asli
dan serialisasi JSON.

Kedua jenis fingerprint tidak dibandingkan secara langsung.

## 5. Fingerprint Historis

### Kelompok A

Resource:

- Products.

Fingerprint:

    7aebab274067f8cfefb99aead4aaa5a5ee2021ea063cf30f4529fd15fd5e18a4

Snapshot yang cocok:

- Working tree saat investigasi.
- HEAD.
- Commit 94a439e.
- Commit b354d1f.
- Commit 2044f73.
- Commit dasar stash.
- Snapshot index stash.

### Kelompok B

Resource:

- Books.
- Inventory Items.
- Notes.

Fingerprint:

    da8cb84199501be8ad8fab7e8f46216b9d72060bb2ded7b9b2fda2fe7a8dd970

Snapshot yang cocok:

    ac7620239f4d166ef270de37948f13bb8d402158

Snapshot tersebut ditemukan pada refs/stash.

## 6. Hasil Rekonstruksi

| Indikator | Hasil |
| --- | ---: |
| Run historis | 4 |
| Kelompok fingerprint | 2 |
| Commit dalam pencarian riwayat | 13 |
| File Python per snapshot | 45 |
| File ditambahkan | 0 |
| File dihapus | 0 |
| File berbeda setelah normalisasi CRLF | 1 |
| File identik setelah normalisasi CRLF | 44 |

Kedua fingerprint historis berhasil direkonstruksi.

## 7. Identifikasi Penyebab

Satu-satunya file yang berbeda adalah:

    critic_agent/__init__.py

Isi file pada kedua snapshot:

    """Deterministic verification tools for generated Laravel controllers."""

    __version__ = '0.5.0'

Perbedaannya terletak pada newline akhir file.

Snapshot kelompok A memiliki newline akhir, sedangkan
snapshot kelompok B tidak memiliki newline akhir.

Git menampilkan perbedaan tersebut sebagai:

    \ No newline at end of file

Tidak terdapat perubahan pada nilai __version__,
docstring, import, maupun instruksi Python.

## 8. Perbandingan Konfigurasi

Seluruh 15 kategori konfigurasi yang diperiksa
memiliki nilai yang sama, mencakup:

- Versi prototype.
- Profile.
- Ruleset.
- Fingerprint ruleset.
- Fingerprint tabel Pint.
- Pint image ID.
- Konfigurasi model.
- Identitas model.
- Feedback limit.
- Maksimum revisi.
- Model timeout.
- Environment yang tercatat.
- Versi tool yang tercatat.
- Hardware yang tercatat.
- Test timeout.

Harness image dan kontrak resource berbeda sesuai
resource yang diuji.

Kesamaan konfigurasi tercatat tidak membuktikan
seluruh kondisi runtime identik.

## 9. Dampak terhadap Penelitian

Perbedaan fingerprint dapat dijelaskan oleh penghapusan
newline akhir pada critic_agent/__init__.py.

Berdasarkan rekonstruksi source, tidak ditemukan perubahan
logika program di antara kedua kelompok fingerprint.

Temuan ini mendukung keterbandingan implementasi Python
Critic Agent yang direpresentasikan oleh kedua snapshot.

Pengujian ulang Qwen tidak diperlukan semata-mata
untuk menyelesaikan perbedaan fingerprint tersebut.

Fingerprint historis tetap dipertahankan sebagaimana
tercatat pada manifest asli.

## 10. Keterbatasan Investigasi

- Waktu pasti penghapusan newline tidak diketahui.
- Penyebab atau aplikasi yang menghapus newline
  belum dapat dipastikan.
- Fingerprint prototype tidak mencakup seluruh dependency
  dan kondisi runtime.
- Kesamaan source tidak membuktikan hasil inferensi
  model selalu identik.
- Investigasi ini tidak memverifikasi paket final-v1
  dan final-v2 secara keseluruhan.
- Tidak dilakukan pengujian perilaku ulang terhadap
  kedua snapshot historis.

## 11. Integritas Evidence

- Manifest historis diubah: TIDAK.
- Source produksi diubah selama investigasi: TIDAK.
- Stash diterapkan: TIDAK.
- Kandidat dieksekusi: TIDAK.
- Pemanggilan model baru: 0.

Tooling investigasi tersedia pada:

    tools/investigate_run_provenance.py

## 12. Kesimpulan

Kedua fingerprint source historis T1 berhasil direkonstruksi.

Perbedaan fingerprint disebabkan oleh penghapusan newline
akhir pada critic_agent/__init__.py, bukan perubahan
instruksi Python yang teridentifikasi.

Investigasi fingerprint antar-run dinyatakan selesai.

Status: BOTH_FINGERPRINTS_RECONSTRUCTED

Resolusi: END_OF_FILE_NEWLINE_DIFFERENCE

Evaluasi historis T1 tetap dipertahankan tanpa perubahan
terhadap manifest maupun hasil eksperimen sebelumnya.

## 13. Pengamanan Snapshot Historis

Backup snapshot historis dilakukan pada 7 Desember 2026.

Nama artefak:

    t1-historical-source.bundle

Referensi Git:

    refs/stash

Commit snapshot:

    ac7620239f4d166ef270de37948f13bb8d402158

SHA-256 artefak backup:

    25f24a4a18f9c5850155c379f43b7ad11dd38928a9361eca229480cdf59be19c

Hasil pemeriksaan:

- Git bundle creation: PASS.
- Git bundle verification: PASS.
- Historical snapshot reference: PASS.
- Original stash preservation: PASS.
- Production source modification: NONE.
- Historical evidence modification: NONE.

Git bundle disimpan secara privat di luar repository.

Backup ini mempertahankan snapshot historis yang sesuai
dengan fingerprint run Books, Inventory Items, dan Notes.

Backup belum diuji melalui pemulihan pada repository
terpisah, tetapi telah lulus pemeriksaan git bundle verify.