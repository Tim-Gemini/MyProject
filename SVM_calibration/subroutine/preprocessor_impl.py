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
from subroutine.irnormalize import irnormalize
import pathlib

def preprocess(img, log_dir: pathlib.WindowsPath=None, **kwargs):
    # output img
    dst = img.copy()

    # convert gray image
    if 'cvt_code' in kwargs:
        code = kwargs['cvt_code']
        dst = cv2.cvtColor(dst, code)
        if log_dir is not None:
            np.save(log_dir.joinpath('cvt_color.npy'), dst)

    # normalize
    if 'scale' in kwargs:
        dst = (dst - dst.min()) / (dst.max() - dst.min()) * kwargs['scale']
        if log_dir is not None:
            np.save(log_dir.joinpath('normalize.npy'), dst)

    # IR normalize
    if 'ir_scale' in kwargs:
        dst = irnormalize(dst) * kwargs['ir_scale']
        if log_dir is not None:
            np.save(log_dir.joinpath('irnormalize.npy'), dst)

    return dst.astype(np.uint8)
