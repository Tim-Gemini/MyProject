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
import pandas as pd
from txt2dict import (
    txt2dict_for_common,
    txt2dict_for_configurations,
    txt2dict_for_channel_order,
)
from def2dict import (
    def2dict_mp_coordinate,
    def2dict_ds_shift_val
)
from csv2dict import (
    csv2dict_for_svm,
    csv2dict_for_temperature,
    csv2dict_for_offset,
    csv2dict_for_cover_glass,
    csv2dict_for_row_enable,
    csv2dict_for_ref_peak_position,
    csv2dict_for_reserved_1,
    csv2dict_for_reserved_2,
)
import json
from subroutine.encoder import NumpyEncoder

VRLD_SETTING = 0xFFFF
KEY_RGB = 'RGB_intrinsic_and_extrinsic'
KEY_MP = 'MP_coordinate'
KEY_SVM = 'SVM'
KEY_MODE = 'mode_'
KEY_UID = 'uid_'
KEY_CO = 'channel_order_'
KEY_TEMP = 'temperature_'
KEY_OFFSET = 'offset_'
KEY_CG = 'cover_glass_'
KEY_ROW = 'row_enable_'
KEY_RPP = 'ref_peak_position_'
KEY_DSV = 'ds_shift_val_'
KEY_RSV1 = 'reserved_1_'
KEY_RSV2 = 'reserved_2_'


def read_config(config_path):
    assert isinstance(config_path, str)

    df = pd.read_csv(config_path, names=('key', 'value'))
    exist = ~pd.isnull(df.value).values
    config_list = dict(list(map(tuple, df.values[exist])))

    root_dir = os.path.dirname(config_path)
    all_paths = []
    for root, dirs, files in os.walk(root_dir):
        if files:
            for name in files:
                all_paths.append(os.path.join(root, name))

    outputs = dict()
    for key, filename in config_list.items():
        for src_path in all_paths:
            if src_path.endswith(filename):
                outputs[key] = src_path
                break

    return outputs


def read_mode_design(paths):
    assert isinstance(paths, list)

    mode_designs = []
    for filepath in paths:
        data = pd.read_csv(filepath, names=('key', 'value')).values
        mode_design = dict(list(map(tuple, data)))
        mode_designs.append(mode_design)

    return mode_designs


def get_paths(config, key):
    key_list = []
    for tmp_key in config.keys():
        assert isinstance(tmp_key, str)
        if tmp_key.startswith(key):
            key_list.append(tmp_key)

    # sort (by calib config number)
    key_list.sort()

    paths = []
    for tmp_key in key_list:
        paths.append(config[tmp_key])

    return paths


def result2dict(config_path):

    config = read_config(config_path)

    # mode design
    mode_design_paths = get_paths(config, KEY_MODE)     # order by calib config number
    mode_designs = read_mode_design(mode_design_paths)
    mode_design = mode_designs[0]
    mode_design['VRLD_setting'] = VRLD_SETTING

    outputs = dict()
    # Configuration
    outputs['configurations'] = txt2dict_for_configurations(mode_designs)

    # Common parameters
    common_path = get_paths(config, KEY_RGB)[0]
    outputs['common_parameters'] = txt2dict_for_common(common_path, mode_design)

    # Channel Order parameters
    channel_order_paths = get_paths(config, KEY_CO)
    outputs['channel_order_parameters'] = txt2dict_for_channel_order(channel_order_paths, mode_design)

    # MP coordinate parameters
    mp_coordinate_path = get_paths(config, KEY_MP)[0]
    outputs['mp_coordinate_parameters'] = def2dict_mp_coordinate(mp_coordinate_path, mode_design)

    # SVM parameters
    svm_path = get_paths(config, KEY_SVM)[0]
    outputs['svm_parameters'] = csv2dict_for_svm(svm_path, mode_design)

    # Temperature parameters
    temp_paths = get_paths(config, KEY_TEMP)
    outputs['temperature_parameters'] = csv2dict_for_temperature(temp_paths, mode_design)

    # DS_SHIFT_VAL (for offset)
    ds_shift_val_paths = get_paths(config, KEY_DSV)
    ds_shift_val_list = def2dict_ds_shift_val(ds_shift_val_paths)

    # offset parameters
    offset_paths = get_paths(config, KEY_OFFSET)
    outputs['offset_parameters'] = csv2dict_for_offset(offset_paths, mode_design, ds_shift_val_list)

    # cover glass parameters
    cg_paths = get_paths(config, KEY_CG)
    outputs['cover_glass_parameters'] = csv2dict_for_cover_glass(cg_paths, mode_design)

    # enable/disable MP map parameters
    row_paths = get_paths(config, KEY_ROW)
    outputs['enable_disable_mp_map_parameters'] = csv2dict_for_row_enable(row_paths, mode_design)

    # REF peak position parameters
    ref_peak_paths = get_paths(config, KEY_RPP)
    outputs['ref_peak_position_parameters'] = csv2dict_for_ref_peak_position(ref_peak_paths, mode_design)

    # reserved 1 parameters
    reserved_1_paths = get_paths(config, KEY_RSV1)
    outputs['reserved_1_parameters'] = csv2dict_for_reserved_1(reserved_1_paths, mode_design)

    # reserved 2 parameters
    reserved_2_paths = get_paths(config, KEY_RSV2)
    outputs['reserved_2_parameters'] = csv2dict_for_reserved_2(reserved_2_paths)

    return outputs


def result2json(config_path, output_path):
    # convert to dict data
    calibration_data = result2dict(config_path)

    # make output directory
    output_dir = os.path.dirname(output_path)
    os.makedirs(output_dir, exist_ok=True)

    # save json file
    with open(output_path, 'w') as f:
        json.dump(calibration_data, f, indent=4, cls=NumpyEncoder)
