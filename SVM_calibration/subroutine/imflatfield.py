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
import cv2


def imflatfield(src, sigma):
    """
    grayscale image only
    """
    assert src.ndim == 2
    assert src.dtype == np.float64 or src.dtype == np.float32

    filter_size = int(2 * np.ceil(2 * sigma) + 1)
    shading = cv2.GaussianBlur(src, (filter_size, filter_size), sigma, borderType=cv2.BORDER_REFLECT)
    mean_val = np.nanmean(src)

    dst = src * mean_val / shading

    dst[np.isnan(dst)] = 0
    dst[np.isinf(dst)] = 0

    return dst, shading
