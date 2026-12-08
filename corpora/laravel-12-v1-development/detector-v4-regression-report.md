# Regresi perangkat lunak T3.7.B–F

Durasi berikut berasal dari ringkasan unittest, kecuali lint PHP langsung. Pengujian terarah juga tercakup di beberapa suite agregat, sehingga baris tidak dijumlahkan.

| Suite | Lulus | Gagal | Error | Skip | Detik |
|---|---:|---:|---:|---:|---:|
| Detektor v4 awal yang dipindahkan | 33 | 0 | 0 | 0 | 3,273 |
| Detektor v4 terintegrasi, termasuk Pint Docker | 64 | 0 | 0 | 0 | 19,312 |
| Integrasi profil, CLI, loop, feedback dan Pint v4 | 11 | 0 | 0 | 0 | 9,238 |
| Registry dan fingerprint profil | 1 | 0 | 0 | 0 | 0,019 |
| CLI smoke v4 | 1 | 0 | 0 | 0 | 2,201 |
| Loop dan feedback v4 | 6 | 0 | 0 | 0 | 2,284 |
| Pint Docker nyata | 1 | 0 | 0 | 0 | 8,614 |
| Detektor Laravel historis | 33 | 0 | 0 | 1 | 22,971 |
| T3 tooling | 157 | 0 | 0 | 0 | 23,392 |
| Runner baseline v3 | 12 | 0 | 0 | 0 | 3,611 |
| Evaluator baseline v3 | 14 | 0 | 0 | 0 | 0,013 |
| Runner dan adapter v4 | 6 | 0 | 0 | 0 | 0,038 |
| Evaluator v4 | 3 | 0 | 0 | 0 | 0,005 |
| Comparison v3–v4 | 4 | 0 | 0 | 0 | 0,015 |
| Preliminary review tooling | 31 | 0 | 0 | 0 | 23,402 |
| T5 tooling | 53 | 0 | 0 | 0 | 0,440 |
| PHP lint valid dan invalid, langsung | 2 | 0 | 0 | 0 | 0,110 |
| Main suite, run utama | 440 | 6 | 0 | 1 | 447,161 |
| Reproduksi kegagalan historis pada checkout bersih c37b434 | 0 | 6 | 0 | 0 | 11,947 |

Tes Docker menguji hasil style lulus dan gagal, galat lingkungan, penolakan sintaks atau receipt yang tidak terikat, identitas image, versi, preset dan pelestarian byte kandidat. Smoke CLI aktual menghasilkan exit 0, 22 status, `MANDATORY_RULES_PASSED` dan `PASSED_STYLE`. Pengujian loop dan feedback menggunakan fixture lokal dan runner uji. Tes historis Pint host opsional dilewati.

## Enam kegagalan historis

Pengujian terarah pada snapshot bersih commit `c37b434d8657d7750892041f2eeec6d68ebdb5d2` mereproduksi enam kegagalan yang dilaporkan pada baseline.

- `test_ab_final.FinalAblationTests.test_packet_fingerprint_preserved`
- `test_eval_v2.EvalV2Tests.test_original_fingerprint_and_new_counts`
- `test_ab_protocol.ABProtocolTests.test_changing_draft_status_does_not_bypass_config_or_human_review`
- `test_ab_protocol.ABProtocolTests.test_draft_is_integrity_verified_but_blocked_without_model_construction`
- `test_ab_protocol.ABProtocolTests.test_complete_configuration_can_pass_gate_but_review_remains_a_separate_check`
- `test_ab_review.ABReviewRegressions.test_external_review_fixture_passes_without_editing_packet_or_mocking_reviews`

Hash paket final-v1 yang dihitung ulang adalah `4991001cbd19f47ee82133f7c2670d1d12f582977c8ad035703a9391528e67d6` pada snapshot bersih dan working tree. Galat binding S1 direproduksi. Diagnostik terpisah menunjukkan bahwa satu file CRLF yang sudah ada, `resource_templates/ResourceReadinessTest.php`, menjelaskan perbedaan hash paket final-v2 antara arsip Git LF dan checkout saat ini. Sumber dan assertion historis dipertahankan.

Log dan manifest pengujian tersedia di `work/laravel-t3-review/component-detector-v4-testing/`.

## Iterasi formatif 02

| Suite | Lulus | Gagal | Error | Skip | Detik |
|---|---:|---:|---:|---:|---:|
| Empat fixture provenans, sebelum perbaikan | 1 | 3 | 0 | 0 | 0,836 |
| Empat fixture provenans, sesudah perbaikan | 4 | 0 | 0 | 0 | 0,959 |
| Detektor v4, termasuk Pint Docker | 68 | 0 | 0 | 0 | 33,880 |
| Integrasi profil, CLI, loop, feedback dan Pint v4 | 11 | 0 | 0 | 0 | 15,479 |
| T3 tooling | 157 | 0 | 0 | 0 | 38,392 |
| Runner dan adapter v4 | 6 | 0 | 0 | 0 | 0,052 |
| Evaluator v4 | 3 | 0 | 0 | 0 | 0,010 |
| Comparison program | 4 | 0 | 0 | 0 | 0,010 |
| Main suite, iterasi 02 | 444 | 6 | 0 | 1 | 571,744 |

Keenam kegagalan main suite iterasi 02 cocok dengan enam kegagalan pada snapshot Git bersih. Skip adalah tes Pint host opsional dan cek Pint Docker lepas lulus. Manifest `product-main/test-manifest.verified.json` memperbaiki pembacaan ringkasan skip oleh parser laporan pertama. Log unittest mentah dan hasil arsip pertama tetap tersimpan. Manifest koreksi tercakup dalam bukti iterasi 02.
