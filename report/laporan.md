---
title: "Laporan Final Project Computer Vision — P02 Motion Detection & Object Tracking"
subtitle: "Kelompok XX"
author: "Anggota: (isi nama & NIM 8–9 anggota)"
date: "2026"
lang: id
---

# 1. Pendahuluan

## 1.1 Latar belakang

Deteksi gerakan dan pelacakan objek adalah dasar dari banyak sistem *computer vision* praktis: CCTV pintar, penghitung pengunjung, analisis lalu lintas pejalan kaki, hingga interaksi manusia–komputer. Pada kamera statis, objek bergerak bisa dipisahkan dari latar tanpa *deep learning*, cukup dengan memodelkan perubahan intensitas piksel terhadap waktu. Pendekatan klasik ini ringan, mudah dijelaskan, dan dapat berjalan *real-time* di perangkat sederhana. Namun pendekatan ini juga memiliki kelemahan yang khas: sensitif terhadap perubahan cahaya, objek yang berhenti, objek yang saling menempel, dan *occlusion*.

## 1.2 Rumusan masalah

1. Bagaimana mendeteksi objek (orang) yang bergerak pada video dari kamera statis dan menentukan *bounding box*-nya?
2. Bagaimana melacak posisi setiap objek antar-frame dan menghitung lintasan serta kecepatannya (pixel/detik)?
3. Seberapa baik *frame differencing* dibandingkan MOG2, dan *centroid tracking* dibandingkan *centroid tracking* + *optical flow*, pada variasi kecepatan, arah, objek diam, multi-objek, *occlusion*, dan pencahayaan?

## 1.3 Tujuan

* Membangun *pipeline* Python/OpenCV: ekstraksi frame → deteksi gerakan → segmentasi & *bounding box* → *tracking* → lintasan & kecepatan.
* Mengevaluasi secara kuantitatif (precision, recall, F1, *position error*, *track recall*, ID switch, *speed error*, FPS) terhadap anotasi *ground truth*.
* Menjelaskan **mengapa** metode berhasil atau gagal pada tiap skenario.

## 1.4 Batasan

* Kamera statis (diletakkan di tempat yang tetap), indoor, objek berupa orang yang berjalan di depan dinding.
* Kecepatan dinyatakan dalam **pixel/detik pada resolusi proses 640×360**. Tidak ada kalibrasi metrik, sehingga tidak ada klaim m/s.
* *Region of interest* (ROI) adalah area dinding, x < 544 px (85% lebar). Area pintu di sisi kanan, tempat orang lain berdiri atau lewat (distraktor), tidak dievaluasi.
* Tidak memakai detektor berbasis *deep learning*. Fokusnya metode klasik sesuai materi kuliah.

# 2. Metodologi

## 2.1 Dataset

Direkam sendiri: 10 video dengan HP (30 fps), resolusi 1280×720, 1920×1080, dan 3840×2160. Untuk video .MOV, metadata rotasinya diterapkan otomatis oleh OpenCV. Seluruh frame di-*resize* ke 640×360 agar parameter dan kecepatan bisa dibandingkan antar-video.

| No | Video | Skenario | Aspek uji | Frame |
|---|---|---|---|---|
| 1 | v01_jalan_pelan | 1 orang jalan santai kiri → kanan | Baseline | 366 |
| 2 | v02_jalan_cepat | 1 orang jalan cepat / setengah lari | Kecepatan | 183 |
| 3 | v03_lari | 1 orang lari (pada rekaman: kiri → kanan) | Kecepatan tinggi | 142 |
| 4 | v04_bolak_balik | jalan, putar balik, kembali | Perubahan arah | 280 |
| 5 | v05_berhenti | jalan, berhenti ±3 detik, lanjut | Objek diam | 318 |
| 6 | v06_dua_berpapasan | 2 orang dari arah berlawanan | Multi-objek, ID tertukar | 221 |
| 7 | v07_dua_beriringan | 2 orang searah berdekatan, lalu berpisah | Objek menempel | 231 |
| 8 | v08_occlusion | orang lewat di belakang penghalang (tiang) | *Occlusion* | 227 |
| 9 | v09_lampu_redup | seperti v01, lampu diredupkan | Cahaya rendah | 324 |
| 10 | v10_lampu_berubah | lampu dimatikan/dinyalakan saat orang lewat | Perubahan cahaya | 299 |

**Ground truth.** Anotasi *bounding box* per frame (2.591 frame, 2.051 kotak objek) disimpan di `dataset/annotations/`. Anotasi dibuat secara semi-otomatis dengan metode yang **berbeda** dari detektor yang diuji:

1. *Background plate* diperoleh dari median temporal seluruh video setelah normalisasi *gain* kecerahan.
2. Hasil selisih dengan plate diberi threshold, dibersihkan dengan morfologi, lalu diubah menjadi komponen terhubung.
3. Setiap video diverifikasi visual melalui lembar kontak (`results/images/annotation_check_*.jpg`).
4. Segmen yang gagal (v09 seluruhnya, v10 saat lampu padam, v06/v07 saat dua orang menempel, v08 saat di belakang tiang) dianotasi **manual** dengan *keyframe* setiap 8–10 frame lalu diinterpolasi linear (`manual_keyframes.csv`). Pada *occlusion*, kotak GT mencakup seluruh tubuh, termasuk bagian yang tertutup (*amodal*).

Keterbatasan anotasi ini dibahas di §4.6.

## 2.2 Diagram pipeline

![Pipeline sistem](../results/images/pipeline.png)

## 2.3 Deteksi gerakan

**Frame differencing (FD).** Frame dikonversi ke grayscale dan diberi Gaussian blur 5×5 (G). Piksel dianggap bergerak bila

$$D_t(x,y) = \begin{cases}1 & |G_t(x,y) - G_{t-k}(x,y)| > T\\ 0 & \text{lainnya}\end{cases},\quad k = 2,\; T = 25.$$

Jarak k = 2 frame dipakai agar objek lambat tetap menghasilkan selisih yang cukup. FD tidak menyimpan model latar, sehingga cepat beradaptasi pada perubahan global. Kelemahannya: objek yang diam menjadi tak terlihat, dan bagian dalam objek yang bertekstur seragam bisa "berlubang".

**MOG2** (Zivkovic, 2004). Setiap piksel dimodelkan sebagai campuran K Gaussian adaptif $p(x)=\sum_k \pi_k\,\mathcal N(x;\mu_k,\sigma_k^2 I)$. Piksel dianggap *foreground* bila jarak Mahalanobis kuadratnya ke setiap komponen latar melebihi `varThreshold`. Parameter: `history=300`, `varThreshold=32`, `detectShadows=True`. Piksel bayangan (nilai 127) dibuang dengan threshold 200.

**Segmentasi & bounding box** (sama untuk kedua detektor):

1. Mask dipotong ke ROI.
2. *Opening* 3×3 untuk membuang noise.
3. *Closing* elips 25×25 untuk menyatukan bagian tubuh, lalu dilasi 5×5.
4. `findContours` menghasilkan kontur; kontur dengan luas < 1.500 px dibuang.
5. Kotak yang tumpang-tindih horizontal > 50% digabung (kepala dan badan yang terpisah).

## 2.4 Tracking

**T1 — Centroid tracking.** Centroid $c=(x+w/2,\,y+h/2)$ setiap deteksi dipasangkan secara *greedy* dengan track terdekat (jarak Euclidean ≤ 90 px). Deteksi tanpa pasangan menjadi track baru. Track dihapus setelah 5 frame tanpa deteksi, dan baru ditampilkan setelah berumur ≥ 3 frame.

**T2 — Centroid + optical flow Lucas–Kanade.** Asosiasinya sama dengan T1, ditambah langkah berikut:

1. Titik fitur Shi–Tomasi (maks. 60 titik) diambil di dalam *bounding box* setiap kali track cocok dengan deteksi.
2. Pada frame berikutnya, titik-titik itu dilacak dengan LK piramidal (window 21×21, 3 level). Kotak track digeser sebesar median pergeseran titik ($\Delta x,\Delta y$) **sebelum** asosiasi, sehingga pencocokan memakai posisi yang sudah diprediksi.
3. Bila deteksi hilang (objek diam, tertutup, atau lampu berubah), track tetap hidup hingga 20 frame dengan posisi hasil prediksi *flow*. Track ini ditandai "(pred)" di video.

**Kecepatan.** Kecepatan dihitung dengan

$$v_t = \frac{\lVert c_t - c_{t-1}\rVert}{\Delta f / \text{fps}}\ \text{[pixel/detik]},$$

lalu dihaluskan dengan *moving average* 9 frame.

## 2.5 Desain eksperimen & metrik

Eksperimen yang dijalankan adalah 2 detektor × 2 tracker × 10 video = 40 run. Ketiga kondisi uji wajib tercakup oleh video: kecepatan (v01–v03), pencahayaan (v09–v10), dan *occlusion* (v08), ditambah perubahan arah, objek diam, dan multi-objek.

| Metrik | Definisi |
|---|---|
| Precision, Recall, F1 | Deteksi cocok bila IoU ≥ 0,3 dengan GT (pencocokan greedy satu-ke-satu per frame) |
| Mean IoU | Rata-rata IoU pasangan yang cocok |
| *Position error* | Rata-rata jarak centroid track–GT (px) pada pasangan cocok (jarak ≤ 80 px) |
| *Track recall* | Proporsi objek GT per frame yang diikuti oleh suatu track |
| ID switch | Jumlah pergantian ID track yang mengikuti satu objek GT |
| Jumlah ID | ID unik yang dihasilkan (idealnya sama dengan jumlah orang) |
| *Speed error* | Rata-rata \|v_track − v_GT\| (px/s) |
| FPS | Frame / waktu (deteksi + tracking), tanpa I/O dan render, CPU 4 vCPU |

# 3. Implementasi

## 3.1 Arsitektur kode

| Berkas | Isi |
|---|---|
| `src/main.py` | *Entry point*: menjalankan 40 eksperimen, menulis CSV posisi, video, grafik, metrik |
| `src/common.py` | Pembacaan video (`cv2.VideoCapture`), resize, ROI, daftar skenario |
| `src/detectors.py` | `FrameDiffDetector`, `MOG2Detector`, morfologi, contour → bbox |
| `src/trackers.py` | `CentroidTracker` (T1), `CentroidLKTracker` (T2) |
| `src/evaluate.py` | Pencocokan IoU, metrik deteksi/tracking, kecepatan |
| `src/make_annotations.py` | Pembuatan & verifikasi *ground truth* |
| `src/make_demo.py` | Menyusun `demo/demo.mp4` |

Program dijalankan dengan `pip install -r requirements.txt` lalu `python src/main.py`. Satu run lengkap 10 video membutuhkan sekitar 1,5 menit termasuk render.

## 3.2 Keluaran

* `results/videos/<video>_tracking.mp4`: video dengan *bounding box*, ID, lintasan 60 frame terakhir, dan kecepatan (MOG2 + T2).
* `results/videos/<video>_compare.mp4`: tampilan 2×2 berisi FD + T1, MOG2 + T2, serta kedua mask.
* `results/tracks/<video>__<det>__<trk>.csv`: data posisi per frame (frame, waktu, ID, bbox, centroid, kecepatan, flag prediksi).
* `results/plots/`: lintasan, posisi-x dan kecepatan vs waktu per video, serta grafik ringkasan.
* `results/metrics.csv` dan `results/metrics_summary.csv`.

## 3.3 Contoh tahapan

![v10 — frame asli, mask FD, mask MOG2, dan hasil tracking](../results/images/v10_lampu_berubah_masks.jpg){width=95%}

Pada contoh di atas, mask FD hanya menangkap tepi badan yang bergerak dan bagian dalamnya berlubang. Mask MOG2 lebih penuh, tetapi lebih sering bocor ke latar saat cahaya berubah.

# 4. Hasil dan Pembahasan

## 4.1 Ringkasan per konfigurasi (10 video)

| Detektor | Tracker | Precision | Recall | F1 | Pos. error (px) | Track recall | ID sw. (rata²) | Jumlah ID (rata²) | Speed err. (px/s) | FPS |
|---|---|---|---|---|---|---|---|---|---|---|
| FrameDiff | Centroid | 0,857 | 0,868 | 0,862 | **15,2** | 0,863 | 3,8 | 3,2 | 130,6 | **414** |
| FrameDiff | Centroid+LK | 0,857 | 0,868 | 0,862 | 15,6 | 0,891 | 3,5 | **2,7** | 126,0 | 202 |
| MOG2 | Centroid | 0,840 | **0,891** | **0,865** | 18,3 | 0,870 | **1,3** | 4,6 | **65,7** | 204 |
| MOG2 | Centroid+LK | 0,840 | 0,891 | 0,865 | 19,3 | **0,914** | 1,9 | 4,3 | 76,1 | 135 |

Precision, recall, dan F1 adalah nilai *micro* (TP/FP/FN digabung dari semua video). Tracker tidak mengubah deteksi, sehingga metrik deteksinya identik untuk detektor yang sama.

![Precision/Recall/F1 per video](../results/plots/summary_detection.png){width=100%}

![Position error, track recall, ID switch per video](../results/plots/summary_tracking.png){width=100%}

## 4.2 Frame differencing vs MOG2

| Video | F1 FD | F1 MOG2 | Pengamatan |
|---|---|---|---|
| v01 baseline | **0,98** | 0,93 | MOG2: 35 FP karena *auto-exposure* kamera saat orang masuk mengubah warna dinding |
| v02 cepat | 0,97 | 0,97 | keduanya baik |
| v03 lari | 0,96 | 0,96 | *motion blur* tidak mengganggu karena objek besar dan kontras |
| v04 bolak-balik | **0,95** | 0,89 | MOG2 menyisakan *ghost* di posisi saat orang berbalik (melambat) |
| v05 berhenti | 0,77 | **0,91** | FD kehilangan objek diam (recall 0,67); MOG2 baru menyerap objek setelah beberapa detik |
| v06 berpapasan | **0,90** | 0,84 | saat berpapasan kedua orang menyatu menjadi satu blob (lihat §4.4) |
| v07 beriringan | **0,83** | 0,73 | dua orang menempel lama sehingga 1 blob = 2 GT, recall turun |
| v08 occlusion | **0,84** | 0,77 | tiang di dekat kamera ikut bergoyang dan terdeteksi (FP); MOG2 lebih sensitif |
| v09 redup | 0,51 | **0,83** | kontras rendah: selisih antar-frame kecil dan noise sensor besar; MOG2 mengakumulasi statistik |
| v10 lampu berubah | 0,85 | **0,86** | saat saklar ditekan seluruh frame berubah: FD hanya terganggu 1–2 frame, MOG2 lebih lama |

**Analisis.** Kedua detektor memiliki F1 rata-rata hampir sama (0,862 vs 0,865), tetapi kekuatannya berbeda.

* **FD unggul** ketika objek terus bergerak dan latar stabil (v01–v04, v06–v08). FD tidak punya model latar, jadi tidak ada *ghost* dan perubahan global kecil (auto-exposure) hilang dalam 2 frame. *Position error* FD juga lebih kecil (15,2 vs 18,3 px).
* **MOG2 unggul** ketika objek berhenti (v05) atau kontras rendah (v09). Model statistik per piksel tetap mempertahankan objek diam sebagai *foreground* hingga terserap ke latar (bergantung pada `history`). MOG2 juga lebih tahan noise sensor karena memakai variansi per piksel, bukan satu threshold global.
* **Kelemahan MOG2:** *ghost* saat objek melambat atau berbalik, kebocoran ke latar saat kamera menyesuaikan exposure, dan blob yang lebih "gemuk" (IoU sedikit lebih tinggi, tetapi lebih mudah menyatukan dua orang di v07).

## 4.3 Dua konfigurasi tracking

* **Track recall** naik dengan LK flow: FD 0,863 → 0,891 dan MOG2 0,870 → 0,914. Kenaikan terbesar ada di v05 (berhenti: FD 0,65 → 0,73; MOG2 0,82 → 0,90), v06 (0,80 → 0,93 dan 0,79 → 0,90), dan v09 (MOG2 0,80 → 0,94). Ketika deteksi hilang beberapa frame, prediksi *flow* menjaga track tetap hidup.
* **Jumlah ID** turun (FD 3,2 → 2,7; MOG2 4,6 → 4,3): fragmentasi track berkurang.
* **Biayanya:** *position error* sedikit naik (+0,4 dan +1,0 px) karena posisi prediksi tidak sepresisi deteksi. Pada objek diam (v05), titik fitur pada kain yang bergoyang menghasilkan *drift*. FPS juga turun sekitar setengahnya (414 → 202 untuk FD), meskipun tetap jauh di atas *real-time*.
* **ID switch** tidak selalu membaik. Di v06 (MOG2) jumlahnya justru naik 4 → 8: track yang diperpanjang oleh *flow* sempat "mengambil" deteksi orang lain saat keduanya berpapasan.

## 4.4 Analisis kasus kegagalan

**Objek diam (v05).** Saat orang berhenti ±3 detik, FD praktis tidak menghasilkan mask (selisih frame ≈ 0), sehingga track T1 terputus dan muncul ID baru saat orang melanjutkan jalan. MOG2 mempertahankan sebagian *foreground*. LK flow menjembatani celah ini, tetapi titik fitur sempat *drift*. Grafik kecepatan GT turun mendekati 0 px/s pada saat berhenti, dan pola ini terlihat juga pada track MOG2.

![v05 saat berhenti: FD kosong, MOG2 hanya sisa mask kecil](../results/images/v05_berhenti_masks.jpg){width=90%}

**Dua orang menempel (v06, v07).** Background subtraction tidak dapat memisahkan dua blob yang bersentuhan: closing 25×25 dan penggabungan kotak justru menyatukannya. Akibatnya satu kotak menutupi dua GT (FN), dan setelah berpisah track lama mengikuti salah satu orang sementara yang lain mendapat ID baru (ID switch). Ini adalah keterbatasan mendasar metode berbasis gerakan murni. Solusinya memerlukan model penampilan (histogram warna, *Kalman* + Hungarian, atau detektor orang).

![Lintasan v06: ID terfragmentasi saat berpapasan](../results/plots/v06_dua_berpapasan_trajectory.png){width=80%}

**Occlusion (v08).** Tiang penghalang yang sangat dekat dengan kamera bergeser beberapa piksel selama rekaman sehingga tepinya ikut terdeteksi; inilah penyebab utama FP (FD 51, MOG2 78). Saat orang berada di belakang tiang, blob terbelah dua dan digabung kembali oleh aturan *merge*. Recall tetap tinggi (0,96) karena sebagian tubuh selalu terlihat. *Position error* naik ke ~19–21 px karena GT bersifat *amodal* (seluruh tubuh), sedangkan deteksi hanya mencakup bagian yang tampak.

**Cahaya redup (v09).** F1 FD turun drastis (0,51) dengan 13 ID switch. Selisih intensitas orang terhadap dinding gelap sangat kecil dan noise sensor besar, sehingga mask terfragmentasi dan centroid melompat-lompat (*speed error* sekitar 650 px/s). MOG2 jauh lebih baik (F1 0,83).

**Lampu berubah (v10).** Saat saklar ditekan seluruh frame berubah kecerahan. FD menghasilkan satu frame FP besar lalu pulih. MOG2 butuh lebih lama, tetapi ID-nya lebih stabil (1 vs 9 switch) karena FD kehilangan objek di frame-frame gelap.

**Kecepatan (v01–v03).** Median kecepatan GT naik dari 62 px/s (v01, pelan) ke 187 px/s (v02) dan 355 px/s (v03, lari), dan semua konfigurasi tetap melacak dengan *track recall* ≥ 0,93. Pada 640×360 dan 30 fps, perpindahan per frame (≈ 12 px saat lari) masih jauh di bawah batas asosiasi 90 px. Lonjakan pada grafik kecepatan terjadi saat orang masuk/keluar frame: *bounding box* terpotong tepi sehingga centroid bergeser tanpa orangnya ikut bergerak.

![v04: posisi-x dan kecepatan vs waktu (putar balik di t ≈ 5 s)](../results/plots/v04_bolak_balik_position_speed.png){width=90%}

## 4.5 Kecepatan pemrosesan

![FPS per konfigurasi](../results/plots/summary_fps.png){width=70%}

Pada 640×360 dengan 4 vCPU, semua konfigurasi berjalan 135–414 FPS, jauh di atas *real-time* (30 fps). FD paling ringan. LK flow menambah biaya sekitar 2,5 ms/frame (FD: 2,4 → 4,9 ms; MOG2: 4,9 → 7,4 ms), sebanding dengan jumlah track aktif.

## 4.6 Keterbatasan

* **Ground truth semi-otomatis.** Sebagian besar kotak berasal dari *background subtraction* terhadap plate median, lalu diverifikasi visual. Segmen sulit dianotasi manual dengan keyframe dan interpolasi, sehingga akurasi kotak sekitar ±10 px. GT juga memakai prinsip "beda dari latar", yang mirip dengan MOG2. Karena itu metrik IoU sedikit menguntungkan metode berbasis latar. Untuk evaluasi yang lebih ketat, anotasi perlu diperiksa manual per frame (misalnya dengan CVAT).
* Kecepatan hanya dalam pixel/detik. Konversi ke m/s memerlukan kalibrasi skala dan perspektif.
* Parameter (threshold, kernel, `varThreshold`) ditetapkan satu set untuk semua video. Penyetelan per kondisi (misalnya threshold adaptif saat redup) belum dieksplorasi.
* Skenario terbatas pada satu lokasi dengan latar dinding polos.

# 5. Kesimpulan

1. *Pipeline* klasik (background subtraction → morfologi → contour → centroid tracking) mampu mendeteksi dan melacak orang di video kamera statis dengan F1 deteksi sekitar 0,86 dan *position error* 15–19 px pada resolusi 640×360. Pipeline ini berjalan 135–414 FPS.
2. **FD** paling akurat dan cepat untuk objek yang terus bergerak dalam pencahayaan baik. **MOG2** lebih tangguh untuk objek yang berhenti dan cahaya redup (F1 v09: 0,83 vs 0,51), tetapi rentan *ghost* dan perubahan exposure.
3. Menambahkan **optical flow Lucas–Kanade** pada centroid tracking meningkatkan *track recall* (0,87 → 0,91 untuk MOG2) dan mengurangi fragmentasi ID, dengan biaya error posisi sedikit naik dan FPS turun sekitar 35–50%.
4. Kegagalan utama ada pada objek yang menempel atau berpapasan (blob menyatu, ID tertukar) dan penghalang yang ikut bergerak. Ini batasan mendasar metode berbasis gerakan.

**Pengembangan.** Beberapa arah yang bisa ditempuh:

* Kalman filter + Hungarian assignment dengan fitur penampilan (histogram HSV) untuk mengurangi ID switch.
* Pemisahan blob dengan *watershed*/*distance transform* atau detektor orang (HOG/YOLO) untuk kasus menempel.
* Kompensasi *auto-exposure* (normalisasi *gain* sebelum MOG2) dan threshold adaptif untuk cahaya rendah.
* Kalibrasi kamera untuk kecepatan dalam m/s.

# 6. Referensi

1. Zivkovic, Z. (2004). Improved adaptive Gaussian mixture model for background subtraction. *Proc. ICPR*, 2, 28–31.
2. Zivkovic, Z., & van der Heijden, F. (2006). Efficient adaptive density estimation per image pixel for the task of background subtraction. *Pattern Recognition Letters*, 27(7), 773–780.
3. Lucas, B. D., & Kanade, T. (1981). An iterative image registration technique with an application to stereo vision. *Proc. IJCAI*, 674–679.
4. Bouguet, J.-Y. (2001). Pyramidal implementation of the affine Lucas Kanade feature tracker. Intel Corporation.
5. Shi, J., & Tomasi, C. (1994). Good features to track. *Proc. IEEE CVPR*, 593–600.
6. Suzuki, S., & Abe, K. (1985). Topological structural analysis of digitized binary images by border following. *CVGIP*, 30(1), 32–46.
7. Piccardi, M. (2004). Background subtraction techniques: a review. *IEEE SMC*, 3099–3104.
8. Bradski, G. (2000). The OpenCV Library. *Dr. Dobb's Journal of Software Tools*. Dokumentasi: https://docs.opencv.org/4.x/
9. Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362; Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95.
10. Dataset: rekaman sendiri kelompok (10 video, `dataset/raw/`).
