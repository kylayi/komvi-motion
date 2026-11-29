"""Dua konfigurasi tracking.

T1  "Centroid"      : asosiasi deteksi antar frame berdasarkan jarak Euclidean
                      centroid terdekat (greedy), track dihapus setelah
                      `max_missed` frame tanpa deteksi.
T2  "Centroid+LK"   : sama, ditambah optical flow Lucas-Kanade (pyramidal) pada
                      titik fitur Shi-Tomasi di dalam bbox. Saat deteksi hilang
                      (occlusion, objek diam yang terserap background, cahaya
                      berubah) posisi track diprediksi dari median pergeseran
                      titik fitur, dan track dipertahankan lebih lama.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from common import ROI_X_MAX, centroid


@dataclass
class Track:
    tid: int
    box: tuple
    missed: int = 0
    age: int = 1
    history: list = field(default_factory=list)  # (frame, cx, cy, predicted)
    pts: np.ndarray | None = None

    @property
    def c(self):
        return centroid(self.box)


class CentroidTracker:
    name = "Centroid"

    def __init__(self, max_dist: float = 90, max_missed: int = 5, min_age: int = 3):
        self.max_dist, self.max_missed, self.min_age = max_dist, max_missed, min_age
        self.tracks: list[Track] = []
        self.next_id = 0
        self.frame_idx = -1

    # --- asosiasi greedy berbasis jarak centroid ---------------------------------
    def _associate(self, dets):
        pairs = []
        for ti, t in enumerate(self.tracks):
            tc = t.c
            for di, d in enumerate(dets):
                dc = centroid(d)
                dist = np.hypot(tc[0] - dc[0], tc[1] - dc[1])
                if dist <= self.max_dist:
                    pairs.append((dist, ti, di))
        mt, md, matches = set(), set(), []
        for dist, ti, di in sorted(pairs):
            if ti not in mt and di not in md:
                mt.add(ti)
                md.add(di)
                matches.append((ti, di))
        return matches, mt, md

    def _predict(self, gray):
        """Hook untuk subclass (T1: posisi tetap = posisi terakhir)."""
        return None

    def update(self, dets, frame):
        self.frame_idx += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        self._predict(gray)
        matches, mt, md = self._associate(dets)
        for ti, di in matches:
            t = self.tracks[ti]
            t.box, t.missed, t.age = dets[di], 0, t.age + 1
            self._on_matched(t, gray)
        for ti, t in enumerate(self.tracks):
            if ti not in mt:
                t.missed += 1
        for di, d in enumerate(dets):
            if di not in md:
                t = Track(self.next_id, d)
                self.next_id += 1
                self._on_matched(t, gray)
                self.tracks.append(t)
        self.tracks = [t for t in self.tracks if t.missed <= self.max_missed]
        out = []
        for t in self.tracks:
            cx, cy = t.c
            t.history.append((self.frame_idx, cx, cy, t.missed > 0))
            if t.age >= self.min_age and (t.missed == 0 or self._keep_predicted()):
                out.append(t)
        self.prev_gray = gray
        return out

    def _on_matched(self, t, gray):
        pass

    def _keep_predicted(self):
        return False


class CentroidLKTracker(CentroidTracker):
    name = "Centroid+LK"

    def __init__(self, max_dist: float = 90, max_missed: int = 20, min_age: int = 3):
        super().__init__(max_dist, max_missed, min_age)
        self.prev_gray = None
        self.lk = dict(winSize=(21, 21), maxLevel=3,
                       criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03))

    def _on_matched(self, t, gray):
        x, y, w, h = t.box
        m = np.zeros_like(gray)
        m[y:y + h, x:x + w] = 255
        t.pts = cv2.goodFeaturesToTrack(gray, maxCorners=60, qualityLevel=0.01,
                                        minDistance=5, mask=m)

    def _predict(self, gray):
        if self.prev_gray is None:
            return
        for t in self.tracks:
            if t.pts is None or len(t.pts) < 4:
                continue
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(self.prev_gray, gray, t.pts, None, **self.lk)
            good_old = t.pts[st.ravel() == 1]
            good_new = nxt[st.ravel() == 1]
            if len(good_new) < 4:
                t.pts = None
                continue
            dx, dy = np.median((good_new - good_old).reshape(-1, 2), axis=0)
            x, y, w, h = t.box
            nx = int(round(np.clip(x + dx, 0, ROI_X_MAX - 1)))
            t.box = (nx, int(round(y + dy)), min(w, ROI_X_MAX - nx), h)
            t.pts = good_new.reshape(-1, 1, 2)

    def _keep_predicted(self):
        return True


def make_tracker(name: str, **params):
    return {"Centroid": CentroidTracker, "Centroid+LK": CentroidLKTracker}[name](**params)
