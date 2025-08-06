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


def src2dst(src_table, dst_table):
    src_indices = src_table.flatten('F').argsort()
    dst_indices = src_indices[dst_table.flatten('F')].argsort()
    return dst_indices


def generate_lut(src_table_path, dst_table_path):
    src_table = np.loadtxt(src_table_path, delimiter=',', dtype=np.int32)
    dst_table = np.loadtxt(dst_table_path, delimiter=',', dtype=np.int32)
    return src2dst(src_table, dst_table)
