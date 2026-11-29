"""Analisis tambahan: karakteristik dataset (EDA) dan uji sensitivitas parameter.

Keluaran:
  results/eda_videos.csv            statistik per video (resolusi, kecerahan, kontras, ukuran & kecepatan objek GT)
  results/sweep_parameters.csv      micro P/R/F1 (deteksi) & metrik tracking untuk setiap nilai parameter
  results/plots/eda_*.png, sweep_*.png
"""
from __future__ import annotations

import csv
import os
import sys

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from common import RES_DIR, ROI_X_MAX, VIDEOS, centroid, load_video  # noqa: E402
from detectors import make_detector  # noqa: E402
from evaluate import detection_metrics, load_gt, smooth_speed, tracking_metrics  # noqa: E402
from trackers import make_tracker  # noqa: E402

SWEEPS = [
    ("FrameDiff", "thresh", [10, 15, 25, 35, 50], {"gap": 2}),
    ("FrameDiff", "gap", [1, 2, 4, 6], {"thresh": 25}),
    ("MOG2", "var_threshold", [8, 16, 32, 64, 100], {"history": 300}),
    ("MOG2", "history", [50, 100, 300, 500], {"var_threshold": 32}),
]
TRACK_SWEEP = ("Centroid", "max_dist", [30, 60, 90, 150])


def eda(videos):
    rows = []
    for name, vd in videos.items():
        gt = load_gt(name)
        gray = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[:, :ROI_X_MAX].mean() for f in vd.frames])
        contrast = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[:, :ROI_X_MAX].std() for f in vd.frames])
        boxes = [b for f in gt for _, b in gt[f]]
        objs = {}
        for f in sorted(gt):
            for gid, b in gt[f]:
                objs.setdefault(gid, ([], []))
                objs[gid][0].append(f)
                objs[gid][1].append(centroid(b))
        sp = [v for fs, cs in objs.values() for v in smooth_speed(fs, cs, vd.fps) if v is not None]
        rows.append(dict(
            video=name, aspect=VIDEOS[name][1], orig_res=f"{vd.orig_size[0]}x{vd.orig_size[1]}",
            fps=round(vd.fps, 2), frames=len(vd.frames), duration_s=round(len(vd.frames) / vd.fps, 2),
            frames_with_object=sum(1 for f in gt if gt[f]), gt_boxes=len(boxes), n_objects=len(objs),
            brightness_mean=round(float(gray.mean()), 1), brightness_min=round(float(gray.min()), 1),
            brightness_max=round(float(gray.max()), 1), contrast_mean=round(float(contrast.mean()), 1),
            box_width_mean=round(float(np.mean([b[2] for b in boxes])), 1) if boxes else 0,
            box_area_frac=round(float(np.mean([b[2] * b[3] for b in boxes])) / (ROI_X_MAX * 360), 3) if boxes else 0,
            speed_median=round(float(np.median(sp)), 1) if sp else 0,
            speed_p90=round(float(np.percentile(sp, 90)), 1) if sp else 0))
        # kurva kecerahan untuk plot
        rows[-1]["_gray"] = gray
    with open(os.path.join(RES_DIR, "eda_videos.csv"), "w", newline="") as fh:
        keys = [k for k in rows[0] if not k.startswith("_")]
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in keys})

    short = [r["video"].split("_")[0] for r in rows]
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.8))
    axes[0].bar(short, [r["brightness_mean"] for r in rows], color="#4a77a8")
    axes[0].errorbar(short, [r["brightness_mean"] for r in rows],
                     yerr=[[r["brightness_mean"] - r["brightness_min"] for r in rows],
                           [r["brightness_max"] - r["brightness_mean"] for r in rows]],
                     fmt="none", ecolor="k", capsize=3)
    axes[0].set_title("Kecerahan rata-rata ROI (min–maks)")
    axes[0].set_ylabel("intensitas abu-abu (0–255)")
    axes[1].bar(short, [r["speed_median"] for r in rows], color="#4a77a8", label="median")
    axes[1].plot(short, [r["speed_p90"] for r in rows], "o", color="#c0392b", label="persentil 90")
    axes[1].set_title("Kecepatan objek GT (pixel/detik)")
    axes[1].legend()
    axes[2].bar(short, [r["box_area_frac"] for r in rows], color="#4a77a8")
    axes[2].set_title("Luas bbox GT / luas ROI (rata-rata)")
    for a in axes:
        a.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "eda_overview.png"), dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    for r in rows:
        if r["video"].startswith(("v01", "v09", "v10")):
            t = np.arange(len(r["_gray"])) / 30
            ax.plot(t, r["_gray"], label=r["video"])
    ax.set_xlabel("waktu (detik)")
    ax.set_ylabel("kecerahan rata-rata ROI")
    ax.set_title("Profil kecerahan: baseline vs lampu redup vs lampu berubah")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "eda_brightness.png"), dpi=130)
    plt.close(fig)
    return rows


def run_det(name, params, vd):
    det = make_detector(name, **params)
    return {i: det.apply(f)[0] for i, f in enumerate(vd.frames)}


def sweeps(videos):
    gts = {n: load_gt(n) for n in videos}
    out = []
    for det, pname, values, fixed in SWEEPS:
        for v in values:
            params = dict(fixed, **{pname: v})
            tp = fp = fn = 0
            per_video = {}
            for n, vd in videos.items():
                m = detection_metrics(run_det(det, params, vd), gts[n], len(vd.frames))
                tp, fp, fn = tp + m["TP"], fp + m["FP"], fn + m["FN"]
                per_video[n] = m["f1"]
            p, r = tp / max(1, tp + fp), tp / max(1, tp + fn)
            out.append(dict(component=det, parameter=pname, value=v, precision=p, recall=r,
                            f1=2 * p * r / max(1e-9, p + r), **{f"f1_{k[:3]}": per_video[k] for k in videos}))
            print(det, pname, v, round(out[-1]["f1"], 4), flush=True)
    # sweep tracker (detektor MOG2 default)
    dets = {n: run_det("MOG2", {}, vd) for n, vd in videos.items()}
    trk, pname, values = TRACK_SWEEP
    for v in values:
        errs, rec, idsw, nid = [], [], 0, 0
        for n, vd in videos.items():
            t = make_tracker(trk, **{pname: v})
            tracks = {}
            for i, f in enumerate(vd.frames):
                tracks[i] = [(x.tid, x.box) for x in t.update(dets[n][i], f)]
            m = tracking_metrics(tracks, gts[n], len(vd.frames), vd.fps)
            errs.append(m["position_error"])
            rec.append(m["track_recall"])
            idsw += m["id_switches"]
            nid += m["n_track_ids"]
        out.append(dict(component=f"MOG2+{trk}", parameter=pname, value=v,
                        position_error=float(np.nanmean(errs)), track_recall=float(np.mean(rec)),
                        id_switches_total=idsw, track_ids_total=nid))
        print(trk, pname, v, out[-1], flush=True)
    keys = list(dict.fromkeys(k for r in out for k in r))
    with open(os.path.join(RES_DIR, "sweep_parameters.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in out:
            w.writerow({k: (round(r[k], 4) if isinstance(r.get(k), float) else r.get(k, "")) for k in keys})

    fig, axes = plt.subplots(1, 4, figsize=(17, 3.6))
    for ax, (det, pname, values, _) in zip(axes, SWEEPS):
        rs = [r for r in out if r["component"] == det and r["parameter"] == pname]
        for key, lab in (("precision", "Precision"), ("recall", "Recall"), ("f1", "F1")):
            ax.plot([str(r["value"]) for r in rs], [r[key] for r in rs], "o-", label=lab)
        ax.set_title(f"{det}: {pname}")
        ax.set_ylim(0.5, 1.0)
        ax.grid(alpha=0.3)
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "sweep_detectors.png"), dpi=130)
    plt.close(fig)
    rs = [r for r in out if r["parameter"] == pname and r["component"].startswith("MOG2+")]
    fig, a1 = plt.subplots(figsize=(7, 3.6))
    xs = [str(r["value"]) for r in rs]
    a1.bar(xs, [r["id_switches_total"] for r in rs], color="#4a77a8", label="total ID switch")
    a1.set_xlabel("max_dist asosiasi (px)")
    a1.set_ylabel("total ID switch (10 video)")
    a2 = a1.twinx()
    a2.plot(xs, [r["track_recall"] for r in rs], "o-", color="#c0392b", label="track recall")
    a2.set_ylabel("track recall rata-rata")
    a1.set_title("MOG2 + Centroid: pengaruh jarak asosiasi")
    fig.tight_layout()
    fig.savefig(os.path.join(RES_DIR, "plots", "sweep_tracker.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    vids = {n: load_video(n) for n in VIDEOS}
    eda(vids)
    sweeps(vids)
