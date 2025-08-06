# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import numpy
import numpy as np
import pathlib
import cv2
import sys

numpy.set_printoptions(threshold=sys.maxsize)
INT_MAX = np.iinfo(np.int32).max


def calculate_spot_center(bank_image, peak):
    pdc = bank_image
    peak_x, peak_y = np.squeeze(np.split(peak, 2, 1))
    spot_center_x = np.zeros(peak_x.shape, dtype=np.float32)
    spot_center_y = np.zeros(peak_y.shape, dtype=np.float32)
    for i, (x, y) in enumerate(zip(peak_x, peak_y)):
        denominator = pdc[y - 1:y - 1 + 3, x - 1:x - 1 + 3].sum()
        sum_a = pdc[y - 1:y - 1 + 3, x - 1].sum()
        sum_b = pdc[y - 1:y - 1 + 3, x].sum()
        sum_c = pdc[y - 1:y - 1 + 3, x + 1].sum()
        spot_center_x[i] = ((x - 1) * sum_a + x * sum_b + (x + 1) * sum_c) / denominator
        sum_0 = pdc[y - 1, x - 1:x - 1 + 3].sum()
        sum_1 = pdc[y, x - 1:x - 1 + 3].sum()
        sum_2 = pdc[y + 1, x - 1:x - 1 + 3].sum()
        spot_center_y[i] = ((y - 1) * sum_0 + y * sum_1 + (y + 1) * sum_2) / denominator

    return np.array([spot_center_x, spot_center_y], dtype=spot_center_x.dtype).T


def find_mp(bank_image, peak):
    print("$$$ <- peak.shape = {}".format(peak.shape))
    # print("$$$ <- peak:\n{}".format(peak))
    peak_x, peak_y = np.squeeze(np.split(peak, 2, 1))
    peak_x = np.round(peak_x)
    peak_y = np.round(peak_y)
    print("$$$ -> peak_x.shape (after np.round) = {}".format(peak_x.shape))
    print("$$$ -> peak_y.shape (after np.round) = {}".format(peak_y.shape))
    print("$$$ <- bank_image.shape = {}".format(bank_image.shape))
    cv2.imwrite("sample_data/svm_intensity/rx_findMP_0_input_bank_image.png", bank_image)
    pdc = bank_image
    mp_data = np.full((peak_x.size, 4), INT_MAX, dtype=np.int32)
    for i, (x, y) in enumerate(zip(peak_x, peak_y)):
        if ~np.isnan(x) and ~np.isnan(y):
            reference = np.array([
                # origin x : origin coord A0 in case of peak position A0~C2
                [
                    x, x-1, x, x-1,                         # MP size 2x2 : A0, B0, A1, B1 @ peak_x
                    x, x-1, x, x-1, x, x-1,                 # MP size 3x2 : A0, B0, A1, B1, A2, B2 @ peak_x
                    x, x-1, x-2, x, x-1, x-2,               # MP size 2x3 : A0, B0, C0, A1, B1, C1 @ peak_x
                    x, x-1, x-2, x, x-1, x-2, x, x-1, x-2,  # MP size 3x3 : A0, B0, C0, A1, B1, C1, A2, B2, C2 @ peak_x
                ],
                # origin y : origin coord A0 in case of peak position A0~C2
                [
                    y, y, y-1, y-1,                         # MP size 2x2 : A0, B0, A1, B1 @ peak_y
                    y, y, y-1, y-1, y-2, y-2,               # MP size 3x2 : A0, B0, A1, B1, A2, B2 @ peak_y
                    y, y, y, y-1, y-1, y-1,                 # MP size 2x3 : A0, B0, C0, A1, B1, C1 @ peak_y
                    y, y, y, y-1, y-1, y-1, y-2, y-2, y-2   # MP size 3x3 : A0, B0, C0, A1, B1, C1, A2, B2, C2 @ peak_x
                ],
                # MP size height
                [
                    2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3  # 2x2, 3x2, 2x3, 3x3 @ height
                ],
                # MP size width
                [
                    2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3  # 2x2, 3x2, 2x3, 3x3 @ width
                ],
            ], dtype=np.int32)

            snr = np.zeros(reference.shape[1])
            for j, (ox, oy, h, w) in enumerate(zip(*np.squeeze(np.split(reference, 4)))):
                snr[j] = pdc[oy:oy + h, ox:ox + w].sum() / (h * w) ** 0.5
                # print("$$$ -> " + f"[{i}] snr[{j}] = pdc[{oy}:{oy} + {h}, {ox}:{ox} + {w}].sum() / ({h} * {w}) ** 0.5 = {snr[j]}")
            idx = snr.argmax()
            # print("$$$ -> [{}] idx = snr.argmax() = {}\n".format(i, idx))
            mp_data[i] = reference[:, idx]
    print("$$$ -> mp_data.shape = {} (Unused)".format(mp_data.shape))
    # print("$$$ -> [find_mp] mp_data:\n{}".format(mp_data))

    for i in range(mp_data.shape[0]):
        if mp_data[i][0] > 140 or mp_data[i][0] > 170:
            print("\n$$$ WARNING: Exists an MP out of range !!!")
            print("$$$ WARNING: -> [find_mp] mp_data[{}] = {}\n".format(i, mp_data[i]))
            # assert mp_data[i][0] < 140 and mp_data[i][0] < 170

    return mp_data  # x, y, height, width


def find_mp_10m(peak, mp_data,**mp_convert_conf):
    if mp_convert_conf is None:
        fl = 1.31
        xb = -4.15
        z0 = 600
        z_inf = 10000
    else:
        fl = mp_convert_conf["focal_length"]
        xb = mp_convert_conf["base_line"]
        z0 = mp_convert_conf["target_distance"]
        z_inf = mp_convert_conf["converting_distance"]
    print("$$$ <- fl = focal_length = {}".format(fl))
    print("$$$ <- xb = base_line = {}".format(xb))
    print("$$$ <- z0 = target_distance = {}".format(z0))
    print("$$$ <- z_inf = converting_distance = {}".format(z_inf))
    cs = 0.01   # cell size
    mp_data_10m = mp_data.copy()        # x, y, height, width
    indices = np.where(~np.isnan(peak[:, 0]))
    offset_x = mp_data[indices, 0] - peak[indices, 0]
    shift_pix = (fl * xb * (z0 - z_inf) / (z_inf * z0)) / cs
    peak_x_10m = shift_pix + peak[indices, 0]
    peak_x_10m = np.round(peak_x_10m + offset_x).astype(np.int32)
    mp_data_10m[indices, 0] = peak_x_10m
    print("$$$ -> mp_data_10m.shape = {} (Used to return final mp_data)".format(mp_data_10m.shape))
    # print("$$$ -> [find_mp_10m] mp_data_10m:\n{}".format(mp_data_10m))
    return mp_data_10m


def _argsort(pts):
    """
    get index of pts sorted by row order
    pts assume coordinate data of 2 columns 
    group pts on X axis and sort the group by ascending order based on Y asis
    :param pts:
    :return sorted_indices:
    """
    assert isinstance(pts, np.ndarray) and pts.ndim == 2 and pts.shape[1] == 2
    x, y = np.squeeze(np.split(pts, 2, 1))

    # group pts on X axis
    a, b, c = np.polyfit(y, x, 2)       # get boundary (swap x axis and y axis)
    x_th = a*(y**2) + b*y + c           # threthould of each X (x = a*y**2 + b*y + c)
    mask_1st = x - x_th < 0             # mask array of 1st col

    # sort by Y axis
    ind_1st = y[mask_1st].argsort()         
    ind_2nd = y[~mask_1st].argsort() 

    # sort by Y axis
    sorted_indices = np.hstack([np.where(mask_1st)[0][ind_1st], np.where(~mask_1st)[0][ind_2nd]])

    return sorted_indices, [a,b,c]


def generate_missing_map_each_bank(spot, rx_flag, bank_id, bank_map):
    """
    :param spot:            spot coordinate SPAD coordinate system
    :param rx_flag:         Rx flag True: in Rx range, False: out of Rx range
    :param bank_id:         Bank id
    :param bank_map:        Bank map (MxN) True:Tx ON, False:Tx OFF
    :return: missing_map    missing_map(MxN) True:missing (out of Rx)
    """
    assert isinstance(spot, np.ndarray)
    assert np.min(bank_map) <= bank_id <= np.max(bank_map)          # bank_id must exist in bank_map
    assert spot.shape[0] == np.count_nonzero(bank_map == bank_id)   # spot coordinate and bank map must be equal number
    assert np.unique(np.where(bank_map == bank_id)[1]).size == 2    # bank_map must be 2 columns allocation

    # get spot coordinate sorted index (row order)
    sorted_indices, _ = _argsort(spot)

    # sort Rx flag
    sorted_rx_flag = rx_flag[sorted_indices]

    # create missing map
    light_map = np.array((bank_map == bank_id)) # map of receiving position
    missing_array = np.full(light_map.size, False)
    missing_array[light_map.flatten(order='F')] = ~sorted_rx_flag
    missing_map = missing_array.reshape(light_map.shape, order='F')

    return missing_map


def bank2index(spot_coordinates, bank_id, lut_bank, lut_index, log_dir: pathlib.WindowsPath = None):
    assert isinstance(spot_coordinates, np.ndarray) and spot_coordinates.ndim == 2
    assert isinstance(bank_id, int)
    assert isinstance(lut_bank, np.ndarray) and lut_bank.ndim == 2
    assert isinstance(lut_index, np.ndarray) and lut_index.ndim == 2

    spot_xy = spot_coordinates

    # get sorted_bank_indices (row order)
    rows, cols = np.where(lut_bank == bank_id)  #LUT index corresponding to bank_id
    bank_xy = np.array([cols, rows]).T
    sorted_bank_indices, _ = _argsort(bank_xy)

    # get sorted_spot_indices (row order)
    sorted_spot_indices, coefficients = _argsort(spot_xy)

    # get index No of each spot_xy with reference to index_table
    ordered_indices = np.zeros_like(sorted_spot_indices)
    for i, (spot_idx, bank_idx) in enumerate(zip(sorted_spot_indices, sorted_bank_indices)):
        row, col = rows[bank_idx], cols[bank_idx]
        ordered_indices[spot_idx] = lut_index[row, col]

    if log_dir is not None:
        np.save(log_dir.joinpath('coefficients_{:02d}.npy'.format(bank_id)), coefficients)
    return ordered_indices
