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


def add_3d_vector_to_source(input_source, offset):
    output_source = np.zeros((input_source.shape[0], 3), dtype=input_source.dtype)
    output_source[:, 0] = input_source[:, 0] + offset[0]    # x
    output_source[:, 1] = input_source[:, 1] + offset[1]    # y
    output_source[:, 2] = 0.0 + offset[2]                   # z

    return output_source
