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
from multiprocessing import Process
from calc_lib import svm_load_result, calc_shift_error, calc_radial, svm_calc_target, extract_frame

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

def plot_line_map(shift_data_array, ds_shift, image_path, image_name):
    fig = Figure()
    FigureCanvas(fig)
    ax1 = fig.subplots(1, 1)

    # Titles
    ax1.set_title("{}".format(image_name), fontsize=LARGE_FONT)
    ax1.set_xlim(0, TOTAL_DP_NUM)
    if image_name[8:12] == "Diff":
        ax1.set_ylabel('Shift Error Difference [ps]')
    else:
        ax1.set_ylabel('Shift Error [ps]')
    ax1.set_xlabel('DP')

    # Ticks
    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5)
    ax1.tick_params(which='minor', width=0.75, length=2.5)

    # x-axis ticks (DP number)
    x_major_tick = 48
    x_minor_tick = 24
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    if image_name[8:12] == "Diff":
        ax1.set_ylim(-DIFF_PLOT_RANGE, DIFF_PLOT_RANGE)

        # # Ticks
        # ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
        # ax1.tick_params(which='major', width=1.00, length=5)
        # ax1.tick_params(which='minor', width=0.75, length=2.5)
        #
        # # x-axis ticks (DP number)
        # x_major_tick = 48
        # x_minor_tick = 24
        # ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
        # ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

        # Y-axis ticks (Shift Error Diff)
        y_major_tick = 50
        y_minor_tick = 10
        ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
        ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

        # [-128, 127] horizontal lines
        y = UPPER_SPEC
        ax1.axhline(y=y, linewidth=1.0, linestyle="-", color='gray', label='127', zorder=0)
        ax1.text(x=TOTAL_DP_NUM - 20, y=y, s=f"{int(y):+}", ha="center", va="bottom", fontsize=SMALL_FONT, color="black")
        y = LOWER_SPEC
        ax1.axhline(y=y, linewidth=1.0, linestyle="-", color='gray',label='-128', zorder=0)
        ax1.text(x=TOTAL_DP_NUM - 20, y=y, s=f"{int(y):+}", ha="center", va="bottom", fontsize=SMALL_FONT, color="black")

        # Result
        x = TOTAL_DP_NUM - 40
        y = DIFF_PLOT_RANGE * (x/TOTAL_DP_NUM)
        if np.max(shift_data_array) < UPPER_SPEC and np.min(shift_data_array) > LOWER_SPEC:
            ax1.text(x=x, y=y, s=f"Result: PASS", ha="right", va="top",
                     fontsize=LARGE_FONT, color="black", bbox={"facecolor": "springgreen", "alpha": 0.9, "pad": 2})
        else:
            ax1.text(x=x, y=y, s=f"Result: FAIL", ha="right", va="top",
                     fontsize=LARGE_FONT, color="black", bbox={"facecolor": "salmon", "alpha": 0.9, "pad": 2})

    # Edge DP vertical line indicator
    for x in range(0, TOTAL_DP_NUM, 24):
        ax1.axvline(x=x, linewidth=0.8, linestyle="--", color='lightgray', label='127', zorder=0)

    # Line Plot Max
    x_min = -1
    x_max = TOTAL_DP_NUM
    y = np.max(shift_data_array)
    ax1.hlines(y=y, xmin=x_min, xmax=x_max, linewidth=1.0, linestyle="--", color='black', zorder=2)
    ax1.text(x=int(TOTAL_DP_NUM/2), y=y, s=f"Max = {int(y)}", ha="center", va="bottom",
             fontsize=LARGE_FONT, color="black", bbox={"facecolor": "turquoise", "alpha": 0.9, "pad": 2})

    # Line Plot Min
    x_min = -1
    x_max = TOTAL_DP_NUM
    y = np.min(shift_data_array)
    ax1.hlines(y=y, xmin=x_min, xmax=x_max, linewidth=1.0, linestyle="--", color='black', zorder=2)
    ax1.text(x=int(TOTAL_DP_NUM/2), y=y, s=f"Min = {int(y)}", ha="center", va="bottom",
             fontsize=LARGE_FONT, color="black", bbox={"facecolor": "aquamarine", "alpha": 0.9, "pad": 2})

    # Print ds_shift
    y = np.max(shift_data_array)
    ax1.text(x=int(TOTAL_DP_NUM * 0.75), y=y, s=f"ds = 0x{ds_shift:02x}", ha="center", va="bottom",
             fontsize=LARGE_FONT, color="black", bbox={"facecolor": "lightgray", "alpha": 0.9, "pad": 2})

    ax1.plot(range(len(shift_data_array)), shift_data_array, linewidth=1.0, zorder=1)

    fig.savefig(image_path, dpi=400)

def read_and_process_frame(shift_err_path, shift_err_result, ds_shift_path, result_mode_output_dir_path):
    print(f"Start csv {shift_err_result}")
    input_csv_path = os.path.join(shift_err_path, shift_err_result)

    # Extract ds_shift_val
    ds_main_ref_ps = 0
    hex_values = []
    with open(ds_shift_path, 'r') as file:
        for line in file:
            if line[:2] == "DS":
                hex_values.append(line[-13:-11])

    bytes_int = [int(h, 16) for h in hex_values]
    ds_main_ref = (bytes_int[0] << 8) | bytes_int[1]
    ds_sub_ele = (bytes_int[2] << 8) | bytes_int[3]
    if ds_main_ref != ds_sub_ele:
        assert ds_main_ref == ds_sub_ele
    # print(f"ds_shift_val = 0x{ds_main_ref:02x}")

    # Extract shift_err
    shift_err_data = np.loadtxt(input_csv_path, delimiter=',')
    shift_err_diff_data = shift_err_data[1:] - shift_err_data[:-1]

    # print(shift_err_data)
    # for i in range(TOTAL_DP_NUM):
    #     print(f"shift_error[{i}] = {shift_err_data[i]}")
    # dp_x, dp_y, dp_z, dp_r, dp_height = extract_frame(frame_data)  # Array of xyz in correct DP order for this frame

    output_result_name = shift_err_result[14:-4]

    output_png_name = "shiftErr_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(shift_err_data, ds_main_ref, output_png_path, output_png_name)

    output_png_name = "shiftErrDiff_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(shift_err_diff_data, ds_main_ref, output_png_path, output_png_name)




def create_plot_process(shift_err_path, shift_err_result, ds_shift_path, result_mode_output_dir_path):
    p = Process(target=read_and_process_frame, args=(shift_err_path, shift_err_result, ds_shift_path, result_mode_output_dir_path))
    p.start()
    return p

def raw2shifterr_main(raw_data_dir_path, output_dir_path, is_batch):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record
    if is_batch != 0:
        sub_folders = [f for f in os.listdir(raw_data_dir_path)]
        # for each SN folder
        for sub_folder in sub_folders:
            sub_folder_path = os.path.join(raw_data_dir_path, sub_folder)

            output_sub_dir_path = os.path.join(output_dir_path, sub_folder)
            if not Path(output_sub_dir_path).exists():
                Path(output_sub_dir_path).mkdir(exist_ok=True, parents=True)

            # Extract DS_Shift_Val
            ds_shift_path = os.path.join(sub_folder_path, "result2json\\input")
            ds_shift_files = [f for f in os.listdir(ds_shift_path)  if f.endswith(".def") and "ds_shift_val" in f]
            ds_shift_paths = []
            for ds_shift_file in ds_shift_files:
                ds_shift_file_path = os.path.join(ds_shift_path, ds_shift_file)
                ds_shift_paths.append(ds_shift_file_path)
            # Extract Shift Err
            shift_err_path = os.path.join(sub_folder_path, "offset\\output\\calib")
            shift_err_results = [f for f in os.listdir(shift_err_path) if f.endswith(".csv") and "shiftErrCoef" in f]

            if len(shift_err_results) == len(ds_shift_files) and shift_err_results:
                # serial_number = shift_err_results[0][14:24]
                # output_dir_path = os.path.join(output_dir_path, serial_number)
                # if not Path(output_dir_path).exists():
                #     Path(output_dir_path).mkdir(exist_ok=True, parents=True)

                processes = []
                for i in range(len(shift_err_results)):
                    p = create_plot_process(shift_err_path, shift_err_results[i], ds_shift_paths[i], output_sub_dir_path)
                    processes.append(p)

                for p in processes:
                    p.join()
    else:
        sub_folder_path = raw_data_dir_path
        output_sub_dir_path = output_dir_path
        if not Path(output_sub_dir_path).exists():
            Path(output_sub_dir_path).mkdir(exist_ok=True, parents=True)

        # Extract DS_Shift_Val
        ds_shift_path = os.path.join(sub_folder_path, "result2json\\input")
        ds_shift_files = [f for f in os.listdir(ds_shift_path) if f.endswith(".def") and "ds_shift_val" in f]
        ds_shift_paths = []
        for ds_shift_file in ds_shift_files:
            ds_shift_file_path = os.path.join(ds_shift_path, ds_shift_file)
            ds_shift_paths.append(ds_shift_file_path)
        # Extract Shift Err
        shift_err_path = os.path.join(sub_folder_path, "offset\\output\\calib")
        shift_err_results = [f for f in os.listdir(shift_err_path) if f.endswith(".csv") and "shiftErrCoef" in f]

        if len(shift_err_results) == len(ds_shift_files) and shift_err_results:
            # serial_number = shift_err_results[0][14:24]
            # output_dir_path = os.path.join(output_dir_path, serial_number)
            # if not Path(output_dir_path).exists():
            #     Path(output_dir_path).mkdir(exist_ok=True, parents=True)

            processes = []
            for i in range(len(shift_err_results)):
                p = create_plot_process(shift_err_path, shift_err_results[i], ds_shift_paths[i], output_sub_dir_path)
                processes.append(p)

            for p in processes:
                p.join()

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--output-dir")
    parser.add_argument("--is-batch")
    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    is_batch_flag = int(args.is_batch)
    raw2shifterr_main(raw_data_path, output_path, is_batch_flag)








