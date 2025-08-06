# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
"""
check around 4 corners level of crossing point
judge likeness of chessboard corner if corner1 and corner4,corner2 and corner3 were same level 

corner1          corner2

    crossing point

corner3          corner4

"""
import numpy as np
import pathlib

def judgment_of_corner_likeness_of_chessboard(image, corners, pix, limits):
    (h, w) = image.shape

    # Exclude corner of image edge
    print("\n$$$ Select Corners - Exclude corners at image edges:")
    print("$$$ <- image.shape = {}".format(image.shape))
    print("$$$ <- pix = {}".format(pix))
    indices = np.where((pix < corners[:, 0]) & (corners[:, 0] < w-pix) &
                       (pix < corners[:, 1]) & (corners[:, 1] < h-pix))
    corners = corners[indices]

    print("$$$ -> corners.shape = {}".format(corners.shape))

    x = corners[:, 0]
    y = corners[:, 1]
    print("$$$ Select Corners - Get 4 pixels around corner centroid:")
    print("$$$ <- x.shape = {}".format(x.shape))
    print("$$$ <- y.shape = {}".format(y.shape))

    # get 4 pixels around the corner (TL, TR, BL, BR)
    xx = [x - pix, x + pix, x - pix, x + pix]
    yy = [y - pix, y - pix, y + pix, y + pix]
    dtype = [
        ('corner_x', np.float32), ('corner_y', np.float32),
        ('tl_x', np.int32), ('tl_y', np.int32), ('tl_level', np.int32),
        ('tr_x', np.int32), ('tr_y', np.int32), ('tr_level', np.int32),
        ('bl_x', np.int32), ('bl_y', np.int32), ('bl_level', np.int32),
        ('br_x', np.int32), ('br_y', np.int32), ('br_level', np.int32),
        ('ratio1', np.float32), ('ratio2', np.float32), ('ratio3', np.float32), ('ratio4', np.float32),
    ]
    data = np.empty(corners.shape[0], dtype=dtype)
    data['corner_x'] = x
    data['corner_y'] = y
    for i, label in enumerate(['tl', 'tr', 'bl', 'br']):
        x_indices = np.clip(np.round(xx[i]).astype(np.int32), 0, w - 1)
        y_indices = np.clip(np.round(yy[i]).astype(np.int32), 0, h - 1)
        data_level = image[y_indices, x_indices]
        # print("$$$ -> data_level.shape = {}".format(data_level.shape))
        # print("$$$ -> data_level = {}".format(data_level))
        # print("$$$ -> data_level[{}, {}] = {}".format(i, label, data_level))

        data['{}_x'.format(label)] = x_indices
        data['{}_y'.format(label)] = y_indices
        data['{}_level'.format(label)] = data_level

    # calc ratio
    data['ratio1'] = data['tl_level'] / data['br_level']
    data['ratio2'] = data['tr_level'] / data['bl_level']
    data['ratio3'] = data['tl_level'] / data['tr_level']
    data['ratio4'] = data['tl_level'] / data['bl_level']
    # print("$$$ -> data['ratio1'] A/C :\n {}".format(data['ratio1']))
    # print("$$$ -> data['ratio2'] B/D :\n {}".format(data['ratio2']))
    # print("$$$ -> data['ratio3'] A/B :\n {}".format(data['ratio3']))
    # print("$$$ -> data['ratio4'] A/D :\n {}".format(data['ratio4']))

    # select corners by ratio
    print("$$$ Select Corners - Select corners by ratio:")
    print("$$$ <- limits[0] = {}".format(limits[0]))
    print("$$$ <- limits[1] = {}".format(limits[1]))
    print("$$$ <- limits[2] = {}".format(limits[2]))
    print("$$$ <- limits[3] = {}".format(limits[3]))
    selection_indices = np.where(
        (limits[0][0] <= data['ratio1']) & (data['ratio1'] <= limits[0][1])
        & (limits[1][0] <= data['ratio2']) & (data['ratio2'] <= limits[1][1])
        & ((data['ratio3'] <= limits[2][0]) | (limits[2][1] <= data['ratio3']))
        & ((data['ratio4'] <= limits[3][0]) | (limits[3][1] <= data['ratio4']))
    )

    selection_indices = np.squeeze(selection_indices)
    print("$$$ -> selection_indices.shape: {}".format(selection_indices.shape))

    return corners[selection_indices, :], data


def select_corners(image, corners, log_dir: pathlib.WindowsPath = None, **kwargs):
    corners_selection = corners
    enable = kwargs['enable']
    if enable:
        # select corners with likeness of chessboard corner
        corners_selection, data = judgment_of_corner_likeness_of_chessboard(
            image, corners, kwargs['pix'], kwargs['ratio_limits']
        )
        if log_dir is not None:
            np.save(log_dir.joinpath('ratio_data.npy'), data)

    return corners_selection
