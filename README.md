# Komvi Motion — Motion Detection & Object Tracking

Repositori ini berisi Final Project mata kuliah **Computer Vision** kelompok kami. Kami mengambil topik **P02 Motion Detection & Object Tracking**: mendeteksi orang yang bergerak di video lalu melacak lintasannya.

## Anggota Kelompok

| NIM | Nama |
|---|---|
| 2402756 | Aulia Aufa Zahron |
| 2402730 | Kaylla Asyifa |
| 2402905 | Muhammad Nur Kahfi |
| 2400867 | Reifana Muhamad Al Kindi |

Universitas Pendidikan Indonesia

## Tentang Proyek

Kami merekam sendiri 10 video dengan kamera HP yang diletakkan diam. Setiap video punya skenario berbeda: jalan pelan, jalan cepat, lari, putar balik, berhenti di tengah, dua orang berpapasan, dua orang jalan beriringan, lewat di belakang penghalang, lampu redup, dan lampu dimatikan/dinyalakan.

Dari video-video itu, kami membandingkan:
- **Deteksi gerakan:** Frame Differencing vs MOG2
- **Tracking:** Centroid tracking vs Centroid + optical flow Lucas–Kanade

Hasilnya kami evaluasi memakai precision, recall, F1, error posisi, ID switch, kecepatan objek (pixel/detik), dan FPS.

## Isi Repositori

```text
├── src/            # kode program
├── dataset/
│   ├── raw/        # 10 video rekaman kami
│   └── annotations/# ground truth bounding box
├── results/        # video hasil, data posisi per frame, grafik, metrics.csv
├── report/         # laporan (laporan.pdf)
├── presentation/   # slide presentasi
└── demo/           # video demo
```

## Cara Menjalankan

Program kami buat dengan Python, OpenCV, NumPy, dan Matplotlib.

```bash
pip install -r requirements.txt
python src/main.py
```

Kalau hanya ingin menjalankan satu video:

```bash
python src/main.py v05_berhenti
```

Semua hasil akan tersimpan di folder `results/`.

## Hasil Singkat

- **Frame Differencing** paling bagus untuk orang yang terus bergerak dengan cahaya normal, dan juga paling cepat.
- **MOG2** lebih bagus ketika orangnya berhenti atau lampunya redup.
- Tambahan **optical flow Lucas–Kanade** membuat track lebih jarang putus, tetapi prosesnya lebih lambat.
- Kesulitan terbesar ada pada dua orang yang berjalan menempel: keduanya terbaca sebagai satu objek sehingga ID-nya sering tertukar.

Pembahasan lengkapnya ada di laporan (`report/laporan.pdf`), dan demonstrasinya bisa dilihat di `demo/demo.mp4`.

## Catatan

- Kecepatan masih dalam satuan pixel/detik karena kamera tidak kami kalibrasi.
- Ground truth dibuat semi-otomatis lalu kami cek ulang secara visual. Bagian yang sulit (lampu padam, dua orang menempel, dan saat tertutup penghalang) kami labeli manual.
