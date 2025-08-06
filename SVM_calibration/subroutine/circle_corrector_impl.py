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

from PIL import Image

def find_circle_indices(stats, sizes, centroids, im_size):
    # area in specified size range
    area_min, area_max = sizes
    area_array = stats[:, cv2.CC_STAT_AREA]
    indices = np.where((area_min <= area_array) & (area_array <= area_max))[0]
    print("$$$ -> labels (that within range {}) = {}".format(sizes, indices))
    # nearest 3 points to image center
    if indices.size != 0:
        cx, cy = im_size[1]/2, im_size[0]/2
        print("$$$ <- cx = im_size[1]/2 = {} | cx = im_size[0]/2 = {}".format(cx, cy))
        dist = np.linalg.norm(centroids[indices] - [cx, cy], axis=1)
        # print("$$$ -> np.linalg.norm(centroids[indices] - [cx, cy]) =\n{}".format(dist))
        indices2 = dist.argsort()[0:3]
        indices = indices[indices2]

    print("$$$ -> Final selected indices as circles = {}\n".format(indices))
    return indices


def find_circle_area_from_label(shape, label, indices):
    mask = np.full(shape, False, dtype=bool)
    for idx in indices:
        mask[label == idx] = True
    return mask


def find_circle_area_from_stats(shape, stats):
    mask = np.full(shape, False, dtype=bool)
    for stat in stats:
        x, y, w, h = stat[cv2.CC_STAT_LEFT], stat[cv2.CC_STAT_TOP], stat[cv2.CC_STAT_WIDTH], stat[cv2.CC_STAT_HEIGHT]
        mask[y:y+h, x:x+w] = True
    return mask


def fill_circle(src, circle_area, value):
    # fill circle area
    print("\n$$$ Fill Circles:")
    print("$$$ <- fill value = {}".format(value))
    cv2.imwrite("sample_data/svm_intensity/rx_circleFill_0_before_fillCircle.png", src)
    dst = src.copy()
    dst[circle_area] = value
    cv2.imwrite("sample_data/svm_intensity/rx_circleFill_1_after_fillCircle.png", dst)

    return dst


def detect_circles(src, thresh, sizes):
    # image thresholding
    print("\n$$$ Detect Circles - Binary:")
    print("$$$ <- thresh = {}".format(thresh))
    cv2.imwrite("sample_data/svm_intensity/rx_circleDetect_0_before_binaryThreshold.png", src)
    _, src_bin = cv2.threshold(src, thresh, 255, cv2.THRESH_BINARY)
    cv2.imwrite("sample_data/svm_intensity/rx_circleDetect_1_after_binaryThreshold.png", src_bin)
    print("$$$ -> Save threshold image to sample_data/svm_intensity/rx_circleDetect_1_after_binaryThreshold.png")

    # labeling
    print("$$$ Detect Circles - Labelling:")
    ret, labels, stats, centroids = cv2.connectedComponentsWithStats(src_bin)
    print("$$$ -> labels.shape = {}".format(labels.shape))
    print("$$$ -> stats.shape = {}".format(stats.shape))
    print("$$$ -> centroids.shape = {}".format(centroids.shape))
    cv2.imwrite("sample_data/svm_intensity/rx_circleDetect_2_after_labelling.png", labels)

    # Save label image
    labels_norm = cv2.normalize(labels, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_32F)
    cv2.imwrite("sample_data/svm_intensity/rx_circleDetect_3_after_normalization.png", labels_norm)
    print("$$$ -> Save norm image to sample_data/svm_intensity/rx_circleDetect_3_after_normalization")
    area_list = stats[:, cv2.CC_STAT_AREA]
    # print("$$$ -> list of found labels:")
    # for label in range(stats.shape[0]):
    #     print("index {}: area = {} | centroid = {}".format(label, area_list[label], centroids[label]))

    # find circle indices
    print("$$$ Detect Circles - Find labels within size range:")
    print("$$$ <- sizes = {}".format(sizes))
    indices = find_circle_indices(stats, sizes, centroids, src.shape)

    # find circle area
    circle_area = find_circle_area_from_label(src.shape, labels, indices)

    print(f'detect_circles thresh={thresh} sizes={sizes}')
    return circle_area, centroids[indices]


def correct_circle(src, fill_value, thresh, sizes):
    # detect circles
    circle_area, centroids = detect_circles(src, thresh, sizes)

    # fill circle
    dst = fill_circle(src, circle_area, fill_value)

    # return dst, centroids[indices]
    return dst, centroids


def detect_hough_circle(src, dp, min_dist, param1, param2, min_radius, max_radius):
    circles = cv2.HoughCircles(src, cv2.HOUGH_GRADIENT, dp, min_dist,
                               param1=param1, param2=param2, minRadius=min_radius, maxRadius=max_radius)
    print("$$$ - circles = \n", circles)
    return np.squeeze(circles) if circles is not None else circles


def detect_and_fill_circles_hough(
        src, fill_value, dp, min_dist, param1, param2, min_radius, max_radius, dilation_iteration
):
    # print("$$$ Detect and Fill Circles Hough - Detect circles")
    # print("$$$ <- min_dist = ", min_dist)
    # print("$$$ <- min_radius = ", min_radius)
    # print("$$$ <- max_radius = ", max_radius)
    # detect circles
    circles = detect_hough_circle(src, dp, min_dist, param1, param2, min_radius, max_radius)
    print("$$$ -> circles.shape = ", circles.shape)
    # mask circle area
    if circles is not None:
        # nearest 3 points to image center
        cx, cy = src.shape[1] / 2, src.shape[0] / 2
        dist = np.linalg.norm(circles[:, 0:2] - [cx, cy], axis=1)
        indices = dist.argsort()[0:3]
        circles = circles[indices]

        mask = np.zeros_like(src, dtype=np.uint8)
        for x, y, radius in circles:
            cv2.circle(mask, (round(x), round(y)), round(radius), 1, thickness=-1)
        kernel = np.ones((3, 3), np.uint8)
        circle_area = cv2.dilate(mask, kernel, iterations=dilation_iteration).astype(bool)
    else:
        circle_area = np.empty(0, np.bool)

    # fill circle
    # print("$$$ Detect and Fill Circles Hough - Fill circles")
    # print("$$$ <- fill_value = ", fill_value)
    dst = fill_circle(src, circle_area, fill_value)

    # get centroids
    if circles is not None:
        centroids = circles[:, 0:2]
    else:
        centroids = np.empty(0)

    return dst, centroids


def do_not_correct_circle(img):
    return img, np.empty(0)
