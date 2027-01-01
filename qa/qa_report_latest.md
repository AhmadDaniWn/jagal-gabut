# QA Report - Jagal Gabut v2.2 (Rich Background & Detail Fix)

- Total renders: 4

| Render | Size | Luma (Mean) | Contrast (Std) | Noise (HF Est) |
| --- | --- | --- | --- | --- |
| `s01_pos_ronda.png` | 1131 KB | 70.08 | 59.42 | 0.662 |
| `s02_jalan_desa_ratna.png` | 1087 KB | 49.63 | 44.43 | 0.555 |
| `s03_rumah_pak_rt.png` | 1094 KB | 132.80 | 45.14 | 0.609 |
| `s04_jalan_desa_pulang.png` | 1034 KB | 38.05 | 29.87 | 0.528 |

## Verifikasi 10 Teknik Grafis Sinematik

| # | Teknik | Status | Detail Implementasi |
| --- | --- | --- | --- |
| 01 | **Procedural Modeling** | `PASS` | Genteng ber-ridge, pagar silang bevel, tiang lampu ber-kap lengkap, plafon kayu s03, kentongan bambu, jam dinding, kalender, papan KETUA RT 03 |
| 02 | **PBR Material** | `PASS` | Roughness/Metallic/IOR/Bump terpisah (plester 0.85, kayu 0.70, aspal 0.84, terakota 0.16, motor Metallic 0.55) |
| 03 | **Procedural Texture** | `PASS` | Multi-layer Noise + Voronoi + Wave/Brick (serat kayu, retak plester, agregat aspal, nat keramik, mask genangan organik) |
| 04 | **Hair and Fur** | `PASS` | Instanced grass tufts tepi jalan (s01/s02/s04) + coir bristle fibers keset pintu s03 |
| 05 | **Clearcoat** | `PASS` | Coat Weight=1.0, Coat Roughness=0.05 pada motor Mbak Ratna, lantai terakota s03, cangkir kopi, dan genangan air |
| 06 | **Instancing** | `PASS` | Linked-data mesh instancing untuk rumput, bilah pagar, genteng/ridge atap, dan daun pohon tropis |
| 07 | **Wet Reflection** | `PASS` | Genangan s02 & s04 memakai noise alpha mask organik, Roughness 0.03-0.09, ripple bump 0.015 |
| 08 | **Practical Lights** | `PASS` | Bohlam fisik dalam kap lampu (lampu kanan s04 menempel utuh di ujung lengan tiang), window emitters, cone falloff kuadratik opacity <= 0.05 |
| 09 | **Depth of Field** | `PASS` | Shallow DoF aktif (s01 f/2.6, s02 f/2.5, s03 f/2.8, s04 f/2.4) fokus tepat ke karakter utama |
| 10 | **Bloom & Color Grade** | `PASS` | Fog Glow selektif threshold=1.7 mix=-0.78, AgX Medium High Contrast, Color Balance warm/indigo, vignette tipis |
