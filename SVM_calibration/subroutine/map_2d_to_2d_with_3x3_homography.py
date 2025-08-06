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
import itertools
import pathlib

def _solve(src_anchor, dst_anchor):
    assert src_anchor.ndim == 2 and dst_anchor.ndim == 2

    # A,B,C,D are anchor. A=src_anchor x, B=src_anchor y, C=dst_anchor x, D=dst_anchor y
    A, B, C, D = src_anchor[:, 0], src_anchor[:, 1], dst_anchor[:, 0], dst_anchor[:, 1]

    # solve
    mat = np.array([[A[0], B[0], 1, 0, 0, 0, -A[0] * C[0], -B[0] * C[0]],
                    [0, 0, 0, A[0], B[0], 1, -A[0] * D[0], -B[0] * D[0]],
                    [A[1], B[1], 1, 0, 0, 0, -A[1] * C[1], -B[1] * C[1]],
                    [0, 0, 0, A[1], B[1], 1, -A[1] * D[1], -B[1] * D[1]],
                    [A[2], B[2], 1, 0, 0, 0, -A[2] * C[2], -B[2] * C[2]],
                    [0, 0, 0, A[2], B[2], 1, -A[2] * D[2], -B[2] * D[2]],
                    [A[3], B[3], 1, 0, 0, 0, -A[3] * C[3], -B[3] * C[3]],
                    [0, 0, 0, A[3], B[3], 1, -A[3] * D[3], -B[3] * D[3]]], dtype=np.float64)

    dst = np.array([C[0], D[0], C[1], D[1], C[2], D[2], C[3], D[3]], dtype=np.float64).T

    ans = np.matmul(np.linalg.inv(mat), dst)

    homography = np.array([[ans[0], ans[1], ans[2]],
                           [ans[3], ans[4], ans[5]],
                           [ans[6], ans[7], 1]])
    return homography


def homography_transform(h, pts):
    assert pts.ndim == 2
    z = np.ones(pts.shape[0], dtype=pts.dtype).reshape(-1, 1)
    rhs = np.hstack((pts, z))   # [E, F, 1]
    lhs = np.matmul(h, rhs.T)
    return np.array([lhs[0] / lhs[2], lhs[1] / lhs[2]]).T       # destination x, destination y


def _find_homography(src_anchor, dst_anchor):
    assert src_anchor.ndim == 2 and dst_anchor.ndim == 2
    assert src_anchor.shape[0] >= 4 and dst_anchor.shape[0] >= 4

    # initialize
    h, error, use_indices = np.empty((3, 3)), np.inf, np.empty(4)

    # define indices
    indices_all = np.arange(src_anchor.shape[0])

    # select homography transformation matrix from minimum projection anchor error of 4 points
    for indices in itertools.combinations(indices_all, 4):
        indices = np.array(indices)
        try:
            tmp_h = _solve(src_anchor[indices], dst_anchor[indices])
        except np.linalg.LinAlgError:
            continue

        projection_anchor = homography_transform(tmp_h, src_anchor[indices])
        projection_error = np.linalg.norm(dst_anchor[indices] - projection_anchor, axis=1).max()
        if projection_error < error:
            h = tmp_h
            error = projection_error
            use_indices = indices

    return h, error, use_indices


def map_2d_to_2d_with_3x3_homography(input_source, input_anchor, n=5, log_dir: pathlib.WindowsPath=None):
    assert n >= 4
    print("$$$ Map 2D to 2D with 3x3 Homography:")
    # print("---input_source =", input_source)
    # print("---input_source.ndim =", input_source.ndim)
    # print("---input_source.shape[0] =", input_source.shape[0])
    assert input_source.ndim == 2 and input_source.shape[0] >= n
    assert input_anchor[0].ndim == 2 and input_anchor[0].shape[0] >= n
    assert input_anchor[1].ndim == 2 and input_anchor[1].shape[0] >= n

    src_anchor = input_anchor[0]    # source anchor
    dst_anchor = input_anchor[1]    # destination anchor

    # initialize
    homography = np.zeros((input_source.shape[0], 3, 3), dtype=np.float64)
    anchor_error = np.zeros(input_source.shape[0], dtype=np.float64)
    anchor_indices = np.zeros((input_source.shape[0], 4), dtype=np.int32)
    output = np.zeros_like(input_source)

    # interpolate input source
    for i, src in enumerate(input_source):
        # select n nearest input_anchor.source to input_source
        dist = np.linalg.norm(src_anchor - src, axis=1)
        indices = dist.argsort()[0:n]

        # calculate homography matrix
        h, error, use_indices = _find_homography(src_anchor[indices], dst_anchor[indices])

        # set output (destination(x, y))
        output[i] = homography_transform(h, np.array([src]))[0]

        # set read point
        homography[i], anchor_error[i], anchor_indices[i] = h, error, indices[use_indices]

    if log_dir is not None:
        # save read point
        np.savez(log_dir.joinpath('homography'),
                input_source=input_source,
                src_anchor=src_anchor,
                dst_anchor=dst_anchor,
                homography=homography,
                anchor_error=anchor_error,
                anchor_indices=anchor_indices,
                output=output
                )

    return input_source, output, anchor_error.max()


def map_2d_to_2d_with_3x3_homography_cv(input_source, input_anchor, n=5, thresh=3.0, log_dir: pathlib.WindowsPath=None):
    src_anchor = input_anchor[0]    # source anchor
    dst_anchor = input_anchor[1]    # destination anchor

    output = np.zeros_like(input_source)
    homography = np.zeros((input_source.shape[0], 3, 3), dtype=np.float64)
    mask = np.zeros((input_source.shape[0], n, 1), dtype=np.uint8)
    for i, src in enumerate(input_source):
        # select 4 nearest input_anchor.source to input_source
        dist = np.linalg.norm(src_anchor - src, axis=1)
        indices = dist.argsort()[0:n]
        homography[i], mask[i] = cv2.findHomography(src_anchor[indices], dst_anchor[indices], cv2.RANSAC, thresh)

        # set output
        output[i] = homography_transform(homography[i], np.array([src]))[0]

    if log_dir is not None:
        np.savez(log_dir.joinpath('homography_cv'), homography=homography, mask=mask)
    return input_source, output
