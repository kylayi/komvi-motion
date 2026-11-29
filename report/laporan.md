---
title: "Laporan Eksperimen Computer Vision — P02 Motion Detection & Object Tracking"
lang: id
---

```{=html}
<div class="cover">
  <p class="cover-title">LAPORAN EKSPERIMEN</p>
  <p class="cover-course">Computer Vision</p>
  <img class="cover-logo" src="assets/logo_upi.png" alt="Logo UPI">
  <p class="cover-main">Deteksi Gerakan dan Pelacakan Objek: Frame Differencing vs MOG2<br>serta Centroid Tracking vs Optical Flow Lucas–Kanade</p>
  <p class="cover-sub">dengan Studi Kasus: P02 Motion Detection &amp; Object Tracking (10 Video Rekaman)</p>
  <p class="cover-by"><u>Dibuat oleh:</u></p>
  <p class="cover-name">NIM/Nama: 2402756 / Aulia Aufa Zahron</p>
  <p class="cover-name">NIM/Nama: 2402730 / Kaylla Asyifa</p>
  <p class="cover-name">NIM/Nama: 2402905 / Muhammad Nur Kahfi</p>
  <p class="cover-name">NIM/Nama: 2400867 / Reifana Muhamad Al Kindi</p>
  <p class="cover-date">Tanggal: 29 November 2026</p>
  <p class="cover-univ">Universitas Pendidikan Indonesia</p>
</div>
```

# I. Pendahuluan

## 1. Latar Belakang

Deteksi gerakan dan pelacakan objek menjadi dasar banyak sistem *computer vision*: CCTV pintar, penghitung pengunjung, dan analisis lalu lintas pejalan kaki. Pada kamera statis, objek bergerak dapat dipisahkan dari latar tanpa *deep learning*. Caranya adalah memodelkan perubahan intensitas piksel terhadap waktu. Pendekatan klasik ini ringan dan mudah dijelaskan, tetapi memiliki kelemahan khas: sensitif terhadap perubahan cahaya, objek yang berhenti, objek yang saling menempel, dan *occlusion*.

## 2. Rumusan Masalah

1. Bagaimana mendeteksi orang yang bergerak pada video kamera statis dan menentukan *bounding box*-nya?
2. Bagaimana melacak posisi setiap objek antar-frame serta menghitung lintasan dan kecepatannya dalam pixel/detik?
3. Seberapa baik *frame differencing* dibandingkan MOG2, dan *centroid tracking* dibandingkan *centroid tracking* + *optical flow*, pada variasi kecepatan, arah, objek diam, multi-objek, *occlusion*, dan pencahayaan?

## 3. Tujuan Eksperimen

1. Membandingkan performa deteksi gerakan *Frame Differencing* (FD) dan MOG2 dalam menemukan objek bergerak dan *bounding box*-nya. Perbandingan dilakukan untuk mengetahui karakteristik masing-masing metode, yaitu metode tanpa model latar dan metode model latar statistik.
2. Membandingkan dua konfigurasi tracking, yaitu *Centroid* (T1) dan *Centroid + Lucas–Kanade optical flow* (T2), dalam menjaga identitas dan kontinuitas lintasan objek.
3. Menguji ketahanan metode terhadap perubahan kecepatan, perubahan pencahayaan, dan *occlusion* sesuai eksperimen wajib, serta terhadap perubahan arah, objek diam, dan multi-objek.
4. Mengevaluasi *trade-off* antara kualitas (precision, recall, F1, *position error*, ID switch) dan efisiensi komputasi (FPS) untuk menentukan konfigurasi yang sesuai bagi aplikasi *real-time*.

## 4. Batasan

* Kamera statis dan indoor. Objek berupa orang yang berjalan di depan dinding polos.
* Seluruh frame diproses pada resolusi 640×360. Kecepatan dinyatakan dalam **pixel/detik** pada resolusi tersebut. Karena tidak ada kalibrasi metrik, laporan ini tidak mengklaim kecepatan dalam m/s.
* *Region of interest* (ROI) adalah area dinding (x < 544 px). Pintu di sisi kanan, tempat orang lain berdiri atau lewat, tidak dievaluasi.
* Laporan ini hanya membahas metode klasik sesuai materi kuliah, tanpa detektor *deep learning*.

# II. Deskripsi Dataset

Dataset direkam sendiri oleh kelompok: 10 video dari kamera HP yang diletakkan diam, 30 fps, total 2.591 frame (±86 detik). Setiap video merepresentasikan satu skenario uji.

: Tabel 1. Skenario video dan aspek yang diuji

| No | Video | Skenario | Aspek Uji | Resolusi Asli | Frame |
|:--:|:--|:--|:--|:--:|:--:|
| 1 | v01_jalan_pelan | 1 orang jalan santai kiri → kanan | Baseline | 1280×720 | 366 |
| 2 | v02_jalan_cepat | 1 orang jalan cepat / setengah lari | Kecepatan | 3840×2160 | 183 |
| 3 | v03_lari | 1 orang lari (pada rekaman: kiri → kanan) | Kecepatan tinggi | 3840×2160 | 142 |
| 4 | v04_bolak_balik | jalan, putar balik, kembali | Perubahan arah | 1280×720 | 280 |
| 5 | v05_berhenti | jalan, berhenti ±3 detik, lanjut | Objek diam | 1280×720 | 318 |
| 6 | v06_dua_berpapasan | 2 orang dari arah berlawanan | Multi-objek, ID tertukar | 3840×2160 | 221 |
| 7 | v07_dua_beriringan | 2 orang searah berdekatan, lalu berpisah | Objek menempel | 3840×2160 | 231 |
| 8 | v08_occlusion | orang lewat di belakang penghalang | *Occlusion* | 3840×2160 | 227 |
| 9 | v09_lampu_redup | skenario v01 dengan lampu redup | Cahaya rendah | 1920×1080 | 324 |
| 10 | v10_lampu_berubah | lampu dimatikan/dinyalakan saat orang lewat | Perubahan cahaya | 1920×1080 | 299 |

Untuk evaluasi kuantitatif dibuat anotasi *ground truth* (GT) berupa *bounding box* setiap objek pada setiap frame. Hasilnya 1.978 kotak objek pada 1.796 frame yang berisi objek. Format anotasinya dirangkum pada Tabel 2, dan cara pembuatannya dijelaskan pada Bagian IV.

: Tabel 2. Struktur data anotasi dan data posisi hasil tracking

| Berkas | Kolom | Makna | Peran |
|:--|:--|:--|:--|
| `dataset/annotations/<video>.csv` | frame, obj, x, y, w, h | bbox GT per objek per frame (640×360) | Acuan evaluasi |
| `dataset/annotations/manual_keyframes.csv` | video, obj, frame, x, y, w, h | keyframe manual untuk segmen sulit | Koreksi GT |
| `results/tracks/<video>__<det>__<trk>.csv` | frame, time_s, track_id, x, y, w, h, cx, cy, speed_px_per_s, predicted | posisi & kecepatan hasil sistem | Keluaran |

# III. Exploratory Data Analysis (EDA)

## 1. Karakteristik Pencahayaan, Ukuran, dan Kecepatan Objek

Statistik per video dihitung pada area ROI (Gambar 1, Tabel 3). Video v01–v08 memiliki kecerahan rata-rata 147–161 (skala 0–255). Video v09 jauh lebih gelap (57) dengan kontras setengahnya (27,7 vs ±55). Pada v10, kecerahan turun dari ±150 hingga 1,9 (hampir hitam) saat lampu dimatikan, lalu naik hingga 212 saat lampu dinyalakan kembali (Gambar 2).

![Gambar 1. Kecerahan ROI, kecepatan objek GT, dan ukuran relatif objek pada setiap video](../results/plots/eda_overview.png){width=92%}

: Tabel 3. Statistik dataset per video (dihitung dari frame dan anotasi GT)

| Video | Frame berisi objek | Objek | Kecerahan rata² (min–maks) | Kontras | Luas bbox / ROI | Kecepatan GT median (px/s) | P90 (px/s) |
|:--|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| v01 | 262 | 1 | 155 (140–172) | 53,0 | 0,29 | 62 | 140 |
| v02 | 107 | 1 | 157 (137–173) | 49,0 | 0,29 | 187 | 351 |
| v03 | 62 | 1 | 161 (136–175) | 43,5 | 0,27 | 355 | 470 |
| v04 | 243 | 1 | 155 (137–174) | 55,5 | 0,27 | 146 | 248 |
| v05 | 249 | 1 | 153 (140–173) | 55,1 | 0,29 | 72 | 192 |
| v06 | 165 | 2 | 149 (114–175) | 56,8 | 0,26 | 129 | 237 |
| v07 | 178 | 2 | 152 (115–171) | 55,4 | 0,24 | 123 | 221 |
| v08 | 157 | 1 | 147 (128–163) | 58,9 | 0,30 | 78 | 284 |
| v09 | 151 | 1 | **57 (41–87)** | **27,7** | 0,28 | 113 | 149 |
| v10 | 222 | 1 | 142 (**1,9**–212) | 44,4 | 0,27 | 83 | 158 |

::: insight
**Key Insight.** Variasi kecepatan sudah terwakili dengan baik: median kecepatan naik sekitar 6 kali dari v01 (62 px/s) ke v03 (355 px/s). Objek sangat besar (±27% luas ROI) karena orang berjalan dekat kamera. Akibatnya objek sering terpotong tepi frame dan dua orang mudah menyatu menjadi satu blob. Kontras v09 yang hanya setengah video lain menjadi indikasi awal bahwa threshold global FD akan bermasalah pada cahaya rendah.
:::

![Gambar 2. Profil kecerahan rata-rata ROI terhadap waktu (v01 baseline, v09 redup, v10 lampu berubah)](../results/plots/eda_brightness.png){width=66%}

## 2. Karakteristik Latar dan Gangguan

Pemeriksaan visual seluruh frame (Lampiran F) menemukan beberapa sumber gangguan:

* **Auto-exposure kamera.** Saat orang berbaju gelap masuk frame, kamera menyesuaikan kecerahan sehingga warna dinding ikut berubah.
* **Penghalang v08.** Tiang yang sangat dekat dengan kamera bergeser beberapa piksel selama rekaman.
* **Area pintu di kanan.** Orang lain berdiri atau lewat di area ini (v08, v10). Area ini dikeluarkan dengan ROI.
* **Kabel dan bayangan di dinding** yang bergoyang saat orang lewat.

::: insight
**Key Insight.** Sumber kesalahan terbesar bukan *noise* acak, melainkan perubahan global (exposure, lampu) dan gerakan non-target (penghalang, kabel). FD dan MOG2 diperkirakan bereaksi berbeda: FD hanya melihat 2 frame sehingga cepat "lupa", sedangkan MOG2 menyimpan model latar sehingga lebih lambat pulih.
:::

# IV. Penyiapan Data (Data Preprocessing)

## 1. Ekstraksi Frame dan Normalisasi Resolusi

Frame diekstraksi dengan `cv2.VideoCapture`. Metadata rotasi video .MOV (rotasi 180°) diterapkan otomatis oleh backend FFmpeg OpenCV. Video sumber memiliki tiga resolusi berbeda (720p, 1080p, 4K), sehingga seluruh frame di-*resize* ke 640×360 dengan interpolasi `INTER_AREA`. Langkah ini membuat parameter morfologi, luas minimum kontur, jarak asosiasi, dan satuan kecepatan setara antar-video. Langkah ini juga mempercepat pemrosesan video 4K sekitar 36 kali (jumlah piksel 8,3 juta → 0,23 juta).

: Tabel 4. Before-after penyiapan frame

| Aspek | Sebelum | Sesudah | Keputusan |
|:--|:--:|:--:|:--|
| Resolusi | 1280×720 / 1920×1080 / 3840×2160 | 640×360 | Disamakan |
| Orientasi .MOV | rotasi −180° (metadata) | tegak | Rotasi otomatis |
| Area analisis | seluruh frame | x < 544 px (ROI dinding) | Pintu/distraktor dikeluarkan |
| Jumlah frame | 2.591 | 2.591 | Tidak ada frame dibuang |

## 2. Pembuatan Ground Truth

Anotasi GT dibuat semi-otomatis dengan metode yang **berbeda** dari detektor yang diuji:

1. **Background plate.** Median temporal seluruh video setelah normalisasi *gain* kecerahan, untuk mengompensasi auto-exposure.
2. **Segmentasi.** Selisih absolut terhadap plate diberi threshold, dibersihkan dengan morfologi, lalu diubah menjadi komponen terhubung. Hanya kotak yang menyentuh tepi bawah frame yang dipertahankan, karena orang selalu berdiri di lantai.
3. **Verifikasi visual.** Lembar kontak setiap video diperiksa (Lampiran F).
4. **Keyframe manual.** Segmen yang gagal dianotasi manual setiap 8–10 frame lalu diinterpolasi linear (Tabel 5). Pada *occlusion*, kotak GT mencakup seluruh tubuh, termasuk bagian yang tertutup (*amodal*).
5. **ID objek** dihubungkan antar-frame dengan centroid terdekat agar ID switch dapat dihitung.

: Tabel 5. Segmen yang dianotasi manual

| Video | Rentang frame | Alasan |
|:--|:--:|:--|
| v06_dua_berpapasan | 56–160 | dua orang menyatu menjadi satu blob saat berpapasan |
| v07_dua_beriringan | 48–136 | dua orang menempel, saling menutupi |
| v08_occlusion | 100–164 | badan terbelah oleh penghalang |
| v09_lampu_redup | seluruh video | kontras terlalu rendah untuk plate |
| v10_lampu_berubah | 121–185 | lampu padam/menyala |

::: insight
**Key Insight.** GT dibuat dengan *background plate* median, bukan dengan FD atau MOG2. Plate median melihat seluruh video sekaligus (tidak kausal), sehingga lebih akurat daripada detektor *online*. Meski begitu, prinsipnya sama-sama "beda dari latar", sehingga metrik IoU sedikit menguntungkan metode berbasis latar. Keterbatasan ini dibahas pada Bagian VIII.
:::

# V. Metode Eksperimen

## 1. Pipeline Sistem

![Gambar 3. Pipeline deteksi gerakan dan pelacakan objek](../results/images/pipeline.png){width=96%}

## 2. Deteksi Gerakan

**Frame Differencing (FD).** Frame dikonversi ke grayscale dan diberi Gaussian blur 5×5 (G). Piksel dianggap bergerak bila

$$D_t(x,y) = \begin{cases}1 & |G_t(x,y) - G_{t-k}(x,y)| > T\\ 0 & \text{lainnya}\end{cases}$$

dengan k = 2 frame dan T = 25. FD tidak menyimpan model latar.

**MOG2** (Zivkovic, 2004). Setiap piksel dimodelkan sebagai campuran K Gaussian adaptif, $p(x)=\sum_k \pi_k\,\mathcal N(x;\mu_k,\sigma_k^2 I)$. Piksel dianggap *foreground* bila jarak Mahalanobis kuadratnya ke setiap komponen latar melebihi `varThreshold`. Parameter: `history=300`, `varThreshold=32`, `detectShadows=True`. Piksel bayangan (nilai 127) dibuang dengan threshold 200.

**Segmentasi dan bounding box** (sama untuk kedua detektor):

1. Mask dipotong ke ROI.
2. *Opening* 3×3 untuk membuang noise.
3. *Closing* elips 25×25 untuk menyatukan bagian tubuh, lalu dilasi 5×5.
4. `findContours` menghasilkan kontur; kontur dengan luas < 1.500 px dibuang.
5. Kotak yang tumpang-tindih horizontal > 50% digabung.

## 3. Tracking dan Estimasi Kecepatan

**T1 — Centroid tracking.** Centroid $c=(x+w/2,\,y+h/2)$ setiap deteksi dipasangkan secara *greedy* dengan track terdekat (jarak ≤ 90 px). Deteksi tanpa pasangan menjadi track baru. Track dihapus setelah 5 frame tanpa deteksi, dan baru ditampilkan setelah berumur ≥ 3 frame.

**T2 — Centroid + Lucas–Kanade.** Langkah tambahannya:

1. Titik fitur Shi–Tomasi (≤ 60 titik) diambil di dalam bbox setiap kali track cocok dengan deteksi.
2. Pada frame berikutnya, titik dilacak dengan LK piramidal (window 21×21, 3 level). Bbox digeser sebesar median pergeseran titik **sebelum** asosiasi.
3. Saat deteksi hilang, track dipertahankan hingga 20 frame dengan posisi prediksi *flow*.

**Kecepatan.** Kecepatan dihitung dengan $v_t = \lVert c_t - c_{t-1}\rVert \cdot \text{fps} / \Delta f$ [pixel/detik], lalu dihaluskan dengan *moving average* 9 frame.

## 4. Skema Eksperimen

Eksperimen utama: 2 detektor × 2 tracker × 10 video = **40 run**. Tracker tidak mengubah keluaran detektor, sehingga metrik deteksi bergantung hanya pada detektor, sedangkan metrik tracking bergantung pada kombinasi keduanya. Uji sensitivitas parameter dilakukan terpisah (Tabel 6, Lampiran C–D).

: Tabel 6. Parameter utama dan ruang uji sensitivitas

| Komponen | Parameter | Nilai Utama | Nilai yang Diuji |
|:--|:--|:--:|:--|
| FrameDiff | threshold T | 25 | 10, 15, 25, 35, 50 |
| FrameDiff | jarak frame k | 2 | 1, 2, 4, 6 |
| MOG2 | varThreshold | 32 | 8, 16, 32, 64, 100 |
| MOG2 | history | 300 | 50, 100, 300, 500 |
| Centroid | jarak asosiasi max_dist | 90 px | 30, 60, 90, 150 |
| Centroid / +LK | max_missed | 5 / 20 frame | — |
| Morfologi | closing, luas minimum | 25×25, 1.500 px | — |

Parameter utama ditetapkan sebelum evaluasi berdasarkan nilai umum dan uji visual pada v01. Parameter ini **tidak** dipilih dari hasil sweep, karena dataset yang sama dipakai untuk evaluasi dan tidak ada data uji terpisah. Sweep dipakai untuk menganalisis sensitivitas.

## 5. Metrik Evaluasi

: Tabel 7. Metrik evaluasi

| Metrik | Definisi |
|:--|:--|
| Precision, Recall, F1 | Deteksi cocok bila IoU ≥ 0,3 dengan GT (pencocokan greedy satu-ke-satu per frame). Nilai *micro* menggabungkan TP/FP/FN seluruh video |
| Mean IoU | Rata-rata IoU pasangan yang cocok |
| *Position error* | Rata-rata jarak centroid track–GT (px) pada pasangan cocok (≤ 80 px) |
| *Track recall* | Proporsi objek GT per frame yang diikuti oleh suatu track |
| ID switch | Jumlah pergantian ID track yang mengikuti satu objek GT |
| *Speed error* | Rata-rata \|v_track − v_GT\| (px/s) |
| FPS | Frame / waktu (deteksi + tracking), tanpa I/O dan render, CPU 4 vCPU |

# VI. Implementasi

Program ditulis dalam Python dengan OpenCV 4, NumPy, dan Matplotlib. Seluruh eksperimen dijalankan dengan `python src/main.py` (±1,5 menit untuk 10 video termasuk render video), dan uji sensitivitas dengan `python src/experiments_extra.py`.

: Tabel 8. Arsitektur kode

| Berkas | Isi |
|:--|:--|
| `src/main.py` | *Entry point*: 40 run, CSV posisi, video hasil, grafik, `metrics.csv` |
| `src/common.py` | Pembacaan video, resize, ROI, daftar skenario |
| `src/detectors.py` | `FrameDiffDetector`, `MOG2Detector`, morfologi, contour → bbox |
| `src/trackers.py` | `CentroidTracker` (T1), `CentroidLKTracker` (T2) |
| `src/evaluate.py` | Pencocokan IoU, metrik deteksi/tracking, estimasi kecepatan |
| `src/make_annotations.py` | Pembuatan & verifikasi *ground truth* |
| `src/experiments_extra.py` | EDA dan uji sensitivitas parameter |
| `src/make_demo.py` | Menyusun `demo/demo.mp4` |

Keluaran program:

* `results/videos/<video>_tracking.mp4`: *bounding box*, ID, lintasan 60 frame terakhir, dan kecepatan (MOG2 + T2).
* `results/videos/<video>_compare.mp4`: tampilan 2×2 berisi FD + T1, MOG2 + T2, serta kedua mask.
* `results/tracks/` untuk data posisi per frame, `results/plots/` untuk grafik, dan `results/metrics.csv` untuk tabel metrik.

![Gambar 4. Contoh tahapan pada v10: frame asli, mask FD, mask MOG2, dan hasil tracking (kotak abu-abu = GT)](../results/images/v10_lampu_berubah_masks.jpg){width=66%}

# VII. Hasil Eksperimen dan Analisis

## 1. Hasil Utama Empat Konfigurasi

: Tabel 9. Perbandingan performa utama (rata-rata 10 video, resolusi 640×360)

| Detektor | Tracker | Precision | Recall | F1 | Pos. Error (px) | Track Recall | ID Switch (rata²) | Jumlah ID (rata²) | Speed Error (px/s) | FPS |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| FrameDiff | Centroid | 0,857 | 0,868 | 0,862 | **15,2** | 0,863 | 3,8 | 3,2 | 130,6 | **414** |
| FrameDiff | Centroid+LK | 0,857 | 0,868 | 0,862 | 15,6 | 0,891 | 3,5 | **2,7** | 126,0 | 202 |
| MOG2 | Centroid | 0,840 | **0,891** | **0,865** | 18,3 | 0,870 | **1,3** | 4,6 | **65,7** | 204 |
| MOG2 | Centroid+LK | 0,840 | 0,891 | 0,865 | 19,3 | **0,914** | 1,9 | 4,3 | 76,1 | 135 |

::: insight
**Key Insight.** F1 deteksi kedua metode hampir sama (0,862 vs 0,865), tetapi karakternya berbeda. FD lebih presisi dalam posisi (error 15,2 px) dan 2× lebih cepat. MOG2 memiliki recall lebih tinggi dan identitas lebih stabil (ID switch 1,3 vs 3,8). Penambahan LK flow menaikkan track recall pada kedua detektor.
:::

## 2. Frame Differencing vs MOG2 per Skenario

: Tabel 10. F1 deteksi per video (IoU ≥ 0,3)

| Video | Aspek | TP / FP / FN (FD) | F1 FD | TP / FP / FN (MOG2) | F1 MOG2 |
|:--|:--|:--:|:--:|:--:|:--:|
| v01 | Baseline | 262 / 6 / 0 | **0,98** | 260 / 35 / 2 | 0,93 |
| v02 | Kecepatan | 107 / 6 / 0 | 0,97 | 107 / 5 / 0 | 0,97 |
| v03 | Kecepatan tinggi | 61 / 3 / 1 | 0,96 | 62 / 5 / 0 | 0,96 |
| v04 | Perubahan arah | 236 / 14 / 7 | **0,95** | 224 / 32 / 19 | 0,89 |
| v05 | Objek diam | 167 / 14 / 82 | 0,77 | 216 / 8 / 33 | **0,91** |
| v06 | Multi-objek | 234 / 19 / 32 | **0,90** | 225 / 44 / 41 | 0,84 |
| v07 | Objek menempel | 202 / 20 / 57 | **0,83** | 168 / 31 / 91 | 0,73 |
| v08 | *Occlusion* | 151 / 51 / 6 | **0,84** | 150 / 78 / 7 | 0,77 |
| v09 | Cahaya rendah | 84 / 90 / 67 | 0,51 | 144 / 50 / 7 | **0,83** |
| v10 | Perubahan cahaya | 212 / 63 / 10 | 0,85 | 207 / 49 / 15 | **0,86** |

![Gambar 5. Precision, Recall, dan F1 deteksi per video](../results/plots/summary_detection.png){width=92%}

* **FD unggul** ketika objek terus bergerak dan latar stabil (v01–v04, v06–v08). FD tidak memiliki model latar, sehingga tidak ada *ghost*, dan perubahan exposure hilang dalam 2 frame. Pada v01, MOG2 menghasilkan 35 FP karena dinding kanan berubah warna saat kamera menyesuaikan exposure.
* **MOG2 unggul** ketika objek berhenti (v05: FN FD 82 vs MOG2 33) dan saat cahaya redup (v09: F1 0,51 vs 0,83). Model statistik per piksel mempertahankan objek diam sebagai *foreground* sampai terserap ke latar, dan variansi per piksel lebih adaptif daripada threshold global.

## 3. Centroid vs Centroid + Lucas–Kanade

: Tabel 11. Metrik tracking per skenario terpilih (MOG2)

| Video | Track Recall T1 | Track Recall T2 | ID Switch T1 | ID Switch T2 | Pos. Error T1 | Pos. Error T2 |
|:--|:--:|:--:|:--:|:--:|:--:|:--:|
| v05 objek diam | 0,82 | **0,90** | 1 | 1 | 14,9 | 20,6 |
| v06 berpapasan | 0,79 | **0,90** | 4 | 8 | 16,6 | 16,1 |
| v07 menempel | 0,59 | **0,66** | 3 | 5 | 24,7 | 27,1 |
| v09 redup | 0,80 | **0,94** | 2 | 2 | 26,9 | 29,3 |

![Gambar 6. Position error, track recall, dan ID switch per video untuk keempat konfigurasi](../results/plots/summary_tracking.png){width=92%}

::: insight
**Key Insight.** LK flow berguna ketika deteksi hilang sementara: track recall naik hingga +0,14 pada v09 dan +0,11 pada v06. Harganya adalah posisi prediksi yang kurang presisi (error naik hingga +6 px pada v05). Pada dua objek yang bersilangan (v06), track yang diperpanjang flow kadang "merebut" deteksi orang lain, sehingga ID switch bertambah. Optical flow tanpa model penampilan tidak menyelesaikan masalah identitas.
:::

## 4. Lintasan dan Estimasi Kecepatan

: Tabel 12. Kecepatan objek: GT vs estimasi sistem (median, pixel/detik)

| Video | GT | FD + Centroid | Speed Error FD | MOG2 + Centroid+LK | Speed Error MOG2 |
|:--|:--:|:--:|:--:|:--:|:--:|
| v01 pelan | 62 | 71 | 54 | 68 | 31 |
| v02 cepat | 187 | 179 | 28 | 184 | 40 |
| v03 lari | 355 | 307 | 36 | 330 | 54 |
| v04 bolak-balik | 146 | 158 | 46 | 204 | 105 |
| v05 berhenti | 72 | 130 | 102 | 113 | 48 |
| v09 redup | 113 | **531** | **659** | 136 | 104 |
| v10 lampu berubah | 83 | 102 | 166 | 85 | 60 |

Estimasi kecepatan pada skenario kecepatan (v01–v03) sesuai dengan GT: median FD dan MOG2 berada dalam ±15% dari GT. Urutan pelan < cepat < lari tertangkap dengan benar. Kesalahan besar muncul pada v09 FD: mask terfragmentasi sehingga centroid melompat-lompat dan kecepatan semu mencapai 531 px/s.

![Gambar 7. Posisi-x dan kecepatan terhadap waktu pada v04 (putar balik di t ≈ 5 s)](../results/plots/v04_bolak_balik_position_speed.png){width=64%}

## 5. Uji Sensitivitas Parameter

![Gambar 8. Pengaruh parameter detektor terhadap precision, recall, dan F1 (micro, 10 video)](../results/plots/sweep_detectors.png){width=96%}

: Tabel 13. Ringkasan uji sensitivitas (F1 micro 10 video; rincian di Lampiran C–D)

| Parameter | Nilai Terbaik | F1 Terbaik | F1 Nilai Utama | Pengamatan |
|:--|:--:|:--:|:--:|:--|
| FD threshold T | 10 | 0,881 | 0,862 (T=25) | F1 v09 naik 0,52 → 0,81; T=50 runtuh ke 0,69 |
| FD jarak frame k | 2 | 0,862 | 0,862 | k=1 terlalu kecil untuk objek lambat (0,77) |
| MOG2 varThreshold | 32 | 0,865 | 0,865 | 8 → banyak FP (P 0,72); 100 → v09 gagal (0,61) |
| MOG2 history | 300 | 0,865 | 0,865 | 50 → objek diam cepat terserap (0,73) |
| Centroid max_dist | 150 | — | 90 px | ID switch total 47 (30 px) → 13 (90 px) → 10 (150 px) |

::: insight
**Key Insight.** Parameter paling sensitif adalah threshold FD. Nilai T yang optimal bergantung pada kontras scene: T=10 menyelamatkan v09 (redup) tetapi menambah FP pada video terang. Ini menunjukkan perlunya threshold adaptif terhadap kontras. MOG2 lebih robust: rentang varThreshold 16–64 hanya mengubah F1 sebesar ±0,01.
:::

## 6. Kecepatan Pemrosesan

![Gambar 9. FPS (deteksi + tracking) per konfigurasi](../results/plots/summary_fps.png){width=52%}

Pada 640×360 dengan 4 vCPU, semua konfigurasi berjalan 135–414 FPS, jauh di atas *real-time* (30 fps). FD + Centroid membutuhkan 2,4 ms/frame. LK flow menambah sekitar 2,5 ms/frame (FD: 2,4 → 4,9 ms; MOG2: 4,9 → 7,4 ms).

# VIII. Pembahasan/Analisis

## 1. Analisis Kasus Kegagalan

**Objek diam (v05).** Saat orang berhenti ±3 detik, selisih antar-frame ≈ 0 sehingga mask FD kosong (Gambar 10) dan track T1 terputus. MOG2 mempertahankan sebagian *foreground* lebih lama, dan LK flow menjembatani celah tersebut, walaupun titik fitur pada kain yang bergoyang sempat *drift*.

![Gambar 10. v05 saat orang berhenti: mask FD kosong, MOG2 hanya menyisakan mask kecil](../results/images/v05_berhenti_masks.jpg){width=60%}

**Dua orang menempel (v06, v07).** Background subtraction tidak dapat memisahkan dua blob yang bersentuhan: closing 25×25 dan aturan penggabungan kotak justru menyatukannya. Satu kotak menutupi dua GT (FN), dan setelah berpisah salah satu orang mendapat ID baru. Pada v07, recall MOG2 hanya 0,64 karena kedua orang berjalan menempel cukup lama.

![Gambar 11. Lintasan v06: ID terfragmentasi saat kedua orang berpapasan](../results/plots/v06_dua_berpapasan_trajectory.png){width=58%}

**Occlusion (v08).** Penghalang ikut terdeteksi sebagai objek dan menjadi sumber FP terbesar (FD 51, MOG2 78). Saat orang berada di belakang penghalang, blob terbelah lalu digabung kembali, sehingga recall tetap 0,96. *Position error* naik ke 19–21 px karena GT bersifat *amodal* (seluruh tubuh), sedangkan deteksi hanya mencakup bagian yang tampak.

**Cahaya rendah dan perubahan cahaya (v09, v10).** Dengan kontras setengah dari normal, selisih intensitas orang terhadap dinding gelap sering di bawah T=25, sehingga mask FD terfragmentasi (13 ID switch). Saat saklar ditekan (v10), FD menghasilkan FP besar selama 1–2 frame lalu pulih. MOG2 butuh lebih lama untuk pulih, tetapi ID-nya lebih stabil (1 vs 9 ID switch).

**Perubahan arah (v04).** Saat orang melambat dan berbalik, MOG2 meninggalkan *ghost* di posisi sebelumnya, yang kemudian dilacak sebagai objek palsu (garis datar pada Gambar 7). FD tidak mengalaminya.

## 2. Analisis Kebutuhan Real-Time

Semua konfigurasi memenuhi kebutuhan *real-time* dengan margin besar (≥ 4,5× dari 30 fps). Untuk perangkat terbatas (misalnya Raspberry Pi), FD + Centroid paling ringan (2,4 ms/frame). Penambahan LK flow menggandakan biaya, tetapi masih layak.

## 3. Pilihan Konfigurasi Terbaik

* **Lingkungan terang, objek terus bergerak:** FD + Centroid, yang paling presisi (error 15,2 px), paling cepat, dan F1 0,95–0,98 pada v01–v04.
* **Pencahayaan tidak stabil atau objek sering berhenti:** **MOG2 + Centroid+LK**, dengan recall deteksi dan track recall tertinggi (0,891 dan 0,914) serta ID switch rendah. Konfigurasi ini dipakai sebagai keluaran video utama.

::: insight
**Key Insight.** Tidak ada satu konfigurasi yang unggul di semua skenario. Pilihannya bergantung pada kondisi lapangan. Untuk sistem umum yang menghadapi perubahan lampu dan orang yang berhenti, MOG2 + LK lebih aman. Untuk lingkungan terkontrol dan perangkat terbatas, FD + Centroid lebih efisien.
:::

## 4. Keterbatasan

* **GT semi-otomatis** dengan akurasi sekitar ±10 px. Prinsip "beda dari latar" pada GT sedikit menguntungkan MOG2 dalam metrik IoU. Pemeriksaan manual per frame (misalnya dengan CVAT) akan memperketat evaluasi.
* Parameter utama tidak di-*tuning* pada data terpisah. Sweep dan evaluasi memakai data yang sama, sehingga hasil sweep tidak boleh dibaca sebagai performa *out-of-sample*.
* Kecepatan hanya dalam pixel/detik, dan latar terbatas pada satu lokasi berdinding polos.

# IX. Kesimpulan

1. Pipeline klasik (background subtraction → morfologi → contour → centroid tracking) mampu mendeteksi dan melacak orang di video kamera statis dengan F1 deteksi ≈ 0,86 dan *position error* 15–19 px pada 640×360, pada kecepatan 135–414 FPS.
2. **Frame Differencing** paling akurat dan cepat untuk objek yang terus bergerak dalam cahaya baik (F1 0,95–0,98 pada v01–v04). **MOG2** lebih tangguh untuk objek yang berhenti (v05: 0,91 vs 0,77) dan cahaya redup (v09: 0,83 vs 0,51), tetapi rentan *ghost* dan perubahan exposure.
3. **Optical flow Lucas–Kanade** pada centroid tracking menaikkan track recall (MOG2: 0,870 → 0,914) dan mengurangi fragmentasi ID, dengan biaya *position error* sedikit naik dan FPS turun ±35–50%. LK flow tidak menyelesaikan ID tertukar pada objek yang bersilangan.
4. Threshold FD adalah parameter paling sensitif (F1 0,69–0,88). Kegagalan utama ada pada objek menempel dan penghalang yang ikut bergerak. Pengembangan selanjutnya: threshold adaptif kontras, Kalman filter + Hungarian dengan fitur warna, pemisahan blob (*watershed* atau detektor orang), dan kalibrasi kamera untuk kecepatan dalam m/s.

# X. Referensi

1. Zivkovic, Z. (2004). Improved adaptive Gaussian mixture model for background subtraction. *Proc. ICPR*, 2, 28–31.
2. Zivkovic, Z., & van der Heijden, F. (2006). Efficient adaptive density estimation per image pixel for the task of background subtraction. *Pattern Recognition Letters*, 27(7), 773–780.
3. Lucas, B. D., & Kanade, T. (1981). An iterative image registration technique with an application to stereo vision. *Proc. IJCAI*, 674–679.
4. Bouguet, J.-Y. (2001). *Pyramidal implementation of the affine Lucas Kanade feature tracker*. Intel Corporation.
5. Shi, J., & Tomasi, C. (1994). Good features to track. *Proc. IEEE CVPR*, 593–600.
6. Suzuki, S., & Abe, K. (1985). Topological structural analysis of digitized binary images by border following. *CVGIP*, 30(1), 32–46.
7. Piccardi, M. (2004). Background subtraction techniques: a review. *Proc. IEEE SMC*, 3099–3104.
8. Bradski, G. (2000). The OpenCV Library. *Dr. Dobb's Journal of Software Tools*. https://docs.opencv.org/4.x/
9. Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362.
10. Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95.

```{=html}
<div class="pagebreak"></div>
```

# Lampiran A - Tautan Repositori dan Berkas Hasil {.appendix}

**Repositori GitHub:** <https://github.com/kylayi/komvi-motion>

Seluruh kode (`src/`), dataset dan anotasi (`dataset/`), video hasil (`results/videos/`), data posisi per frame (`results/tracks/`), grafik (`results/plots/`), metrik (`results/metrics.csv`, `results/sweep_parameters.csv`, `results/eda_videos.csv`), presentasi, dan video demo (`demo/demo.mp4`) tersedia di repositori tersebut.

```{=html}
<div class="pagebreak"></div>
```

# Lampiran B - Visualisasi Pendukung {.appendix}

Lampiran ini menampilkan contoh tahapan (frame asli, mask FD, mask MOG2, hasil MOG2 + Centroid+LK dengan GT abu-abu) dan lintasan untuk skenario yang tidak ditampilkan di bagian utama.

![Gambar B1. v01 baseline](../results/images/v01_jalan_pelan_masks.jpg){width=72%}

![Gambar B2. v06 dua orang berpapasan](../results/images/v06_dua_berpapasan_masks.jpg){width=72%}

![Gambar B3. v08 occlusion](../results/images/v08_occlusion_masks.jpg){width=72%}

![Gambar B4. v09 lampu redup](../results/images/v09_lampu_redup_masks.jpg){width=72%}

![Gambar B5. Lintasan v07 dua orang beriringan](../results/plots/v07_dua_beriringan_trajectory.png){width=72%}

![Gambar B6. Lintasan v08 occlusion](../results/plots/v08_occlusion_trajectory.png){width=72%}

```{=html}
<div class="pagebreak"></div>
```

# Lampiran C - Uji Sensitivitas Parameter Detektor {.appendix}

Pengujian mengisolasi pengaruh satu parameter, sedangkan parameter lain tetap pada nilai utama. Nilai yang dilaporkan adalah precision, recall, dan F1 *micro* untuk 10 video, ditambah F1 video yang paling terpengaruh.

: Tabel C1. Pengaruh parameter detektor

| Detektor | Parameter | Nilai | Precision | Recall | F1 | F1 v05 | F1 v09 | F1 v10 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| FrameDiff | T | 10 | 0,851 | 0,913 | **0,881** | 0,800 | 0,812 | 0,943 |
| FrameDiff | T | 15 | 0,865 | 0,891 | 0,878 | 0,807 | 0,718 | 0,879 |
| FrameDiff | T | 25 | 0,857 | 0,868 | 0,862 | 0,777 | 0,517 | 0,853 |
| FrameDiff | T | 35 | 0,836 | 0,838 | 0,837 | 0,732 | 0,407 | 0,842 |
| FrameDiff | T | 50 | 0,674 | 0,717 | 0,695 | 0,667 | 0,141 | 0,543 |
| FrameDiff | k | 1 | 0,760 | 0,775 | 0,768 | 0,709 | 0,284 | 0,698 |
| FrameDiff | k | 2 | 0,857 | 0,868 | **0,862** | 0,777 | 0,517 | 0,853 |
| FrameDiff | k | 4 | 0,824 | 0,874 | 0,848 | 0,775 | 0,618 | 0,879 |
| FrameDiff | k | 6 | 0,801 | 0,877 | 0,838 | 0,797 | 0,615 | 0,913 |
| MOG2 | varThreshold | 8 | 0,721 | 0,896 | 0,799 | 0,833 | 0,791 | 0,772 |
| MOG2 | varThreshold | 16 | 0,811 | 0,896 | 0,852 | 0,866 | 0,803 | 0,862 |
| MOG2 | varThreshold | 32 | 0,840 | 0,891 | **0,865** | 0,913 | 0,835 | 0,866 |
| MOG2 | varThreshold | 64 | 0,841 | 0,867 | 0,854 | 0,863 | 0,862 | 0,840 |
| MOG2 | varThreshold | 100 | 0,813 | 0,839 | 0,826 | 0,876 | 0,611 | 0,841 |
| MOG2 | history | 50 | 0,721 | 0,740 | 0,731 | 0,723 | 0,485 | 0,675 |
| MOG2 | history | 100 | 0,828 | 0,842 | 0,835 | 0,815 | 0,681 | 0,795 |
| MOG2 | history | 300 | 0,840 | 0,891 | **0,865** | 0,913 | 0,835 | 0,866 |
| MOG2 | history | 500 | 0,827 | 0,892 | 0,859 | 0,913 | 0,823 | 0,843 |

Hasil menunjukkan *trade-off* yang konsisten. Threshold kecil (FD T=10, MOG2 varThreshold=8) menaikkan recall tetapi menambah FP. Threshold besar membuat objek berkontras rendah (v09) hilang. History MOG2 yang pendek (50) membuat objek yang berhenti cepat terserap ke latar.

# Lampiran D - Uji Jarak Asosiasi Centroid Tracker {.appendix}

Detektor MOG2 (parameter utama) dikombinasikan dengan Centroid tracker pada berbagai `max_dist`.

: Tabel D1. Pengaruh jarak asosiasi terhadap metrik tracking (10 video)

| max_dist (px) | Pos. Error rata² (px) | Track Recall rata² | Total ID Switch | Total ID Track |
|:--:|:--:|:--:|:--:|:--:|
| 30 | 18,4 | 0,829 | 47 | 94 |
| 60 | 18,5 | 0,851 | 28 | 64 |
| 90 | 18,3 | 0,870 | 13 | 46 |
| 150 | 18,3 | 0,873 | 10 | 38 |

![Gambar D1. Total ID switch dan track recall terhadap max_dist](../results/plots/sweep_tracker.png){width=62%}

Jarak asosiasi yang terlalu kecil (30 px) memecah satu orang menjadi banyak ID, karena centroid bbox orang yang besar dapat bergeser > 30 px antar-frame saat bentuk mask berubah. Nilai 90–150 px stabil. Nilai yang lebih besar berisiko menukar ID dua orang yang berdekatan.

```{=html}
<div class="pagebreak"></div>
```

# Lampiran E - Metrik Lengkap per Video {.appendix}

: Tabel E1. Seluruh 40 run (P/R/F1 deteksi, metrik tracking, FPS)

| Video | Detektor | Tracker | P | R | F1 | Pos.Err | Trk.Rec | IDsw | ID | Spd.Err | FPS |
|:--|:--|:--|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
$METRICS_ROWS$

# Lampiran F - Verifikasi Anotasi Ground Truth {.appendix}

Lembar kontak berikut menampilkan GT (kotak hijau) pada setiap ±1/24 durasi video. Garis vertikal biru muda adalah batas ROI. Lembar untuk seluruh video tersedia di `results/images/annotation_check_*.jpg`.

![Gambar F1. Verifikasi GT v06 (dua orang berpapasan, segmen 56–160 manual)](../results/images/annotation_check_v06_dua_berpapasan.jpg){width=100%}

![Gambar F2. Verifikasi GT v10 (lampu berubah, segmen 121–185 manual)](../results/images/annotation_check_v10_lampu_berubah.jpg){width=100%}
