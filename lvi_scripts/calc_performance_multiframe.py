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
from multiprocessing import Process, Manager
from calc_lib import extract_valid_frame_numpy_with_ref
from collections import defaultdict

import pandas as pd

import time
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas

np.set_printoptions(threshold=np.inf)

TOTAL_DP_NUM = 576
DIFF_PLOT_RANGE = 200
LARGE_FONT = 10
SMALL_FONT = 8
UPPER_SPEC = 127
LOWER_SPEC = -128
LEAK_SEARCH_RANGE = 8

ROI_LEFT_UP = [75, 76, 99, 100]
ROI_RIGH_UP = [459, 460, 483, 484]
ROI_CENTER = [275, 276, 299, 300]
ROI_LEFT_DN = [91, 92, 115, 116]
ROI_RIGH_DN = [45, 476, 499, 500]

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

def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)

def recreate_if_file_exist(file_path):
    file_path = Path(file_path)
    if file_path.exists():
        file_path.unlink()
    file_path.touch()

def worker(barcode, mode, frame, mode_in_dir_path, mode_out_dir_path, true_depth, q):
    # print(f"Start frame {frame}")
    frame_path = os.path.join(mode_in_dir_path, frame)
    frame_data = np.loadtxt(frame_path, delimiter=',')
    peak_z, peak_height, histogram, ref_peak_height, ref_radial, ref_temp = extract_valid_frame_numpy_with_ref(frame_data)

    frame_peak_z = peak_z.tolist()
    frame_peak_height = peak_height.tolist()
    frame_histogram = histogram.tolist()
    frame_ref_peak_height = ref_peak_height.tolist()
    frame_ref_radial = ref_radial.tolist()
    frame_temp = ref_temp.tolist()
    q.put((mode, frame_peak_z, frame_peak_height, frame_histogram, frame_ref_peak_height, frame_ref_radial, frame_temp))

    # Draw png
    png_out_path = os.path.join(mode_out_dir_path, frame.replace('.csv', '.png'))
    fig = plt.figure()
    ax = fig.add_subplot(111)
    mappable = ax.scatter(X, Y, c=peak_z)
    fig.colorbar(mappable, ax=ax)

    plt.savefig(png_out_path)
    plt.close()

def calc_performance_multiframe_main(raw_data_dir_path, output_dir_path, true_depth, fuse_id):

    # Create output folder for all modes
    output_png_dir_path = os.path.join(output_dir_path, "png")
    recreate_if_folder_exist(output_png_dir_path)

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    barcode, mode = mode_folders[0].split('_', 1)
    # Create performance.txt for all modes
    output_txt_path = os.path.join(output_dir_path, f"performance_{barcode}.txt")
    recreate_if_file_exist(output_txt_path)

    for mode_folder in mode_folders:
        with Manager() as manager:
            q = manager.Queue()
            processes = []
            results = []

            mode_in_dir_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)
            barcode, mode = mode_folder.split('_', 1)

            # Record the start time
            start_time = time.time()
            start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # Create output folder for this mode
            mode_out_dir_path = os.path.join(output_png_dir_path, mode_folder)
            recreate_if_folder_exist(mode_out_dir_path)

            frames = [f for f in os.listdir(mode_in_dir_path) if f.endswith(".csv")]

            for frame in frames:
                # Create process for each input frame
                p = Process(target=worker, args=(barcode, mode, frame, mode_in_dir_path, mode_out_dir_path, true_depth, q))
                p.start()
                processes.append(p)

            for p in processes:
                p.join()

            for _ in processes:
                results.append(q.get())

            mode_z_values = defaultdict(list)
            mode_height_values = defaultdict(list)
            mode_bin_values = defaultdict(list)
            mode_ref_heights_values = defaultdict(list)
            mode_ref_radial_values = defaultdict(list)
            mode_ref_temp_values = defaultdict(list)

            for mode, peaks_z, peaks_height, histograms, ref_peaks_height, ref_radials, temps in results:
                mode_z_values[mode].append(peaks_z)
                mode_height_values[mode].append(peaks_height)
                mode_bin_values[mode].append(histograms)
                mode_ref_heights_values[mode].append(ref_peaks_height)
                mode_ref_radial_values[mode].append(ref_radials)
                mode_ref_temp_values[mode].append(temps)
            for mode, z_frames in mode_z_values.items():
                z_array = np.array(z_frames)  # Shape: (num_frames, 576)
            for mode, h_frames in mode_height_values.items():
                height_array = np.array(h_frames)  # Shape: (num_frames, 576)
            for mode, bin_frames in mode_bin_values.items():
                bin_array = np.array(bin_frames)  # Shape: (num_frames, 576, 26)
            for mode, ref_h_frames in mode_ref_heights_values.items():
                ref_height_array = np.array(ref_h_frames)  # Shape: (num_frames, 12)
            for mode, ref_r_frames in mode_ref_radial_values.items():
                ref_radial_array = np.array(ref_r_frames)  # Shape: (num_frames, 12)
            for mode, temp in mode_ref_temp_values.items():
                ebd_temperature = np.array(temp)                   # Shape: (num_frames, 1)

            # calc performance indices for this mode
            acc, uni, pre  = calc_performance_indices(z_array, true_depth)
            acc_center     = (acc[ROI_CENTER[0]] + acc[ROI_CENTER[1]] + acc[ROI_CENTER[2]] + acc[ROI_CENTER[3]]) / 4.0
            acc_left_up    = (acc[ROI_LEFT_UP[0]] + acc[ROI_LEFT_UP[1]] + acc[ROI_LEFT_UP[2]] + acc[ROI_LEFT_UP[3]]) / 4.0
            acc_right_up   = (acc[ROI_RIGH_UP[0]] + acc[ROI_RIGH_UP[1]] + acc[ROI_RIGH_UP[2]] + acc[ROI_RIGH_UP[3]]) / 4.0
            acc_left_down  = (acc[ROI_LEFT_DN[0]] + acc[ROI_LEFT_DN[1]] + acc[ROI_LEFT_DN[2]] + acc[ROI_LEFT_DN[3]]) / 4.0
            acc_right_down = (acc[ROI_RIGH_DN[0]] + acc[ROI_RIGH_DN[1]] + acc[ROI_RIGH_DN[2]] + acc[ROI_RIGH_DN[3]]) / 4.0
            pre_center     = (pre[ROI_CENTER[0]] + pre[ROI_CENTER[1]] + pre[ROI_CENTER[2]] + pre[ROI_CENTER[3]]) / 4.0
            pre_left_up    = (pre[ROI_LEFT_UP[0]] + pre[ROI_LEFT_UP[1]] + pre[ROI_LEFT_UP[2]] + pre[ROI_LEFT_UP[3]]) / 4.0
            pre_right_up   = (pre[ROI_RIGH_UP[0]] + pre[ROI_RIGH_UP[1]] + pre[ROI_RIGH_UP[2]] + pre[ROI_RIGH_UP[3]]) / 4.0
            pre_left_down  = (pre[ROI_LEFT_DN[0]] + pre[ROI_LEFT_DN[1]] + pre[ROI_LEFT_DN[2]] + pre[ROI_LEFT_DN[3]]) / 4.0
            pre_right_down = (pre[ROI_RIGH_DN[0]] + pre[ROI_RIGH_DN[1]] + pre[ROI_RIGH_DN[2]] + pre[ROI_RIGH_DN[3]]) / 4.0

            uni_max = max(abs(x) for x in uni)
            uni_max_center     = max(uni[ROI_CENTER[0]], uni[ROI_CENTER[1]], uni[ROI_CENTER[2]], uni[ROI_CENTER[3]])
            uni_max_left_up    = max(uni[ROI_LEFT_UP[0]], uni[ROI_LEFT_UP[1]], uni[ROI_LEFT_UP[2]], uni[ROI_LEFT_UP[3]])
            uni_max_right_up   = max(uni[ROI_RIGH_UP[0]], uni[ROI_RIGH_UP[1]], uni[ROI_RIGH_UP[2]], uni[ROI_RIGH_UP[3]])
            uni_max_left_down  = max(uni[ROI_LEFT_DN[0]], uni[ROI_LEFT_DN[1]], uni[ROI_LEFT_DN[2]], uni[ROI_LEFT_DN[3]])
            uni_max_right_down = max(uni[ROI_RIGH_DN[0]], uni[ROI_RIGH_DN[1]], uni[ROI_RIGH_DN[2]], uni[ROI_RIGH_DN[3]])

            # peak_height average
            peak_ave = np.nanmean(height_array, axis=0)
            peak_center     = (peak_ave[ROI_CENTER[0]] + peak_ave[ROI_CENTER[1]] + peak_ave[ROI_CENTER[2]] + peak_ave[ROI_CENTER[3]]) / 4.0
            peak_left_up    = (peak_ave[ROI_LEFT_UP[0]] + peak_ave[ROI_LEFT_UP[1]] + peak_ave[ROI_LEFT_UP[2]] + peak_ave[ROI_LEFT_UP[3]]) / 4.0
            peak_right_up   = (peak_ave[ROI_RIGH_UP[0]] + peak_ave[ROI_RIGH_UP[1]] + peak_ave[ROI_RIGH_UP[2]] + peak_ave[ROI_RIGH_UP[3]]) / 4.0
            peak_left_down  = (peak_ave[ROI_LEFT_DN[0]] + peak_ave[ROI_LEFT_DN[1]] + peak_ave[ROI_LEFT_DN[2]] + peak_ave[ROI_LEFT_DN[3]]) / 4.0
            peak_right_down = (peak_ave[ROI_RIGH_DN[0]] + peak_ave[ROI_RIGH_DN[1]] + peak_ave[ROI_RIGH_DN[2]] + peak_ave[ROI_RIGH_DN[3]]) / 4.0

            # histogram average
            histogram_ave = np.mean(bin_array, axis=0)
            leakages = np.max(histogram_ave[:, :LEAK_SEARCH_RANGE], axis=1)
            leak_max = max(leakages)

            # ref height
            # for i in range(len(ref_height_array)):
            #     print(ref_height_array[i])
            ref_peak_height_min = np.min(ref_height_array)

            # ref radial
            # for i in range(len(ref_radial_array)):
            #     print(ref_radial_array[i])
            ref_peak_radial_min = np.min(ref_radial_array)
            ref_peak_radial_max = np.max(ref_radial_array)

            # temperature
            temp_ave = np.mean(ebd_temperature)


            # Draw 1 histogram plot
            output_plot_path = os.path.join(output_dir_path, f"histogram_{barcode}_{mode}.png")
            plot_line_chart(histogram_ave, output_plot_path, barcode, mode)

            # Write output txt
            output_txt_path = os.path.join(output_dir_path, f"performance_{barcode}.txt")
            with open(output_txt_path, "a") as file:
                file.write('[{}]\n'.format(mode))
                file.write('fuse_id={}\n'.format(fuse_id))
                file.write('acc_center={:0.3f}\n'.format(acc_center))
                file.write('acc_left_up={:0.3f}\n'.format(acc_left_up))
                file.write('acc_right_up={:0.3f}\n'.format(acc_right_up))
                file.write('acc_left_down={:0.3f}\n'.format(acc_left_down))
                file.write('acc_right_down={:0.3f}\n'.format(acc_right_down))
                file.write('pre_center={:0.3f}\n'.format(pre_center))
                file.write('pre_left_up={:0.3f}\n'.format(pre_left_up))
                file.write('pre_right_up={:0.3f}\n'.format(pre_right_up))
                file.write('pre_left_down={:0.3f}\n'.format(pre_left_down))
                file.write('pre_right_down={:0.3f}\n'.format(pre_right_down))
                file.write('uni_max_center={:0.3f}\n'.format(uni_max_center))
                file.write('uni_max_left_up={:0.3f}\n'.format(uni_max_left_up))
                file.write('uni_max_right_up={:0.3f}\n'.format(uni_max_right_up))
                file.write('uni_max_left_down={:0.3f}\n'.format(uni_max_left_down))
                file.write('uni_max_right_down={:0.3f}\n'.format(uni_max_right_down))
                file.write('peak_center={:0.3f}\n'.format(peak_center))
                file.write('peak_left_up={:0.3f}\n'.format(peak_left_up))
                file.write('peak_right_up={:0.3f}\n'.format(peak_right_up))
                file.write('peak_left_down={:0.3f}\n'.format(peak_left_down))
                file.write('peak_right_down={:0.3f}\n'.format(peak_right_down))
                file.write('ref_peak_height_min={:0.3f}\n'.format(ref_peak_height_min))
                file.write('ref_peak_radial_min={:0.3f}\n'.format(ref_peak_radial_min))
                file.write('ref_peak_radial_max={:0.3f}\n'.format(ref_peak_radial_max))
                file.write('leakage={:0.3f}\n'.format(leak_max))
                file.write('temperature={:0.3f}\n'.format(temp_ave))
                file.write('\n')

            # Record the end time
            end_time = time.time()
            end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            duration = end_time - start_time

            # print(f"All frames processed.")
            print(f"{mode} processing time: {duration:.2f} seconds")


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

    calc_performance_multiframe_main(input_path, output_path, input_true_depth, input_fuse_id)

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record






