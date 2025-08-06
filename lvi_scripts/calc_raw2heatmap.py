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
PLOT_LIMIT = 1000

# for plot fix square
X = [x for x in range(24) for _ in range(24)]
Y = [y % 24 for y in range(576)]

def plot_heatmap(x_arr, y_arr, z_arr, diff, image_path, image_name, frame):
    fig = Figure()
    FigureCanvas(fig)
    ax1 = fig.subplots(1, 1)
    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)

    print(frame)
    print(frame[11:15])

    if frame[11:15] == "7p5m":
        ax1.set_ylim(-PLOT_LIMIT, PLOT_LIMIT)
    elif frame[11:15] == "R20m":
        ax1.set_ylim(-PLOT_LIMIT - 400, PLOT_LIMIT + 400)
    else:
        ax1.set_ylim(-PLOT_LIMIT, PLOT_LIMIT)

    y_major_tick = 200
    y_minor_tick = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

    if frame[11:15] == "7p5m":
        ax1.set_xlim(-PLOT_LIMIT, PLOT_LIMIT)
    elif frame[11:15] == "R20m":
        ax1.set_xlim(-PLOT_LIMIT - 400, PLOT_LIMIT + 400)
    else:
        ax1.set_xlim(-PLOT_LIMIT, PLOT_LIMIT)

    x_major_tick = 200
    x_minor_tick = 50
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    xy_coordinate = np.zeros((2, TOTAL_DP_NUM))
    dist = 10
    for dp in range(TOTAL_DP_NUM):
        xy_coordinate[0][dp] = int(dp/24) * dist
        xy_coordinate[1][dp] = (dp % 24) * dist

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}".format(image_name[:-4]), fontsize=8)

    for dp in range(TOTAL_DP_NUM):

        # Display DP# order
        ax1.text(x_arr[dp], y_arr[dp], "DP{}".format(str(dp)), horizontalalignment='center',
                 verticalalignment='center', fontsize=2, color='red')

        if dp < TOTAL_DP_NUM - 1 and dp % 24 != 23:
            # Display diff (ps) line segment
            line = [[(x_arr[dp], y_arr[dp]), (x_arr[dp+1], y_arr[dp+1])]]
            lc = mc.LineCollection(line, colors='gray', linewidths=0.2, zorder=1)
            ax1.add_collection(lc)
            mid_point_x = (x_arr[dp] + x_arr[dp+1]) / 2
            mid_point_y = (y_arr[dp] + y_arr[dp+1]) / 2
            ax1.text(mid_point_x, mid_point_y, str(diff[dp]), horizontalalignment='center',
                     verticalalignment='center', c='k', fontsize=2, zorder=5)

            # Display highlight diff fail DP
            if not 128 > diff[dp] > -127 or not 128 > diff[dp-1] > -127 and dp % 24 != 0:
                circle = plt.Circle(xy=(x_arr[dp], y_arr[dp]), radius=10, color='k')
                ax1.add_patch(circle)

    mappable = ax1.scatter(x_arr, y_arr, c=z_arr)
    fig.colorbar(mappable, ax=ax1)
    fig.savefig(image_path, bbox_inches="tight", dpi=400)


def plot_heatmap_fix_square(data_array, image_path, image_name):
    fig = Figure()
    FigureCanvas(fig)
    ax1 = fig.subplots(1, 1)
    side = 1

    ax1.xaxis.tick_top()
    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.set_title("{}".format(image_name[:-4]), fontsize=8)
    mappable1 = ax1.scatter(X, Y, c=data_array)
    fig.colorbar(mappable1, ax=ax1)
    for dp in range(TOTAL_DP_NUM):
        # Display Value inside circle
        loc_x = side * int(dp / 24)
        loc_y = side * (dp % 24)
        if int(data_array[dp]) > 9999:
            ax1.text(loc_x, loc_y, str(int(data_array[dp] / 1000)) + "K", horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')
        else:
            ax1.text(loc_x, loc_y, str(int(data_array[dp])), horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')
        # Display DP number on top-right of circle
        text_offset_x = side * 0.42
        text_offset_y = side * 0.32
        ax1.text(loc_x + text_offset_x, loc_y - text_offset_y, "DP" + str(dp), horizontalalignment='center',
                 verticalalignment='center', fontsize=1.5, color='black')

    ax1.invert_yaxis()
    fig.savefig(image_path, dpi=400)

def read_and_process_frame(mode_folder_path, frame_name, remap_svm_xyz, result_mode_output_dir_path):
    print(f"Start frame {frame_name[-7:-4]}")
    frame_path = os.path.join(mode_folder_path, frame_name)
    frame_data = np.loadtxt(frame_path, delimiter=',')
    dp_x, dp_y, dp_z, dp_r, dp_height = extract_frame(frame_data)  # Array of xyz in correct DP order for this frame

    frame_xyz = np.zeros((TOTAL_DP_NUM, 3))
    for dp in range(TOTAL_DP_NUM):
        frame_xyz[dp][0] = dp_x[dp]
        frame_xyz[dp][1] = dp_y[dp]
        frame_xyz[dp][2] = dp_z[dp]

    # Calculate diff of 1 frame
    radial_avg = calc_radial(frame_xyz)
    shift_error = calc_shift_error(remap_svm_xyz, radial_avg)
    shift_error_int = np.array(shift_error, np.int16)
    diff = shift_error_int[1:] - shift_error_int[:-1]
    diff = np.insert(diff, 575, 0)

    output_frame_name = frame_name[:-4]

    output_png_name = "depth_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap_fix_square(dp_z, output_png_path, output_png_name)

    output_png_name = "radial_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap_fix_square(dp_r, output_png_path, output_png_name)

    output_png_name = "peakHeight_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap_fix_square(dp_height, output_png_path, output_png_name)

    output_png_name = "shiftError_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap_fix_square(shift_error_int, output_png_path, output_png_name)

    output_png_name = "shiftErrorDiff_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap_fix_square(diff, output_png_path, output_png_name)

    output_png_name = "depth_xy_{}.png".format(output_frame_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_heatmap(dp_x, dp_y, dp_z, diff, output_png_path, output_png_name, frame_name)

    print(f"End frame {frame_name[-7:-4]}")

def create_plot_process(mode_folder_path, frame_name, remap_svm_xyz, result_mode_output_dir_path):
    p = Process(target=read_and_process_frame, args=(mode_folder_path, frame_name, remap_svm_xyz, result_mode_output_dir_path))
    p.start()
    return p

def raw2heatmap_main(raw_data_dir_path, output_dir_path, svm_path, mpxy_path, frame_num, calib_target):
    # fig = plt.figure()
    svm_data = svm_load_result(svm_path)
    svm_xyz = svm_calc_target(svm_data, calib_target)

    remap_svm_xyz = np.zeros((TOTAL_DP_NUM, 3))
    new_dp_list = []
    for dp in range(TOTAL_DP_NUM):
        if int(dp/24) % 4 == 2:
            new_dp = 24 * (int(dp/24) - 1) + (dp % 24)
        elif int(dp/24) % 4 == 1:
            new_dp = 24 * (int(dp/24) + 1) + (dp % 24)
        else:
            new_dp = dp
        new_dp_list.append(new_dp)
    for dp in range(TOTAL_DP_NUM):
        remap_svm_xyz[new_dp_list[dp]] = svm_xyz[dp]

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]

    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\nProcesses (All modes) started at {all_mode_start_timestamp}")

    for mode_folder in mode_folders:
        mode_folder_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)

        result_mode_output_dir_path = os.path.join(output_dir_path, mode_folder)
        if Path(result_mode_output_dir_path).exists():
            shutil.rmtree(result_mode_output_dir_path)
        Path(result_mode_output_dir_path).mkdir(exist_ok=True)

        frames = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
        processes = []

        # Record the start time
        start_time = time.time()
        start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"\nStart Mode {mode_folder}\nProcesses started at {start_timestamp}")

        for frame in frames:
            p = create_plot_process(mode_folder_path, frame, remap_svm_xyz, result_mode_output_dir_path)
            processes.append(p)

        for p in processes:
            p.join()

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
    parser.add_argument("--svm-path")
    parser.add_argument("--mpxy-path")
    parser.add_argument("--output-dir")
    parser.add_argument("--frame-length")
    parser.add_argument("--calib-target")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.calib_target is not None

    if args.frame_length is not None:
        frame_len = int(args.frame_length)
    else:
        frame_len = 30

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    raw2heatmap_main(raw_data_path,
                     output_path,
                     os.path.join(os.getcwd(), args.svm_path),
                     os.path.join(os.getcwd(), args.mpxy_path),
                     frame_len,
                     int(args.calib_target))








