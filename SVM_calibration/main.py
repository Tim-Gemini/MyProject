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
import cv2
import numpy as np
import pathlib
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use('Agg')

from detect_position_and_direction import detect_position_and_direction
from subroutine.parameter_definition import get_parameters_from_file
from subroutine.lensmodel import Intrinsics
from subroutine.encoder import NumpyEncoder

from detect_position_and_direction import detect_position_and_direction_test

SPOT_POSITION_ERROR_FILE_NAME = 'spot_position_error_on_rx_image.csv'

def save_svm_result(output_path,svm_data,replace_flag):
    dtype = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
    output = np.zeros(svm_data.source.shape[0], dtype=dtype)
    output['X'] = svm_data.source[:, 0]
    output['Y'] = svm_data.source[:, 1]
    output['Z'] = svm_data.source[:, 2]
    output['u'] = svm_data.destination[:, 0]
    output['v'] = svm_data.destination[:, 1]
    output['flag'] = replace_flag
    output = output[np.argsort(output, order=['v', 'u'])]
    header = ','.join(output.dtype.names)
    fmt = '%f,%f,%f,%f,%f,%d'
    np.savetxt(output_path, output, delimiter=',', fmt=fmt, header=header, comments='')

def make_svm_data(svm_data,replace_flag):
    dtype = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
    output = np.zeros(svm_data.source.shape[0], dtype=dtype)
    output['X'] = svm_data.source[:, 0]
    output['Y'] = svm_data.source[:, 1]
    output['Z'] = svm_data.source[:, 2]
    output['u'] = svm_data.destination[:, 0]
    output['v'] = svm_data.destination[:, 1]
    output['flag'] = replace_flag
    output = output[np.argsort(output, order=['v', 'u'])]
    return output

def read_svm_result(file_path):
    dtype_svm = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
    return np.loadtxt(file_path, delimiter=',', dtype=dtype_svm, skiprows=1)

def main(
    hi_res_path,
    hi_res_tx_on_path,
    rx_path,
    rx_tx_on_path,
    config_path,
    id_hi_res,
    id_rx,
    undistortion_hi_res,
    hi_res_rot=0,
    log_dir: pathlib.WindowsPath = None,
):
    if log_dir is not None:
        output_dir = log_dir
        output_dir.mkdir(exist_ok=True,parents=True)
    else:
        output_dir = None
    # read image
    hi_res_checker_image = np.loadtxt(hi_res_path, delimiter=',')
    hi_res_checker_and_spot_image = np.loadtxt(hi_res_tx_on_path, delimiter=',')
    rx_checker_image = np.loadtxt(rx_path, delimiter=',')
    rx_checker_and_spot_image = np.loadtxt(rx_tx_on_path, delimiter=',')

    # read parameter
    parameters_hi_res = get_parameters_from_file(config_path, id_hi_res)
    parameters_rx = get_parameters_from_file(config_path, id_rx)

    # undistort image
    if undistortion_hi_res:
        intrinsic = Intrinsics(**parameters_hi_res['linking']['intrinsic'])
        hi_res_checker_image = \
            cv2.undistort(hi_res_checker_image, intrinsic.camera_mtx(), intrinsic.dist_coef())
        hi_res_checker_and_spot_image = \
            cv2.undistort(hi_res_checker_and_spot_image, intrinsic.camera_mtx(), intrinsic.dist_coef())
        parameters_hi_res['linking']['intrinsic']['k1'] = 0.0
        parameters_hi_res['linking']['intrinsic']['k2'] = 0.0
        parameters_hi_res['linking']['intrinsic']['k3'] = 0.0
        parameters_hi_res['linking']['intrinsic']['p1'] = 0.0
        parameters_hi_res['linking']['intrinsic']['p2'] = 0.0

    hi_res_checker_image = np.rot90(hi_res_checker_image, hi_res_rot)
    hi_res_checker_and_spot_image = np.rot90(hi_res_checker_and_spot_image, hi_res_rot)

    # ---------- Produce SVM10 input Rx and IRCam Image even when SVM fail -----
    if output_dir is not None:
        plt.imsave(output_dir.joinpath('hi_res_checker_image.png'), hi_res_checker_image, cmap='gray')
        plt.imsave(output_dir.joinpath('hi_res_checker_and_spot_image.png'), hi_res_checker_and_spot_image, cmap='gray')
        plt.imsave(output_dir.joinpath('rx_checker_image.png'), rx_checker_image, cmap='gray', vmax=1000)
        plt.imsave(output_dir.joinpath('rx_checker_and_spot_image.png'), rx_checker_and_spot_image, cmap='gray', vmax=1000)

    print("\n\n$$$ Detect Position and Direction - 1st Time to produce debug_img")
    detect_position_and_direction_test(
        hi_res_checker_image,
        hi_res_checker_and_spot_image,
        rx_checker_image,
        rx_checker_and_spot_image,
        parameters_hi_res,
        parameters_rx,
        log_dir = output_dir,
    )

    hi_res_corner = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\image_points.npy'))
    hi_res_world = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\world_points.npy'))
    hi_res_circle = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\circles.npy'))
    hi_res_spot = np.load(output_dir.joinpath(r'cache\HiRes\detect_spot_positions\spot_position.npy'))
    rx_corner = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\image_points.npy'))
    rx_world = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\world_points.npy'))
    rx_circle = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\circles.npy'))
    rx_spot = np.load(output_dir.joinpath(r'cache\Rx\detect_spot_positions\spot_position.npy'))
    rx_diff_image = np.load(output_dir.joinpath(r'cache\Rx\make_differential_image\diff_image.npy'))
    # npz = np.load(output_dir.joinpath(r'cache\replace_destination\replace_destination.npz'))
    rx_corner_after_harris = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\corners.npy'))

    _, ax = plt.subplots()
    # Hi Res Corner
    ax.set_title(f'Hi Res Corner count={int(hi_res_corner.size / 2)}')
    ax.imshow(hi_res_checker_image, cmap='gray')
    ax.scatter(hi_res_corner[:, 0], hi_res_corner[:, 1], fc='none', ec='r')
    origin_idx = np.where((hi_res_world[:, 0] == 0) & (hi_res_world[:, 1] == 0))
    ax.scatter(hi_res_corner[origin_idx, 0], hi_res_corner[origin_idx, 1], c='g')
    ax.scatter(hi_res_circle[:, 0], hi_res_circle[:, 1], marker='+', c='c')
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('hi_res_corner.png'))
    # Hi Res Spot
    _, ax = plt.subplots()
    ax.set_title(f'Hi Res Spot count={int(hi_res_spot.size / 2)}')
    ax.imshow(hi_res_checker_and_spot_image, cmap='gray', vmax=100)
    ax.scatter(hi_res_spot[:, 0], hi_res_spot[:, 1], marker='x', c='r')
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('hi_res_spot.png'))
    # Rx Corner
    _, ax = plt.subplots()
    ax.set_title(f'Rx Corner count={int(rx_corner.size / 2)}')
    ax.imshow(rx_checker_image, cmap='gray')
    ax.scatter(rx_corner[:, 0], rx_corner[:, 1], fc='none', ec='r')
    origin_idx = np.where((rx_world[:, 0] == 0) & (rx_world[:, 1] == 0))
    ax.scatter(rx_corner[origin_idx, 0], rx_corner[origin_idx, 1], c='g')
    ax.scatter(rx_circle[:, 0], rx_circle[:, 1], marker='+', c='c')
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('rx_corner.png'))
    # Rx Spot
    _, ax = plt.subplots()
    ax.set_title(f'Rx Spot count={int(rx_spot.size / 2)}')
    ax.imshow(rx_checker_and_spot_image, cmap='gray', vmax=1000)
    ax.scatter(rx_spot[:, 0], rx_spot[:, 1], marker='x', c='r')
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('rx_spot.png'))
    # # Replace
    # _, ax = plt.subplots()
    # ax.imshow(rx_checker_and_spot_image, cmap='gray', vmax=1000)
    # ax.scatter(old_destination[replace_flag, 0], old_destination[replace_flag, 1])
    # ax.scatter(new_destination[:, 0], new_destination[:, 1])
    # ax.scatter(old_destination[~replace_flag, 0], old_destination[~replace_flag, 1])
    # plt.tight_layout()
    # plt.savefig(output_dir.joinpath('replace.png'))
    # diff image
    _, ax = plt.subplots()
    ax.set_title('Rx diff image')
    ax.imshow(rx_diff_image, cmap='gray', vmax=1000)
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('rx_diff_image.png'))
    plt.close('all')

    # Rx Corner After Harris
    _, ax = plt.subplots()
    ax.set_title(f'Rx Corner after Harris+SubPixRefine count={int(rx_corner_after_harris.shape[0])}')
    ax.imshow(rx_checker_image, cmap='gray')
    ax.scatter(rx_corner_after_harris[:, 0], rx_corner_after_harris[:, 1], fc='none', ec='r')
    # origin_idx = np.where((rx_world[:, 0] == 0) & (rx_world[:, 1] == 0))
    # ax.scatter(rx_corner[origin_idx, 0], rx_corner[origin_idx, 1], c='g')
    # ax.scatter(rx_circle[:, 0], rx_circle[:, 1], marker='+', c='c')
    plt.tight_layout()
    plt.savefig(output_dir.joinpath('rx_corner_after_harris.png'))

    # ---------------------------------------------------------------------

    print("\n\n$$$ Detect Position and Direction - 2nd Time to produce svm_data")
    svm_data, replace_flag, std_error, max_error = detect_position_and_direction(
        hi_res_checker_image,
        hi_res_checker_and_spot_image,
        rx_checker_image,
        rx_checker_and_spot_image,
        parameters_hi_res,
        parameters_rx,
        log_dir = output_dir,
    )

    if output_dir is not None:
        output_path = output_dir.joinpath('output.csv')
        save_svm_result(output_path,svm_data,replace_flag)

        with open(output_dir.joinpath('parameters_hi_res.json'), 'w') as f:
            json.dump(parameters_hi_res, f, indent=4, cls=NumpyEncoder)

        with open(output_dir.joinpath('parameters_rx.json'), 'w') as f:
            json.dump(parameters_rx, f, indent=4, cls=NumpyEncoder)

        with open(output_dir.joinpath(SPOT_POSITION_ERROR_FILE_NAME), 'w') as f:
            f.write(f'{std_error}, {max_error}')

        plt.imsave(output_dir.joinpath('hi_res_checker_image.png'), hi_res_checker_image, cmap='gray')
        plt.imsave(output_dir.joinpath('hi_res_checker_and_spot_image.png'), hi_res_checker_and_spot_image, cmap='gray')
        plt.imsave(output_dir.joinpath('rx_checker_image.png'), rx_checker_image, cmap='gray', vmax=1000)
        plt.imsave(output_dir.joinpath('rx_checker_and_spot_image.png'), rx_checker_and_spot_image, cmap='gray', vmax=1000)

        ip, wp = svm_data.destination, svm_data.source
        _, axs = plt.subplots(1, 2, figsize=(8, 5))
        axs[0].set_title('on rx image (in={}, out={}, ttl={})'.format(
            np.count_nonzero(replace_flag), np.count_nonzero(~replace_flag), replace_flag.size))
        axs[0].imshow(rx_checker_and_spot_image, cmap='gray', vmax=1000)
        axs[0].scatter(ip[replace_flag, 0], ip[replace_flag, 1], marker='x', c='r', lw=1.0)
        axs[0].scatter(ip[~replace_flag, 0], ip[~replace_flag, 1], marker='x', c='b', lw=1.0)
        axs[1].set_title('on_board')
        axs[1].scatter(wp[:, 0], wp[:, 1], marker='x', c='r')
        axs[1].invert_yaxis()
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('output.png'))

        hi_res_corner   = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\image_points.npy'))
        hi_res_world    = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\world_points.npy'))
        hi_res_circle   = np.load(output_dir.joinpath(r'cache\HiRes\detect_corner\circles.npy'))
        hi_res_spot     = np.load(output_dir.joinpath(r'cache\HiRes\detect_spot_positions\spot_position.npy'))
        rx_corner       = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\image_points.npy'))
        rx_world        = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\world_points.npy'))
        rx_circle       = np.load(output_dir.joinpath(r'cache\Rx\detect_corner\circles.npy'))
        rx_spot         = np.load(output_dir.joinpath(r'cache\Rx\detect_spot_positions\spot_position.npy'))
        rx_diff_image   = np.load(output_dir.joinpath(r'cache\Rx\make_differential_image\diff_image.npy'))
        npz             = np.load(output_dir.joinpath(r'cache\replace_destination\replace_destination.npz'))
        new_destination = npz['new_destination'][npz['p_indices']]
        old_destination = npz['old_destination']

        _, ax = plt.subplots()
        # Hi Res Corner
        ax.set_title(f'Hi Res Corner count={int(hi_res_corner.size/2)}')
        ax.imshow(hi_res_checker_image, cmap='gray')
        ax.scatter(hi_res_corner[:, 0], hi_res_corner[:, 1], fc='none', ec='r')
        origin_idx = np.where((hi_res_world[:, 0] == 0) & (hi_res_world[:, 1] == 0))
        ax.scatter(hi_res_corner[origin_idx, 0], hi_res_corner[origin_idx, 1], c='g')
        ax.scatter(hi_res_circle[:, 0], hi_res_circle[:, 1], marker='+', c='c')
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('hi_res_corner.png'))
        # Hi Res Spot
        _, ax = plt.subplots()
        ax.set_title(f'Hi Res Spot count={int(hi_res_spot.size/2)}')
        ax.imshow(hi_res_checker_and_spot_image, cmap='gray', vmax=100)
        ax.scatter(hi_res_spot[:, 0], hi_res_spot[:, 1], marker='x', c='r')
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('hi_res_spot.png'))
        # Rx Corner
        _, ax = plt.subplots()
        ax.set_title(f'Rx Corner count={int(rx_corner.size/2)}')
        ax.imshow(rx_checker_image, cmap='gray')
        ax.scatter(rx_corner[:, 0], rx_corner[:, 1], fc='none', ec='r')
        origin_idx = np.where((rx_world[:, 0] == 0) & (rx_world[:, 1] == 0))
        ax.scatter(rx_corner[origin_idx, 0], rx_corner[origin_idx, 1], c='g')
        ax.scatter(rx_circle[:, 0], rx_circle[:, 1], marker='+', c='c')
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('rx_corner.png'))
        # Rx Spot
        _, ax = plt.subplots()
        ax.set_title(f'Rx Spot count={int(rx_spot.size/2)}')
        ax.imshow(rx_checker_and_spot_image, cmap='gray', vmax=1000)
        ax.scatter(rx_spot[:, 0], rx_spot[:, 1], marker='x', c='r')
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('rx_spot.png'))
        # Replace
        _, ax = plt.subplots()
        ax.imshow(rx_checker_and_spot_image, cmap='gray', vmax=1000)
        ax.scatter(old_destination[replace_flag, 0], old_destination[replace_flag, 1])
        ax.scatter(new_destination[:, 0], new_destination[:, 1])
        ax.scatter(old_destination[~replace_flag, 0], old_destination[~replace_flag, 1])
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('replace.png'))
        # diff image
        _, ax = plt.subplots()
        ax.set_title('Rx diff image')
        ax.imshow(rx_diff_image, cmap='gray', vmax=1000)
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('rx_diff_image.png'))
        plt.close('all')
    
    return svm_data, replace_flag, std_error, max_error
