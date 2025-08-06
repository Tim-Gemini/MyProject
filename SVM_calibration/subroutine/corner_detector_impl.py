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


def find_chessboard_corners(image, pattern_size, flags=None):
    ret, corners = cv2.findChessboardCorners(image, pattern_size, flags)
    corners = np.squeeze(corners)
    return ret, corners


def find_harris_corners(image, block_size, kernel_size, k, c, win_size, zero_zone):
    # find Harris corners
    print("\n$$$ Detect Corners - Harris corner detection:")
    print("$$$ <- block_size = {}".format(block_size))
    print("$$$ <- kernel_size = {}".format(kernel_size))
    print("$$$ <- k = {}".format(k))
    print("$$$ <- c = {}".format(c))
    image = np.float32(image)
    dst_harris = cv2.cornerHarris(image, block_size, kernel_size, k)

    cv2.imwrite("sample_data/svm_intensity/rx_corner_3_after_harrisCornerDetection.png", dst_harris)

    # find centroids
    dst = dst_harris.copy()
    r_thresh = c * dst.max()
    _, dst = cv2.threshold(dst, r_thresh, 255, 0)
    dst = np.uint8(dst)
    cv2.imwrite("sample_data/svm_intensity/rx_corner_4_after_labelling.png", dst)

    print("$$$ Detect Corners - Labelling:")
    ret, labels, stats, centroids = cv2.connectedComponentsWithStats(dst, connectivity=8)
    print("$$$ -> labels.shape = {}".format(labels.shape))
    print("$$$ -> stats.shape = {}".format(stats.shape))
    print("$$$ -> centroids.shape = {}".format(centroids.shape))
    cv2.imwrite("sample_data/svm_intensity/rx_corner_5_after_connectedComponentWithStats.png", labels)
    print("$$$ -> Save label image to sample_data/svm_intensity/rx_corner_labels.png")

    # define the criteria to stop and refine the corners
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.001)

    print("$$$ Detect Corners - Sub-pixel corner location refining:")
    print("$$$ <- win_size = {}".format(win_size))
    print("$$$ <- zero_zone = {}".format(zero_zone))
    print("$$$ <- criteria = {}".format(criteria))

    # corner subpixel
    # centroids[1:] -> exclude background data
    corners = cv2.cornerSubPix(image, np.float32(centroids[1:]), (win_size, win_size), (zero_zone, zero_zone), criteria)
    # => corners[size, (x, y)]

    print("$$$ -> corners.shape = {}".format(corners.shape))

    return True, corners
