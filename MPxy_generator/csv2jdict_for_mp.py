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
INT_MAX = np.iinfo(np.int32).max


def csv2dict_for_mp_and_ref_coordinate(input_mp_path, input_ref_path):
    dic_mp = csv2dict_for_mp_coordinate(input_mp_path)
    dic_ref = csv2dict_for_ref_coordinate(input_ref_path)
    output = dict()
    output['mp_coordinate_parameters'] = dict()
    output['mp_coordinate_parameters']['REF_size'] = dic_ref['mp_coordinate_parameters']['REF_size']
    output['mp_coordinate_parameters']['REF_coordinates'] = dic_ref['mp_coordinate_parameters']['REF_coordinates']
    output['mp_coordinate_parameters']['MP_size'] = dic_mp['mp_coordinate_parameters']['MP_size']
    output['mp_coordinate_parameters']['MP_coordinates'] = dic_mp['mp_coordinate_parameters']['MP_coordinates']

    return output


def csv2dict_for_mp_coordinate(input_path):
    assert '.csv' in input_path

    dtype = [
        ('u', float), ('v', float), ('flag', bool),
        ('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)
    ]
    data = np.loadtxt(input_path, delimiter=',', dtype=dtype, skiprows=1)

    mp_xy = get_xy(data)
    mp_size = get_size(data)

    output = dict()
    output['mp_coordinate_parameters'] = dict()
    output['mp_coordinate_parameters']['MP_coordinates'] = mp_xy.tolist()
    output['mp_coordinate_parameters']['MP_size'] = mp_size.tolist()

    return output


def csv2dict_for_ref_coordinate(input_path):
    assert '.csv' in input_path

    dtype_mp = [('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
    dtype = dtype_mp
    data = np.loadtxt(input_path, delimiter=',', dtype=dtype, skiprows=1)

    ref_xy = get_xy(data)
    ref_size = get_size(data)

    output = dict()
    output['mp_coordinate_parameters'] = dict()
    output['mp_coordinate_parameters']['REF_coordinates'] = ref_xy.tolist()
    output['mp_coordinate_parameters']['REF_size'] = ref_size.tolist()

    return output


def get_xy(data):
    mp_xy = np.array([data['mp_left'], data['mp_top']], np.int32).T
    mp_xy[mp_xy == INT_MAX] = 0xFF
    return mp_xy


def get_size(data):
    assert isinstance(data, np.ndarray)

    mp_size = np.zeros(data.size, np.int32)
    (indices_2x2,) = np.where((data['mp_width'] == 2) & (data['mp_height'] == 2))  # width x height
    (indices_3x2,) = np.where((data['mp_width'] == 3) & (data['mp_height'] == 2))  # width x height
    (indices_2x3,) = np.where((data['mp_width'] == 2) & (data['mp_height'] == 3))  # width x height
    (indices_3x3,) = np.where((data['mp_width'] == 3) & (data['mp_height'] == 3))  # width x height
    (indices_out_of_rx_range,) = np.where((data['mp_width'] == INT_MAX))
    mp_size[indices_2x2] = 0
    mp_size[indices_3x2] = 2
    mp_size[indices_2x3] = 1
    mp_size[indices_3x3] = 3
    mp_size[indices_out_of_rx_range] = 0

    return mp_size
