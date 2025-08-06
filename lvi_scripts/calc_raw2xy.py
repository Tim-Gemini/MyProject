import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
# from data_parser import *
import numpy as np
from pathlib import Path
import shutil
import os
import csv
from matplotlib import collections as mc


sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50
CALIB_TARGET_DISTANCE = 1000    # mm
SPEED_OF_LIGHT = 299792458      # m/s


def little_to_big_four_byte(b_data, exponent=19, fraction=2, signed=False):
    result = []
    denominator = 1 << fraction
    if signed:
        mask = (1 << (exponent + fraction + 1)) - 1
    else:
        mask = (1 << (exponent + fraction)) - 1

    for i in range(0, len(b_data), 4):
        if i + 3 < len(b_data):
            big = int(b_data[i]) + (int(b_data[i + 1]) << 8) + (int(b_data[i + 2]) << 16) + (int(b_data[i + 3]) << 24) & mask
            if big > (1 << (exponent + fraction)):
                result.append((big - (1 << (exponent + fraction + 1))) / denominator)
            else:
                result.append(big / denominator)

    return result


def plot_xy(fig, dp_x, dp_y, diff, out_image_path, image_name):

    ax1 = fig.subplots(1, 1)

    ax1.set_aspect('equal', adjustable='box')

    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)

    ax1.set_ylim(-1000, 1000)
    y_major_tick = 200
    y_minor_tick = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

    ax1.set_xlim(-1000, 1000)
    x_major_tick = 200
    x_minor_tick = 50
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("XY_{}".format(image_name), fontsize=8)

    ax1.scatter(dp_x, dp_y, marker='o', c='cyan', edgecolor='gray', lw=0.1, zorder=2)

    for i in range(TOTAL_DP_NUM):
        ax1.text(dp_x[i], dp_y[i], str(i), horizontalalignment='center',
                 verticalalignment='center', fontsize=3, zorder=3)
        if i < TOTAL_DP_NUM - 1 and i % 24 != 23:
            line = [[(dp_x[i], dp_y[i]), (dp_x[i+1], dp_y[i+1])]]
            lc = mc.LineCollection(line, colors='gray', linewidths=0.2, zorder=1)
            ax1.add_collection(lc)

            mid_point_x = (dp_x[i] + dp_x[i+1]) / 2
            mid_point_y = (dp_y[i] + dp_y[i+1]) / 2
            ax1.text(mid_point_x, mid_point_y, str(diff[i]), horizontalalignment='center',
                     verticalalignment='center', c='k', fontsize=2, zorder=5)

    fig.savefig(out_image_path, bbox_inches="tight", dpi=400)
    print("Saved figured at {}".format(out_image_path))

    plt.clf()


def extract_xyr(fullframe):
    mp_x_array = []
    mp_y_array = []
    mp_r_array = []
    mp_order_array = []
    dp_x_array = np.zeros(TOTAL_DP_NUM)
    dp_y_array = np.zeros(TOTAL_DP_NUM)
    dp_r_array = np.zeros(TOTAL_DP_NUM)

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_x = little_to_big_four_byte(fullframe[i][604:608], exponent=19, fraction=2, signed=True)
            mp_x_array.append(mp_x[0])
            mp_y = little_to_big_four_byte(fullframe[i][608:612], exponent=19, fraction=2, signed=True)
            mp_y_array.append(mp_y[0])
            mp_r = little_to_big_four_byte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)
            mp_r_array.append(mp_r[0])

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(TOTAL_DP_NUM):

        dp_x_array[mp_order_array[i]] = mp_x_array[i]
        dp_y_array[mp_order_array[i]] = mp_y_array[i]
        dp_r_array[mp_order_array[i]] = mp_r_array[i]

    return dp_x_array, dp_y_array, dp_r_array


def svm_load_result(path):
    svm = np.loadtxt(path, delimiter=',', skiprows=1)
    return svm


def svm_calc_target(svm):
    x_r = svm[:, 0]
    y_r = svm[:, 1]
    z_r = np.sqrt((1 - (x_r * x_r + y_r * y_r)))
    radial = CALIB_TARGET_DISTANCE / z_r
    size = x_r.shape[0]
    target_svm_data = np.zeros([size, 3])
    target_svm_data[:, 0] = x_r * radial
    target_svm_data[:, 1] = y_r * radial
    target_svm_data[:, 2] = z_r * radial

    return target_svm_data


def calc_shift_error(svm_xyz, mp_radial):

    r = np.linalg.norm(svm_xyz, axis=1)
    offset = mp_radial - r

    shift_error = (offset / SPEED_OF_LIGHT) * 10**(12-3)    # mm -> psec
    shift_error = shift_error * 2

    return shift_error


def raw2xy_main(data_path, svm_path):
    fig = plt.figure()

    svm_data = svm_load_result(svm_path)
    svm_xyz = svm_calc_target(svm_data)

    folders = [f for f in os.listdir(data_path) if os.path.isdir(os.path.join(data_path, f))]
    for folder in folders:
        raw_image_path = os.path.join(os.getcwd(), data_path, folder)
        raw_image_output_path = os.path.join(raw_image_path, "output")
        if Path(raw_image_output_path).exists():
            shutil.rmtree(raw_image_output_path)
        Path(raw_image_output_path).mkdir(exist_ok=True)

        images = [f for f in os.listdir(raw_image_path) if f.endswith(".csv")]
        for image in images:
            full_frame = np.loadtxt(os.path.join(raw_image_path, image), delimiter=',')
            out_image_png_path = os.path.join(raw_image_output_path, image.replace(".csv", ".png"))
            dp_x, dp_y, dp_radial = extract_xyr(full_frame)

            shift_error = calc_shift_error(svm_xyz, dp_radial)
            shift_error_int = np.array(shift_error, np.int16)
            diff = shift_error_int[1:] - shift_error_int[:-1]

            plot_xy(fig, dp_x, dp_y, diff, out_image_png_path, image.replace(".csv", ".png"))

    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--output-dir")
    parser.add_argument("--svm-path")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.output_dir is not None

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    raw2xy_main(raw_data_path, os.path.join(os.getcwd(), args.svm_path))








