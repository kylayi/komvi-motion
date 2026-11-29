"""P02 — Motion Detection & Object Tracking (entry point).

Menjalankan seluruh eksperimen pada 10 video:
  detektor  : Frame Differencing vs MOG2
  tracker   : T1 Centroid vs T2 Centroid + Lucas-Kanade optical flow
Keluaran:
  results/videos/<video>_tracking.mp4   video bbox + ID + lintasan + kecepatan (MOG2 + T2)
  results/videos/<video>_compare.mp4    2x2: FrameDiff vs MOG2 (hasil & mask)
  results/tracks/<video>__<det>__<trk>.csv  posisi per frame (+ kecepatan px/s)
  results/plots/*.png                   lintasan, posisi-x & kecepatan terhadap waktu, ringkasan
  results/images/<video>_masks.jpg      contoh frame: asli | mask FD | mask MOG2 | hasil
  results/metrics.csv                   metrik per video x detektor x tracker
  results/metrics_summary.csv           rata-rata per konfigurasi

Pemakaian:
  python src/main.py                    # semua video
  python src/main.py v01_jalan_pelan    # video tertentu
  python src/main.py --no-video         # tanpa render video (lebih cepat)
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
import time

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from common import (PROC_H, PROC_W, RES_DIR, ROI_X_MAX, VIDEOS, centroid,  # noqa: E402
                    color_for, load_video)
from detectors import make_detector  # noqa: E402
from evaluate import detection_metrics, load_gt, smooth_speed, tracking_metrics  # noqa: E402
from trackers import make_tracker  # noqa: E402

DETECTORS = ["FrameDiff", "MOG2"]
TRACKERS = ["Centroid", "Centroid+LK"]
MAIN = ("MOG2", "Centroid+LK")


def slug(s):
    return s.replace("+", "")


# ----------------------------------------------------------------------------- run
def run_detector(det_name, frames):
    det = make_detector(det_name)
    boxes, masks, t0 = {}, [], time.perf_counter()
    for i, fr in enumerate(frames):
        b, m = det.apply(fr)
        boxes[i] = b
        masks.append(m)
    return boxes, masks, time.perf_counter() - t0


def run_tracker(trk_name, frames, boxes):
    trk = make_tracker(trk_name)
    out, t0 = {}, time.perf_counter()
    for i, fr in enumerate(frames):
        tracks = trk.update(boxes.get(i, []), fr)
        out[i] = [(t.tid, tuple(int(v) for v in t.box), t.missed > 0) for t in tracks]
    return out, time.perf_counter() - t0


def track_table(tracks, fps):
    """Ubah keluaran tracker menjadi baris CSV + kecepatan pixel/detik per ID."""
    per_id = {}
    for f in sorted(tracks):
        for tid, b, pred in tracks[f]:
            per_id.setdefault(tid, []).append((f, b, pred))
    rows, speed = [], {}
    for tid, seq in per_id.items():
        fs = [s[0] for s in seq]
        cs = [centroid(s[1]) for s in seq]
        v = smooth_speed(fs, cs, fps)
        for (f, b, pred), c, sp in zip(seq, cs, v):
            speed[(f, tid)] = sp
            rows.append([f, round(f / fps, 3), tid, *b, round(c[0], 1), round(c[1], 1),
                         "" if sp is None else round(sp, 1), int(pred)])
    rows.sort(key=lambda r: (r[0], r[2]))
    return rows, speed, per_id


# ----------------------------------------------------------------------------- draw
def draw_tracks(frame, tracks_f, per_id, f, speed, title, gt_f=None):
    img = frame.copy()
    cv2.line(img, (ROI_X_MAX, 0), (ROI_X_MAX, PROC_H), (200, 200, 0), 1)
    if gt_f:
        for _, (x, y, w, h) in gt_f:
            cv2.rectangle(img, (x, y), (x + w, y + h), (180, 180, 180), 1)
    for tid, (x, y, w, h), pred in tracks_f:
        col = color_for(tid)
        pts = [centroid(b) for ff, b, _ in per_id[tid] if ff <= f][-60:]
        for p, q in zip(pts, pts[1:]):
            cv2.line(img, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), col, 2)
        cv2.rectangle(img, (x, y), (x + w, y + h), col, 2 if not pred else 1,
                      lineType=cv2.LINE_AA)
        cx, cy = centroid((x, y, w, h))
        cv2.circle(img, (int(cx), int(cy)), 4, col, -1)
        sp = speed.get((f, tid))
        label = f"ID {tid}" + (f" {sp:.0f}px/s" if sp is not None else "") + (" (pred)" if pred else "")
        ty = max(14, y + 16)
        cv2.rectangle(img, (x, ty - 14), (x + 8 * len(label), ty + 4), (0, 0, 0), -1)
        cv2.putText(img, label, (x + 2, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1, cv2.LINE_AA)
    cv2.rectangle(img, (0, 0), (PROC_W, 22), (0, 0, 0), -1)
    cv2.putText(img, f"{title} | frame {f}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (255, 255, 255), 1, cv2.LINE_AA)
    return img


def mask_panel(mask, boxes, title):
    img = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    for x, y, w, h in boxes:
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
    cv2.rectangle(img, (0, 0), (PROC_W, 22), (0, 0, 0), -1)
    cv2.putText(img, title, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return img


class Writer:
    """Tulis mp4v lewat OpenCV lalu transcode ke H.264 (bisa diputar di semua player)."""

    def __init__(self, path, fps, size):
        self.path, self.tmp = path, path + ".tmp.mp4"
        self.w = cv2.VideoWriter(self.tmp, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)

    def write(self, img):
        self.w.write(img)

    def close(self):
        self.w.release()
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", self.tmp, "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-crf", "28", "-preset", "veryfast", self.path],
                           check=True)
            os.remove(self.tmp)
        else:
            os.replace(self.tmp, self.path)


# ----------------------------------------------------------------------------- plots
def plot_video(name, vd, gt, results):
    fps, n = vd.fps, len(vd.frames)
    # 1) lintasan di atas frame latar
    bg = cv2.cvtColor(vd.frames[0], cv2.COLOR_BGR2RGB)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.imshow(bg, alpha=0.55)
    gts = {}
    for f in range(n):
        for gid, b in gt.get(f, []):
            gts.setdefault(gid, []).append(centroid(b))
    for gid, pts in gts.items():
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], "k--", lw=1.5, label=f"GT obj {gid}")
    _, _, per_id = results[MAIN]["table"]
    for tid, seq in per_id.items():
        p = np.array([centroid(b) for _, b, _ in seq])
        c = np.array(color_for(tid)[::-1]) / 255
        ax.plot(p[:, 0], p[:, 1], "-", color=c, lw=2.2, label=f"track ID {tid}")
        ax.plot(p[0, 0], p[0, 1], "o", color=c)
        ax.plot(p[-1, 0], p[-1, 1], "s", color=c)
    ax.axvline(ROI_X_MAX, color="y", lw=1, ls=":")
    ax.set_xlim(0, PROC_W)
    ax.set_ylim(PROC_H, 0)
    ax.set_title(f"{name}: lintasan centroid ({MAIN[0]} + {MAIN[1]}) vs GT")
    ax.set_xlabel("x (px)")
    ax.set_ylabel("y (px)")
    ax.legend(fontsize=7, loc="upper right", ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", f"{name}_trajectory.png"), dpi=120)
    plt.close(fig)

    # 2) posisi-x & kecepatan terhadap waktu
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)
    for gid in sorted(gts):
        fs = [f for f in range(n) for g, _ in gt.get(f, []) if g == gid]
        cs = [centroid(b) for f in range(n) for g, b in gt.get(f, []) if g == gid]
        t = np.array(fs) / fps
        a1.plot(t, [c[0] for c in cs], "k-", lw=3, alpha=0.35, label=f"GT obj {gid}")
        v = smooth_speed(fs, cs, fps)
        a2.plot(t, [np.nan if x is None else x for x in v], "k-", lw=3, alpha=0.35,
                label=f"GT obj {gid}")
    styles = {("FrameDiff", "Centroid"): "C0", ("FrameDiff", "Centroid+LK"): "C1",
              ("MOG2", "Centroid"): "C2", ("MOG2", "Centroid+LK"): "C3"}
    for key, col in styles.items():
        rows, _, per_id = results[key]["table"]
        first = True
        for tid, seq in per_id.items():
            if len(seq) < 5:
                continue
            fs = [s[0] for s in seq]
            cs = [centroid(s[1]) for s in seq]
            t = np.array(fs) / fps
            a1.plot(t, [c[0] for c in cs], ".", ms=2.5, color=col,
                    label=f"{key[0]}+{key[1]}" if first else None)
            if key == MAIN:
                v = smooth_speed(fs, cs, fps)
                a2.plot(t, [np.nan if x is None else x for x in v], "-", color=col, lw=1.4,
                        label=f"{key[0]}+{key[1]} ID {tid}")
            first = False
    a1.set_ylabel("posisi x centroid (px)")
    a1.legend(fontsize=7, ncol=3)
    a1.grid(alpha=0.3)
    a2.set_ylabel("kecepatan (pixel/detik)")
    a2.set_xlabel("waktu (detik)")
    a2.legend(fontsize=7, ncol=3)
    a2.grid(alpha=0.3)
    a1.set_title(f"{name}: posisi & kecepatan terhadap waktu")
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", f"{name}_position_speed.png"), dpi=120)
    plt.close(fig)


def plot_summary(metric_rows):
    names = list(dict.fromkeys(r["video"] for r in metric_rows))
    short = [n.split("_")[0] for n in names]

    def get(det, trk, key):
        return [next(r[key] for r in metric_rows if r["video"] == n and r["detector"] == det
                     and r["tracker"] == trk) for n in names]

    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    for ax, key, lab in zip(axes, ["precision", "recall", "f1"], ["Precision", "Recall", "F1"]):
        for k, det in enumerate(DETECTORS):
            ax.bar(x + (k - 0.5) * 0.38, get(det, "Centroid", key), 0.38, label=det)
        ax.set_xticks(x, short)
        ax.set_ylim(0, 1)
        ax.set_title(f"Deteksi: {lab} (IoU≥0.3)")
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "summary_detection.png"), dpi=120)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    combos = [(d, t) for d in DETECTORS for t in TRACKERS]
    w = 0.2
    for ax, key, lab in zip(axes, ["position_error", "track_recall", "id_switches"],
                            ["Position error (px, ↓)", "Track recall (↑)", "ID switches (↓)"]):
        for k, (d, t) in enumerate(combos):
            ax.bar(x + (k - 1.5) * w, get(d, t, key), w, label=f"{d}+{t}")
        ax.set_xticks(x, short)
        ax.set_title(lab)
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "summary_tracking.png"), dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    for k, (d, t) in enumerate(combos):
        ax.bar(x + (k - 1.5) * w, get(d, t, "fps"), w, label=f"{d}+{t}")
    ax.set_xticks(x, short)
    ax.set_ylabel("FPS (640x360)")
    ax.set_title("Kecepatan pemrosesan (deteksi + tracking)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "summary_fps.png"), dpi=120)
    plt.close(fig)


# ----------------------------------------------------------------------------- main
def process(name, render=True):
    print(f"[{name}] memuat video ...", flush=True)
    vd = load_video(name)
    n, fps = len(vd.frames), vd.fps
    gt = load_gt(name)
    results, rows_out, dets = {}, [], {}
    for dn in DETECTORS:
        boxes, masks, td = run_detector(dn, vd.frames)
        dets[dn] = (boxes, masks)
        dm = detection_metrics(boxes, gt, n)
        for tn in TRACKERS:
            tracks, tt = run_tracker(tn, vd.frames, boxes)
            table = track_table(tracks, fps)
            results[(dn, tn)] = dict(tracks=tracks, table=table)
            tm = tracking_metrics({f: [(a, b) for a, b, _ in v] for f, v in tracks.items()},
                                  gt, n, fps)
            path = os.path.join(RES_DIR, "tracks", f"{name}__{dn}__{slug(tn)}.csv")
            with open(path, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["frame", "time_s", "track_id", "x", "y", "w", "h", "cx", "cy",
                            "speed_px_per_s", "predicted"])
                w.writerows(table[0])
            rows_out.append(dict(video=name, scenario=VIDEOS[name][0], aspect=VIDEOS[name][1],
                                 detector=dn, tracker=tn, frames=n, **dm, **tm,
                                 det_time_s=td, trk_time_s=tt, fps=n / (td + tt)))
            print(f"  {dn:9s} + {tn:12s} P={dm['precision']:.2f} R={dm['recall']:.2f} "
                  f"F1={dm['f1']:.2f} err={tm['position_error']:.1f}px "
                  f"trkR={tm['track_recall']:.2f} IDsw={tm['id_switches']} "
                  f"IDs={tm['n_track_ids']} FPS={n / (td + tt):.0f}", flush=True)

    plot_video(name, vd, gt, results)

    # contoh frame (saat objek paling besar terlihat)
    areas = [sum(b[2] * b[3] for _, b in gt.get(f, [])) for f in range(n)]
    f_ex = int(np.argsort(areas)[len(areas) * 3 // 4]) if any(areas) else n // 2
    tr, sp, pid = results[MAIN]["table"]
    panel = np.vstack([
        np.hstack([vd.frames[f_ex], mask_panel(dets["FrameDiff"][1][f_ex], dets["FrameDiff"][0][f_ex],
                                                "Frame Differencing")]),
        np.hstack([mask_panel(dets["MOG2"][1][f_ex], dets["MOG2"][0][f_ex], "MOG2"),
                   draw_tracks(vd.frames[f_ex], results[MAIN]["tracks"][f_ex], pid, f_ex, sp,
                               "MOG2 + Centroid+LK", gt.get(f_ex))])])
    cv2.imwrite(os.path.join(RES_DIR, "images", f"{name}_masks.jpg"), panel,
                [cv2.IMWRITE_JPEG_QUALITY, 85])

    if render:
        wr = Writer(os.path.join(RES_DIR, "videos", f"{name}_tracking.mp4"), fps, (PROC_W, PROC_H))
        wc = Writer(os.path.join(RES_DIR, "videos", f"{name}_compare.mp4"), fps, (PROC_W * 2, PROC_H * 2))
        fd_tr, fd_sp, fd_pid = results[("FrameDiff", "Centroid")]["table"]
        for f in range(n):
            main_img = draw_tracks(vd.frames[f], results[MAIN]["tracks"][f], pid, f, sp,
                                   f"{name} | MOG2 + Centroid+LK")
            wr.write(main_img)
            fd_img = draw_tracks(vd.frames[f], results[("FrameDiff", "Centroid")]["tracks"][f],
                                 fd_pid, f, fd_sp, "FrameDiff + Centroid")
            wc.write(np.vstack([
                np.hstack([fd_img, main_img]),
                np.hstack([mask_panel(dets["FrameDiff"][1][f], dets["FrameDiff"][0][f], "mask FrameDiff"),
                           mask_panel(dets["MOG2"][1][f], dets["MOG2"][0][f], "mask MOG2")])]))
        wr.close()
        wc.close()
    return rows_out


METRIC_COLS = ["video", "scenario", "aspect", "detector", "tracker", "frames", "TP", "FP", "FN",
               "precision", "recall", "f1", "mean_iou", "position_error", "position_error_median",
               "track_recall", "id_switches", "n_track_ids", "speed_error", "det_time_s",
               "trk_time_s", "fps"]


def write_metrics(rows):
    def fmt(v):
        return round(v, 4) if isinstance(v, float) else v

    with open(os.path.join(RES_DIR, "metrics.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=METRIC_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(r[k]) for k in METRIC_COLS})
    keys = ["precision", "recall", "f1", "mean_iou", "position_error", "track_recall",
            "id_switches", "n_track_ids", "speed_error", "fps"]
    with open(os.path.join(RES_DIR, "metrics_summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["detector", "tracker", "TP", "FP", "FN", "micro_precision", "micro_recall",
                    "micro_f1"] + [f"mean_{k}" for k in keys])
        for d in DETECTORS:
            for t in TRACKERS:
                rs = [r for r in rows if r["detector"] == d and r["tracker"] == t]
                tp, fp, fn = (sum(r[k] for r in rs) for k in ("TP", "FP", "FN"))
                p, rc = tp / max(1, tp + fp), tp / max(1, tp + fn)
                f1 = 2 * p * rc / max(1e-9, p + rc)
                w.writerow([d, t, tp, fp, fn, round(p, 4), round(rc, 4), round(f1, 4)] +
                           [round(float(np.nanmean([r[k] for r in rs])), 4) for k in keys])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="*", help="nama video (default: semua)")
    ap.add_argument("--no-video", action="store_true", help="lewati render video hasil")
    args = ap.parse_args()
    for sub in ("images", "videos", "tracks", "plots"):
        os.makedirs(os.path.join(RES_DIR, sub), exist_ok=True)
    names = args.videos or list(VIDEOS)
    rows = []
    for nm in names:
        rows += process(nm, render=not args.no_video)
    if set(names) == set(VIDEOS):
        write_metrics(rows)
        plot_summary(rows)
        print("metrics ->", os.path.join(RES_DIR, "metrics.csv"))


if __name__ == "__main__":
    main()
