# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
def preprocessor_args(src):
    dst = dict()

    if "ir_normalization_filter" in src:
        if src["ir_normalization_filter"]["enable"]:
            dst["ir_scale"] = src["ir_normalization_filter"]["ir_scale"]

    return dst


def circle_corrector_args(src):
    dst = dict()
    dst["fill_value"] = src["fill_value"]
    dst["thresh"] = src["binary_thresh"]
    dst["sizes"] = src["area_sizes"]

    return dst


def hough_args(src):
    dst = dict()
    dst["fill_value"] = src["fill_value"]
    dst["dp"] = src["dp"]
    dst["min_dist"] = src["min_dist"]
    dst["param1"] = src["param1"]
    dst["param2"] = src["param2"]
    dst["min_radius"] = src["min_radius"]
    dst["max_radius"] = src["max_radius"]
    dst["dilation_iteration"] = src["dilation_iteration"]

    return dst


def harris_args(src):
    dst = dict()
    dst["block_size"] = src["block_size"]
    dst["kernel_size"] = src["kernel_size"]
    dst["k"] = src["k"]
    dst["c"] = src["c"]
    dst["win_size"] = src["win_size"]
    dst["zero_zone"] = src["zero_zone"]

    return dst


def chess_args(src):
    dst = dict()
    dst["pattern_size"] = src["pattern_size"]
    dst["flags"] = src["flags"]

    return dst


def detect_corner_args(**kwargs):
    dst = dict()

    if 'preprocess' in kwargs:
        dst['preprocess'] = kwargs['preprocess']

    if 'circle_correction' in kwargs:
        dst['circle_correction'] = kwargs['circle_correction']

    if 'corner_detection' in kwargs:
        dst['corner_detection'] = kwargs['corner_detection']

    return dst


def select_corner_args(**kwargs):
    dst = dict()

    if 'corner_selection' in kwargs:
        src = kwargs['corner_selection']
        dst['enable'] = src['enable']
        dst['pix'] = src['pix']
        dst['ratio_limits'] = src['ratio_limits']

    return dst


def make_diff_args(**kwargs):
    dst = dict()

    if 'spot_detection' in kwargs:
        src = kwargs['spot_detection']
        dst['gain_adjustment_to_diff_images'] = src['gain_adjustment_to_diff_images']
        dst['sigma'] = src['sigma']

    return dst


def detect_spot_args(**kwargs):
    dst = dict()

    if 'spot_detection' in kwargs:
        src = kwargs['spot_detection']
        dst['dilation_iteration'] = src['dilation_iteration']
        dst['thresh_gain'] = src['thresh_gain']
        dst['level_check'] = src['level_check']
        dst['num_of_dots'] = src['num_of_dots']

    return dst


def linking_args(**kwargs):
    dst = dict()

    if 'linking' in kwargs:
        dst = kwargs['linking']

    return dst


def interpolation_args(**kwargs):
    dst = dict()

    if 'interpolation' in kwargs:
        src = kwargs['interpolation']
        dst["mode"] = src["mode"]
        dst["n"] = src["n"]

    return dst


def vector3d_args(**kwargs):
    dst = dict()

    if 'vector3d' in kwargs:
        src = kwargs['vector3d']
        dst["offset"] = src["offset"]

    return dst


def output_args(basename, corner_algorithm, parameters):
    return dict(
        prefix=basename,
        corner_csv_name=corner_algorithm + '_' + 'corners_' + basename + '.csv',
        circle_csv_name=corner_algorithm + '_' + 'circles_' + basename + '.csv',
        png_name=corner_algorithm + '_' + basename + '.png',
        parameters=parameters,
    )
