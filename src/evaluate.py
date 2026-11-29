"""Metrik evaluasi deteksi & tracking terhadap anotasi ground truth."""
from __future__ import annotations

import csv
import os

import numpy as np

from common import ANN_DIR, centroid, iou

IOU_THR = 0.3     # bbox gerakan cenderung longgar; 0.3 umum dipakai untuk motion detection
DIST_THR = 80.0   # px; batas jarak centroid track <-> GT agar dianggap objek yang sama


def load_gt(name):
    gt = {}
    with open(os.path.join(ANN_DIR, f"{name}.csv")) as fh:
        for r in csv.DictReader(fh):
            gt.setdefault(int(r["frame"]), []).append(
                (int(r["obj"]), (int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"]))))
    return gt


def match_iou(dets, gts, thr=IOU_THR):
    pairs = sorted(((iou(d, g), di, gi) for di, d in enumerate(dets) for gi, g in enumerate(gts)),
                   reverse=True)
    md, mg, out = set(), set(), []
    for v, di, gi in pairs:
        if v < thr:
            break
        if di not in md and gi not in mg:
            md.add(di)
            mg.add(gi)
            out.append((di, gi, v))
    return out


def detection_metrics(det_per_frame, gt, n_frames):
    tp = fp = fn = 0
    ious = []
    for f in range(n_frames):
        dets = det_per_frame.get(f, [])
        gts = [b for _, b in gt.get(f, [])]
        m = match_iou(dets, gts)
        tp += len(m)
        fp += len(dets) - len(m)
        fn += len(gts) - len(m)
        ious += [v for *_, v in m]
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return dict(TP=tp, FP=fp, FN=fn, precision=p, recall=r, f1=f1,
                mean_iou=float(np.mean(ious)) if ious else 0.0)


def tracking_metrics(tracks_per_frame, gt, n_frames, fps):
    """tracks_per_frame[f] = list of (tid, box).

    - position_error : rata-rata jarak centroid track-GT (px) pada pasangan cocok
    - track_recall   : proporsi objek GT (per frame) yang tertutup oleh track
    - id_switches    : berapa kali ID track yang mengikuti satu objek GT berganti
    - n_track_ids    : jumlah ID unik yang dihasilkan (ideal = jumlah objek nyata)
    - speed_error    : |v_track - v_GT| rata-rata (pixel/detik)
    """
    errs, covered, total, idsw = [], 0, 0, 0
    last_tid = {}
    pos_tr, pos_gt = {}, {}
    for f in range(n_frames):
        trs = tracks_per_frame.get(f, [])
        gts = gt.get(f, [])
        total += len(gts)
        pairs = []
        for ti, (tid, tb) in enumerate(trs):
            tc = centroid(tb)
            for gi, (gid, gb) in enumerate(gts):
                gc = centroid(gb)
                d = float(np.hypot(tc[0] - gc[0], tc[1] - gc[1]))
                if d <= DIST_THR:
                    pairs.append((d, ti, gi))
        mt, mg = set(), set()
        for d, ti, gi in sorted(pairs):
            if ti in mt or gi in mg:
                continue
            mt.add(ti)
            mg.add(gi)
            tid, tb = trs[ti]
            gid, gb = gts[gi]
            errs.append(d)
            covered += 1
            if gid in last_tid and last_tid[gid] != tid:
                idsw += 1
            last_tid[gid] = tid
            pos_tr.setdefault(gid, {})[f] = centroid(tb)
            pos_gt.setdefault(gid, {})[f] = centroid(gb)
    # kesalahan estimasi kecepatan (pada frame berurutan yang sama-sama cocok)
    sp_err = []
    for gid in pos_tr:
        tr, g = pos_tr[gid], pos_gt[gid]
        fs = sorted(tr)
        vt, vg = smooth_speed(fs, [tr[f] for f in fs], fps), smooth_speed(fs, [g[f] for f in fs], fps)
        sp_err += [abs(a - b) for a, b in zip(vt, vg) if a is not None and b is not None]
    ids = {tid for f in tracks_per_frame for tid, _ in tracks_per_frame[f]}
    return dict(position_error=float(np.mean(errs)) if errs else float("nan"),
                position_error_median=float(np.median(errs)) if errs else float("nan"),
                track_recall=covered / total if total else 0.0,
                id_switches=idsw, n_track_ids=len(ids),
                speed_error=float(np.mean(sp_err)) if sp_err else float("nan"))


def smooth_speed(frames, pts, fps, win=9):
    """Kecepatan (pixel/detik) dari selisih centroid, dihaluskan moving average.

    v_t = ||c_t - c_{t-1}|| / Δt,  Δt = (f_t - f_{t-1}) / fps
    Hanya dihitung untuk frame yang berurutan (Δf <= 2).
    """
    v = [None]
    for i in range(1, len(frames)):
        df = frames[i] - frames[i - 1]
        if df > 2:
            v.append(None)
            continue
        dx = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        v.append(float(np.hypot(dx, dy)) * fps / df)
    out = []
    for i in range(len(v)):
        seg = [x for x in v[max(0, i - win // 2): i + win // 2 + 1] if x is not None]
        out.append(float(np.mean(seg)) if seg and v[i] is not None else None)
    return out
