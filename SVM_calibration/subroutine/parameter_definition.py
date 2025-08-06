# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import json
"""
preprocess_presets
    <id>                id for link to config 
    <enable>            enabling each filters 
    <scale>             normalize scale(if set to 255, scale is 0~255) 
    <cvt_code>          color space convert code 
    <clip_area>         clip area TL[x,y], TR[x,y], BL[x,y], BR[x,y]
    <mask_value>        value of mask area 

circle_correction_presets
    <id>                id for link to config 
    <enable>            enabling circle correction 
    <fill_value>        filling value of detected circle 
    <binary_thresh>     binary thresh 
    <area_sizes>        area size of circle 

circle_correction_presets
    <id>                id for link to config 
    <algorithm>         algorithm name of detecting circle 
    (1)for algorithm=harris parameters
    (1-1) cv2.cornerHarris
    <block_size>        considering size of neibor area when detecting corner
    <kernel_size>       Sobel kernel size of slope 
    <k>                 free parameters
    (1-2) cv2.threshold
    <c>                 coefficient of detecting binary threthold 
    (1-3) cv2.cornerSubPix
    <win_size>          half of sarching window size
    <zeroZone>          half size of excluding area in the center of searching area 
    (2) for algorithm=chess parameters
    <pattern_size>      number of detect corners 
    <flags>             processing flag (deteals in below)
        http://opencv.jp/opencv-2svn/cpp/camera_calibration_and_3d_reconstruction.html#cv-findchessboardcorners
"""


preset_name_list = [
    "preprocess_presets",
    "circle_correction_presets",
    "corner_detection_presets",
    "corner_selection_presets",
    "linking_presets",
    "interpolation_presets",
    "vector3d_presets",
    "spot_detection_presets",
]

parameter_name_list = [
    "preprocess",
    "circle_correction",
    "corner_detection",
    "corner_selection",
    "linking",
    "interpolation",
    "vector3d",
    "spot_detection",
]

id_name_list = [
    "preprocess_preset",
    "circle_correction_preset",
    "corner_detection_preset",
    "corner_selection_preset",
    "linking_preset",
    "interpolation_preset",
    "vector3d_preset",
    "spot_detection_preset",
]


def validate(parameter):
    for parameter_name in parameter_name_list:
        assert parameter_name in parameter


def get_parameters(config_id, parameters):
    dst = dict()
    for config in parameters["config"]:
        if config["id"] == config_id:
            for preset_name, parameter_name, id_name in (zip(preset_name_list, parameter_name_list, id_name_list)):
                for preset in parameters[preset_name]:
                    if preset["id"] == config[id_name]:
                        dst[parameter_name] = preset
    validate(dst)
    return dst


def get_parameters_from_file(json_path, config_id):
    with open(json_path) as f:
        parameters = json.load(f)

    return get_parameters(config_id, parameters)
