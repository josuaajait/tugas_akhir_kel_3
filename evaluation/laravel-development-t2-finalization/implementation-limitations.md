
# Audit Keterbatasan Implementasi Aturan Laravel

## 1. Identitas

- Tanggal: 7 Desember 2026.
- Branch: johannes-t2-evidence.
- Prototype: 0.5.0.
- Ruleset: laravel-12-v1.
- Baseline source: 94a439e.
- Baseline finalisasi: 0ab5bc0.
- Jumlah keterbatasan: 9.
- Status: SOURCE_AUDIT_COMPLETED.
- Empirical verification: PENDING_T3.
- Audit ini mendeskripsikan baseline historis `94a439e`; pembaruan status setelah integrasi `169a92a` ada di bagian 15. Tidak ada klaim pengujian empiris baru.

## 2. Tujuan

Audit dilakukan untuk mengidentifikasi perbedaan
antara definisi operasional aturan Laravel dan
kemampuan implementasi Critic Agent saat ini.

Audit juga digunakan untuk menentukan kebutuhan
pengujian empiris pada corpus T3.

Temuan berdasarkan pembacaan source code tidak
langsung dianggap sebagai false positive atau
false negative yang telah terbukti.

## 3. Metode Audit

Audit dilakukan melalui:

- Pemeriksaan source code Laravel ruleset.
- Pemeriksaan static analyzer.
- Pemeriksaan evidence review T2.
- Pemeriksaan bagian unit test yang tersedia.
- Pemetaan synthetic case dan edge case T3.
- Pemeriksaan protokol pelabelan corpus.
- Pemeriksaan hasil rekonsiliasi reference label.

Tidak dilakukan perubahan source produksi,
prediksi Critic baru, generasi Qwen baru,
atau eksekusi dinamis kandidat.

Cakupan lengkap unit test belum dapat dipastikan
karena bagian awal test_laravel_rules.py tidak
tercakup dalam output audit yang tersedia.

## 4. Kategori Keterbatasan

| Kategori | Jumlah |
| --- | ---: |
| Potensi kelemahan pendeteksian | 7 |
| Klarifikasi definisi aturan | 1 |
| Keterbatasan ruang lingkup MVP | 1 |
| Total | 9 |

Prioritas usulan:

| Prioritas | Jumlah |
| --- | ---: |
| High | 5 |
| Medium | 4 |

Prioritas merupakan rekomendasi penanganan,
bukan hasil pengukuran severity secara empiris.

## 5. Audit Per Aturan

### LV-S07 — Signature API Controller

Kategori:
Klarifikasi definisi.

Expected behaviour:
Action menggunakan nama, tipe, jumlah, dan urutan
parameter sesuai kontrak API controller.

Actual implementation:
Pemeriksaan struktur membandingkan signature
parameter dengan kontrak yang telah ditetapkan.

Return type tidak diperiksa sebagai bagian dari
signature tersebut.

Implementation gap:
Saat audit historis belum terdapat keputusan apakah return type merupakan persyaratan wajib LV-S07. K-7/DEC-T2-004 kemudian menetapkan return type bebas; lihat bagian 15.

Potential error:
Tidak dapat ditetapkan sebagai false negative
sebelum definisi return type disepakati.

Existing synthetic case:
SYN-015.

Targeted edge case:
EDGE-008.

Edge case menguji penggunaan return type di luar
signature yang digunakan sebagai acuan.

Recommendation:
Pertahankan pemeriksaan parameter sebagai ruang
lingkup LV-S07 saat ini.

Return type tidak dianggap sebagai pelanggaran
tersendiri apabila belum dipersyaratkan oleh
definisi operasional.

Kesesuaian return type dengan nilai yang
dikembalikan dapat diperiksa melalui functional
testing atau aturan versi berikutnya.

Priority:
MEDIUM.

Status:
DEFINITION_CLARIFIED_AS_REPORTED_BY_TEAM; runtime tetap diuji.

### LV-V01 — Validasi Sebelum Persistence

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Validasi harus benar-benar dijalankan sebelum
operasi persistence.

Actual implementation:
Fungsi _validation_calls() mengenali pemanggilan
Validator::make sebagai entry point validasi.

Implementation gap:
Pembuatan validator tidak membuktikan bahwa
validasi benar-benar dijalankan.

Contoh:

    $validator = Validator::make($request->all(), [
        'name' => ['required', 'string'],
    ]);

Apabila tidak terdapat pemanggilan validate atau
mekanisme validasi lain yang diterima, keberadaan
validator saja belum memenuhi tujuan aturan.

Potential error:
False negative ketika controller menyimpan data
tanpa menjalankan validasi.

Existing synthetic case:
SYN-016.

Targeted edge case:
EDGE-005.

Recommendation:
Evaluasi apakah Critic dapat membedakan pembuatan
validator dengan pelaksanaan validasi.

Perbaikan versi berikutnya dapat melacak
pemanggilan metode validator dan urutan operasi
persistence secara lebih tepat.

Priority:
HIGH.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-V03 — Unique Validation Update

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Unique validation menggunakan tabel dan kolom
sesuai spesifikasi serta identitas record yang
tepercaya pada ignore.

Actual implementation:
Pemeriksaan mengenali pola Rule::unique, ignore,
dan beberapa bentuk identitas model.

Implementation gap:
Kesesuaian tabel, kolom, dan asal identitas record
belum diperiksa secara menyeluruh.

Contoh:

    Rule::unique('products', 'name')
        ->ignore($product);

Apabila field yang divalidasi adalah sku,
penggunaan kolom name dapat melanggar kontrak
unique validation pada spesifikasi.

Potential error:
False negative ketika bentuk pemanggilan terlihat
benar, tetapi target unique atau identitas
record tidak sesuai.

Existing synthetic case:
SYN-009.

Intended compliant variant:
SYN-018.

Targeted edge case:
EDGE-007.

Recommendation:
Uji kesesuaian tabel, kolom, dan identitas record
secara terpisah.

Jangan menganggap satu edge case telah membuktikan
seluruh kemungkinan kelemahan LV-V03.

Priority:
HIGH.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-V04 — Automatic Validation Response

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Kegagalan validasi diserahkan kepada mekanisme
Laravel sesuai kontrak profil penelitian.

Actual implementation:
Pemeriksaan menggunakan pola token tertentu,
termasuk token angka 422.

Implementation gap:
Angka 422 dapat digunakan untuk tujuan selain
status HTTP validation response.

Contoh:

    $products = Product::where('price', 422)->get();

Angka tersebut merupakan nilai query, bukan
status respons kegagalan validasi.

Potential error:
False positive ketika literal 422 yang tidak
berkaitan dengan respons validasi menghasilkan
temuan.

Existing synthetic case:
SYN-013.

Targeted edge case:
EDGE-004.

Additional interpretation:
EDGE-005 pada audit awal membutuhkan keputusan LV-V04. K-4/DEC-T2-009 kini mengatribusikan cacat validator tidak berjalan hanya ke LV-V01 inti (V); LV-V04 C untuk cacat itu, bukan NA.

Recommendation:
Bedakan konteks HTTP response dari literal angka
yang tidak berkaitan dengan respons.

Uji konteks literal 422 sebagai hipotesis historis terpisah. Terapkan atribusi K-4/K-1 pada versi baru; tidak menghitung ulang cacat validasi tidak efektif.

Priority:
MEDIUM.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-V05 — Nullable Field

Kategori:
Keterbatasan ruang lingkup MVP.

Expected behaviour:
Field yang secara eksplisit mengizinkan nilai
null menggunakan aturan nullable sesuai
kontrak spesifikasi.

Actual implementation:
Pemeriksaan mencari field yang tidak memiliki
required dan tidak mendeklarasikan nullable.

Implementation gap:
Field optional tidak selalu nullable.

Spesifikasi MVP juga mewajibkan required untuk
seluruh field yang didukung.

Applicability:
NOT_APPLICABLE pada spesifikasi MVP yang valid.

Existing synthetic case:
Tidak tersedia untuk kondisi optional field.

Targeted edge case:
Tidak tersedia karena kondisi tersebut berada
di luar kontrak MVP.

Recommendation:
Pertahankan aturan dalam inventaris historis.

Kecualikan pasangan yang tidak applicable dari
confusion matrix biner.

Perluasan dukungan optional dan nullable
dilakukan melalui kontrak dan ruleset versi
berikutnya apabila disetujui.

Priority:
MEDIUM.

Status:
TECHNICAL_APPLICABILITY_CONFIRMED.

Methodological approval: applicability historis APPROVED_AS_REPORTED_BY_TEAM. Definisi nullable baru tetap PENDING. Jalur bertipe pada main terbaru tidak memiliki keterbatasan yang sama secara umum.

### LV-I01 — Penggunaan Data Tervalidasi

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Data yang disimpan harus berasal dari hasil
validasi yang sah.

Actual implementation:
Fungsi _validated_variables() mengenali variabel
yang berasal dari mekanisme validasi tertentu.

Nama variabel disimpan dalam kumpulan variabel
yang dianggap tervalidasi.

Implementation gap:
Pelacakan belum memperhitungkan reassignment
dan alur eksekusi secara menyeluruh.

Contoh:

    $validated = $request->validate($rules);
    $validated = $request->all();
    Product::create($validated);

Variabel yang sebelumnya tervalidasi dapat
ditimpa oleh data mentah.

Potential error:
False negative ketika variabel yang ditimpa
tetap dianggap tervalidasi.

False positive juga berpotensi terjadi apabila
data tervalidasi diproses melalui bentuk yang
belum dikenali pemeriksaan.

Existing synthetic case:
SYN-006.

Targeted edge case:
EDGE-003.

Recommendation:
Evaluasi pelacakan asal data, reassignment,
dan penggunaan data pada persistence.

Temuan aturan lain tidak boleh digunakan untuk
menganggap LV-I01 otomatis berhasil mendeteksi
pelanggarannya sendiri.

Priority:
HIGH.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-I02 — Pembatasan Input Mentah

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Controller tidak menggunakan input mentah
secara bertentangan dengan kontrak penelitian.

Actual implementation:
Pemeriksaan memberikan pengecualian terhadap
pembacaan input dalam argumen data pertama
Validator::make.

Implementation gap:
Pengecualian berbasis rentang token dapat
mencakup ekspresi yang lebih luas daripada
kebutuhan input validasi yang sah.

Potential error:
False negative apabila penggunaan input
yang dilarang berada dalam cakupan pengecualian.

Kepatuhan harus ditentukan berdasarkan tujuan
dan konteks penggunaan input, bukan semata-mata
lokasi token.

Existing synthetic case:
SYN-010.

Targeted edge case:
EDGE-006.

Recommendation:
Perjelas batas pengecualian yang diizinkan
oleh definisi operasional.

Uji kasus pengecualian yang sah dan penyalahgunaan
pengecualian secara terpisah.

Priority:
MEDIUM.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-E03 — Update dan Delete Instance Model

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Update dan delete dilakukan melalui instance
model yang telah diambil sesuai kontrak.

Actual implementation:
Pemeriksaan mengenali pola tertentu pada
statement pemanggilan static class dan
operasi update atau delete.

Implementation gap:
Query dapat disimpan dalam variabel sebelum
operasi update atau delete dijalankan.

Contoh:

    $query = Product::where('id', $id);
    $query->delete();

Bentuk tersebut berbeda dari pola pemanggilan
static class secara langsung.

Potential error:
False negative ketika mass update atau mass
delete melalui variabel query tidak terdeteksi.

Existing synthetic case:
SYN-008.

Targeted edge case:
EDGE-001.

Recommendation:
Uji perbedaan antara instance model dan query
builder yang disimpan dalam variabel.

Perbaikan berikutnya dapat melacak asal objek
sebelum operasi update atau delete.

Priority:
HIGH.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

### LV-R01 — HTTP Response Eksplisit

Kategori:
Potensi kelemahan pendeteksian.

Expected behaviour:
Action menggunakan bentuk respons eksplisit
response()->json atau response()->noContent
sesuai kontrak penelitian.

Actual implementation:
Pemeriksaan return mengenali awalan pemanggilan
fungsi response.

Implementation gap:
Pemeriksaan belum memastikan bahwa response
dilanjutkan dengan json atau noContent.

Contoh:

    return response('Success', 200);

Bentuk tersebut bukan respons yang dipilih
dalam kontrak penelitian.

Potential error:
False negative apabila bentuk response yang
tidak sesuai kontrak dianggap memenuhi aturan.

Existing synthetic case:
SYN-004.

Targeted edge case:
EDGE-002.

Additional interpretations:

- SYN-020: return terdapat setelah dd().
- SYN-024: action index tidak tersedia.

Kedua kasus membutuhkan keputusan mengenai
ruang lingkup penilaian struktur respons.

Recommendation:
Uji pemanggilan response dengan bentuk yang
diterima dan bentuk yang tidak diterima.

Pisahkan pemeriksaan struktur respons dari
keterjangkauan eksekusi dan ketepatan perilaku
HTTP yang diuji melalui functional testing.

Priority:
HIGH.

Status:
HYPOTHESIS_PENDING_EMPIRICAL_VERIFICATION.

## 6. Pemetaan Corpus T3

| Rule ID | Synthetic | Edge case | Status |
| --- | --- | --- | --- |
| LV-S07 | SYN-015 | EDGE-008 | Definition clarified; not empirically verified |
| LV-V01 | SYN-016 | EDGE-005 | Not tested |
| LV-V03 | SYN-009 | EDGE-007 | Not tested |
| LV-V04 | SYN-013 | EDGE-004 | Not tested |
| LV-V05 | NA | NA | Not applicable |
| LV-I01 | SYN-006 | EDGE-003 | Not tested |
| LV-I02 | SYN-010 | EDGE-006 | Not tested |
| LV-E03 | SYN-008 | EDGE-001 | Not tested |
| LV-R01 | SYN-004 | EDGE-002 | Not tested |

Seluruh sembilan keterbatasan telah terakomodasi
dalam desain corpus:

- Delapan keterbatasan memiliki edge case.
- Satu keterbatasan memiliki pengecualian
  applicability.

Cakupan desain tidak membuktikan akurasi
pendeteksian.

Satu edge case juga tidak membuktikan seluruh
varian kelemahan implementasi pada aturan
yang sama.

## 7. Cakupan Unit Testing

Unit test yang tersedia memberikan pemeriksaan
terhadap beberapa aspek berikut:

- Signature parameter controller.
- Penolakan namespace dan class yang salah.
- Penanganan syntax error.
- Perlindungan terhadap eksekusi kandidat
  melalui PHP host.
- Penerimaan alias Request yang sah.
- Integrasi static analysis dengan revision loop.
- Penghentian pemeriksaan lanjutan ketika
  struktur gagal.
- Persyaratan functional testing, ruleset,
  dan Pint untuk memperoleh status LOLOS.
- Penanganan environment error.

StaticTests pada test_static.py menguji analyzer
kontrak lama dan tidak dapat digunakan sebagai
bukti langsung seluruh aturan laravel-12-v1.

LaravelLoopTests menggunakan model client,
dynamic runner, dan style runner simulasi.

Kelulusan pengujian tersebut tidak membuktikan
efektivitas model pada eksperimen aktual.

Pengujian khusus delapan edge case masih perlu
dilakukan pada T3 setelah reference label
ditetapkan secara sah.

## 8. Kondisi Corpus T3

Corpus development terdiri dari:

| Origin | Jumlah |
| --- | ---: |
| Synthetic | 25 |
| Edge case | 8 |
| Qwen | 12 |
| Total | 45 |

Jumlah aturan: 22.

Jumlah pasangan controller-rule: 990.

Hasil rekonsiliasi terakhir:

| Label | Jumlah |
| --- | ---: |
| COMPLIANT | 846 |
| VIOLATED | 68 |
| NOT_APPLICABLE | 53 |
| UNDETERMINED | 23 |
| Total | 990 |

Binary reference labels: 914.

Overall binary coverage: 92.32 persen.

Applicable binary coverage: 97.55 persen.

Angka coverage tersebut menunjukkan ketersediaan
label referensi, bukan akurasi Critic Agent.

Status:

- RECONCILED_EXPLORATORY_ONLY.
- Human-reviewed pairs: 0.
- Ground truth finalized: False.
- Corpus frozen: False.
- Held-out corpus: False.
- Independent accuracy evidence: False.

Sebanyak 52 pengujian tooling T3 telah tercatat
lulus pada eksekusi sebelumnya.

Pengujian tooling tidak sama dengan evaluasi
empiris kemampuan pendeteksian aturan.

## 9. Interpretasi setelah keputusan tim

| Case | Rule | Aktual | Interpretasi disetujui secara prinsip (belum diterapkan) |
| --- | --- | --- | --- |
| SYN-020 | LV-R01 | U | C |
| SYN-024 | LV-R01 | U | C, jika action lain yang dapat dinilai memenuhi kriteria |
| EDGE-005 | LV-V04 | U | C untuk cacat validator tidak berjalan (LV-V01 inti V) |

Ketiga interpretasi disetujui secara prinsip menurut laporan tim; belum diterapkan. Proyeksi C849/V68/NA53/U20 dari total 990, bukan hasil aktual. Pada SYN-023, pertahankan 1 V (LV-S01), 1 NA (LV-V05), 20 U. Perbedaan reference label dan status detektor NOT_EVALUATED harus dicatat. Rubrik masih draf; klarifikasi yang tersisa dan review independen diselesaikan sebelum penguncian label.

## 10. Kebijakan Penanganan

Rekomendasi:

- Pertahankan implementasi historis.
- Pertahankan seluruh delapan edge case.
- Jangan mengubah label agar sesuai prediksi.
- Finalisasi definisi operasional terlebih dahulu.
- Tentukan reference label melalui prosedur
  yang disetujui.
- Bekukan corpus sebelum evaluasi yang akan
  digunakan sebagai evidence penelitian.
- Evaluasi baseline sebelum memperbaiki
  kelemahan implementasi.
- Dokumentasikan perubahan melalui versi baru.
- Gunakan corpus development untuk diagnosis.
- Siapkan evaluasi terpisah apabila diperlukan
  untuk mengukur generalisasi versi perbaikan.

Tidak dilakukan perbaikan source produksi
pada T2.6.

## 11. Kriteria Verifikasi Empiris

Pada tahap T3, setiap pasangan controller-rule
harus memiliki:

- Identitas kasus.
- Identitas aturan.
- Fingerprint controller.
- Fingerprint spesifikasi.
- Reference label.
- Status applicability.
- Status pemeriksaan Critic.
- Temuan Critic apabila tersedia.
- Hasil perbandingan.
- Alasan pengecualian apabila diperlukan.

Reference label dan status prediksi harus
disimpan secara terpisah.

NOT_EVALUATED tidak boleh dianggap compliant.

ERROR tidak boleh dianggap false negative atau
true negative tanpa kebijakan yang sah.

False positive dan false negative hanya
ditetapkan berdasarkan pasangan dengan
reference label dan hasil prediksi yang
dapat dibandingkan.

## 12. Kesimpulan

Audit mengidentifikasi:

- Tujuh potensi kelemahan pendeteksian.
- Satu kebutuhan klarifikasi definisi.
- Satu keterbatasan applicability MVP.
- Delapan edge case yang telah tersedia.

Seluruh temuan perlu dipertahankan dalam
dokumentasi penelitian.

Belum terdapat hasil empiris yang membuktikan
seluruh hipotesis keterbatasan tersebut.

## 13. Referensi Internal

- critic_agent/laravel_rules.py
- critic_agent/static.py
- critic_agent/spec.py
- tests/test_laravel_rules.py
- tests/test_static.py
- evaluation/laravel-development-t2/rule-review.md
- evaluation/laravel-development-t2/rule-matrix.json
- rule-definition.md
- rule-classification.md
- decision-record.md

Referensi corpus pada branch johannes-t3-corpus,
checkpoint f90931a:

- corpora/laravel-12-v1-development/protocol.md
- corpora/laravel-12-v1-development/progress.md
- corpora/laravel-12-v1-development/synthetic/design-notes.json
- corpora/laravel-12-v1-development/edge-cases/design-notes.json

## 14. Status Akhir Audit

- Source audit: COMPLETED.
- Limitation inventory: 9/9.
- Edge case design mapping: 8/8.
- Applicability exception: 1/1.
- Empirical verification: PENDING_T3.
- Team approval: keputusan prinsip DEC-T2-001–010 dilaporkan disetujui; pengesahan rubrik dan definisi baru LV-V05 masih pending.
- Production source changes: NONE.
- Historical ruleset changes: NONE.

## 15. Rekonsiliasi setelah integrasi T2.10

Inventaris sembilan keterbatasan tetap merupakan hasil audit baseline v1, bukan sembilan bug v3/v4 yang telah dibuktikan. Main `f9a32b5` menambahkan ruleset v2 dan v3, profil bertipe, serta readiness-v3. V2 menyempurnakan atribusi temuan LV-E01; v3 memperketat bentuk return LV-R01 (`response()->json()` atau `response()->noContent()`). Ini perubahan source yang terlihat, bukan bukti bahwa seluruh variasi EDGE-002, SYN-020, atau SYN-024 sudah teratasi. Tidak dilakukan prediksi empiris baru pada korpus T3 selama revisi dokumen.

| Aturan audit | Status rekonsiliasi | Tindak lanjut development |
| --- | --- | --- |
| LV-S07 | Return type bebas (K-7); parameter saran pada v4 | Uji bentuk parameter dan runtime terpisah; return type saja bukan V |
| LV-V01 | Inti wajib, cara saran; validator tidak berjalan hanya diatribusikan ke inti V01 | Uji eksekusi efektif, urutan persistence, dan hasil validasi yang diabaikan |
| LV-V03 | Wajib bersyarat unique | Uji target tabel/kolom dan identitas ignore tepercaya |
| LV-V04 | Saran; K-4 menyelesaikan atribusi validator tidak berjalan | Uji literal 422, konteks respons, dan cacat independen |
| LV-V05 | NA pada spesifikasi historis; definisi baru masih pending | Uji jalur nullable setelah definisi disahkan; jangan menghitung NA sebagai TN |
| LV-I01 | Saran | Uji asal data dan reassignment |
| LV-I02 | Saran | Uji batas pengecualian input validator |
| LV-E03 | Saran | Uji query builder yang disimpan pada variabel |
| LV-R01 | Saran; v3 memperketat bentuk return; K-2/K-3 memperjelas atribusi | Uji varian respons dan satu kasus method hilang dengan label terkunci atau sebagai diagnosis terkontrol |

K-5 memerlukan implementasi v4 untuk klasifikasi wajib/saran, pemisahan dua bagian aturan campuran, gate pemeriksaan yang tidak melewatkan functional test hanya karena temuan saran, stopping criteria dan prioritas feedback. Seluruh temuan tetap dicatat. Tidak ada perubahan pada detektor v1–v3 oleh rekonsiliasi ini. Perubahan baru berdasarkan bukti development, berversi, diuji regresi, dan selesai sebelum freeze final-v3.

### 15.1 Keterbatasan integrasi dan paket historis (terpisah dari sembilan audit)

- Main yang diintegrasikan: `f9a32b5`; merge lokal: `169a92a`, tanpa conflict. Source profil v1–v3 dari main tidak dimodifikasi oleh revisi dokumen T2. Pemeriksaan Git pada source/evidence dan fingerprint v1 lulus.
- Regression suite: 348 test dijalankan. Sebelum pemulihan PHP terdapat 23 failure (termasuk subtest) dan 1 skip; setelah PHP 8.3.37 serta Composer autoload terverifikasi, tersisa 6 failure dan 1 skip, tanpa failure PHP yang sebelumnya teridentifikasi. Enam failure tersebar pada `test_ab_final.py` (1), `test_ab_protocol.py` (3), `test_ab_review.py` (1), dan `test_eval_v2.py` (1). Full suite tidak dinyatakan PASS. Angka failure tidak diperlakukan sebagai metrik akurasi Critic atau jumlah unik test yang gagal tanpa rincian subtest.
- Paket `evaluation/final-v1` dan `evaluation/final-v2` tidak menunjukkan perubahan pada pemeriksaan Git terhadap HEAD sebelum merge. Expected SHA-256 paket `161800f41fcf6601b0e7935fcb2cc01c87506ec420fb0907a6f38262df913a78`, actual `4991001cbd19f47ee82133f7c2670d1d12f582977c8ad035703a9391528e67d6`. Pemeriksaan 640 file final-v1 menunjukkan `i/lf w/lf`. Pola menyerupai masalah historis T1, tetapi pencarian hash/nama test di dokumentasi T1 tidak menemukan kecocokan dan penyebab enam failure belum dikonfirmasi secara definitif. Tidak ada penggantian expected hash atau assertion. Integrasi: COMPLETED_WITH_LIMITATIONS; paket evaluasi historis tetap gagal integrity gate pada lingkungan ini. Pemulihan paket dipisah dari finalisasi T2 dan wajib diselesaikan untuk penggunaan yang memerlukan paket tersebut.
- PRD v1.4 dan tiga dokumen definisi/klasifikasi/rubrik telah direvisi; pemeriksaan Git tahap T2.10.3–4 tidak melaporkan whitespace error. Verifikasi checksum paket finalisasi baru, commit dokumentasi, push dan PR masih pending.

Kegagalan integritas paket tidak boleh dihitung sebagai FP/FN Critic. Penyebab enam failure belum terkonfirmasi; dokumentasikan sebagai blocker penggunaan paket historis yang bersangkutan, bukan klaim seluruh source kompatibel secara perilaku.
