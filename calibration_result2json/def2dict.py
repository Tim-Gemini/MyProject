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
import pandas as pd
import re
IGNORE_TEXT = 'HiAddress'


def read_mp_def(def_path, ignore_list=None, ch_num=12, dp_num=576):
    # read file
    data = pd.read_csv(def_path, sep='\t', names=('name', 'value', '_0', '_1', '_2')).values

    # except comment line
    if ignore_list is not None:
        for ignore_text in ignore_list:
            data = data[~np.char.startswith(data[:, 0].astype(str), ignore_text)]

    # convert value type (str(hex) -> int)
    values = []
    for v in data[:, 1]:
        assert isinstance(v, str)
        if not v.endswith('h'):
            raise AssertionError
        values.append(int(v[:-1], 16))
    values = np.array(values, np.int32)
    data[:, 1] = values

    # ndarray to dict
    data_dic = dict(list(map(tuple, data[:, 0:2])))

    # initialize
    ref_sizes = []
    ref_xs = []
    ref_ys = []
    dp_sises = []
    dp_xs = []
    dp_ys = []
    hb_number_dp = []
    hb_number_ref = []

    # parse data
    # REF##_Size
    for name, val in data_dic.items():
        for s in reversed(re.split('[,\[]', name)):
            # REF##_Size
            if s.startswith('REF') and s.endswith('Size'):
                ch = int(s[3:5])
                shift = (ch % 4) * 2
                size = (val >> shift) & 0b11
                ref_sizes.append(size)
            # REF##_X
            elif s.startswith('REF') and s.endswith('X'):
                ref_xs.append(val)
            # REF##_Y
            elif s.startswith('REF') and s.endswith('Y'):
                ref_ys.append(val)
            # DP###_Size
            elif s.startswith('DP') and s.endswith('Size'):
                dp = int(s[2:5])
                shift = (dp % 4) * 2
                size = (val >> shift) & 0b11
                dp_sises.append(size)
            # DP###_X
            elif s.startswith('DP') and s.endswith('X'):
                dp_xs.append(val)
            # DP###_Y
            elif s.startswith('DP') and s.endswith('Y'):
                dp_ys.append(val)
            # HB_number_for_DP###
            elif s.startswith('HB_number_for_DP'):
                hb_number_dp.append(val)
            # HB_number_for_Main_REF##
            elif s.startswith('HB_number_for_Main_REF'):
                ch = int(s[-2:])
                hb_number_ref.append(val)

    # list to ndarray
    ref_sizes = np.array(ref_sizes)
    ref_xs = np.array(ref_xs)
    ref_ys = np.array(ref_ys)
    dp_sises = np.array(dp_sises)
    dp_xs = np.array(dp_xs)
    dp_ys = np.array(dp_ys)
    hb_number_dp = np.array(hb_number_dp)
    hb_number_ref = np.array(hb_number_ref)

    if ref_sizes.size != ch_num:
        raise AssertionError
    if ref_xs.size != ch_num:
        raise AssertionError
    if ref_ys.size != ch_num:
        raise AssertionError
    if dp_sises.size != dp_num:
        raise AssertionError
    if dp_xs.size != dp_num:
        raise AssertionError
    if dp_ys.size != dp_num:
        raise AssertionError
    if hb_number_dp.size != dp_num:
        raise AssertionError
    if hb_number_ref.size != ch_num:
        raise AssertionError

    # dict
    return {
        "REF_size": ref_sizes.astype(np.int32),
        "REF_coordinates": np.array([ref_xs, ref_ys], np.int32).T,
        "MP_size": dp_sises.astype(np.int32),
        "MP_coordinates": np.array([dp_xs, dp_ys], np.int32).T,
        "hist_builder": {
            "REF": hb_number_ref.astype(np.int32),
            "MP": hb_number_dp.astype(np.int32),
        },
    }


def def2dict_mp_coordinate(def_path, header):
    assert isinstance(def_path, str)
    assert isinstance(header, dict)
    ignore_list = ['HiAddress', '//']
    ch_num = header['Number_Of_Channels']
    dp_num = ch_num * header['Number_Of_Lines_Per_Channel'] * header['Number_Of_MPs_Per_Line']

    parameters = read_mp_def(def_path, ignore_list, ch_num, dp_num)

    outputs = {
        "coding_version": header['Coding_Version_MP_Coordinate'],
        "number_of_channel": header['Number_Of_Channels'],
        "number_of_lines_per_channel": header['Number_Of_Lines_Per_Channel'],
        "number_of_MPs_per_line": header['Number_Of_MPs_Per_Line'],
        "REF_setting": {
            "REF_EN": header['REF_EN'],
            "SC_CALC_EN": header['SC_CALC_EN'],
            "AUTO_ZERO_MODE": header['AUTO_ZERO_MODE']
        },
        "VBD_setting": {
            "VBDSEL": header['VBDSEL']
        },
    }
    outputs.update(parameters)

    return outputs


def def2dict_ds_shift_val(def_paths):
    ignore_list = ['HiAddress', '//']

    input_paths = def_paths
    if isinstance(def_paths, str):
        input_paths = [def_paths]

    outputs = []
    for def_path in input_paths:
        # read file
        data = pd.read_csv(def_path, sep='\t', names=('name', 'value', '_0', '_1', '_2')).values

        # except comment line
        if ignore_list is not None:
            for ignore_text in ignore_list:
                data = data[~np.char.startswith(data[:, 0].astype(str), ignore_text)]

        # convert value type (str -> int)
        values = []
        for v in data[:, 1]:
            assert isinstance(v, str)
            if not v.endswith('h'):
                raise AssertionError
            values.append(int(v[:-1], 16))
        values = np.array(values, np.int32)
        data[:, 1] = values

        # ndarray to dict
        dic = dict(list(map(tuple, data[:, 0:2])))
        output = {
            "DS_SHIFT_VAL": {
                'Main_REF': (dic['DS_SHIFT_VAL_Main_REF[15:8]'] << 8) + dic['DS_SHIFT_VAL_Main_REF[7:0]'],
                'Electric_REF': (dic['DS_SHIFT_VAL_Sub_Elec[15:8]'] << 8) + dic['DS_SHIFT_VAL_Sub_Elec[7:0]'],
            }
        }
        outputs.append(output)

    return outputs
