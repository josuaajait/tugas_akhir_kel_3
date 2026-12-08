# Perbandingan baseline v3 dengan detektor v4

Perbandingan utama memakai 990 pasangan yang identik, snapshot preliminary terkunci, dan agregasi baseline eksploratif. Kolom delta menyatakan perubahan v4 dikurangi v3 dalam poin persentase.

## Tingkat aturan, complete case

| Metrik | v3 | v4 | Delta |
|---|---:|---:|---:|
| Precision | 95,0000% (57/60) | 100,0000% (55/55) | +5,0000 |
| Recall | 95,0000% (57/60) | 100,0000% (55/55) | +5,0000 |
| Full reference recall | 91,9355% (57/62) | 88,7097% (55/62) | −3,2258 |
| FPR | 0,4425% (3/678) | 0,0000% (0/795) | −0,4425 |
| F1 | 95,0000% (114/120) | 100,0000% (110/110) | +5,0000 |
| Accuracy | 99,1870% (732/738) | 100,0000% (850/850) | +0,8130 |
| Prediction coverage | 80,4798% (738/917) | 92,6936% (850/917) | +12,2137 |
| Overall scored coverage | 74,5455% (738/990) | 85,8586% (850/990) | +11,3131 |

| Tingkat | TP/FP/TN/FN v3 | TP/FP/TN/FN v4 | Pelanggaran belum terperiksa v3 → v4 |
|---|---:|---:|---:|
| Aturan | 57/3/675/3 | 55/0/795/0 | 2 → 7 |
| Controller | 38/1/0/0 | 41/0/0/0 | 3 → 0 |

## Tingkat controller, complete case

| Metrik | v3 | v4 | Delta |
|---|---:|---:|---:|
| Precision | 97,4359% (38/39) | 100,0000% (41/41) | +2,5641 |
| Recall | 100,0000% (38/38) | 100,0000% (41/41) | 0,0000 |
| Full reference recall | 92,6829% (38/41) | 100,0000% (41/41) | +7,3171 |
| FPR | 100,0000% (1/1) | N/A (0/0) | N/A |
| F1 | 98,7013% (76/77) | 100,0000% (82/82) | +1,2987 |
| Accuracy | 97,4359% (38/39) | 100,0000% (41/41) | +2,5641 |
| Prediction dan overall scored coverage | 86,6667% (39/45) | 91,1111% (41/45) | +4,4444 |

## Common scored set

Irisan acuan dan prediksi biner pada kedua profil mencakup 698 pasangan aturan dan 38 controller. Pada irisan aturan, v3 memiliki 51 TP, 3 FP, 641 TN dan 3 FN. v4 memiliki 54 TP dan 644 TN. Precision dan recall naik dari 51/54 menjadi 54/54 (+5,5556 poin), FPR berubah dari 3/644 menjadi 0/644 (−0,4658 poin), F1 dari 102/108 menjadi 108/108 (+5,5556 poin), dan accuracy dari 692/698 menjadi 698/698 (+0,8596 poin). Semua 38 controller pada irisan adalah TP untuk kedua profil. FPR pada irisan controller tidak terdefinisi untuk keduanya.

Tiga FP dan tiga FN aturan v3 berubah menjadi klasifikasi benar pada snapshot preliminary. Ada 152 pasangan baru terperiksa dan 40 berubah menjadi tidak terperiksa, semuanya beracuan biner. Pada tingkat controller, satu FP v3 beralih ke tidak terperiksa dan tiga controller menjadi TP. Full reference recall tingkat aturan turun meskipun enam kesalahan pada irisan terkoreksi. JSON menyimpan ukuran irisan, distribusi transisi, metrik per aturan dan asal, pembilang, penyebut, dan perubahan di setiap agregat.

| Prediksi v3 | Prediksi v4 | Pasangan aturan |
|---|---|---:|
| COMPLIANT | COMPLIANT | 641 |
| COMPLIANT | NOT_EVALUATED | 34 |
| COMPLIANT | VIOLATED | 3 |
| NOT_EVALUATED | COMPLIANT | 151 |
| NOT_EVALUATED | NOT_EVALUATED | 100 |
| NOT_EVALUATED | VIOLATED | 1 |
| VIOLATED | COMPLIANT | 3 |
| VIOLATED | NOT_EVALUATED | 6 |
| VIOLATED | VIOLATED | 51 |

`work/laravel-t3-review/component-detector-v3-v4-comparison/comparison-v3-v4.json` memiliki SHA-256 `04145ab8897ba82dc46cc9d3ca27301b8864cc9af2f2986c64989565bf1939c9`. Audit komparasi menghitung ulang angka dari kedua matriks dan memeriksa fingerprint baseline. [Analisis ketidaksesuaian](detector-v4-error-analysis-report.md)

## Iterasi formatif 02 dibandingkan dengan baseline v3

| Metrik aturan | v3 | Iterasi 02 | Delta |
|---|---:|---:|---:|
| Precision | 95,0000% (57/60) | 100,0000% (57/57) | +5,0000 |
| Recall | 95,0000% (57/60) | 100,0000% (57/57) | +5,0000 |
| Full reference recall | 91,9355% (57/62) | 91,9355% (57/62) | 0,0000 |
| FPR | 0,4425% (3/678) | 0,0000% (0/795) | −0,4425 |
| F1 | 95,0000% (114/120) | 100,0000% (114/114) | +5,0000 |
| Accuracy | 99,1870% (732/738) | 100,0000% (852/852) | +0,8130 |
| Prediction coverage | 80,4798% (738/917) | 92,9117% (852/917) | +12,4318 |
| Overall scored coverage | 74,5455% (738/990) | 86,0606% (852/990) | +11,5152 |

Common scored set iterasi 02 berisi 700 pasangan aturan dan 38 controller. Pada irisan aturan, v3 memiliki 53 TP, 3 FP, 641 TN dan 3 FN. Iterasi 02 memiliki 56 TP dan 644 TN. Precision dan recall berubah dari 53/56 menjadi 56/56 (+5,3571 poin), FPR dari 3/644 menjadi 0/644 (−0,4658 poin), F1 dari 106/112 menjadi 112/112 (+5,3571 poin), dan accuracy dari 694/700 menjadi 700/700 (+0,8571 poin). Keluaran berisi 152 pasangan baru terperiksa dan 38 pasangan beralih ke tidak terperiksa dibandingkan v3. Hasil dan delta tingkat controller sama dengan run utama.

Fingerprint JSON `work/laravel-t3-review/component-detector-v3-v4-comparison-iteration-02/comparison-v3-v4.json` adalah `3dfa5d1613df691c861324d4366e22113c731e47206c0e85d03771a7c7dfa4db`.
