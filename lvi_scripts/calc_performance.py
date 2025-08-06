import os
import sys
import csv
import argparse
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from data_parser import *
import numpy as np

NUM_DP = 576
NUM_LEAKAGE_BIN = 6

bank_order = [0, 12, 1, 13, 4, 16, 5, 17, 8, 20, 9, 21, 2, 14, 3, 15, 6, 18, 7, 19, 10, 22, 11, 23]
raw_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]

import time
from datetime import datetime


def find_peaks(nums):
    peaks = []
    peak_indices = []

    for i in range(1, len(nums) - 1):
        if nums[i] > nums[i - 1] and nums[i] > nums[i + 1]:
            peaks.append(nums[i])
            peak_indices.append(i)
    si = np.argsort(peaks)
    if len(peaks) > 1:
        index1 = peak_indices[si[-1]]
        index2 = peak_indices[si[-2]]
        if index1 > index2:
            return peaks[si[-2]], peaks[si[-1]], index2, index1
        else:
            return peaks[si[-1]], peaks[si[-2]], index1, index2
    else:
        return peaks[si[-1]], 0, peak_indices[si[-1]], 0


def plot_line_chart(data, output_file, mode):
    # 設定圖表大小
    plt.figure(figsize=(10, 6))

    # 迭代每一行，繪製折線圖
    for index, row in enumerate(data):
        x = range(1, PLOT_BIN_LEN + 1)  # Assuming you want x-axis to start from 1
        plt.plot(x, row[:PLOT_BIN_LEN], label=f'Row {index + 1}')

    # 設定圖表標題和標籤
    plt.title(mode)
    plt.xlabel('Bin Position')
    plt.ylabel('PDC')

    # 顯示圖例
    # plt.legend()

    # 儲存圖片為PNG檔案
    plt.savefig(output_file)
    plt.close()



def calc_performance_main(image_path, out_path):

    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record


    folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]

    X = [x for x in range(24) for _ in range(24)]
    Y = [y % 24 for y in range(576)]

    for folder in folders:
        print('processing {}'.format(folder))
        barcodeSN, mode = folder.split('_', 1)

        # Record the start time
        start_time = time.time()
        start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        peaks_z = []
        peakHeights = []
        histograms = np.zeros((576, PLOT_BIN_LEN))
        images = [f for f in os.listdir(os.path.join(image_path, folder)) if f.endswith(".csv")]

        for image in images:
            full_frame = np.loadtxt(os.path.join(image_path, folder, image), delimiter=',')
            peak_z, peak_height, histogram = fullframe_process(full_frame, dp_ascending=True)
            peaks_z.append(peak_z)
            peakHeights.append(peak_height)
            histograms += histogram

            if args.plot_png:
                # plot png
                png_name = image.replace('.csv', '.png')
                fig = plt.figure()
                ax = fig.add_subplot(111)
                mappable = ax.scatter(X, Y, c=peak_z)
                fig.colorbar(mappable, ax=ax)

                png_out_path = os.path.join(out_path, 'Image', folder, 'png')
                os.makedirs(png_out_path, exist_ok=True)

                plt.savefig(os.path.join(out_path, 'Image', folder, 'png', png_name))
                plt.close()

        # calc performance indices
        acc, uni, pre = calc_performance_indices(peaks_z, args.true_depth)
        acc_center = (acc[275] + acc[276] + acc[299] + acc[300]) / 4.0
        acc_corner = (acc[0] + acc[23] + acc[552] + acc[575]) / 4.0
        pre_center = (pre[275] + pre[276] + pre[299] + pre[300]) / 4.0
        pre_corner = (pre[0] + pre[23] + pre[552] + pre[575]) / 4.0
        uni_max = max(abs(x) for x in uni)
        # peak_height average
        peak_ave = np.nanmean(peakHeights, axis=0)
        peak_center = (peak_ave[275] + peak_ave[276] + peak_ave[299] + peak_ave[300]) / 4
        # histgram average
        histogram_ave = histograms / len(images)
        leakages = np.max(histogram_ave[:, :8], axis=1)

        # # -----------------------------------------------------------
        # # print(np.shape(histogram_ave))
        # all_dp_leakage = []
        # all_dp_leakage_max = []
        # for dp in range(0, NUM_DP):
        #     one_dp_leakage = []
        #     for bin_idx in range(0, NUM_LEAKAGE_BIN):
        #         one_dp_leakage.append(int(histogram_ave[dp, bin_idx]))
        #     all_dp_leakage.append(one_dp_leakage)
        #     all_dp_leakage_max.append(np.max(one_dp_leakage))
        #
        # all_ch_leakage = []
        # all_ch_leakage_max = []
        # for bank in range(0, 24):
        #     one_ch_leakage = []
        #     for mp in range(0, 24):
        #         one_ch_leakage.append(all_dp_leakage_max[bank * 24 + mp])
        #     all_ch_leakage_max.append(np.max(one_ch_leakage))
        #
        # # print(all_ch_leakage_max)
        #
        # all_ch_leakage_max_reorder = np.zeros(24, dtype=int)
        # for bank in range(0, 24):
        #     all_ch_leakage_max_reorder[raw_order[bank]] = all_ch_leakage_max[bank]

        # print(all_ch_leakage_max_reorder)
        # header = 'mp_left,mp_top,mp_height,mp_width'
        # np.savetxt(os.path.join(os.getcwd(), 'valid', barcodeSN, '{}_channel_leakage.csv'.format(folder)),
        #            np.column_stack(all_ch_leakage_max_reorder), delimiter=',', comments='', fmt='%d')

        # np.savetxt(os.path.join(os.getcwd(), 'valid', barcodeSN, '{}_channel_leakage.csv'.format(folder)),
        #            np.column_stack([all_ch_leakage_max, all_ch_leakage_max_reorder]), delimiter=',', comments='', fmt='%d')

        # -----------------------------------------------------------

        # plot histogram average
        plot_line_chart(histogram_ave, os.path.join(out_path, 'histogram_{}.png'.format(folder)), folder)

        if not os.path.exists(out_path):
            os.makedirs(out_path)

        with open(os.path.join(out_path, 'performance_{}.txt'.format(barcodeSN)), "a") as file:
            file.write('[{}]\n'.format(mode))
            file.write('fuse_id={}\n'.format(args.fuse_id))
            file.write('acc_center={:0.3f}\n'.format(acc_center))
            file.write('acc_corner={:0.3f}\n'.format(acc_corner))
            file.write('pre_center={:0.3f}\n'.format(pre_center))
            file.write('pre_corner={:0.3f}\n'.format(pre_corner))
            file.write('uni_max={:0.3f}\n'.format(uni_max))
            file.write('peak_center={:0.3f}\n'.format(peak_center))
            file.write('leakage={:0.3f}\n'.format(max(leakages)))
            file.write('\n')


        # Record the end time
        end_time = time.time()
        end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        duration = end_time - start_time

        # print(f"All frames processed.")
        print(f"Mode processing time: {duration:.2f} seconds")

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuse-id")
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--true-depth")
    parser.add_argument("--out-dir")
    parser.add_argument("--plot-png", action="store_true")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.true_depth is not None
    assert args.out_dir is not None
    assert args.fuse_id is not None

    input_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.out_dir)

    calc_performance_main(input_path, output_path)




    
