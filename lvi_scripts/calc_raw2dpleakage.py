import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
# from data_parser import *
import numpy as np
from pathlib import Path
import shutil
import os
import csv

sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50

campus_mode_name = ["7p5m_1Bur_SH",
                    "7p5m_1Bur_SL",
                    "R20m_1Bur_SH",
                    "R20m_4Bur_SH"]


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


def extract_mp_histogram(fullframe, bin_len):
    mp_hist_array = []
    mp_peak_err_array = []
    mp_peak_height_array = []
    mp_order_array = []

    dp_hist_array = np.zeros((TOTAL_DP_NUM, bin_len))
    dp_peak_err_array = np.zeros(TOTAL_DP_NUM)
    dp_peak_height_array = np.zeros(TOTAL_DP_NUM)

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_hist = little_to_big_four_byte(fullframe[i][4: 4 + bin_len * 4], exponent=18, fraction=0, signed=False)
            mp_hist_array.append(mp_hist)

            mp_peak_err = little_to_big_four_byte(fullframe[i][620:624], exponent=2, fraction=0, signed=False)
            mp_peak_err_array.append(mp_peak_err[0])

            mp_peak_height = little_to_big_four_byte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            mp_peak_height_array.append(mp_peak_height[0])

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(TOTAL_DP_NUM):
        dp_hist_array[mp_order_array[i]] = mp_hist_array[i]
        dp_peak_err_array[mp_order_array[i]] = mp_peak_err_array[i]
        dp_peak_height_array[mp_order_array[i]] = mp_peak_height_array[i]

    return dp_hist_array, dp_peak_err_array, dp_peak_height_array


def raw2dpleakage_process_raw_image(full_frame, bin_len, leak_len):

    histogram, peak_err, peak_height = extract_mp_histogram(full_frame, bin_len)
    # Find maximum of bin0 to leak_len
    dp_leak_max = []
    for dp in range(TOTAL_DP_NUM):
        # print(f"DP{dp}:")
        # print(histogram[dp])
        dp_leak_max.append(np.max(histogram[dp][0:leak_len]))

    # print(dp_leak_max)
    frame_leak_max = np.max(dp_leak_max)
    return frame_leak_max


def plot_one_mode_leak(fig, all_frame_leak, frame_len, raw_image_dir_path, output_folder_path, image_name):

    ax = fig.add_subplot(111)
    ax.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax.tick_params(which='major', width=1.00, length=5)
    ax.tick_params(which='minor', width=0.75, length=2.5)

    # y-axis ticks (Peak PDC)
    leak_max = np.max(all_frame_leak)
    leak_min = np.min(all_frame_leak)
    if leak_max > 100000:
        y_major_tick = 20000
        y_minor_tick = 4000
    elif 100000 >= leak_max > 50000:
        y_major_tick = 10000
        y_minor_tick = 2000
    elif 50000 >= leak_max > 500:
        y_major_tick = int(int(leak_max / 500) * 100)
        y_minor_tick = int(y_major_tick / 5)
    elif 50 > leak_max >= 0:
        y_major_tick = 10
        y_minor_tick = 1
    else:
        y_major_tick = 50
        y_minor_tick = 10

    ax.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
    plt.ylim(0, leak_max * 1.5)

    # x-axis ticks (frame)
    if frame_len > 50:
        x_major_tick = int(int(frame_len / 50) * 10)
        x_minor_tick = int(x_major_tick / 10)
    else:
        x_major_tick = 5
        x_minor_tick = 1
    ax.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))
    plt.xlim(0, frame_len)

    plt.xlabel('Frame')
    plt.ylabel('PDC')

    out_png_title = "{}".format(image_name)
    ax.set_title(out_png_title)

    # plt.bar(range(0, frame_len), all_frame_leak)  # Change to Bar Chart for visuality
    ax.plot(range(0, frame_len), all_frame_leak)  # Change to Line Chart

    # plt.figtext(0.2, 0.8, "Leak Height = {}".format(int(np.max(leak_histogram[i]))), ha="left", va="center",
    #             fontsize=11, bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2})
    plt.figtext(0.6, 0.8, "Max leakage = {}".format(int(leak_max)), ha="left", va="center", fontsize=11,
                bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2})
    plt.figtext(0.6, 0.75, "Min leakage = {}".format(int(leak_min)), ha="left", va="center", fontsize=11,
                bbox={"facecolor": "yellow", "alpha": 0.9, "pad": 2})
    plt.grid(axis='y')
    out_png_name = image_name + ".png"

    plt.savefig(os.path.join(output_folder_path, out_png_name), bbox_inches="tight")
    print(f"Saved figure at {os.path.join(output_folder_path, out_png_name)}")
    plt.clf()


def plot_all_mode_leak(fig, all_mode_leak, frame_len, raw_image_dir_path, output_folder_path, image_name):

    ax = fig.add_subplot(111)
    ax.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax.tick_params(which='major', width=1.00, length=5)
    ax.tick_params(which='minor', width=0.75, length=2.5)

    # y-axis ticks (Peak PDC)
    leak_max = np.max(all_mode_leak)
    leak_min = np.min(all_mode_leak)
    if leak_max > 100000:
        y_major_tick = 20000
        y_minor_tick = 4000
    elif 100000 >= leak_max > 50000:
        y_major_tick = 10000
        y_minor_tick = 2000
    elif 50000 >= leak_max > 500:
        y_major_tick = int(int(leak_max / 500) * 100)
        y_minor_tick = int(y_major_tick / 5)
    elif 50 > leak_max >= 0:
        y_major_tick = 10
        y_minor_tick = 1
    else:
        y_major_tick = 50
        y_minor_tick = 10

    ax.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
    plt.ylim(0, leak_max * 1.5)

    # x-axis ticks (frame)
    if frame_len > 50:
        x_major_tick = int(int(frame_len / 50) * 10)
        x_minor_tick = int(x_major_tick / 10)
    else:
        x_major_tick = 5
        x_minor_tick = 1
    ax.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))
    plt.xlim(0, frame_len)

    plt.xlabel('Frame')
    plt.ylabel('PDC')

    out_png_title = "{}".format(image_name[-10:])
    ax.set_title(out_png_title)

    # plt.bar(range(0, frame_len), all_frame_leak)  # Change to Bar Chart for visuality
    for mode in range(0, len(campus_mode_name)):
        ax.plot(range(0, frame_len), all_mode_leak[mode])  # Change to Line Chart

    ax.legend([campus_mode_name[0], campus_mode_name[1], campus_mode_name[2], campus_mode_name[3]])

    # plt.figtext(0.2, 0.8, "Leak Height = {}".format(int(np.max(leak_histogram[i]))), ha="left", va="center",
    #             fontsize=11, bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2})
    # plt.figtext(0.6, 0.8, "Max leakage = {}".format(int(leak_max)), ha="left", va="center", fontsize=11,
    #             bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2})
    # plt.figtext(0.6, 0.75, "Min leakage = {}".format(int(leak_min)), ha="left", va="center", fontsize=11,
    #             bbox={"facecolor": "yellow", "alpha": 0.9, "pad": 2})
    plt.grid(axis='y')
    out_png_name = image_name + ".png"

    plt.savefig(os.path.join(output_folder_path, out_png_name), bbox_inches="tight")
    print(f"Saved figure at {os.path.join(output_folder_path, out_png_name)}")
    plt.clf()


def raw2dpleakage_main_calib(raw_data_dir_path, output_dir_path, frame_len, bin_len, leak_len):
    fig = plt.figure()

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    for mode_folder in mode_folders:

        raw_image_folder_path = os.path.join(raw_data_dir_path, mode_folder)
        images = [f for f in os.listdir(raw_image_folder_path) if f.endswith(".csv")]
        all_frame_leak = []
        for image in images:
            full_frame = np.loadtxt(os.path.join(raw_image_folder_path, image), delimiter=',')
            print("Processing image {}".format(image))

            frame_leak = raw2dpleakage_process_raw_image(full_frame, bin_len, leak_len)
            all_frame_leak.append(frame_leak)
        plot_one_mode_leak(fig, all_frame_leak, frame_len, raw_data_dir_path, output_dir_path, mode_folder)
    plt.close()


def raw2dpleakage_main_valid(valid_dir_path, output_dir_path, frame_len, bin_len, leak_len):
    fig = plt.figure()

    sn_folders = [f for f in os.listdir(valid_dir_path) if os.path.isdir(os.path.join(valid_dir_path, f))]
    for sn_folder in sn_folders:
        print("Processing SN {}".format(sn_folder))
        all_mode_leak = []
        sn_folder_path = os.path.join(valid_dir_path, sn_folder)
        image_folders = [f for f in os.listdir(sn_folder_path) if os.path.isdir(os.path.join(sn_folder_path, f)) and "Image" in f]
        for image_folder in image_folders:
            image_folder_path = os.path.join(sn_folder_path, image_folder)
            mode_folders = [f for f in os.listdir(image_folder_path) if os.path.isdir(os.path.join(image_folder_path, f))]
            for mode_folder in mode_folders:

                raw_image_folder_path = os.path.join(image_folder_path, mode_folder)
                images = [f for f in os.listdir(raw_image_folder_path) if f.endswith(".csv")]
                one_mode_leak = []
                for image in images:
                    full_frame = np.loadtxt(os.path.join(raw_image_folder_path, image), delimiter=',')
                    # print("Processing image {}".format(image))

                    frame_leak = raw2dpleakage_process_raw_image(full_frame, bin_len, leak_len)
                    one_mode_leak.append(frame_leak)
                plot_one_mode_leak(fig, one_mode_leak, frame_len, valid_dir_path, output_dir_path, mode_folder)
                all_mode_leak.append(one_mode_leak)

        plot_all_mode_leak(fig, all_mode_leak, frame_len, valid_dir_path, output_dir_path, sn_folder)
    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--output-dir")
    parser.add_argument("--frame-length")
    parser.add_argument("--bin-length")
    parser.add_argument("--leak-length")
    parser.add_argument("--mode")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.raw_data_dir is not None
    assert args.output_dir is not None
    assert args.frame_length is not None
    assert args.bin_length is not None
    assert args.leak_length is not None
    assert args.mode is not None

    frame_length = int(args.frame_length)
    bin_length = int(args.bin_length)
    leak_length = int(args.leak_length)

    assert int(args.bin_length) > int(args.leak_length)

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    if args.mode == "calib":
        raw2dpleakage_main_calib(raw_data_path, output_path, frame_length, bin_length, leak_length)
    elif args.mode == "valid":
        raw2dpleakage_main_valid(raw_data_path, output_path, frame_length, bin_length, leak_length)








