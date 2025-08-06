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
from subroutine.imflatfield import imflatfield
import pathlib

def make_diff_image(checker_and_spot_image, checker_image, log_dir: pathlib.WindowsPath=None, **kwargs):
    gain_adjustment_to_diff_images = kwargs['gain_adjustment_to_diff_images']
    sigma = kwargs['sigma']

    # diff image (spot image)
    dst_image = checker_and_spot_image - checker_image

    # offset min value = 0
    dst_image = dst_image - dst_image.min()

    # ffc
    if gain_adjustment_to_diff_images:
        if sigma is None:
            sigma = 100
        dst_image, shading = imflatfield(dst_image, sigma)
        if log_dir is not None:
            np.save(log_dir.joinpath('shading.npy'), shading)

    return dst_image


def detect_spot(spot_image, checker_and_spot_image, log_dir: pathlib.WindowsPath=None, **kwargs):
    iteration = kwargs['dilation_iteration']
    level_check, num_of_dots = False, 0
    c = 1.5
    if 'thresh_gain' in kwargs:
        c = kwargs['thresh_gain']
    if 'level_check' in kwargs:
        level_check = kwargs['level_check']
        num_of_dots = kwargs['num_of_dots']

    # normalize
    print("$$$ Detect Spots - Normalize:")
    scale = 255
    dst_image = (spot_image - spot_image.min()) / (spot_image.max() - spot_image.min()) * scale
    dst_image = dst_image.astype(np.uint8)
    if log_dir is not None:
        np.save(log_dir.joinpath('normalized_image.npy'), dst_image)
    cv2.imwrite("sample_data/svm_intensity/rx_spotDetect_0_Normalize.png", dst_image)

    # image thresholding
    print("$$$ Detect Spots - Threshold:")
    # c = 1.5
    th, _ = cv2.threshold(dst_image, 0, 255, cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    th, dst_image = cv2.threshold(dst_image, th*c, 255, cv2.THRESH_BINARY)
    print('thresh', th)
    if log_dir is not None:
        np.save(log_dir.joinpath('binary_image.npy'), dst_image)
    cv2.imwrite("sample_data/svm_intensity/rx_spotDetect_1_BinaryThreshold.png", dst_image)

    # dilation
    print("$$$ Detect Spots - Dilation:")
    if iteration != 0:
        kernel_size = 3
        kernel = np.ones((kernel_size, kernel_size), np.uint8)
        dst_image = cv2.dilate(dst_image, kernel, iterations=iteration)
        if log_dir is not None:
            np.save(log_dir.joinpath('dilation_image.npy'), dst_image)
    cv2.imwrite("sample_data/svm_intensity/rx_spotDetect_2_Dilation.png", dst_image)

    # labeling
    print("$$$ Detect Spots - Labelling:")
    ret, labels, stats, centroids = cv2.connectedComponentsWithStats(dst_image)
    print('spot max size =', stats[1:, cv2.CC_STAT_AREA].max())
    print('spot min size =', stats[1:, cv2.CC_STAT_AREA].min())
    cv2.imwrite("sample_data/svm_intensity/rx_spotDetect_3_Labelling_{}.png".format(len(centroids)), labels)
    print(f"$$$ -> centroids = {centroids}")
    print(f"$$$ -> stats = {stats}")

    if 570 < len(centroids) < 578:
        with open('sample_data/svm_intensity/rx_spotDetect_labeling_stats.csv', 'w') as f:
            for row in stats:
                f.write(','.join(map(str, row)) + '\n')

    # print(f"$$$ <- detect_spot: len(centroids) = {len(centroids)}")

    indices = np.arange(1, len(centroids))
    # print(f"$$$ <- indices = {indices}")
    # print(f"$$$ <- detect_spot: len(centroids[indices]) = {len(centroids[indices])}")
    if level_check:
        level_sums = []
        for n in range(ret):
            level_sum = checker_and_spot_image[labels == n].sum()
            level_sums.append(level_sum)
        level_sums = np.array(level_sums)
        indices = level_sums.argsort()[::-1]
        indices = indices[1:num_of_dots+1]
    if log_dir is not None:
        np.savez(log_dir.joinpath('labeling'), ret=ret, labels=labels, stats=stats, centroids=centroids, indices=indices)

    # print(f"$$$ -> indices = {indices}")
    print(f"$$$ -> detect_spot: len(centroids) = {len(centroids)}")
    print(f"$$$ -> detect_spot: len(centroids[indices]) = {len(centroids[indices])}")
    return centroids[indices]
