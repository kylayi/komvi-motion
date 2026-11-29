"""Deteksi gerakan: Frame Differencing dan MOG2, lalu segmentasi -> bounding box."""
from __future__ import annotations

import cv2
import numpy as np

from common import PROC_H, PROC_W, ROI_X_MAX

MIN_AREA = 1500  # px pada 640x360; blob lebih kecil dianggap noise


def _postprocess(mask: np.ndarray, close_k: int = 25) -> np.ndarray:
    """Morfologi: buang noise kecil (opening) lalu satukan bagian tubuh (closing)."""
    mask[:, ROI_X_MAX:] = 0
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_k, close_k)))
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    return mask


def boxes_from_mask(mask: np.ndarray, min_area: int = MIN_AREA, merge_overlap: float = 0.5):
    """Contour detection -> bbox; potongan yang bertumpuk horizontal digabung."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= min_area]
    changed = True
    while changed and len(boxes) > 1:
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ov = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                if ov > merge_overlap * min(a[2], b[2]):
                    x, y = min(a[0], b[0]), min(a[1], b[1])
                    x2 = max(a[0] + a[2], b[0] + b[2])
                    y2 = max(a[1] + a[3], b[1] + b[3])
                    boxes[i] = (x, y, x2 - x, y2 - y)
                    boxes.pop(j)
                    changed = True
                    break
            if changed:
                break
    return [tuple(int(v) for v in b) for b in boxes]


class FrameDiffDetector:
    """Frame differencing dengan jarak k frame:

    D_t(x,y) = 1 jika |G_t(x,y) - G_{t-k}(x,y)| > T, G = grayscale + Gaussian blur.
    k = 2 dipakai agar objek lambat tetap menghasilkan selisih yang cukup.
    """

    name = "FrameDiff"

    def __init__(self, thresh: int = 25, gap: int = 2, blur: int = 5):
        self.thresh, self.gap, self.blur = thresh, gap, blur
        self.hist: list[np.ndarray] = []

    def apply(self, frame):
        g = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (self.blur, self.blur), 0)
        self.hist.append(g)
        if len(self.hist) > self.gap + 1:
            self.hist.pop(0)
        if len(self.hist) <= 1:
            return [], np.zeros((PROC_H, PROC_W), np.uint8)
        d = cv2.absdiff(g, self.hist[0])
        _, m = cv2.threshold(d, self.thresh, 255, cv2.THRESH_BINARY)
        m = _postprocess(m)
        return boxes_from_mask(m), m


class MOG2Detector:
    """Gaussian Mixture background subtraction (Zivkovic, 2004).

    Setiap piksel dimodelkan K Gaussian; piksel foreground jika jarak Mahalanobis
    ke semua komponen background > varThreshold. Bayangan (nilai 127) dibuang.
    """

    name = "MOG2"

    def __init__(self, history: int = 300, var_threshold: float = 32, learning_rate: float = -1):
        self.sub = cv2.createBackgroundSubtractorMOG2(history=history, varThreshold=var_threshold,
                                                      detectShadows=True)
        self.lr = learning_rate

    def apply(self, frame):
        fg = self.sub.apply(cv2.GaussianBlur(frame, (5, 5), 0), learningRate=self.lr)
        _, m = cv2.threshold(fg, 200, 255, cv2.THRESH_BINARY)  # buang shadow (127)
        m = _postprocess(m)
        return boxes_from_mask(m), m


def make_detector(name: str, **params):
    return {"FrameDiff": FrameDiffDetector, "MOG2": MOG2Detector}[name](**params)
