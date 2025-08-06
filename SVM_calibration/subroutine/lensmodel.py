# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import numpy as np


class Intrinsics:
    def __init__(self, fx, fy, cx, cy, k1, k2, k3, p1, p2):
        self.fx = fx
        self.fy = fy
        self.cx = cx
        self.cy = cy
        self.k1 = k1
        self.k2 = k2
        self.k3 = k3
        self.p1 = p1
        self.p2 = p2

    def camera_mtx(self):
        return np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1]], dtype=np.float64)

    def dist_coef(self):
        return np.array([self.k1, self.k2, self.p1, self.p2, self.k3], dtype=np.float64)


class Extrinsics:
    def __init__(self, r_vecs=None, t_vecs=None):
        self.r_vecs = np.array(r_vecs, dtype=np.float64)
        self.t_vecs = np.array(t_vecs, dtype=np.float64)


class LensModel:
    def __init__(self, intrinsics, extrinsics):
        self.intrinsics = intrinsics
        self.extrinsics = extrinsics


