import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from pathlib import Path
import shutil
import os
from matplotlib import collections as mc    # for drawing line segment
from multiprocessing import Process, Queue
from calc_lib import extract_valid_frame

import pandas as pd

import time
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas

TOTAL_DP_NUM = 576
DIFF_PLOT_RANGE = 200
LARGE_FONT = 10
SMALL_FONT = 8
UPPER_SPEC = 127
LOWER_SPEC = -128

X = [x for x in range(24) for _ in range(24)]
Y = [y % 24 for y in range(576)]

def plot_line_chart(data, output_file, barcode, mode):
    plt.figure(figsize=(10, 6))

    for index, row in enumerate(data):
        x = range(1, 26 + 1)  # Assuming you want x-axis to start from 1
        plt.plot(x, row[:26], label=f'Row {index + 1}')

    plt.title(f"{barcode}_{mode}")
    plt.xlabel('Bin Position')
    plt.ylabel('PDC')

    plt.savefig(output_file)
    plt.close()


def calc_performance_indices(z_depth_map, true_depth):
    # average
    ave_depth = np.nanmean(z_depth_map, axis=0)
    # accuracy
    accuracy_all = ave_depth - float(true_depth)
    # uniformity
    ave_center = (ave_depth[275] + ave_depth[276] + ave_depth[299] + ave_depth[300]) / 4
    uniformity_all = ave_depth - ave_center
    # precision
    std = np.nanstd(z_depth_map, axis=0)
    precision_all = 100 * std / ave_depth
    return accuracy_all, uniformity_all, precision_all

def worker(barcode, mode, mode_in_dir_path, mode_out_dir_path, true_depth, q):
    print(f"Start mode {mode}")

    frames = [f for f in os.listdir(mode_in_dir_path) if f.endswith(".csv")]
    peaks_z = []
    peaks_height = []
    histograms = np.zeros((576, 26))

    for frame in frames:
        frame_path = os.path.join(mode_in_dir_path, frame)
        frame_data = np.loadtxt(frame_path, delimiter=',')
        peak_z, peak_height, histogram = extract_valid_frame(frame_data)
        peaks_z.append(peak_z)                     # Correct order
        peaks_height.append(peak_height)           # Correct order
        histograms += histogram                    # Raw order, not yet correct

        # Draw png
        png_out_path = os.path.join(mode_out_dir_path, frame.replace('.csv', '.png'))
        fig = plt.figure()
        ax = fig.add_subplot(111)
        mappable = ax.scatter(X, Y, c=peak_z)
        fig.colorbar(mappable, ax=ax)

        plt.savefig(png_out_path)
        plt.close()

    # calc performance indices for this mode
    acc, uni, pre = calc_performance_indices(peaks_z, true_depth)
    acc_center = (acc[275] + acc[276] + acc[299] + acc[300]) / 4.0
    acc_corner = (acc[0] + acc[23] + acc[552] + acc[575]) / 4.0
    pre_center = (pre[275] + pre[276] + pre[299] + pre[300]) / 4.0
    pre_corner = (pre[0] + pre[23] + pre[552] + pre[575]) / 4.0
    uni_max = max(abs(x) for x in uni)
    # peak_height average
    peak_ave = np.nanmean(peaks_height, axis=0)
    peak_center = (peak_ave[275] + peak_ave[276] + peak_ave[299] + peak_ave[300]) / 4
    # histgram average
    histogram_ave = histograms / len(frames)
    leakages = np.max(histogram_ave[:, :8], axis=1)
    leak_max = max(leakages)

    q.put((mode, acc_center, acc_corner, pre_center, pre_corner, uni_max, peak_center, leak_max))

    output_plot_path = os.path.join(mode_out_dir_path, f"histogram_{barcode}_{mode}.png")
    plot_line_chart(histogram_ave, output_plot_path, barcode, mode)


def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)

def recreate_if_file_exist(file_path):
    file_path = Path(file_path)
    if file_path.exists():
        file_path.unlink()
    file_path.touch()

def calc_performance_new_main(raw_data_dir_path, output_dir_path, true_depth, fuse_id):

    barcode = "Invalid"
    # Create output folder for all modes
    output_png_dir_path = os.path.join(output_dir_path, "png")
    recreate_if_folder_exist(output_png_dir_path)

    # ACTION 1: Create performance.txt & Draw mode histogram
    q = Queue()
    processes = []

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    for mode_folder in mode_folders:
        mode_in_dir_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)
        barcode, mode = mode_folder.split('_', 1)

        # Record the start time
        start_time = time.time()
        start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Create output folder for this mode
        mode_out_dir_path = os.path.join(output_png_dir_path, mode_folder)
        recreate_if_folder_exist(mode_out_dir_path)

        # Create process for each input mode data
        p = Process(target=worker, args=(barcode, mode, mode_in_dir_path, mode_out_dir_path, true_depth, q))
        p.start()
        processes.append(p)

        for p in processes:
            p.join()

        # Record the end time
        end_time = time.time()
        end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        duration = end_time - start_time

        # print(f"All frames processed.")
        print(f"Mode processing time: {duration:.2f} seconds")

    mode_results = [q.get() for _ in range(len(processes))]

    # Place data into data matrix
    df = pd.DataFrame(mode_results, columns=["mode", "acc_center", "acc_corner", "pre_center", "pre_corner", "uni_max", "peak_center", "leak_max"])

    # Write output txt from data matrix
    output_txt_path = os.path.join(output_dir_path, f"performance_{barcode}.txt")
    recreate_if_file_exist(output_txt_path)
    for i in range(len(mode_folders)):
        with open(output_txt_path, "a") as file:
            file.write('[{}]\n'.format(df.loc[i, "mode"]))
            file.write('fuse_id={}\n'.format(fuse_id))
            file.write('acc_center={:0.3f}\n'.format(df.loc[i, "acc_center"]))
            file.write('acc_corner={:0.3f}\n'.format(df.loc[i, "acc_corner"]))
            file.write('pre_center={:0.3f}\n'.format(df.loc[i, "pre_center"]))
            file.write('pre_corner={:0.3f}\n'.format(df.loc[i, "pre_corner"]))
            file.write('uni_max={:0.3f}\n'.format(df.loc[i, "uni_max"]))
            file.write('peak_center={:0.3f}\n'.format(df.loc[i, "peak_center"]))
            file.write('leakage={:0.3f}\n'.format(df.loc[i, "leak_max"]))
            file.write('\n')

    # # ACTION 2: Create performance.txt & Draw mode histogram
    # q = Queue()
    # processes = []


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuse-id")
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--true-depth")
    parser.add_argument("--out-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.fuse_id is not None
    assert args.raw_data_dir is not None
    assert args.true_depth is not None
    assert args.out_dir is not None

    input_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.out_dir)
    input_true_depth = int(args.true_depth)
    input_fuse_id = args.fuse_id

    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record

    calc_performance_new_main(input_path, output_path, input_true_depth, input_fuse_id)

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record






