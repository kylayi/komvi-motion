"""Utilitas bersama: daftar video, pembacaan frame, ROI, dan konstanta."""
from __future__ import annotations

import os
from dataclasses import dataclass

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "dataset", "raw")
ANN_DIR = os.path.join(ROOT, "dataset", "annotations")
RES_DIR = os.path.join(ROOT, "results")

# Semua video diproses pada resolusi yang sama agar parameter & kecepatan (pixel/detik)
# dapat dibandingkan antar video (video asli: 1280x720, 1920x1080, dan 3840x2160).
PROC_W, PROC_H = 640, 360

# Region of interest: area dinding tempat objek berjalan. Bagian kanan (> 85% lebar)
# adalah pintu/lorong tempat orang lain sering lewat atau berdiri (distraktor),
# sehingga dikeluarkan dari deteksi dan evaluasi.
ROI_X_MAX = int(0.85 * PROC_W)

VIDEOS = {
    # nama: (deskripsi skenario, aspek yang diuji)
    "v01_jalan_pelan": ("1 orang jalan santai kiri -> kanan", "Baseline"),
    "v02_jalan_cepat": ("1 orang jalan cepat / setengah lari", "Kecepatan"),
    "v03_lari": ("1 orang lari (pada rekaman: kiri -> kanan)", "Kecepatan tinggi"),
    "v04_bolak_balik": ("1 orang jalan, putar balik, kembali", "Perubahan arah"),
    "v05_berhenti": ("Jalan, berhenti ~3 detik di tengah, lanjut", "Objek diam"),
    "v06_dua_berpapasan": ("2 orang dari arah berlawanan, berpapasan", "Multi-objek, ID tertukar"),
    "v07_dua_beriringan": ("2 orang jalan searah berdekatan, lalu berpisah", "Objek menempel"),
    "v08_occlusion": ("Orang lewat di belakang penghalang (tiang)", "Occlusion"),
    "v09_lampu_redup": ("Skenario v01 dengan lampu diredupkan", "Cahaya rendah"),
    "v10_lampu_berubah": ("Lampu dimatikan/dinyalakan saat orang lewat", "Perubahan pencahayaan"),
}


def video_path(name: str) -> str:
    for f in os.listdir(RAW_DIR):
        if os.path.splitext(f)[0] == name:
            return os.path.join(RAW_DIR, f)
    raise FileNotFoundError(name)


@dataclass
class VideoData:
    name: str
    fps: float
    frames: list  # list of BGR uint8 (PROC_H, PROC_W, 3)
    orig_size: tuple


def load_video(name: str) -> VideoData:
    """Ekstraksi frame menggunakan cv2.VideoCapture lalu resize ke resolusi proses.

    OpenCV (backend FFmpeg) otomatis menerapkan metadata rotasi video .MOV.
    """
    cap = cv2.VideoCapture(video_path(name))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames, orig = [], None
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        orig = (fr.shape[1], fr.shape[0])
        frames.append(cv2.resize(fr, (PROC_W, PROC_H), interpolation=cv2.INTER_AREA))
    cap.release()
    return VideoData(name, fps, frames, orig)


def iou(a, b) -> float:
    """IoU dua bbox (x, y, w, h)."""
    ax2, ay2 = a[0] + a[2], a[1] + a[3]
    bx2, by2 = b[0] + b[2], b[1] + b[3]
    iw = max(0, min(ax2, bx2) - max(a[0], b[0]))
    ih = max(0, min(ay2, by2) - max(a[1], b[1]))
    inter = iw * ih
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def centroid(b):
    return (b[0] + b[2] / 2.0, b[1] + b[3] / 2.0)


def clip_box_to_roi(b):
    x, y, w, h = b
    x2 = min(x + w, ROI_X_MAX)
    if x2 <= x:
        return None
    return (x, y, x2 - x, h)


def color_for(tid: int):
    rng = np.random.RandomState(tid * 7 + 3)
    return tuple(int(c) for c in rng.randint(60, 255, 3))
