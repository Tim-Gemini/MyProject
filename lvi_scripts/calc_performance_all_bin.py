import os
import sys
import csv
import argparse
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from data_parser import *
import numpy as np

TOTAL_DP_NUM = 576
LEAK_BIN_NUM = 8
FRAME_NUM = 30


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuse-id")
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--true-depth")
    parser.add_argument("--out-dir")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.true_depth is not None
    assert args.out_dir is not None
    assert args.fuse_id is not None

    out_path = os.path.join(os.getcwd(), args.out_dir)
    image_path = os.path.join(os.getcwd(), args.raw_data_dir)
    folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]

    X = [x for x in range(24) for _ in range(24)]
    Y = [y % 24 for y in range(576)]

    for folder in folders:
        print('processing {}'.format(folder))
        barcodeSN, mode = folder.split('_', 1)

        peaks_z = []
        peakHeights = []
        input_histograms = np.zeros((FRAME_NUM, TOTAL_DP_NUM, PLOT_BIN_LEN))
        output_histograms = np.zeros((TOTAL_DP_NUM, PLOT_BIN_LEN, FRAME_NUM))
        images = [f for f in os.listdir(os.path.join(image_path, folder)) if f.endswith(".csv")]
        print_once = 1
        frame_cnt = 0
        for image in images:
            full_frame = np.loadtxt(os.path.join(image_path, folder, image), delimiter=',')
            peak_z, peakHeight, histogram = fullframe_process(full_frame, dp_ascending=True)
            peaks_z.append(peak_z)
            peakHeights.append(peakHeight)

            input_histograms[frame_cnt] = histogram
            frame_cnt = frame_cnt + 1
            if print_once == 1:
                print_once = 0

        # calc performance indices
        acc, uni, pre = calc_performance_indices(peaks_z, args.true_depth)
        acc_center = (acc[275] + acc[276] + acc[299] + acc[300]) / 4.0
        acc_corner = (acc[0] + acc[23] + acc[552] + acc[575]) / 4.0
        pre_center = (pre[275] + pre[276] + pre[299] + pre[300]) / 4.0
        pre_corner = (pre[0] + pre[23] + pre[552] + pre[575]) / 4.0
        uni_max = max(abs(x) for x in uni)

        # peakHeight average
        peak_ave = np.nanmean(peakHeights, axis=0)
        peak_center = (peak_ave[275] + peak_ave[276] + peak_ave[299] + peak_ave[300]) / 4

        for frame in range(FRAME_NUM):
            for dp in range(TOTAL_DP_NUM):
                for bin_cnt in range(LEAK_BIN_NUM):
                    output_histograms[dp][bin_cnt][frame] = input_histograms[frame][dp][bin_cnt]

        # for dp in range(TOTAL_DP_NUM):
        #     for bin_cnt in range(LEAK_BIN_NUM):
        #         print(f"MAX dp[{dp}][{bin_cnt}] = {np.max(output_histograms[dp][bin_cnt])}")
        leakages = np.max(output_histograms[:][:])
        print(f"$$$ -> [{folder}] leakages = {leakages}")

        if not os.path.exists(out_path):
            os.makedirs(out_path)

        with open(os.path.join(out_path, 'performance_all_bin_{}.txt'.format(barcodeSN)), "a") as file:
            file.write('[{}]\n'.format(mode))
            file.write('fuse_id={}\n'.format(args.fuse_id))
            file.write('acc_center={:0.3f}\n'.format(acc_center))
            file.write('acc_corner={:0.3f}\n'.format(acc_corner))
            file.write('pre_center={:0.3f}\n'.format(pre_center))
            file.write('pre_corner={:0.3f}\n'.format(pre_corner))
            file.write('uni_max={:0.3f}\n'.format(uni_max))
            file.write('peak_center={:0.3f}\n'.format(peak_center))
            file.write('all_bin_max_leakage={:0.3f}\n'.format(leakages))
            file.write('\n')











    
