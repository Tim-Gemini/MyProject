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
import cv2
import pathlib

def predict_corners(intrinsic, extrinsic, world_pts):
    r_vecs = extrinsic.r_vecs
    t_vecs = extrinsic.t_vecs
    camera_mtx = intrinsic.camera_mtx()
    dist_coef = intrinsic.dist_coef()
    world_pts_3d = np.zeros((world_pts.shape[0], 3), np.float32)
    world_pts_3d[:, :2] = world_pts

    project_pts, _ = cv2.projectPoints(world_pts_3d, r_vecs, t_vecs, camera_mtx, dist_coef)
    project_pts = np.squeeze(project_pts)

    return project_pts


def generate_world_points(square_size, board_size, ref_pos=(0, 0)):
    """
    create world coordinate with ref_pos orign
    if left corner is orign, ref_pos=(0,0)
    :param square_size:
    :param board_size:
    :param ref_pos:
    :return: world_points, origin_idx
    """
    max_col, max_row = board_size
    ref_col, ref_row = ref_pos
    world_pts = (np.mgrid[0:max_col, 0:max_row].T.reshape(-1, 2) - [ref_col, ref_row])*square_size
    return world_pts, ref_col + max_col * ref_row


def neighbor_min_distance(corners):
    assert corners.ndim == 2 and corners.shape[1] == 2
    min_dist = np.inf
    for corner in corners:
        dist = np.linalg.norm(corners-corner, axis=1)
        min_dist = min(min_dist, dist[dist.argsort()][1])
    return min_dist


def generate_image_points(corners, prediction_pts, err_max, im_size):
    """
    generate image coordinate
    set image coordinate from corner if less than error limit
    set np.nan if higher than error limit
    the number of image coordinate is equal to prediction_pts
    :param corners:
    :param prediction_pts:
    :param err_max:
    :param im_size: [0] height [1] width
    :return: image_points
    """
    image_pts = np.full_like(prediction_pts, np.nan)
    for i, pt in enumerate(prediction_pts):
        if 0 < pt[0] < im_size[1] and 0 < pt[1] < im_size[0]:
            dist_error = np.linalg.norm(corners - pt, axis=1)
            nearest_idx = dist_error.argmin()
            if dist_error[nearest_idx] < err_max:
                image_pts[i] = corners[nearest_idx]
    return image_pts


def link_world_points(corners, square_size, board_size, ref_pos, lens_model, err_max, im_size, log_dir: pathlib.WindowsPath=None):
    print("\n$$$ ---Link World Points Use Lens Model---")

    world_pts_full, origin_idx_full = generate_world_points(square_size, board_size, ref_pos)

    prediction_pts_full = predict_corners(lens_model.intrinsics, lens_model.extrinsics, world_pts_full)

    image_pts_full = generate_image_points(corners, prediction_pts_full, err_max, im_size)

    # exclude undetected corners
    indices = np.where(~np.isnan(image_pts_full[:, 0]))[0]
    image_pts, world_pts, prediction_pts = image_pts_full[indices], world_pts_full[indices], prediction_pts_full[indices]
    origin_idx = np.count_nonzero(indices < origin_idx_full)

    if log_dir is not None:
        np.savez(
            log_dir.joinpath('link_world_points'),
            world_pts_full=world_pts_full,
            origin_idx_full=origin_idx_full,
            prediction_pts_full=prediction_pts_full,
            image_pts_full=image_pts_full,
            prediction_pts=prediction_pts,
            origin_idx=origin_idx
        )

    return image_pts, world_pts
