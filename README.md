# Komvi Motion — Motion Detection & Object Tracking

Proyek *computer vision* untuk mendeteksi objek bergerak dan melacak lintasannya pada video dari kamera statis, menggunakan metode klasik berbasis OpenCV.

## Fitur

- **Deteksi gerakan** dengan dua metode: *Frame Differencing* dan *background subtraction* MOG2
- **Segmentasi objek**: morfologi, deteksi kontur, dan *bounding box*
- **Tracking objek** dengan dua konfigurasi: *centroid tracking* dan *centroid tracking* + *optical flow* Lucas–Kanade
- **Lintasan dan estimasi kecepatan** dalam pixel/detik
- **Evaluasi kuantitatif** terhadap *ground truth*: precision, recall, F1, error posisi, ID switch, dan FPS
- **Visualisasi**: video beranotasi, grafik lintasan dan kecepatan, serta tabel metrik

## Teknologi

Python · OpenCV · NumPy · Matplotlib

## Instalasi

```bash
git clone https://github.com/kylayi/komvi-motion.git
cd komvi-motion
pip install -r requirements.txt
```

## Cara Menjalankan

```bash
python src/main.py                  # proses semua video
python src/main.py v01_jalan_pelan  # proses satu video
python src/main.py --no-video       # tanpa render video hasil (lebih cepat)
```

Hasil tersimpan di folder `results/`.

## Struktur Proyek

```text
komvi-motion/
├── src/            # kode program (deteksi, tracking, evaluasi)
├── dataset/
│   ├── raw/        # video input
│   └── annotations/# ground truth bounding box
├── results/        # video hasil, data posisi, grafik, metrik
├── report/         # laporan
├── presentation/   # slide presentasi
└── demo/           # video demonstrasi
```

## Alur Kerja

1. Ekstraksi frame dari video
2. Deteksi gerakan (Frame Differencing / MOG2)
3. Pembersihan mask dengan operasi morfologi
4. Deteksi kontur dan pembuatan *bounding box*
5. Tracking objek antar frame (Centroid / Centroid + Lucas–Kanade)
6. Visualisasi lintasan, perhitungan kecepatan, dan evaluasi

## Keluaran

| Keluaran | Lokasi |
|---|---|
| Video dengan bounding box, ID, dan lintasan | `results/videos/` |
| Data posisi per frame (CSV) | `results/tracks/` |
| Grafik lintasan, kecepatan, dan perbandingan | `results/plots/` |
| Tabel metrik evaluasi | `results/metrics.csv` |

## Menggunakan Video Sendiri

Letakkan video (`.mp4` / `.MOV`) di `dataset/raw/`, lalu jalankan `python src/main.py <nama_video>`. Agar dapat dievaluasi, sediakan anotasi *ground truth* di `dataset/annotations/<nama_video>.csv` dengan kolom `frame, obj, x, y, w, h`.

## Batasan

- Dirancang untuk kamera statis
- Kecepatan dinyatakan dalam pixel/detik (tanpa kalibrasi ke satuan meter)
- Objek yang saling menempel dapat terdeteksi sebagai satu objek

## Tim

| NIM | Nama |
|---|---|
| 2402756 | Aulia Aufa Zahron |
| 2402730 | Kaylla Asyifa |
| 2402905 | Muhammad Nur Kahfi |
| 2400867 | Reifana Muhamad Al Kindi |

Universitas Pendidikan Indonesia — Mata Kuliah Computer Vision
