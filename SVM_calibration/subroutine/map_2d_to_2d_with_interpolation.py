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
from enum import IntEnum
from subroutine.map_2d_to_2d_with_3x3_homography import map_2d_to_2d_with_3x3_homography


class InterpolationMethod(IntEnum):
    quadraticFunction = 0
    homography = 1


def map_2d_to_2d_with_interpolation(input_source, input_anchor,log_dir = None, **kwargs):
    # parse inputs
    mode, n = parse_inputs(**kwargs)

    if mode == InterpolationMethod.homography:
        return map_2d_to_2d_with_3x3_homography(input_source, input_anchor, n, log_dir)
    else:
        return np.empty(0), np.empty(0), np.nan     # input source, input destination, projection error


def parse_inputs(**kwargs):
    mode = InterpolationMethod.homography
    if 'mode' in kwargs:
        mode = kwargs['mode']

    n = 5
    if 'n' in kwargs:
        n = kwargs['n']

    return mode, n


def output_csv(filename, image_points, world_points):
    dtype = [('image_x', float), ('image_y', float), ('world_x', float), ('world_y', float)]
    csv_data = np.zeros(image_points.shape[0], dtype=dtype)
    csv_data['image_x'] = image_points[:, 0]
    csv_data['image_y'] = image_points[:, 1]
    csv_data['world_x'] = world_points[:, 0]
    csv_data['world_y'] = world_points[:, 1]
    np.savetxt(filename, csv_data, header=','.join(csv_data.dtype.names), delimiter=',', fmt='%f,%f,%f,%f', comments='')
