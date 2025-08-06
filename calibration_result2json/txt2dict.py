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
COMMENT_TEXT = '//'


def txt2dict_for_common(txt_path, header):
    assert isinstance(txt_path, str)
    assert isinstance(header, dict)

    data = pd.read_csv(txt_path, sep='\t', names=('key', 'value')).values
    data = data[~np.char.startswith(data[:, 0].astype(str), COMMENT_TEXT)]     # except comment line
    parameters = dict(list(map(tuple, data)))     # convert ndarray(list of tuple) to dict

    return {
        "cx": parameters['RGB_CX'],
        "cy": parameters['RGB_CY'],
        "fx": parameters['RGB_FOCAL_LENGTH_X'],
        "fy": parameters['RGB_FOCAL_LENGTH_Y'],
        "k1": parameters['RGB_K1'],
        "k2": parameters['RGB_K2'],
        "k3": parameters['RGB_K3'],
        "p1": parameters['RGB_P1'],
        "p2": parameters['RGB_P2'],
        "R00": parameters['EXT_R_00'],
        "R10": parameters['EXT_R_10'],
        "R20": parameters['EXT_R_20'],
        "R01": parameters['EXT_R_01'],
        "R11": parameters['EXT_R_11'],
        "R21": parameters['EXT_R_21'],
        "R02": parameters['EXT_R_02'],
        "R12": parameters['EXT_R_12'],
        "R22": parameters['EXT_R_22'],
        "tx": parameters['EXT_T_0'],
        "ty": parameters['EXT_T_1'],
        "tz": parameters['EXT_T_2'],
        "VRLD_setting": header['VRLD_setting'],
    }


def txt2dict_for_channel_order(txt_paths, header):
    assert isinstance(txt_paths, list)
    assert isinstance(header, dict)
    print(f"txt_paths = {txt_paths}")
    print(f"len(txt_paths) = {len(txt_paths)}")
    print(f"header['Number_Of_Parameters_Ch_Order'] = {header['Number_Of_Parameters_Ch_Order']}")
    assert len(txt_paths) == header['Number_Of_Parameters_Ch_Order']

    parameters = []
    for txt_path in txt_paths:
        parameters.append({
            "order": np.loadtxt(txt_path, delimiter=',', dtype=np.int32)
        })

    return {
        "number_of_channel": header['Number_Of_Channels'],
        "parameters": parameters
    }


def txt2dict_for_configurations(mode_designs):
    number_of_configurations = mode_designs[0]['Number_Of_Configurations']
    assert number_of_configurations == len(mode_designs)

    outputs = []
    for mode_design in mode_designs:
        high_low_flag = mode_design['High_Low_Flag']
        ch_order_ids = [mode_design['Ch_Order']]
        temp_ids = [mode_design['Temp']]
        offset_ids = [mode_design['Offset_Para0'], mode_design['Offset_Para1']]
        mp_map_id = [mode_design['Enable_Disable_MP_Flag']]
        ref_peak_id = [mode_design['REF_Peak_Parameter_Selection']]
        cg_id = [mode_design['CG_Parameter_Selection']]

        outputs.append({
            "high_low_mode": [high_low_flag],
            "thinning_mode": [mode_design['Half_Resolution_Flag']],
            "channel_order_parameter": ch_order_ids,
            "temperature_parameter": temp_ids,
            "enable_disable_mp_map_parameter": mp_map_id,
            "offset_parameter": offset_ids,
            "cover_glass_parameter": cg_id,
            "ref_peak_position_parameter": ref_peak_id,
        })

    return outputs
