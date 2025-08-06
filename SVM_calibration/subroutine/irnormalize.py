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


def irnormalize(image):
    logI = np.log1p(image)

    limits = [np.min(logI[logI > 0]), np.max(logI)]
    delta = 1 / (limits[1] - limits[0])
    I = delta * logI - limits[0] * delta
    I = np.clip(I, 0.0, 1.0)

    clahe = cv2.createCLAHE(clipLimit=2.55, tileGridSize=(8, 8))
    I2 = clahe.apply(np.uint8(I * 255)) / 255.0

    return I2