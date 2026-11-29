"""Membuat anotasi ground truth (bbox objek per frame) secara semi-otomatis.

Metode (independen dari detektor yang dievaluasi):
  1. Background plate = median temporal piksel seluruh video yang sudah
     dinormalisasi gain (kamera statis, objek terus berpindah).
  2. Setiap frame dinormalisasi gain-nya (rasio median kecerahan dinding) agar
     perubahan lampu (v09, v10) tidak dianggap objek.
  3. Selisih absolut terhadap plate -> threshold -> morfologi -> komponen terhubung.
  4. Hasil diperiksa visual frame per frame (lembar kontak di
     results/images/annotation_check_*.jpg) dan dikoreksi dengan aturan per video
     di MANUAL_FIXES bila diperlukan.

Hasil: dataset/annotations/<video>.csv (frame, obj, x, y, w, h) pada resolusi 640x360.
Frame tanpa baris = tidak ada objek di dalam ROI.
"""
from __future__ import annotations

import csv
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from common import ANN_DIR, PROC_H, PROC_W, RES_DIR, ROI_X_MAX, VIDEOS, load_video  # noqa: E402

DIFF_THR = 40        # ambang selisih (0..255)
MIN_AREA = 1200      # luas minimum objek (px) pada 640x360

# Frame yang dipakai untuk plate bila frame awal/akhir tidak kosong.
PLATE_FRAMES = {}
# Tinggi minimum bbox per video (penghalang v08 menimbulkan potongan kecil di bawah).
MIN_HEIGHT = {"v08_occlusion": 100}
MANUAL_CSV = os.path.join(ANN_DIR, "manual_keyframes.csv")


def load_manual():
    """Keyframe manual: video,obj,frame,x,y,w,h. Di dalam rentang keyframe sebuah video,
    seluruh bbox otomatis diganti hasil interpolasi linear antar keyframe (per objek).
    w=0 berarti objek tidak tampak (di dalam ROI) pada keyframe tsb."""
    out = {}
    if not os.path.exists(MANUAL_CSV):
        return out
    with open(MANUAL_CSV) as fh:
        for r in csv.DictReader(fh):
            if not r["video"] or r["video"].startswith("#"):
                continue
            out.setdefault(r["video"], {}).setdefault(int(r["obj"]), []).append(
                (int(r["frame"]), *(int(r[k]) for k in ("x", "y", "w", "h"))))
    return out


def interp_keys(keys):
    keys = sorted(keys)
    res = {}
    for (f0, *b0), (f1, *b1) in zip(keys, keys[1:]):
        for f in range(f0, f1 + 1):
            if b0[2] and b1[2]:
                t = (f - f0) / max(1, f1 - f0)
                res[f] = tuple(int(round(p + (q - p) * t)) for p, q in zip(b0, b1))
            elif f == f0 and b0[2]:
                res[f] = tuple(b0)
            elif f == f1 and b1[2]:
                res[f] = tuple(b1)
            else:
                res.setdefault(f, None)
    return res


def gain(frame):
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[:, :ROI_X_MAX]
    return float(np.median(g)) + 1e-6


def build_plate(frames, idx=None):
    if idx is None:
        # median temporal seluruh video (tiap 2 frame): objek yang bergerak hanya
        # menempati suatu piksel < 50% waktu sehingga hilang dari median.
        idx = list(range(0, len(frames), 2))
    stack = []
    for i in idx:
        f = frames[i].astype(np.float32)
        stack.append(f / gain(frames[i]))
    plate = np.median(np.stack(stack), axis=0)
    # kembalikan ke skala kecerahan rata-rata frame plate
    return plate * np.median([gain(frames[i]) for i in idx]), idx


def occluder_mask(frame):
    """Khusus v08: penghalang (tiang abu-abu kebiruan, saturasi rendah) bukan target."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] < 40) & (hsv[..., 2] > 45) & (hsv[..., 2] < 150)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((15, 3), np.uint8))
    return cv2.dilate(m, np.ones((1, 15), np.uint8)) > 0


def fg_mask(frame, plate, remove_occluder=False):
    plate_u8 = np.clip(plate, 0, 255).astype(np.uint8)
    pg = gain(plate_u8)
    f = frame.astype(np.float32) * (pg / gain(frame))  # kompensasi gain global
    d = np.abs(f - plate).max(axis=2) * (140.0 / pg)
    m = (d > DIFF_THR).astype(np.uint8) * 255
    m[:, ROI_X_MAX:] = 0
    if remove_occluder:
        m[occluder_mask(frame) | occluder_mask(plate_u8)] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    return m


def boxes_from_mask(m, max_obj=2):
    n, _, stats, _ = cv2.connectedComponentsWithStats(m)
    boxes = [tuple(int(v) for v in stats[i, :4]) for i in range(1, n) if stats[i, 4] >= MIN_AREA]
    # gabungkan potongan yang bertumpuk secara horizontal (badan & kepala terpisah)
    merged = True
    while merged and len(boxes) > 1:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ov = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                if ov > 0.5 * min(a[2], b[2]):
                    x, y = min(a[0], b[0]), min(a[1], b[1])
                    x2, y2 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
                    boxes[i] = (x, y, x2 - x, y2 - y)
                    boxes.pop(j)
                    merged = True
                    break
            if merged:
                break
    boxes.sort(key=lambda b: -b[2] * b[3])
    return sorted(boxes[:max_obj], key=lambda b: b[0])


def annotate(name):
    vd = load_video(name)
    plate, _ = build_plate(vd.frames, PLATE_FRAMES.get(name))
    max_obj = 2 if name in ("v06_dua_berpapasan", "v07_dua_beriringan") else 1
    min_h = MIN_HEIGHT.get(name, 0)
    manual = load_manual().get(name, {})
    man = {k: interp_keys(v) for k, v in manual.items()}
    allf = [f for v in manual.values() for f, *_ in v]
    lo, hi = (min(allf), max(allf)) if allf else (1, 0)
    rows = []
    for i, fr in enumerate(vd.frames):
        if lo <= i <= hi:
            objs = [man[k].get(i) for k in sorted(man)]
            objs = [b for b in objs if b is not None]
        else:
            # objek nyata selalu menyentuh tepi bawah frame (orang dekat kamera);
            # potongan yang melayang = noise/bayangan.
            objs = [b for b in boxes_from_mask(fg_mask(fr, plate, name == "v08_occlusion"), max_obj)
                    if b[3] >= min_h and b[1] + b[3] >= PROC_H - 5]
        for b in objs:
            rows.append((i, -1, *b))
    rows = link_ids(rows)
    os.makedirs(ANN_DIR, exist_ok=True)
    with open(os.path.join(ANN_DIR, f"{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "obj", "x", "y", "w", "h"])
        w.writerows(rows)
    return vd, rows


def link_ids(rows, max_dist=120):
    """Beri ID objek konsisten antar frame (nearest-centroid ke frame sebelumnya)."""
    by_f = {}
    for r in rows:
        by_f.setdefault(r[0], []).append(list(r))
    prev, next_id, out = [], 0, []
    for f in sorted(by_f):
        cur = by_f[f]
        pairs = []
        for ci, c in enumerate(cur):
            cc = (c[2] + c[4] / 2, c[3] + c[5] / 2)
            for pid, pc in prev:
                pairs.append((np.hypot(cc[0] - pc[0], cc[1] - pc[1]), ci, pid))
        used_c, used_p = set(), set()
        for d, ci, pid in sorted(pairs):
            if d <= max_dist and ci not in used_c and pid not in used_p:
                cur[ci][1] = pid
                used_c.add(ci)
                used_p.add(pid)
        for c in cur:
            if c[1] == -1:
                c[1] = next_id
                next_id += 1
        # jika frame sebelumnya kosong, ID baru tetap bertambah (objek masuk lagi)
        prev = [(c[1], (c[2] + c[4] / 2, c[3] + c[5] / 2)) for c in cur]
        out.extend(tuple(c) for c in cur)
    return out


def check_sheet(vd, rows, step=None):
    """Lembar kontak untuk verifikasi visual anotasi."""
    n = len(vd.frames)
    step = step or max(1, n // 24)
    by_f = {}
    for r in rows:
        by_f.setdefault(r[0], []).append(r[2:])
    tiles = []
    for i in range(0, n, step):
        t = vd.frames[i].copy()
        cv2.line(t, (ROI_X_MAX, 0), (ROI_X_MAX, PROC_H), (255, 255, 0), 1)
        for (x, y, w, h) in by_f.get(i, []):
            cv2.rectangle(t, (x, y), (x + w, y + h), (0, 255, 0), 3)
        cv2.putText(t, str(i), (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
        tiles.append(cv2.resize(t, (320, 180)))
    while len(tiles) % 6:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[k:k + 6]) for k in range(0, len(tiles), 6)])
    os.makedirs(os.path.join(RES_DIR, "images"), exist_ok=True)
    cv2.imwrite(os.path.join(RES_DIR, "images", f"annotation_check_{vd.name}.jpg"), sheet,
                [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == "__main__":
    names = sys.argv[1:] or list(VIDEOS)
    for nm in names:
        vd, rows = annotate(nm)
        check_sheet(vd, rows)
        print(nm, "frames:", len(vd.frames), "boxes:", len(rows))
