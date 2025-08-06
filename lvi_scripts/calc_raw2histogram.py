import argparse

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
# from data_parser import *
import numpy as np
from pathlib import Path
import shutil
import os

from multiprocessing import Process, Manager, Pool
import time
from datetime import datetime
from calc_lib import extract_frame_histogram

from collections import defaultdict

np.set_printoptions(threshold=np.inf)

TOTAL_DP_NUM = 576

def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)

def set_x_ticks(ax, bin_len):
    # x-axis ticks (bin)
    if bin_len > 50:
        x_major_tick = int(int(bin_len / 50) * 10)
        x_minor_tick = int(x_major_tick / 10)
    else:
        x_major_tick = 5
        x_minor_tick = 1
    ax.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

def set_y_ticks(ax, peak_height):
    # y-axis ticks (Peak PDC)
    if peak_height > 100000:
        y_major_tick = 20000
        y_minor_tick = 4000
    elif 100000 >= peak_height > 50000:
        y_major_tick = 10000
        y_minor_tick = 2000
    elif 50000 >= peak_height > 500:
        y_major_tick = int(int(peak_height / 500) * 100)
        y_minor_tick = int(y_major_tick / 5)
    elif 50 > peak_height >= 0:
        y_major_tick = 10
        y_minor_tick = 1
    else:
        y_major_tick = 50
        y_minor_tick = 10
    ax.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

def set_tick_params(ax):
    ax.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax.tick_params(which='major', width=1.00, length=5)
    ax.tick_params(which='minor', width=0.75, length=2.5)

def draw_histogram(bin_array, peak_height, depth, bin_len, i, result_hist_dir_path):
    item = "DP"
    fig = plt.figure()
    print("Processing DP{}".format(i))
    ax = fig.add_subplot(111)

    set_tick_params(ax)
    set_y_ticks(ax, peak_height)
    set_x_ticks(ax, bin_len)

    plt.xlim(-1, bin_len - 1)
    plt.xlabel('Bin Position')
    plt.ylabel('PDC')

    plt.bar(range(0, bin_len), bin_array)

    plt.figtext(0.63, 0.85, "Peak Height = {}".format(int(peak_height)), ha="left", va="center",
            fontsize=11, bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2})
    plt.figtext(0.63, 0.8, "Depth = {}".format(int(depth)), ha="left", va="center",
            fontsize=11, bbox={"facecolor": "yellow", "alpha": 0.9, "pad": 2})

    plt.grid(axis='y')
    out_png_title = f"{item}{i}"
    out_png_name = out_png_title + ".png"
    ax.set_title(out_png_title)

    plt.savefig(os.path.join(result_hist_dir_path, out_png_name), bbox_inches="tight")
    plt.close()

def worker(image_path, result_mode_output_dir_path, barcode, mode, image, bin_len, first_mp, last_mp, q):
    full_frame = np.loadtxt(image_path, delimiter=',')
    frame_num = image[-7:-4]
    depth, peak_err, peak_height, histogram = extract_frame_histogram(full_frame, bin_len)
    frame_depth = depth.tolist()
    frame_peak_err = peak_err.tolist()
    frame_peak_height = peak_height.tolist()
    frame_histogram = histogram.tolist()

    q.put((frame_num, frame_depth, frame_peak_err, frame_peak_height, frame_histogram))

def draw_histogram_wrapper(arguments):
    histogram, peak, depth, bin_len, idx, output_dir = arguments
    draw_histogram(histogram, peak, depth, bin_len, idx, output_dir)

def raw2histogram_main(raw_data_dir_path, output_dir_path, bin_len, first_mp, last_mp):
    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]

    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\nProcesses (All modes) started at {all_mode_start_timestamp}")

    for mode_folder in mode_folders:
        with Manager() as manager:
            q = manager.Queue()
            processes = []
            results = []

            # Record the start time
            start_time = time.time()
            start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\nStart Mode {mode_folder}\nProcesses started at {start_timestamp}")

            result_mode_output_dir_path = Path(output_dir_path) / Path(mode_folder)
            print(f"result_mode_output_dir_path = {result_mode_output_dir_path}")
            recreate_if_folder_exist(result_mode_output_dir_path)

            barcode, mode = mode_folder.split('_', 1)

            raw_image_path = Path(raw_data_dir_path) / Path(mode_folder)
            frames = [f for f in os.listdir(raw_image_path) if f.endswith(".csv")]

            for frame in frames:
                frame_path = Path(raw_image_path) / Path(frame)
                # Create process for each input frame
                p = Process(target=worker, args=(frame_path, result_mode_output_dir_path, barcode, mode, frame, bin_len, first_mp, last_mp, q))
                p.start()
                processes.append(p)

            for p in processes:
                p.join()

            for _ in processes:
                results.append(q.get())

            mode_height_values = defaultdict(list)
            mode_bin_values = defaultdict(list)
            mode_depth_values = defaultdict(list)
            for frame_num, depth, peaks_err, peaks_height, histograms in results:
                mode_depth_values[int(frame_num)].append(depth)
                mode_height_values[int(frame_num)].append(peaks_height)
                mode_bin_values[int(frame_num)].append(histograms)

            all_depth_frames = []
            for depth_frames in mode_depth_values.values():
                all_depth_frames.extend(depth_frames)
            depth_array = np.array(all_depth_frames) # Shape: (num_frames, 576)

            all_height_frames = []
            for h_frames in mode_height_values.values():
                all_height_frames.extend(h_frames)
            height_array = np.array(all_height_frames) # Shape: (num_frames, 576)

            all_bin_frames = []
            for bin_frames in mode_bin_values.values():
                all_bin_frames.extend(bin_frames)
            bin_array = np.array(all_bin_frames)  # Shape: (num_frames, 576, 26)

            histogram_ave = np.mean(bin_array, axis=0)
            peak_ave = np.nanmean(height_array, axis=0)
            depth_ave = np.mean(depth_array, axis=0)

            # for i in range(TOTAL_DP_NUM):
            #     result_hist_dir_path = Path(result_mode_output_dir_path)
            #     draw_histogram(histogram_ave[i], peak_ave[i], depth_ave[i], bin_len, i, result_hist_dir_path)

            draw_args = [
                (histogram_ave[i], peak_ave[i], depth_ave[i], bin_len, i, Path(result_mode_output_dir_path))
                for i in range(TOTAL_DP_NUM)
            ]

            with Pool() as pool:
                pool.map(draw_histogram_wrapper, draw_args)

            # Record the end time
            end_time = time.time()
            end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            duration = end_time - start_time

            print(f"All frames processed.")
            print(f"Processes ended at {end_timestamp}")
            print(f"Total processing time: {duration:.2f} seconds\nEnd Mode {mode_folder}")


    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\nProcesses (All modes) ended at {all_mode_end_timestamp}")
    print(f"Total processing time (All modes): {all_mode_duration:.2f} seconds\n")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--output-dir")
    parser.add_argument("--mode")
    parser.add_argument("--bin-length")
    parser.add_argument("--start-mp")
    parser.add_argument("--end-mp")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.raw_data_dir is not None
    assert args.output_dir is not None
    assert args.mode is not None
    assert args.bin_length is not None

    bin_length = int(args.bin_length)

    if args.mode == "custom":
        assert args.start_mp is not None
        assert args.end_mp is not None
        start_mp = int(args.start_mp)
        end_mp = int(args.end_mp)
        assert 0 <= start_mp <= end_mp < TOTAL_DP_NUM
    else:
        start_mp = 0
        end_mp = 575

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    raw2histogram_main(raw_data_path, output_path, bin_length, start_mp, end_mp)








