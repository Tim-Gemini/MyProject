# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
from functools import partial
from subroutine.preprocessor_impl import preprocess
from subroutine.circle_corrector_impl import (
    correct_circle,
    detect_and_fill_circles_hough,
    do_not_correct_circle
)
from subroutine.corner_detector_impl import (
    find_harris_corners,
    find_chessboard_corners
)
from subroutine.function_arg_parser import (
    preprocessor_args,
    circle_corrector_args,
    hough_args,
    harris_args,
    chess_args,
)
import numpy as np
from enum import IntEnum
import pathlib

import cv2


class CircleDetectionMethod(IntEnum):
    Hough = 0
    Labeling = 1


class CornerDetectionMethod(IntEnum):
    Harris = 0
    Chessboard = 1


def detect_corner_and_circle(image, log_dir: pathlib.WindowsPath = None, **kwargs):
    # parse inputs
    corner_detection_method = kwargs["corner_detection"]["method"]
    circle_detection_method = kwargs["circle_correction"]["method"]

    # preprocess
    preprocessed_image = preprocess(image, log_dir, **preprocessor_args(kwargs["preprocess"]))
    if log_dir is not None:
        np.save(log_dir.joinpath('gray.npy'), preprocessed_image)

    cv2.imwrite("sample_data/svm_intensity/rx_corner_0_before_preprocessing.png", image)
    cv2.imwrite("sample_data/svm_intensity/rx_corner_1_after_preprocessing.png", preprocessed_image)

    # detect and fill circles
    if circle_detection_method == CircleDetectionMethod.Labeling:
        circle_function = partial(correct_circle, **circle_corrector_args(kwargs["circle_correction"]))
    elif circle_detection_method == CircleDetectionMethod.Hough:
        circle_function = partial(detect_and_fill_circles_hough, **hough_args(kwargs["circle_correction"]))
    else:
        circle_function = do_not_correct_circle
    filled_circle_image, circles = circle_function(preprocessed_image)
    print('circle detection count =', int(circles.size/2))
    if log_dir is not None:
        np.save(log_dir.joinpath('circles.npy'), circles)

    cv2.imwrite("sample_data/svm_intensity/rx_corner_2_after_detectAndFillCircle.png", filled_circle_image)

    # detect corners
    if corner_detection_method == CornerDetectionMethod.Harris:
        corner_function = partial(find_harris_corners, **harris_args(kwargs["corner_detection"]))
    elif corner_detection_method == CornerDetectionMethod.Chessboard:
        corner_function = partial(find_chessboard_corners, **chess_args(kwargs["corner_detection"]))
    else:
        raise ValueError('algorithm={} is not supported'.format(corner_detection_method))
    ret, corners = corner_function(filled_circle_image)
    print('find corner =', ret)
    print('corner detection count =', corners.shape[0])
    if log_dir is not None:
        np.save(log_dir.joinpath('corners.npy'), corners)

    return corners, circles
