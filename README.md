# Final Project Computer Vision — P02 Motion Detection & Object Tracking

**Anggota kelompok** (Universitas Pendidikan Indonesia):

| NIM | Nama |
|---|---|
| 2402756 | Aulia Aufa Zahron |
| 2402730 | Kaylla Asyifa |
| 2402905 | Muhammad Nur Kahfi |
| 2400867 | Reifana Muhamad Al Kindi |

Deteksi objek bergerak dan pelacakan lintasannya pada 10 video kamera statis.
Proyek ini membandingkan **Frame Differencing vs MOG2** dan dua konfigurasi tracking:
**Centroid** vs **Centroid + optical flow Lucas-Kanade**. Instruksi tugas asli ada di [`TUGAS.md`](TUGAS.md).

## Cara menjalankan

```bash
pip install -r requirements.txt
python src/main.py                  # 10 video x 2 detektor x 2 tracker (~1,5 menit)
python src/main.py v05_berhenti     # satu video saja
python src/main.py --no-video       # tanpa render video hasil
python src/make_demo.py             # menyusun demo/demo.mp4
python src/make_annotations.py      # (opsional) membuat ulang ground truth
python src/experiments_extra.py      # EDA + uji sensitivitas parameter (~3,5 menit)
python report/build_report.py       # laporan.md -> laporan.pdf (butuh pandoc + Playwright)
(cd presentation && npm install && npm run build)  # presentasi.pptx (pptxgenjs)
```

## Struktur

```text
├── requirements.txt
├── src/
│   ├── main.py               # entry point: eksperimen, video, CSV, grafik, metrik
│   ├── common.py             # baca video, resize 640x360, ROI, daftar skenario
│   ├── detectors.py          # FrameDiffDetector, MOG2Detector, morfologi, contour -> bbox
│   ├── trackers.py           # CentroidTracker (T1), CentroidLKTracker (T2)
│   ├── evaluate.py           # precision/recall/F1, position error, ID switch, kecepatan
│   ├── make_annotations.py   # ground truth semi-otomatis + keyframe manual
│   ├── experiments_extra.py  # EDA dataset & uji sensitivitas parameter
│   └── make_demo.py
├── dataset/
│   ├── raw/                  # 10 video rekaman
│   └── annotations/          # GT bbox per frame (+ manual_keyframes.csv)
├── results/
│   ├── images/               # contoh mask, diagram pipeline, lembar verifikasi GT
│   ├── videos/               # *_tracking.mp4 (bbox+ID+lintasan+kecepatan), *_compare.mp4 (2x2)
│   ├── tracks/               # posisi per frame: <video>__<detektor>__<tracker>.csv
│   ├── plots/                # lintasan, posisi & kecepatan vs waktu, ringkasan
│   ├── metrics.csv           # metrik per video x detektor x tracker
│   ├── metrics_summary.csv   # rata-rata per konfigurasi
│   ├── eda_videos.csv        # statistik dataset per video
│   └── sweep_parameters.csv  # uji sensitivitas parameter
├── report/laporan.pdf        # (+ laporan.md sumber)
├── presentation/presentasi.pdf   # (+ .pptx yang bisa diedit)
└── demo/demo.mp4
```

## Skenario video

| No | Video | Skenario | Aspek uji |
|---|---|---|---|
| 1 | v01_jalan_pelan | 1 orang jalan santai kiri → kanan | Baseline |
| 2 | v02_jalan_cepat | 1 orang jalan cepat / setengah lari | Kecepatan |
| 3 | v03_lari | 1 orang lari (pada rekaman: kiri → kanan) | Kecepatan tinggi |
| 4 | v04_bolak_balik | jalan, putar balik, kembali | Perubahan arah |
| 5 | v05_berhenti | jalan, berhenti ±3 detik, lanjut | Objek diam |
| 6 | v06_dua_berpapasan | 2 orang dari arah berlawanan, berpapasan | Multi-objek, ID tertukar |
| 7 | v07_dua_beriringan | 2 orang searah berdekatan, lalu berpisah | Objek menempel |
| 8 | v08_occlusion | lewat di belakang penghalang (tiang) | Occlusion |
| 9 | v09_lampu_redup | skenario v01 dengan lampu diredupkan | Cahaya rendah |
| 10 | v10_lampu_berubah | lampu dimatikan/dinyalakan saat orang lewat | Perubahan pencahayaan |

## Hasil ringkas (rata-rata 10 video, resolusi proses 640×360)

| Detektor | Tracker | Precision | Recall | F1 | Pos. error (px) | Track recall | ID switch | FPS |
|---|---|---|---|---|---|---|---|---|
| FrameDiff | Centroid | 0,857 | 0,868 | 0,862 | 15,2 | 0,863 | 3,8 | 414 |
| FrameDiff | Centroid+LK | 0,857 | 0,868 | 0,862 | 15,6 | 0,891 | 3,5 | 202 |
| MOG2 | Centroid | 0,840 | 0,891 | 0,865 | 18,3 | 0,870 | 1,3 | 204 |
| MOG2 | Centroid+LK | 0,840 | 0,891 | 0,865 | 19,3 | 0,914 | 1,9 | 135 |

- **FrameDiff** paling akurat untuk objek yang terus bergerak. **MOG2** unggul saat objek berhenti
  (v05: F1 0,91 vs 0,77) dan saat cahaya redup (v09: 0,83 vs 0,51).
- **LK flow** menaikkan track recall dan mengurangi fragmentasi ID, dengan FPS turun.
- Kegagalan utama: dua orang menempel (satu blob, ID tertukar) dan penghalang yang ikut bergeser.

Catatan: ground truth dibuat semi-otomatis (background plate median + verifikasi visual) dan dilengkapi
keyframe manual untuk segmen sulit (lihat `dataset/annotations/` dan `results/images/annotation_check_*.jpg`).
Kecepatan dinyatakan dalam pixel/detik, bukan m/s, karena tidak ada kalibrasi metrik.
