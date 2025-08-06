# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import glob
from find_mp_coordinate import (
    find_mp,
    find_mp_10m,
    bank2index,
    INT_MAX
)
import numpy.lib.recfunctions as rfn
from subroutine.detect_spot_positions import make_diff_image
import pathlib

def sort_by_index_table(svm, mp, lut_bank, lut_index, log_dir: pathlib.WindowsPath = None):
    assert svm.size == lut_bank.size
    assert svm.size == lut_index.size
    assert svm.shape[0] == mp.shape[0] and svm.shape[1] == mp.shape[1]

    spots = np.array([svm['u'], svm['v']]).transpose((1, 2, 0))
    sorted_svm = np.zeros_like(svm).flatten()
    sorted_mp = np.zeros_like(mp).reshape(-1, mp.shape[2])
    for bank_id, bank_spot in enumerate(spots):

        ###############################################################################
        # sort index
        ###############################################################################
        indices = bank2index(bank_spot, bank_id, lut_bank, lut_index, log_dir)

        sorted_svm[indices] = svm[bank_id]
        sorted_mp[indices] = mp[bank_id]

    return sorted_svm, sorted_mp


def argsort_by_index_table(svm, lut_bank, lut_index, log_dir: pathlib.WindowsPath = None):
    assert svm.size == lut_bank.size
    assert svm.size == lut_index.size

    spots = np.array([svm['u'], svm['v']]).transpose((1, 2, 0))
    indices = []
    for bank_id, bank_spot in enumerate(spots):
        ###############################################################################
        # sort index
        ###############################################################################
        tmp = bank2index(bank_spot, bank_id, lut_bank, lut_index, log_dir)
        indices.append(tmp)

    return np.array(indices)


def find_mp_all(bank_images, spots, rx_flags,**mp_convert_conf):
    assert isinstance(bank_images, np.ndarray) and bank_images.ndim == 3

    mp_data = []
    mp_data_10m = []
    for bank_id, (bank_image, bank_spot, rx_flag) in enumerate(zip(bank_images, spots, rx_flags)):

        bank_spot_rx = bank_spot.copy()
        bank_spot_rx[~rx_flag] = np.nan

        ###############################################################################
        # decide MP size
        ###############################################################################
        bank_mp_data = find_mp(bank_image, bank_spot_rx)
        mp_data.append(bank_mp_data)

        bank_mp_data_10m = find_mp_10m(bank_spot_rx, bank_mp_data,**mp_convert_conf)
        mp_data_10m.append(bank_mp_data_10m)

    return np.array(mp_data), np.array(mp_data_10m)

def save_mpxy_result(output_path,svmdata,mpdata,mp_only=True):
    dtype_mp = [('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
    arrays = [svmdata, np.core.records.fromarrays(mpdata.T, dtype=dtype_mp)]
    output_cm = rfn.merge_arrays(arrays, flatten=True, usemask=False)
    if mp_only:
        header = ','.join(output_cm.dtype.names[3:])
        output_mp_only = rfn.structured_to_unstructured(output_cm)[:, 3:]
        np.savetxt(output_path, output_mp_only,
                delimiter=',', fmt='%f,%f,%d,%d,%d,%d,%d', header=header, comments='')
    else:
        header = ','.join(output_cm.dtype.names)
        np.savetxt(output_path, output_cm,
                delimiter=',', fmt='%f,%f,%f,%f,%f,%d,%d,%d,%d,%d', header=header, comments='')

def save_result_image(output_path,image,sorted_svm,sorted_mp_data,rom2dp):
    dtype_mp = [('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
    arrays = [sorted_svm, np.core.records.fromarrays(sorted_mp_data.T, dtype=dtype_mp)]
    output_cm = rfn.merge_arrays(arrays, flatten=True, usemask=False)
    rx_flag = output_cm['flag']
    spot_full = np.array([output_cm['u'], output_cm['v']]).T

    _, ax = plt.subplots(figsize=(8.4, 9.6))
    ax.imshow(image, cmap='gray')
    mp_full_60cm = np.array(
        [output_cm['mp_left'], output_cm['mp_top'], output_cm['mp_height'], output_cm['mp_width']]).T
    for i, (x, y, h, w) in enumerate(zip(*np.squeeze(np.split(mp_full_60cm, 4, 1)))):
        if rx_flag[i]:
            r = patches.Rectangle(xy=(x - 0.5, y - 0.5), width=w, height=h, ec='b', fill=False)
            ax.add_patch(r)
    spot_full_dp = spot_full[rom2dp]
    for i, (x, y) in enumerate(zip(*np.squeeze(np.split(spot_full_dp, 2, 1)))):
        if rx_flag[i]:
            plt.text(x+2, y+0.5, str(i), c='r', size=6)
        else:
            plt.text(x+2, y+0.5, "{}".format(i), c='c', size=6)
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()

def main(
    bank_table_path,
    index_table_path,
    bank_path_pattern,
    txoff_path_pattern,
    svm_all = None,
    diff_image=False,
    rom2dp=None,
    log_dir: pathlib.WindowsPath = None,
    **mp_convert_conf
):
    if log_dir is not None:
        output_dir = log_dir
        output_dir.mkdir(exist_ok=True,parents=True)
        cache_dir = output_dir.joinpath('cache')
        cache_dir.mkdir(exist_ok=True)
    else:
        output_dir = None
        cache_dir = None

    lut_bank = np.loadtxt(bank_table_path, delimiter=',', dtype=np.int32)
    lut_index = np.loadtxt(index_table_path, delimiter=',', dtype=np.int32)

    ###############################################################################
    # read image (Must be read in bank No. order) Tx On
    ###############################################################################
    bank_paths = glob.glob(bank_path_pattern)
    bank_image_all = []
    for bank_path in bank_paths:
        bank_image_all.append(np.loadtxt(bank_path, delimiter=','))
    bank_image_all = np.array(bank_image_all)       # bankNo, height, width

    ###############################################################################
    # read image (Must be read in bank No. order) Tx Off
    ###############################################################################
    tx_off_image = np.loadtxt(txoff_path_pattern, delimiter=',')

    ###############################################################################
    # make diff image
    ###############################################################################
    if diff_image:
        diffs = []
        for bank_image in bank_image_all:
            diff_image = make_diff_image(bank_image, tx_off_image, gain_adjustment_to_diff_images=False, sigma=None, log_dir=cache_dir)
            diffs.append(diff_image)
        bank_image_all = np.array(diffs)

    ###############################################################################
    # read spot center and flag (Must be read in bank No. order)
    ###############################################################################

    svm_all = np.array(svm_all)       # bankNo, height, width

    ###############################################################################
    # find MP
    ###############################################################################
    spots = np.array([svm_all['u'], svm_all['v']]).transpose((1, 2, 0))
    rx_flags = svm_all['flag']
    mp_data_60cm, mp_data = find_mp_all(bank_image_all, spots, rx_flags,**mp_convert_conf)

    ###############################################################################
    # sort
    ###############################################################################
    sorted_svm_60cm, sorted_mp_data_60cm = sort_by_index_table(svm_all, mp_data_60cm, lut_bank, lut_index, cache_dir)
    sorted_svm, sorted_mp_data = sort_by_index_table(svm_all, mp_data, lut_bank, lut_index, cache_dir)

    image = bank_image_all.sum(axis=0)
    if output_dir is not None:
        ###############################################################################
        # output size
        ###############################################################################

        with open(output_dir.joinpath('total_mp_size_60cm.txt'), 'w') as f:
            print('VxH=2x2', np.count_nonzero((mp_data_60cm[:, :, 2] == 2) & (mp_data_60cm[:, :, 3] == 2)), file=f)
            print('VxH=3x2', np.count_nonzero((mp_data_60cm[:, :, 2] == 3) & (mp_data_60cm[:, :, 3] == 2)), file=f)
            print('VxH=2x3', np.count_nonzero((mp_data_60cm[:, :, 2] == 2) & (mp_data_60cm[:, :, 3] == 3)), file=f)
            print('VxH=3x3', np.count_nonzero((mp_data_60cm[:, :, 2] == 3) & (mp_data_60cm[:, :, 3] == 3)), file=f)
            print('out of Rx range', np.count_nonzero(mp_data_60cm[:, :, 2] == INT_MAX), file=f)

        ###############################################################################
        # output csv
        ###############################################################################

        dtype_mp = [('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
        arrays = [sorted_svm_60cm, np.core.records.fromarrays(sorted_mp_data_60cm.T, dtype=dtype_mp)]
        output_60cm = rfn.merge_arrays(arrays, flatten=True, usemask=False)
        header = ','.join(output_60cm.dtype.names)
        np.savetxt(output_dir.joinpath('output_mp_60cm.csv'), output_60cm,
                delimiter=',', fmt='%f,%f,%f,%f,%f,%d,%d,%d,%d,%d', header=header, comments='')
        header = ','.join(output_60cm.dtype.names[3:])
        output_mp_only = rfn.structured_to_unstructured(output_60cm)[:, 3:]
        np.savetxt(output_dir.joinpath('output_mp_only.csv'), output_mp_only,
                delimiter=',', fmt='%f,%f,%d,%d,%d,%d,%d', header=header, comments='')
        arrays = [sorted_svm, np.core.records.fromarrays(sorted_mp_data.T, dtype=dtype_mp)]
        output = rfn.merge_arrays(arrays, flatten=True, usemask=False)
        header = ','.join(output.dtype.names)
        np.savetxt(output_dir.joinpath('output_mp_10m.csv'), output,
                delimiter=',', fmt='%f,%f,%f,%f,%f,%d,%d,%d,%d,%d', header=header, comments='')
        header = ','.join(output.dtype.names[3:])
        output_mp_only_inf = rfn.structured_to_unstructured(output)[:, 3:]
        np.savetxt(output_dir.joinpath('output_mp_only_10m.csv'), output_mp_only_inf,
                delimiter=',', fmt='%f,%f,%d,%d,%d,%d,%d', header=header, comments='')

        ###############################################################################
        # output figure
        ###############################################################################
        
        rx_flag = output['flag']
        spot_full = np.array([output['u'], output['v']]).T
        spot_rx = spot_full[rx_flag]
        mp_full = np.array([output['mp_left'], output['mp_top'], output['mp_height'], output['mp_width']]).T
        _, ax = plt.subplots()
        ax.imshow(image, cmap='gray')
        ax.scatter(spot_full[:, 0], spot_full[:, 1], marker='x', c='c', lw=0.5)
        ax.scatter(spot_rx[:, 0], spot_rx[:, 1], marker='x', c='r', lw=0.5)
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('spot_rx.png'))

        if rom2dp is not None:
            _, ax = plt.subplots(figsize=(8.4, 9.6))
            ax.imshow(image, cmap='gray')
            mp_full_60cm = np.array(
                [output_60cm['mp_left'], output_60cm['mp_top'], output_60cm['mp_height'], output_60cm['mp_width']]).T
            for i, (x, y, h, w) in enumerate(zip(*np.squeeze(np.split(mp_full, 4, 1)))):
                if rx_flag[i]:
                    r = patches.Rectangle(xy=(x - 0.5, y - 0.5), width=w, height=h, ec='b', fill=False)
                    ax.add_patch(r)
            spot_full_dp = spot_full[rom2dp]
            for i, (x, y) in enumerate(zip(*np.squeeze(np.split(spot_full_dp, 2, 1)))):
                if rx_flag[i]:
                    plt.text(x+2, y+0.5, str(i), c='r', size=6)
                else:
                    plt.text(x+2, y+0.5, "{}".format(i), c='c', size=6)
            plt.tight_layout()
            plt.savefig(output_dir.joinpath('MP_size_60cm_dp_label.png'))

        plt.figure(figsize=(8.4, 9.6))
        plt.imshow(image, cmap='gray')
        for i, (x, y) in enumerate(zip(*np.squeeze(np.split(spot_full, 2, 1)))):
            if rx_flag[i]:
                plt.text(x, y, str(i), c='r', size=8)
            else:
                plt.text(x, y, "{}".format(i), c='c', size=8)
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('mp_order1.png'))

        plt.figure()
        plt.plot(spot_full[:, 0], spot_full[:, 1])
        plt.ylim(plt.ylim()[1], plt.ylim()[0])
        plt.tight_layout()
        plt.savefig(output_dir.joinpath('mp_order2.png'))

        (h, w) = image.shape
        margin = 30
        for i, svm in enumerate(svm_all):
            a, b, c = np.load(cache_dir.joinpath('coefficients_{:02d}.npy'.format(i)))
            x, y, flag = svm['u'], svm['v'], svm['flag']
            fit_y = np.arange(-margin, h+margin, 1)
            fit_x = a*(fit_y**2) + b*fit_y + c

            plt.figure()
            plt.title('BANK{:02d}'.format(i))
            plt.scatter(x[flag], y[flag], marker='x', c='r')
            plt.scatter(x[~flag], y[~flag], marker='x', c='b')
            plt.plot(fit_x, fit_y, linestyle="dashed", lw=0.6)
            plt.tight_layout()
            plt.xlim(-margin, w+margin)
            plt.ylim(h+margin, -margin)
            plt.savefig(output_dir.joinpath('boarder_{:02d}.png'.format(i)))
        plt.close('all')
    
    return sorted_svm_60cm, sorted_mp_data_60cm, sorted_svm, sorted_mp_data, image

