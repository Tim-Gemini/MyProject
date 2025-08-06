import os
import shutil
import sys
import csv
import argparse
import matplotlib.pyplot as plt
from data_parser import *
import numpy as np
import warnings

# def find_peaks(nums):
#     peaks = []
#     peak_indices = []
#
#     for i in range(1, len(nums) - 1):
#         if nums[i] > nums[i - 1] and nums[i] > nums[i + 1]:
#             peaks.append(nums[i])
#             peak_indices.append(i)
#     si = np.argsort(peaks)
#     if len(peaks) > 1:
#         index1 = peak_indices[si[-1]]
#         index2 = peak_indices[si[-2]]
#         if index1 > index2:
#             return peaks[si[-2]], peaks[si[-1]], index2, index1
#         else:
#             return peaks[si[-1]], peaks[si[-2]], index1, index2
#     else:
#         return peaks[si[-1]], 0, peak_indices[si[-1]], 0


def plot_line_chart(data, output_file, mode_name):
    # 設定圖表大小
    plt.figure(figsize=(10, 6))

    # 迭代每一行，繪製折線圖
    for index, row in enumerate(data):
        x = range(1, PLOT_BIN_LEN + 1)  # Assuming you want x-axis to start from 1
        plt.plot(x, row[:PLOT_BIN_LEN], label=f'Row {index + 1}')

    # 設定圖表標題和標籤
    plt.title(mode_name)
    plt.xlabel('Bin Position')
    plt.ylabel('PDC')

    # 顯示圖例
    # plt.legend()

    # 儲存圖片為PNG檔案
    plt.savefig(output_file)
    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuse-id")
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--true-depth")
    parser.add_argument("--plot-png", action="store_true")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.true_depth is not None
    assert args.fuse_id is not None

    warnings.filterwarnings(action='ignore', message='Mean of empty slice')
    warnings.filterwarnings(action='ignore', message='Degrees of freedom <= 0 for slice')
    warnings.filterwarnings(action='ignore', message='invalid value encountered in true_divide')

    valid_folder_path = os.path.join(os.getcwd(), args.raw_data_dir)
    sn_folders = [f for f in os.listdir(valid_folder_path) if os.path.isdir(os.path.join(valid_folder_path, f))]

    fig = plt.figure()

    for sn_folder in sn_folders:
        sn_folder_path = os.path.join(valid_folder_path, sn_folder)
        output_folder_path = os.path.join(sn_folder_path, "output")

        if os.path.exists(output_folder_path):
            shutil.rmtree(output_folder_path)
            os.makedirs(output_folder_path)
        else:
            os.makedirs(output_folder_path)

        image_folders = [f for f in os.listdir(sn_folder_path) if os.path.isdir(os.path.join(sn_folder_path, f)) and "Image" in f]

        for image_folder in image_folders:
            image_folder_path = os.path.join(sn_folder_path, image_folder)
            mode_folders = [f for f in os.listdir(image_folder_path) if os.path.isdir(os.path.join(image_folder_path, f))]

            X = [x for x in range(24) for _ in range(24)]
            Y = [y % 24 for y in range(576)]

            for folder in mode_folders:
                barcodeSN = folder[:10]
                mode = folder[11:]

                peaks_z = []
                peakHeights = []
                histograms = np.zeros((576, PLOT_BIN_LEN))
                images = [f for f in os.listdir(os.path.join(image_folder_path, folder)) if f.endswith(".csv")]

                for image in images:
                    full_frame = np.loadtxt(os.path.join(image_folder_path, folder, image), delimiter=',')
                    peak_z, peakHeight, histogram = fullframe_process(full_frame, dp_ascending=True)
                    peaks_z.append(peak_z)
                    peakHeights.append(peakHeight)
                    histograms += histogram

                    if args.plot_png:
                        # plot png
                        png_name = image.replace('.csv', '.png')
                        # fig = plt.figure()
                        ax = fig.add_subplot(111)
                        mappable = ax.scatter(X, Y, c=peak_z)
                        fig.colorbar(mappable, ax=ax)

                        png_out_path = os.path.join(output_folder_path, 'png', folder)
                        os.makedirs(png_out_path, exist_ok=True)

                        plt.savefig(os.path.join(png_out_path, png_name))
                        plt.clf()

                # calc performance indices
                # print(peaks_z)
                acc, uni, pre = calc_performance_indices(peaks_z, args.true_depth)
                acc_center = (acc[275] + acc[276] + acc[299] + acc[300]) / 4.0
                acc_corner = (acc[0] + acc[23] + acc[552] + acc[575]) / 4.0
                pre_center = (pre[275] + pre[276] + pre[299] + pre[300]) / 4.0
                pre_corner = (pre[0] + pre[23] + pre[552] + pre[575]) / 4.0
                uni_max = max(abs(x) for x in uni)

                # peakHeight average
                peak_ave = np.nanmean(peakHeights, axis=0)
                peak_center = (peak_ave[275] + peak_ave[276] + peak_ave[299] + peak_ave[300]) / 4

                # histgram average
                histogram_ave = histograms / len(images)
                leakages = np.max(histogram_ave[:, :8], axis=1)

                # plot histogram average
                plot_line_chart(histogram_ave, os.path.join(output_folder_path, 'histogram_{}.png'.format(folder)), folder)

                with open(os.path.join(output_folder_path, 'performance_{}.txt'.format(barcodeSN)), "a") as file:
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

                print('Saved result {}\\{}'.format(sn_folder, folder))

    plt.close()









    
