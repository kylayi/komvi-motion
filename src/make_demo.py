"""Menyusun demo/demo.mp4 dari video hasil (results/videos/*_compare.mp4) + kartu judul."""
from __future__ import annotations

import csv
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from common import RES_DIR, ROOT, VIDEOS  # noqa: E402
from main import Writer  # noqa: E402

W, H, FPS = 1280, 720, 30


def card(lines, sub=None):
    img = np.full((H, W, 3), 30, np.uint8)
    y = 300 - 40 * len(lines) // 2
    for i, t in enumerate(lines):
        scale = 1.6 if i == 0 else 1.0
        (tw, _), _ = cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
        cv2.putText(img, t, ((W - tw) // 2, y), cv2.FONT_HERSHEY_SIMPLEX, scale,
                    (255, 255, 255) if i == 0 else (200, 220, 255), 2, cv2.LINE_AA)
        y += 70 if i == 0 else 48
    if sub:
        for j, t in enumerate(sub):
            (tw, _), _ = cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
            cv2.putText(img, t, ((W - tw) // 2, 520 + 40 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                        (140, 230, 140), 2, cv2.LINE_AA)
    return img


def main():
    metrics = {}
    with open(os.path.join(RES_DIR, "metrics.csv")) as fh:
        for r in csv.DictReader(fh):
            metrics[(r["video"], r["detector"], r["tracker"])] = r
    os.makedirs(os.path.join(ROOT, "demo"), exist_ok=True)
    w = Writer(os.path.join(ROOT, "demo", "demo.mp4"), FPS, (W, H))
    for _ in range(FPS * 4):
        w.write(card(["P02 - Motion Detection & Object Tracking",
                      "Frame Differencing vs MOG2  |  Centroid vs Centroid + Lucas-Kanade",
                      "10 video uji: kecepatan, arah, objek diam, multi-objek, occlusion, cahaya"],
                     ["Kiri atas: FrameDiff + Centroid   Kanan atas: MOG2 + Centroid+LK",
                      "Bawah: mask foreground masing-masing detektor"]))
    for name, (desc, aspect) in VIDEOS.items():
        fd = metrics[(name, "FrameDiff", "Centroid")]
        mg = metrics[(name, "MOG2", "Centroid+LK")]
        sub = [f"FrameDiff+Centroid: F1={float(fd['f1']):.2f}  err={float(fd['position_error']):.1f}px  "
               f"IDsw={fd['id_switches']}",
               f"MOG2+Centroid+LK:  F1={float(mg['f1']):.2f}  err={float(mg['position_error']):.1f}px  "
               f"IDsw={mg['id_switches']}"]
        c = card([name, desc, f"Aspek uji: {aspect}"], sub)
        for _ in range(int(FPS * 2.5)):
            w.write(c)
        cap = cv2.VideoCapture(os.path.join(RES_DIR, "videos", f"{name}_compare.mp4"))
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            w.write(cv2.resize(fr, (W, H)))
        cap.release()
    w.close()
    print("demo ->", os.path.join(ROOT, "demo", "demo.mp4"))


if __name__ == "__main__":
    main()
