import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from pathlib import Path
import shutil
import os
from matplotlib import collections as mc
import plotly.graph_objects as go
import matplotlib.patches as patches

sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
sub_bank_order1 = [0, 4, 24, 28, 8, 12, 32, 36, 16, 20, 40, 44, 2, 6, 26, 30, 10, 14, 34, 38, 18, 22, 42, 46]
sub_bank_order2 = [1, 5, 25, 29, 9, 13, 33, 37, 17, 21, 41, 45, 3, 7, 27, 31, 11, 15, 35, 39, 19, 23, 43, 47]
sub_bank_order_dual = [0, 2, 24, 26, 12, 14, 36, 38, 4, 6, 28, 30, 16, 18, 40, 42, 8, 10, 32, 34, 20, 22, 44, 46,
                       1, 3, 25, 27, 13, 15, 37, 39, 5, 7, 29, 31, 17, 19, 41, 43, 9, 11, 33, 35, 21, 23, 45, 47]

TOTAL_DP_NUM = 576
DUAL_DP_NUM = TOTAL_DP_NUM * 2
ROWS_PER_BANK = 100
SPEED_OF_LIGHT = 299792458  # m/s
PLOT_LIMIT = 1000

# for plot fix square
X = [x for x in range(24) for _ in range(24)]
Y = [y % 24 for y in range(576)]


def little_to_big_four_byte(b_data, exponent=19, fraction=2, signed=False):
    result = []
    denominator = 1 << fraction
    if signed:
        mask = (1 << (exponent + fraction + 1)) - 1
    else:
        mask = (1 << (exponent + fraction)) - 1

    for i in range(0, len(b_data), 4):
        if i + 3 < len(b_data):
            big = int(b_data[i]) + (int(b_data[i + 1]) << 8) + (int(b_data[i + 2]) << 16) + (
                    int(b_data[i + 3]) << 24) & mask
            if big > (1 << (exponent + fraction)):
                result.append((big - (1 << (exponent + fraction + 1))) / denominator)
            else:
                result.append(big / denominator)

    return result


def extract_xyzr(fullframe):
    mp_x_array = []
    mp_y_array = []
    mp_z_array = []
    mp_r_array = []
    mp_h_array = []
    mp_order_array = []
    dp_x_array = np.zeros(DUAL_DP_NUM)
    dp_y_array = np.zeros(DUAL_DP_NUM)
    dp_z_array = np.zeros(DUAL_DP_NUM)
    dp_r_array = np.zeros(DUAL_DP_NUM)
    dp_h_array = np.zeros(DUAL_DP_NUM)

    for i in range(1200):
        if i % (ROWS_PER_BANK / 2) >= 2:
            mp_x = little_to_big_four_byte(fullframe[i][604:608], exponent=19, fraction=2, signed=True)
            mp_x_array.append(mp_x[0])
            mp_y = little_to_big_four_byte(fullframe[i][608:612], exponent=19, fraction=2, signed=True)
            mp_y_array.append(mp_y[0])
            mp_z = little_to_big_four_byte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array.append(mp_z[0])
            mp_r = little_to_big_four_byte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)
            mp_r_array.append(mp_r[0])
            mp_h = little_to_big_four_byte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array.append(mp_h[0])

    for dp in range(DUAL_DP_NUM):
        true_sub_bank = sub_bank_order_dual[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(DUAL_DP_NUM):
        dp_x_array[mp_order_array[i]] = mp_x_array[i]
        dp_y_array[mp_order_array[i]] = mp_y_array[i]
        dp_z_array[mp_order_array[i]] = mp_z_array[i]
        dp_r_array[mp_order_array[i]] = mp_r_array[i]
        dp_h_array[mp_order_array[i]] = mp_h_array[i]

    dp_x_array_mode_1, dp_x_array_mode_2 = np.split(dp_x_array, 2)
    dp_y_array_mode_1, dp_y_array_mode_2 = np.split(dp_y_array, 2)
    dp_z_array_mode_1, dp_z_array_mode_2 = np.split(dp_z_array, 2)
    dp_r_array_mode_1, dp_r_array_mode_2 = np.split(dp_r_array, 2)
    dp_h_array_mode_1, dp_h_array_mode_2 = np.split(dp_h_array, 2)

    return (dp_x_array_mode_1, dp_y_array_mode_1, dp_z_array_mode_1, dp_r_array_mode_1, dp_h_array_mode_1,
            dp_x_array_mode_2, dp_y_array_mode_2, dp_z_array_mode_2, dp_r_array_mode_2, dp_h_array_mode_2)


def plot_heatmap(fig, x_arr_1, y_arr_1, z_arr_1, x_arr_2, y_arr_2, z_arr_2, image_path, image_name):
    ax1, ax2 = fig.subplots(1, 2)
    dist = 10

    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)
    ax1.set_ylim(-PLOT_LIMIT, PLOT_LIMIT)
    y_major_tick1 = 200
    y_minor_tick1 = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick1))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick1))
    ax1.set_xlim(-PLOT_LIMIT, PLOT_LIMIT)
    x_major_tick1 = 200
    x_minor_tick1 = 50
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick1))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick1))
    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}_mode1_LOW".format(image_name), fontsize=8)
    for dp in range(TOTAL_DP_NUM):
        # Display Depth (mm)
        ax1.text(x_arr_1[dp], y_arr_1[dp], str(int(z_arr_1[dp])), horizontalalignment='center',
                 verticalalignment='center', fontsize=3, color='red')
        if dp == 0:
            ax1.text(x_arr_1[dp] - dist * 3, y_arr_1[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == 23:
            ax1.text(x_arr_1[dp] - dist * 3, y_arr_1[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 24:
            ax1.text(x_arr_1[dp] + dist * 3, y_arr_1[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 1:
            ax1.text(x_arr_1[dp] + dist * 3, y_arr_1[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
    mappable1 = ax1.scatter(x_arr_1, y_arr_1, c=z_arr_1)
    fig.colorbar(mappable1, ax=ax1)
    ax1.invert_yaxis()

    ax2.set_aspect('equal', adjustable='box')
    ax2.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax2.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax2.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)
    ax2.set_ylim(-PLOT_LIMIT, PLOT_LIMIT)
    y_major_tick2 = 200
    y_minor_tick2 = 50
    ax2.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick2))
    ax2.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick2))
    ax2.set_xlim(-PLOT_LIMIT, PLOT_LIMIT)
    x_major_tick2 = 200
    x_minor_tick2 = 50
    ax2.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick2))
    ax2.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick2))
    ax2.set_ylabel('Y', rotation=0, fontsize=8)
    ax2.set_xlabel('X', fontsize=8)
    ax2.set_title("{}_mode2_HIGH".format(image_name), fontsize=8)
    for dp in range(TOTAL_DP_NUM):
        # Display Depth (mm)
        ax2.text(x_arr_2[dp], y_arr_2[dp], str(int(z_arr_2[dp])), horizontalalignment='center',
                 verticalalignment='center', fontsize=3, color='red')
        if dp == 0:
            ax2.text(x_arr_2[dp] - dist * 3, y_arr_2[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == 23:
            ax2.text(x_arr_2[dp] - dist * 3, y_arr_2[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 24:
            ax2.text(x_arr_2[dp] + dist * 3, y_arr_2[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 1:
            ax2.text(x_arr_2[dp] + dist * 3, y_arr_2[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
    mappable2 = ax2.scatter(x_arr_2, y_arr_2, c=z_arr_2)
    fig.colorbar(mappable2, ax=ax2)
    ax2.invert_yaxis()

    fig.savefig(image_path, dpi=400)
    plt.clf()


def plot_heatmap_fix_square(fig, x_arr_1, y_arr_1, z_arr_1, x_arr_2, y_arr_2, z_arr_2, image_path, image_name):
    ax1, ax2 = fig.subplots(1, 2)
    side = 1

    # ax1.invert_yaxis()
    ax1.xaxis.tick_top()
    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.set_title("{}_mode1_LOW".format(image_name), fontsize=8)
    mappable1 = ax1.scatter(X, Y, c=z_arr_1)
    fig.colorbar(mappable1, ax=ax1)
    for dp in range(TOTAL_DP_NUM):
        # Display Depth (mm)
        loc_x = side * int(dp / 24)
        loc_y = side * (dp % 24)
        if int(z_arr_1[dp]) > 2000:
            ax1.text(loc_x, loc_y, str(int(z_arr_1[dp] / 1000)) + "K", horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')
        else:
            ax1.text(loc_x, loc_y, str(int(z_arr_1[dp])), horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')

    # ax2.invert_yaxis()
    ax2.xaxis.tick_top()
    ax2.set_aspect('equal', adjustable='box')
    ax2.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax2.set_title("{}_mode2_HIGH".format(image_name), fontsize=8)
    mappable2 = ax2.scatter(X, Y, c=z_arr_2)
    fig.colorbar(mappable2, ax=ax2)
    for dp in range(TOTAL_DP_NUM):
        # Display Depth (mm)
        loc_x = side * int(dp / 24)
        loc_y = side * (dp % 24)
        if int(z_arr_2[dp]) > 2000:
            ax2.text(loc_x, loc_y, str(int(z_arr_2[dp] / 1000)) + "K", horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')
        else:
            ax2.text(loc_x, loc_y, str(int(z_arr_2[dp])), horizontalalignment='center',
                     verticalalignment='center', fontsize=2.5, color='white')

    fig.savefig(image_path, dpi=400)
    plt.clf()


def raw2heatdual_main(raw_data_dir_path, output_dir_path, svm_path, mpxy_path, frame_num, calib_target):
    fig = plt.figure(figsize=(12, 5), dpi=400)

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    for mode_folder in mode_folders:
        mode_folder_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)

        result_mode_output_dir_path = os.path.join(output_dir_path, mode_folder)
        if Path(result_mode_output_dir_path).exists():
            shutil.rmtree(result_mode_output_dir_path)
        Path(result_mode_output_dir_path).mkdir(exist_ok=True)

        # xyz_data = np.zeros((3, TOTAL_DP_NUM, frame_num))  # Matrix to hold Ranging Image xyz data
        # frame_cnt = 0
        frames = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
        for frame in frames:
            print(frame)
            full_frame = np.loadtxt(os.path.join(mode_folder_path, frame), delimiter=',')
            dp_x1, dp_y1, dp_z1, dp_r1, dp_h1, dp_x2, dp_y2, dp_z2, dp_r2, dp_h2 = extract_xyzr(full_frame)  # Array of xyz in correct DP order for this frame

            output_png_name = "heat_{}.png".format(frame[:-4])
            output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            plot_heatmap(fig, dp_x1, dp_y1, dp_z1, dp_x2, dp_y2, dp_z2, output_png_path, frame[:-4])

            output_png_name = "depth_{}.png".format(frame[:-4])
            output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            plot_heatmap_fix_square(fig, dp_x1, dp_y1, dp_z1, dp_x2, dp_y2, dp_z2, output_png_path, frame[:-4])

            output_png_name = "pdc_{}.png".format(frame[:-4])
            output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            plot_heatmap_fix_square(fig, dp_x1, dp_y1, dp_h1, dp_x2, dp_y2, dp_h2, output_png_path, frame[:-4])

            # Reserved to check order of plot
            # dp_order = np.arange(TOTAL_DP_NUM)
            # output_png_name = "{}_order.png".format(frame[:-4])
            # output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            # plot_heatmap_fix_square(fig, dp_x1, dp_y1, dp_order, dp_x2, dp_y2, dp_order, output_png_path, frame[:-4])

    plt.close()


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
    raw2heatdual_main(raw_data_path,
                      output_path,
                      os.path.join(os.getcwd(), args.svm_path),
                      os.path.join(os.getcwd(), args.mpxy_path),
                      frame_len,
                      int(args.calib_target))
