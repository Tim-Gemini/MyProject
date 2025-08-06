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

class Direction(IntEnum):
    # Must not change assignment(because of using index)
    TOP = 0
    BOTTOM = 1
    LEFT = 2
    RIGHT = 3


class Position(IntEnum):
    TL = 0
    TR = 1
    BL = 2
    BR = 3


def find_reference_corner(corners, circles):
    index = find_reference_corner_index(corners, circles)
    return corners[index], index


def find_reference_circle(circles):
    assert circles.shape[0] == 3

    # sort by x axis
    indices = np.argsort(circles[:, 0])
    pts = circles[indices]

    # find 2 points of longer distanse from 3
    dist = list()
    dist.append(np.linalg.norm(pts[0] - pts[1]))
    dist.append(np.linalg.norm(pts[1] - pts[2]))
    dist.append(np.linalg.norm(pts[2] - pts[0]))
    dist = np.array(dist)
    index = dist.argmax()

    # calculate slope from 2 points
    if index == 0:
        p1 = 0
        p2 = 1
        p3 = 2
    elif index == 1:
        p1 = 1
        p2 = 2
        p3 = 0
    else:   # index == 2
        p1 = 0
        p2 = 2
        p3 = 1
    a = (pts[p2, 1] - pts[p1, 1]) / (pts[p2, 0] - pts[p1, 0])
    b = pts[p2, 1] - a*pts[p2, 0]

    y1 = pts[p3, 1]
    y2 = a*pts[p3, 0] + b

    if a < 0 and y1 < y2:
        deg = 0
    elif a < 0 and y1 >= y2:
        deg = 180
    elif a >= 0 and y1 < y2:
        deg = 270
    else:   # a >= 0 and y1 >= y2:
        deg = 90

    return indices[p3], deg


def get_position_from_nearest_4_corners(corners):
    print("$$$ Link World Points - Find reference corner - Get position from nearest 4 corners:")
    print("$$$ <- input corners  = {}".format(corners))
    assert corners.shape[0] == 4

    tl_idx = np.linalg.norm(corners, axis=1).argmin()
    br_idx = np.linalg.norm(corners, axis=1).argmax()
    tl = corners[tl_idx]
    br = corners[br_idx]
    tr_design = [br[0], tl[1]]
    tr_idx = np.linalg.norm(corners-tr_design, axis=1).argmin()
    bl_idx = np.linalg.norm(corners-tr_design, axis=1).argmax()

    duplicates_checker = [tl_idx, br_idx, tr_idx, bl_idx]
    print("$$$ -> duplicates_checker (require [tl_idx, br_idx, tr_idx, bl_idx] = 4 different indices) = {}".format(duplicates_checker))
    assert len(duplicates_checker) == len(set(duplicates_checker))

    positions = np.empty(4, np.int32)
    positions[tl_idx] = Position.TL
    positions[br_idx] = Position.BR
    positions[tr_idx] = Position.TR
    positions[bl_idx] = Position.BL
    return positions


def find_reference_corner_index(corners, circles):
    # Reference circle mark
    print("$$$ Link World Points - Find reference corner - Find reference cirlce:")
    circle_idx, deg = find_reference_circle(circles)
    circle_point = circles[circle_idx]
    print("$$$ -> circle_point = {}".format(circle_point))

    # Distance from the reference circle mark to the corners
    dist = np.linalg.norm(corners - circle_point, axis=1)

    # 4 corners nearest to the reference circle mark
    print("$$$ Link World Points - Find reference corner - Find nearest 4 corners:")
    nearest_indices = dist.argsort()
    print("$$$ -> nearest_indices[0:4] = {}".format(nearest_indices[0:4]))
    nearest_corners = corners[nearest_indices][0:4]
    print("$$$ -> nearest_corners = {}".format(nearest_corners))

    positions = get_position_from_nearest_4_corners(nearest_corners)
    if deg == 0:
        pos_idx, = np.where(positions == Position.BR)
    elif deg == 90:
        pos_idx, = np.where(positions == Position.TR)
    elif deg == 180:
        pos_idx, = np.where(positions == Position.TL)
    else:
        pos_idx, = np.where(positions == Position.BL)
    print(f'{deg} deg')
    print("$$$ -> Position = {}".format(positions))

    return nearest_indices[pos_idx[0]]


def direction2index(direction_id):
    if direction_id == Direction.TOP:
        col, row = 0, -1
    elif direction_id == Direction.BOTTOM:
        col, row = 0, 1
    elif direction_id == Direction.LEFT:
        col, row = -1, 0
    elif direction_id == Direction.RIGHT:
        col, row = 1, 0
    else:
        raise AssertionError('undefined direction_id. id={}'.format(direction_id))
    return col, row


def sort_by_distance(points, origin):
    # calucurate distanse between unsorted_points and origin, and sort unsorted_points by nearest distanse
    assert points.ndim == 2
    assert origin.ndim == 1 and origin.size == 2
    distances = np.linalg.norm(points - origin, axis=1)
    points_indices_sorted_by_distance = distances.argsort()
    sorted_points = points[points_indices_sorted_by_distance]
    sorted_distances = distances[points_indices_sorted_by_distance]
    return sorted_points, points_indices_sorted_by_distance, sorted_distances


def _calculate_direction(src, dst):
    assert src.ndim == 1 and dst.ndim == 1
    distance = np.linalg.norm(dst-src)

    # predict points of 4 direction from search source [Top, Bottom, Left, Right]
    prediction_points = src + np.array([[0, -distance], [0, distance], [-distance, 0], [distance, 0]], dtype=np.float32)

    # calcurate distanse between nearest corner and predict points
    distance_directions = np.linalg.norm(prediction_points - dst, axis=1)

    # search direction -> nearest predict point # 0:Top, 1:Bottom, 2:Left, 3:Right
    direction = distance_directions.argmin()

    # error(deg)
    v = dst - src
    angle_error = np.arctan2(v[1], v[0])    # rad
    angle_error = np.rad2deg(np.mod(angle_error+np.pi/4, np.pi/2) - np.pi/4)    # deg (-45, 45)
    return direction, angle_error


def link_world_points(corners, circles, square_size, angle_limits=(-28.0, 24.0), n1=4, n2=3, log_dir: pathlib.WindowsPath=None):
    print("\n$$$ ---Link World Points Use Nearest Scan---")
    print("$$$ <- square_size = {}".format(square_size))
    print("$$$ <- angle_limits = {}".format(angle_limits))
    print("$$$ <- n1 = {} | n2 = {}".format(n1, n2))
    # step1: scan all corners
    print("$$$ Link World Points - Scan all corners:")
    # initialize
    scanned_corners = np.full_like(corners, np.inf)
    src_corners = np.full_like(corners, np.inf)
    cols = np.full(corners.shape[0], 0xFFFF, dtype=np.int32)
    rows = np.full(corners.shape[0], 0xFFFF, dtype=np.int32)
    angle_errors = np.full(corners.shape[0], 0, dtype=np.float32)

    # reference_point
    print("$$$ Link World Points - Find reference corner:")
    reference_point, ref_idx = find_reference_corner(corners, circles)
    print("$$$ -> reference point[x, y] = {}".format(reference_point))

    # update
    print("$$$ Link World Points - Update:")
    scanned_corners[0], src_corners[0], cols[0], rows[0], not_scanned_corners, angle_errors[0] \
        = reference_point, reference_point, 0, 0, np.delete(corners, ref_idx, 0), 0
    print("$$$ -> dst_corner[0] = scanned_corners[0] = {}".format(scanned_corners[0]))
    print("$$$ -> src_corner[0] = src_corners[0] = {}".format(src_corners[0]))
    print("$$$ -> cols[0] = {} | rows[0] = {}".format(cols[0], rows[0]))

    i, max_scan_count = 1, 0
    while not_scanned_corners.size != 0:
        scanned_count, scanned_flag = 1, False
        # get searching corners by nearest order from reference_point
        for dst_corner, nsc_idx, _ in zip(*sort_by_distance(not_scanned_corners, reference_point)):
            # get searched corners by nearest order (MAX n1)
            for src_corner, sc_idx, src_dist in list(zip(*sort_by_distance(scanned_corners[0:i], dst_corner)))[0:n1]:
                # print(f"$$$ -> calculate_direction from src[{src_corner}] to dst[{dst_corner}]")
                # search direction
                direction_id, angle_error = _calculate_direction(src_corner, dst_corner)
                # if direction_id == 0:
                #     print(f"$$$ -> dst[{i}]'s TOP is src[{sc_idx}] with angle_error = {angle_error}")
                # elif direction_id == 1:
                #     print(f"$$$ -> dst[{i}]'s BOT is src[{sc_idx}] with angle_error = {angle_error}")
                # elif direction_id == 2:
                #     print(f"$$$ -> dst[{i}]'s LEF is src[{sc_idx}] with angle_error = {angle_error}")
                # elif direction_id == 3:
                #     print(f"$$$ -> dst[{i}]'s RIG is src[{sc_idx}] with angle_error = {angle_error}")
                # judge direction
                if angle_limits[0] < angle_error < angle_limits[1]:
                    # judge neighborhood
                    max_dist = np.linalg.norm(corners - src_corner, axis=1)
                    max_dist = max_dist[max_dist.argsort()[1:n2+1]].max()
                    if src_dist <= max_dist:
                        # is neihborhood 4 direction
                        scanned_flag = True
                        max_scan_count = max(max_scan_count, scanned_count)
                        col, row = direction2index(direction_id)
                        col, row = cols[sc_idx] + col, rows[sc_idx] + row
                        scanned_corners[i], src_corners[i], cols[i], rows[i], not_scanned_corners, angle_errors[i] \
                            = dst_corner, src_corner, col, row, np.delete(not_scanned_corners, nsc_idx, 0), angle_error
                        i += 1
                        break

                scanned_count += 1

            if scanned_flag:
                # found corners
                break

        if not scanned_flag:
            print('not found corners')
            break

    # step2: exclude not scanned indices
    print("$$$ Link World Points - 2. Exclude not scanned indices:")
    indices = np.where(~np.isinf(scanned_corners[:, 0]))[0]
    scanned_corners, src_corners, cols, rows, angle_errors \
        = scanned_corners[indices], src_corners[indices], cols[indices], rows[indices], angle_errors[indices]

    print('max scan for each corner =', max_scan_count)
    print('range angle error =', angle_errors.min(), angle_errors.max())
    print('corners =', int(np.count_nonzero(corners)/2))
    print('scanned =', int(np.count_nonzero(scanned_corners)/2))
    print('not scanned =', int(np.count_nonzero(not_scanned_corners)/2))
    if log_dir is not None:
        np.save(log_dir.joinpath('scanned_corners.npy'), scanned_corners)
        np.save(log_dir.joinpath('not_scanned_corners.npy'), not_scanned_corners)
        np.save(log_dir.joinpath('src_corners.npy'), src_corners)
        np.save(log_dir.joinpath('angle_errors.npy'), angle_errors)

    # step3: create world points
    print("$$$ Link World Points - 3. Create world points:")
    world_points = np.empty(scanned_corners.shape, dtype=np.int32)
    for i, (col, row) in enumerate(zip(cols, rows)):
        world_points[i, 0] = col*square_size
        world_points[i, 1] = row*square_size

    print("$$$ -> scanned_cornerss.shape = {}".format(scanned_corners.shape))
    print("$$$ -> world_points.shape (scanned_corners*square_size) = {}".format(world_points.shape))
    print("$$$ -> cols =\n {}".format(cols))
    print("$$$ -> rows =\n {}".format(rows))
    print("$$$ -> [Rx] scanned_corners.shape (140, 170) = {}".format(scanned_corners.shape))
    print("$$$ -> [Predicted Board] world_points.shape ((cols, rows)*60) = {}".format(world_points.shape))

    return scanned_corners, world_points
