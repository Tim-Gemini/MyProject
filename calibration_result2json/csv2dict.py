# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import os
import numpy as np
import pandas as pd
from enum import IntEnum


class CGCol(IntEnum):
    positions = 0
    counts = 1
    max_count = 2


class SVMCol(IntEnum):
    XR = 0
    YR = 1


class TempCol(IntEnum):
    name = 0
    value = 1


class TempRow(IntEnum):
    enable = 0
    sensor_slope = 1
    sensor_reference = 3
    ldd_slope = 2
    ldd_reference = 4


class MPCol(IntEnum):
    name = 0
    value = 1


def csv2dict_for_svm(svm_path, header):
    assert isinstance(svm_path, str)
    assert isinstance(header, dict)

    svm = np.loadtxt(svm_path, delimiter=',', skiprows=1)
    num_of_mps = header['Number_Of_Channels']*header['Number_Of_Lines_Per_Channel']*header['Number_Of_MPs_Per_Line']
    assert svm.shape[0] == num_of_mps

    return {
        "coding_version": header['Coding_Version_SVM'],
        "number_of_channel": header['Number_Of_Channels'],
        "number_of_lines_per_channel": header['Number_Of_Lines_Per_Channel'],
        "number_of_MPs_per_line": header['Number_Of_MPs_Per_Line'],
        "X/R": svm[:, SVMCol.XR],
        "Y/R": svm[:, SVMCol.YR],
    }


def csv2dict_for_cover_glass(cover_glass_paths, header):
    assert isinstance(cover_glass_paths, list)
    assert isinstance(header, dict)
    assert len(cover_glass_paths) == header['Number_Of_Parameters_CG']

    parameters = []
    for filename in cover_glass_paths:
        cg = pd.read_csv(filename, names=('pos', 'cnt', 'max_cnt')).values
        parameters.append({
            "positions": cg[:, CGCol.positions],
            "maximum_count": int(cg[0, CGCol.max_count]),
            "counts": cg[:, CGCol.counts].astype(np.int32),
        })

    return {
        "number_of_channel": header['Number_Of_Channels'],
        "number_of_lines_per_channel": header['Number_Of_Lines_Per_Channel'],
        "number_of_MPs_per_line": header['Number_Of_MPs_Per_Line'],
        "REF_setting": {
            "REF_EN": header['REF_EN'],
        },
        "parameters": parameters,
    }


def csv2dict_for_offset(offset_paths, header, ds_shift_val_list):
    assert isinstance(offset_paths, list)   # list of str
    assert isinstance(header, dict)   # list of dictionary
    assert len(offset_paths) == header['Number_Of_Parameters_Offset']
    count = header['Number_Of_Channels'] * header['Number_Of_Lines_Per_Channel'] * header['Number_Of_MPs_Per_Line']

    parameters = []
    for filename, ds_shift_val in zip(offset_paths, ds_shift_val_list):
        offset = np.loadtxt(filename, delimiter=',', dtype=np.int32)
        parameters.append({
            "DS_SHIFT_VAL": ds_shift_val['DS_SHIFT_VAL'],
            "offsets": offset[0:count]
        })

    return {
        "number_of_channel": header['Number_Of_Channels'],
        "number_of_lines_per_channel": header['Number_Of_Lines_Per_Channel'],
        "number_of_MPs_per_line": header['Number_Of_MPs_Per_Line'],
        "parameters": parameters
    }


def csv2dict_for_temperature(temp_paths, header):
    assert isinstance(temp_paths, list)   # list of str
    assert isinstance(header, dict)
    print(f"\n\ntxt_paths = {temp_paths}")
    print(f"len(txt_paths) = {len(temp_paths)}")
    print(f"header['Number_Of_Parameters_Temperature'] = {header['Number_Of_Parameters_Temperature']}")
    assert len(temp_paths) == header['Number_Of_Parameters_Temperature']

    parameters = []
    for filename in temp_paths:
        data = pd.read_csv(filename, names=('key', 'value')).values
        parameters.append({
            "coefficients": [
                data[TempRow.sensor_slope, TempCol.value],
                data[TempRow.ldd_slope, TempCol.value],
            ],
            "reference_temperatures": [
                data[TempRow.sensor_reference, TempCol.value],
                data[TempRow.ldd_reference, TempCol.value],
            ],
        })

    return {
        "TEMP_CAL_EN": header["TEMP_CAL_EN"],
        "parameters": parameters
    }


def csv2dict_for_row_enable(row_paths, header):
    assert isinstance(row_paths, list)   # list of str
    assert isinstance(header, dict)
    assert len(row_paths) == header['Number_Of_Parameters_Enable_Disable']

    parameters = []
    for filename in row_paths:
        parameters.append({
            "row_enable": np.loadtxt(filename, delimiter=',', dtype=np.int32)
        })

    return {
        "number_of_row": header['Number_Of_Row'],
        "parameters": parameters
    }


def csv2dict_for_ref_peak_position(ref_peak_paths, header):
    assert isinstance(ref_peak_paths, list)   # list of str
    assert isinstance(header, dict)
    assert len(ref_peak_paths) == header['Number_Of_Parameters_REF_Peak']

    parameters = []
    for filename in ref_peak_paths:
        parameters.append({
            "peak_position": np.loadtxt(filename, delimiter=',')
        })

    return {
        "number_of_channel": header['Number_Of_Channels'],
        "search_range": header['Search_Range'],
        "parameters": parameters
    }


def csv2dict_for_reserved_1(reserved_1_paths, header):
    assert isinstance(reserved_1_paths, list)   # str list
    assert isinstance(header, dict)
    assert len(reserved_1_paths) == header['Number_Of_Parameters_Reserved_1']

    parameters = []
    for rsv1_path in reserved_1_paths:
        rsv1 = np.loadtxt(rsv1_path, delimiter=',', dtype=[('comment', 'U64'), ('value', int)])
        enb = int(rsv1['value'][0])
        sb = rsv1['value'][1:-1].tolist()
        ref = int(rsv1['value'][-1])

        assert len(sb) == header['Number_Of_Channels']
        parameters.append({
            "AP_AutoZero_ENB": enb,
            "selected_bank": sb,
            "ref_radial_depth": ref
        })

    return {
        "number_of_channel": header['Number_Of_Channels'],
        "parameters": parameters
    }


def csv2dict_for_reserved_2(reserved_2_paths):
    assert isinstance(reserved_2_paths, list)   # str list

    parameters = []
    for rsv2_path in reserved_2_paths:
        data = []
        if os.stat(rsv2_path).st_size != 0:
            rsv2 = np.loadtxt(rsv2_path, delimiter=',', dtype=[('comment', 'U64'), ('value', 'U4')])
            data = [int(v, 16) for v in rsv2['value']]

        parameters.append({
            "data": data
        })

    return {
        "parameters": parameters
    }
