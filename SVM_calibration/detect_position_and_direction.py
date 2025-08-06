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
from enum import IntEnum
import pathlib
from subroutine.detect_spot_positions import make_diff_image, detect_spot
from subroutine.detect_corner_positions import detect_corner_and_circle
from subroutine.link_world_pints import link_world_points
from subroutine.map_2d_to_2d_with_interpolation import (
    map_2d_to_2d_with_interpolation as map_2d_to_2d_with_interpolation_impl
)
from subroutine.replace_destination import (
    replace_destination as replace_destination_impl
)
from subroutine.add_3d_vector_to_source import (
    add_3d_vector_to_source as add_3d_vector_to_source_impl
)
from subroutine.function_arg_parser import (
    make_diff_args,
    detect_spot_args,
    detect_corner_args,
    linking_args,
    interpolation_args,
    vector3d_args,
    select_corner_args
)
from subroutine.corner_selection import select_corners
from subroutine.mapping import MappingFrom2DTo2D, MappingFrom3DTo2D

class Mode(IntEnum):
    HiRes = 0
    Rx = 1


def make_differential_image(checker_and_spot_image, checker_image, parameters, log_dir: pathlib.WindowsPath):
    assert isinstance(checker_and_spot_image, np.ndarray)
    assert isinstance(checker_image, np.ndarray)
    kwargs = make_diff_args(**parameters)
    if log_dir is not None:
        log_dir = log_dir.joinpath(make_differential_image.__name__)
        log_dir.mkdir(exist_ok=True,parents=True)
        diff_image = make_diff_image(checker_and_spot_image, checker_image,log_dir=log_dir, **kwargs)
        np.save(log_dir.joinpath('diff_image.npy'), diff_image)
    else:
        diff_image = make_diff_image(checker_and_spot_image, checker_image, **kwargs)
    return diff_image


def detect_spot_positions(spot_image, checker_and_spot_image, parameters, log_dir: pathlib.WindowsPath):
    assert isinstance(spot_image, np.ndarray)
    kwargs = detect_spot_args(**parameters)
    if log_dir is not None:
        log_dir = log_dir.joinpath(detect_spot_positions.__name__)
        log_dir.mkdir(exist_ok=True,parents=True)
        spot_position = detect_spot(spot_image, checker_and_spot_image,log_dir=log_dir, **kwargs)
        np.save(log_dir.joinpath('spot_position.npy'), spot_position)
        print(f"$$$ -> detect_spot_positions: len(spot_position) = {len(spot_position)}")
    else:
        spot_position = detect_spot(spot_image, checker_and_spot_image, **kwargs)
    return spot_position


def detect_corner(checker_image, parameters, log_dir: pathlib.WindowsPath):
    assert isinstance(checker_image, np.ndarray)
    if log_dir is not None:
        log_dir = log_dir.joinpath(detect_corner.__name__)
        log_dir.mkdir(exist_ok=True,parents=True)
        corners, circles = detect_corner_and_circle(checker_image, log_dir=log_dir, **detect_corner_args(**parameters))
        corners = select_corners(checker_image, corners, log_dir=log_dir, **select_corner_args(**parameters))
        im_size = checker_image.shape
        image_points, world_points = link_world_points(corners, circles, im_size, log_dir=log_dir, **linking_args(**parameters))
        np.save(log_dir.joinpath('image_points.npy'), image_points)
        np.save(log_dir.joinpath('world_points.npy'), world_points)
    else:
        corners, circles = detect_corner_and_circle(checker_image, **detect_corner_args(**parameters))
        corners = select_corners(checker_image, corners, **select_corner_args(**parameters))
        im_size = checker_image.shape
        image_points, world_points = link_world_points(corners, circles, im_size, **linking_args(**parameters))
    print("$$$ -> MappingFrom2DTo2D: src = [Predicted Board] world_points \n"
          "$$$                       dst = [Rx] scanned_corners")
    return MappingFrom2DTo2D(source=world_points, destination=image_points)


def map_2d_to_2d_with_interpolation(input_source, input_anchor, parameters, log_dir: pathlib.WindowsPath):
    assert isinstance(input_source, np.ndarray)
    assert isinstance(input_anchor, MappingFrom2DTo2D)
    kwargs = interpolation_args(**parameters)
    input_anchor_tuple = (input_anchor.source, input_anchor.destination)
    print("$$$ <- input_source.shape = {}".format(input_source.shape))
    print("$$$ <- input_anchor.source.shape = {}".format(input_anchor.source.shape))
    print("$$$ <- input_anchor.destination.shape = {}".format(input_anchor.destination.shape))
    if log_dir is not None:
        log_dir = log_dir.joinpath(map_2d_to_2d_with_interpolation.__name__)
        log_dir.mkdir(exist_ok=True,parents=True)
        source, destination, max_of_anchor_error = \
            map_2d_to_2d_with_interpolation_impl(input_source, input_anchor_tuple,log_dir=log_dir, **kwargs)
        np.save(log_dir.joinpath('source.npy'), source)
        np.save(log_dir.joinpath('destination.npy'), destination)
        print("$$$ -> Saved source data at {}\\source.npy".format(log_dir))
        print("$$$ -> Saved destination data at {}\\destination.npy".format(log_dir))
    else:
        source, destination, max_of_anchor_error = \
            map_2d_to_2d_with_interpolation_impl(input_source, input_anchor_tuple,**kwargs)
    return MappingFrom2DTo2D(source=source, destination=destination), max_of_anchor_error


def replace_destination(input_new_destination, input_mapping_with_old_destination, log_dir: pathlib.WindowsPath):
    assert isinstance(input_new_destination, np.ndarray)
    assert isinstance(input_mapping_with_old_destination, MappingFrom2DTo2D)
    if log_dir is not None:
        log_dir = log_dir.joinpath(replace_destination.__name__)
        log_dir.mkdir(exist_ok=True,parents=True)
        print("\n$$$ Step 8.1: Replace Destination Impl:")
        output_destination, replace_flag, std_of_difference, max_of_difference = \
            replace_destination_impl(input_new_destination, input_mapping_with_old_destination.destination,log_dir=log_dir)
        print("\n$$$ Step 8.2: Mapping from 2D to 2D:")
        output_mapping = MappingFrom2DTo2D(
            source=input_mapping_with_old_destination.source, destination=output_destination)
        # print(f"$$$ <- input_new_destination = {input_new_destination}")
        # print(f"$$$ <- input_mapping_with_old_destination.destination = {input_mapping_with_old_destination.destination}")
        # print(f"$$$ -> output_destination = {output_destination}")

    else:
        output_destination, replace_flag, std_of_difference, max_of_difference = \
            replace_destination_impl(input_new_destination, input_mapping_with_old_destination.destination)
        output_mapping = MappingFrom2DTo2D(
            source=input_mapping_with_old_destination.source, destination=output_destination)
    return output_mapping, replace_flag, std_of_difference, max_of_difference


def add_3d_vector_to_source(inputs, parameters):
    assert isinstance(inputs, MappingFrom2DTo2D)
    kwargs = vector3d_args(**parameters)
    output_source = add_3d_vector_to_source_impl(inputs.source, **kwargs)
    return MappingFrom3DTo2D(source=output_source, destination=inputs.destination)


def swap_source_and_destination(inputs):
    assert isinstance(inputs, MappingFrom2DTo2D)
    return MappingFrom2DTo2D(source=inputs.destination, destination=inputs.source)


def pull_up_source(inputs):
    assert isinstance(inputs, MappingFrom2DTo2D) or isinstance(inputs, MappingFrom3DTo2D)
    return inputs.source


def pull_up_destination(inputs):
    assert isinstance(inputs, MappingFrom2DTo2D) or isinstance(inputs, MappingFrom3DTo2D)
    return inputs.destination

def detect_position_and_direction(
    checker_hi_res_image,
    checker_and_spot_hi_res_image,
    checker_rx_image,
    checker_and_spot_rx_image,
    hi_res_parameters,
    rx_parameters,
    log_dir: pathlib.WindowsPath=None
):
    assert isinstance(checker_hi_res_image, np.ndarray) and checker_hi_res_image.ndim == 2
    assert isinstance(checker_and_spot_hi_res_image, np.ndarray) and checker_and_spot_hi_res_image.ndim == 2
    assert isinstance(checker_rx_image, np.ndarray) and checker_rx_image.ndim == 2
    assert isinstance(checker_and_spot_rx_image, np.ndarray) and checker_and_spot_rx_image.ndim == 2

    if log_dir is not None:
        log_root = log_dir.joinpath('cache')
        ir_log = log_root.joinpath('HiRes')
        rx_log = log_root.joinpath('Rx')
        log_root.mkdir(exist_ok=True,parents=True)
        ir_log.mkdir(exist_ok=True,parents=True)
        rx_log.mkdir(exist_ok=True,parents=True)
    else:
        log_root = None
        ir_log = None
        rx_log = None

    ###########################################################################
    #                             Only Spot Image
    ###########################################################################
    print("\n\n$$$ Step 1.1: Make Diff Image (Hi Res)")
    spot_hi_res_image = make_differential_image(
        checker_and_spot_hi_res_image, checker_hi_res_image, hi_res_parameters, ir_log)

    print("\n\n$$$ Step 1.2: Make Diff Image (Rx)")
    spot_rx_image = make_differential_image(
        checker_and_spot_rx_image, checker_rx_image, rx_parameters, rx_log)

    ###########################################################################
    #                               Spot Position
    ###########################################################################

    print("\n\n$$$ Step 2.1: Detect Spot Position (Hi Res)")
    spot_position_on_hi_res_image = detect_spot_positions(spot_hi_res_image, checker_and_spot_hi_res_image, hi_res_parameters, ir_log)
    print('spot_count_on_hi_res_image', int(spot_position_on_hi_res_image.size/2))

    print("\n\n$$$ Step 2.2: Detect Spot Position (Rx)")
    spot_position_on_rx_image = detect_spot_positions(spot_rx_image, checker_and_spot_rx_image, rx_parameters, rx_log)
    print(f"$$$ -> spot_count_on_rx_image.size/2 = {int(spot_position_on_rx_image.size/2)}")
    # print(f"$$$ -> spot_position_on_rx_image = {spot_position_on_rx_image}")

    ###########################################################################
    #                  Feature Positions on Board v.s. on Image
    ###########################################################################
    # source = on Board , destination = on High Res Image
    print("\n\n$$$ Step 3.1: Detect Corner-Circle (Hi Res)")
    pair_of_feature_position_on_board_and_hi_res_image = \
        detect_corner(checker_hi_res_image, hi_res_parameters, ir_log)
    print('corner_counts_on_hi_res_image', int(pair_of_feature_position_on_board_and_hi_res_image.destination.size/2))

    print("\n\n$$$ Step 3.2: Detect Corner-Circle (Rx)")
    # source = on Board , destination = on Rx Image
    pair_of_feature_position_on_board_and_rx_image = \
        detect_corner(checker_rx_image, rx_parameters, rx_log)
    print('corner_counts_on_rx_image', int(pair_of_feature_position_on_board_and_rx_image.destination.size/2))

    ###########################################################################
    #              Spot Positions on High Res Image v.s. on Board
    ###########################################################################
    print("\n\n$$$ Step 4: Swap (Hi Res)")
    pair_of_feature_position_on_hi_res_image_and_board = \
        swap_source_and_destination(pair_of_feature_position_on_board_and_hi_res_image)

    print("\n\n$$$ Step 5: Map 2D to 2D with Interpolation (Hi Res)")
    pair_of_spot_position_on_hi_res_image_and_board, max_of_anchor_error_hi_res = map_2d_to_2d_with_interpolation(
        spot_position_on_hi_res_image, pair_of_feature_position_on_hi_res_image_and_board, hi_res_parameters, ir_log)
    print('max_of_anchor_error_on_hi_res', max_of_anchor_error_hi_res)

    ###########################################################################
    #                          Spot Positions on Board
    ###########################################################################

    print("\n\n$$$ Step 6: Pull up destination (More like extract only the source part of the Mapping object)")
    accurate_spot_position_on_board = pull_up_destination(pair_of_spot_position_on_hi_res_image_and_board)
    print("$$$ -> accurate_spot_position_on_board.shape = {}".format(accurate_spot_position_on_board.shape))

    ###########################################################################
    #                  Spot Positions on Board v.s. Rx Image
    ###########################################################################
    print("\n\n$$$ Step 7: Map 2D to 2D with Interpolation (Rx)")
    pair_of_accurate_spot_position_on_board_and_rx_image, max_of_anchor_error_rx = map_2d_to_2d_with_interpolation(
        accurate_spot_position_on_board, pair_of_feature_position_on_board_and_rx_image, rx_parameters, rx_log)
    print('max_of_anchor_error_on_rx', max_of_anchor_error_rx)

    print("\n$$$ Step 8: Replace Destination:")
    print("$$$ <- old_destination = pair_of_accurate_spot_position_on_board_and_rx_image [Output of Step 7: Map 2D to 2D with Interpolation]")
    print("$$$ <- new_destination = spot_position_on_rx_image [Output of Step 2.2: Detect Spot Position (Rx)]")
    result = replace_destination(spot_position_on_rx_image, pair_of_accurate_spot_position_on_board_and_rx_image,log_root)
    pair_of_accurate_spot_position_on_board_and_actual_rx_image = result[0]
    replace_flag_spot_position = result[1]
    std_of_calculated_spot_position_error_on_rx_image = result[2]
    max_of_calculated_spot_position_error_on_rx_image = result[3]
    print('std_of_calculated_spot_position_error_on_rx_image', std_of_calculated_spot_position_error_on_rx_image)
    print('max_of_calculated_spot_position_error_on_rx_image', max_of_calculated_spot_position_error_on_rx_image)

    ###########################################################################
    #                  Output Spot Direction and MP position
    ###########################################################################
    pair_of_direction_on_3d_and_position_on_rx = add_3d_vector_to_source(
        pair_of_accurate_spot_position_on_board_and_actual_rx_image, rx_parameters)

    return (
        pair_of_direction_on_3d_and_position_on_rx,
        replace_flag_spot_position,
        std_of_calculated_spot_position_error_on_rx_image,
        max_of_calculated_spot_position_error_on_rx_image
    )


# ------------------- TEST By Charlie ---------------------------


def detect_position_and_direction_test(
    checker_hi_res_image,
    checker_and_spot_hi_res_image,
    checker_rx_image,
    checker_and_spot_rx_image,
    hi_res_parameters,
    rx_parameters,
    log_dir: pathlib.WindowsPath=None
):
    assert isinstance(checker_hi_res_image, np.ndarray) and checker_hi_res_image.ndim == 2
    assert isinstance(checker_and_spot_hi_res_image, np.ndarray) and checker_and_spot_hi_res_image.ndim == 2
    assert isinstance(checker_rx_image, np.ndarray) and checker_rx_image.ndim == 2
    assert isinstance(checker_and_spot_rx_image, np.ndarray) and checker_and_spot_rx_image.ndim == 2

    if log_dir is not None:
        log_root = log_dir.joinpath('cache')
        ir_log = log_root.joinpath('HiRes')
        rx_log = log_root.joinpath('Rx')
        log_root.mkdir(exist_ok=True,parents=True)
        ir_log.mkdir(exist_ok=True,parents=True)
        rx_log.mkdir(exist_ok=True,parents=True)
    else:
        log_root = None
        ir_log = None
        rx_log = None

    ###########################################################################
    #                             Only Spot Image
    ###########################################################################
    spot_hi_res_image = make_differential_image(
        checker_and_spot_hi_res_image, checker_hi_res_image, hi_res_parameters, ir_log)
    spot_rx_image = make_differential_image(
        checker_and_spot_rx_image, checker_rx_image, rx_parameters, rx_log)

    ###########################################################################
    #                               Spot Position
    ###########################################################################
    spot_position_on_hi_res_image = detect_spot_positions(spot_hi_res_image, checker_and_spot_hi_res_image, hi_res_parameters, ir_log)
    print('spot_count_on_hi_res_image', int(spot_position_on_hi_res_image.size/2))
    spot_position_on_rx_image = detect_spot_positions(spot_rx_image, checker_and_spot_rx_image, rx_parameters, rx_log)
    print('spot_count_on_rx_image', int(spot_position_on_rx_image.size/2))

    ###########################################################################
    #                  Feature Positions on Board v.s. on Image
    ###########################################################################
    # source = on Board , destination = on High Res Image
    pair_of_feature_position_on_board_and_hi_res_image = \
        detect_corner(checker_hi_res_image, hi_res_parameters, ir_log)
    print('corner_counts_on_hi_res_image', int(pair_of_feature_position_on_board_and_hi_res_image.destination.size/2))

    # source = on Board , destination = on Rx Image
    pair_of_feature_position_on_board_and_rx_image = detect_corner(checker_rx_image, rx_parameters, rx_log)
    print('corner_counts_on_rx_image', int(pair_of_feature_position_on_board_and_rx_image.destination.size/2))

    ###########################################################################
    #              Spot Positions on High Res Image v.s. on Board
    ###########################################################################
    pair_of_feature_position_on_hi_res_image_and_board = \
        swap_source_and_destination(pair_of_feature_position_on_board_and_hi_res_image)
    pair_of_spot_position_on_hi_res_image_and_board, max_of_anchor_error_hi_res = map_2d_to_2d_with_interpolation(
        spot_position_on_hi_res_image, pair_of_feature_position_on_hi_res_image_and_board, hi_res_parameters, ir_log)
    print('max_of_anchor_error_on_hi_res', max_of_anchor_error_hi_res)

    ###########################################################################
    #                          Spot Positions on Board
    ###########################################################################
    accurate_spot_position_on_board = pull_up_destination(pair_of_spot_position_on_hi_res_image_and_board)

    """
    ###########################################################################
    #                  Spot Positions on Board v.s. Rx Image
    ###########################################################################
    pair_of_accurate_spot_position_on_board_and_rx_image, max_of_anchor_error_rx = map_2d_to_2d_with_interpolation(
        accurate_spot_position_on_board, pair_of_feature_position_on_board_and_rx_image, rx_parameters, rx_log)
    print('max_of_anchor_error_on_rx', max_of_anchor_error_rx)

    result = replace_destination(spot_position_on_rx_image, pair_of_accurate_spot_position_on_board_and_rx_image,log_root)
    pair_of_accurate_spot_position_on_board_and_actual_rx_image = result[0]
    replace_flag_spot_position = result[1]
    std_of_calculated_spot_position_error_on_rx_image = result[2]
    max_of_calculated_spot_position_error_on_rx_image = result[3]
    print('std_of_calculated_spot_position_error_on_rx_image', std_of_calculated_spot_position_error_on_rx_image)
    print('max_of_calculated_spot_position_error_on_rx_image', max_of_calculated_spot_position_error_on_rx_image)

    ###########################################################################
    #                  Output Spot Direction and MP position
    ###########################################################################
    pair_of_direction_on_3d_and_position_on_rx = add_3d_vector_to_source(
        pair_of_accurate_spot_position_on_board_and_actual_rx_image, rx_parameters)

    return (
        pair_of_direction_on_3d_and_position_on_rx,
        replace_flag_spot_position,
        std_of_calculated_spot_position_error_on_rx_image,
        max_of_calculated_spot_position_error_on_rx_image
    )
"""