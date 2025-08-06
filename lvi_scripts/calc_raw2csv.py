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

def read_and_process_frame(mode_folder_path, frame_name, result_mode_output_dir_path, is_draw_png):
    print(f"Start frame {frame_name[-7:-4]}")
    frame_path = os.path.join(mode_folder_path, frame_name)
    frame_data = np.loadtxt(frame_path, delimiter=',')
    dp_x, dp_y, dp_z, dp_r, dp_height = extract_frame(frame_data)  # Array of xyz in correct DP order for this frame

    output_frame_name = frame_name[:-4]

    if is_draw_png:
        # Draw depth map png (as comparison reference for depth csv)
        output_png_name = "depth_{}.png".format(output_frame_name)
        output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
        plot_heatmap_fix_square(dp_z, output_png_path, output_png_name)

    # output_png_name = "radial_{}.png".format(output_frame_name)
    # output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    # plot_heatmap_fix_square(dp_r, output_png_path, output_png_name)
    #
    # output_png_name = "peakHeight_{}.png".format(output_frame_name)
    # output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    # plot_heatmap_fix_square(dp_height, output_png_path, output_png_name)

    # Convert 1D 576x1 depth dp_z array to 24x24 grid
    grid_2d = dp_z.reshape(24, 24, order='F') # order = Fortran-style (column-major) to avoid transposing
                                              # not using default C-style (row-major)
    # Write 24*24 Depth CSV
    output_csv_name = f"{output_frame_name}.csv"
    output_csv_path = os.path.join(result_mode_output_dir_path, output_csv_name)
    np.savetxt(output_csv_path, grid_2d, delimiter=',', fmt='%d')


    print(f"End frame {frame_name[-7:-4]}")

def create_plot_process(mode_folder_path, frame_name, result_mode_output_dir_path, is_draw_png):
    p = Process(target=read_and_process_frame, args=(mode_folder_path, frame_name, result_mode_output_dir_path, is_draw_png))
    p.start()
    return p

def raw2csv_main(raw_data_dir_path, output_dir_path, is_draw_png):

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
            p = create_plot_process(mode_folder_path, frame, result_mode_output_dir_path, is_draw_png)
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
    parser.add_argument("--output-dir")
    parser.add_argument("--draw-png")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    raw2csv_main(raw_data_path, output_path, int(args.draw_png))








