import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

import numpy as np
from pathlib import Path
import shutil
import os
import csv

sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50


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


def extract_leak_max(fullframe, leak_search_len):
    mp_hist_array = []
    mp_peak_err_array = []
    mp_peak_height_array = []
    mp_order_array = []

    dp_hist_array = np.zeros((TOTAL_DP_NUM, leak_search_len))
    # dp_peak_err_array = np.zeros(TOTAL_DP_NUM)
    # dp_peak_height_array = np.zeros(TOTAL_DP_NUM)

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_hist = little_to_big_four_byte(fullframe[i][4: 4 + leak_search_len * 4], exponent=18, fraction=0, signed=False)
            mp_hist_array.append(mp_hist)

            # mp_peak_err = little_to_big_four_byte(fullframe[i][620:624], exponent=2, fraction=0, signed=False)
            # mp_peak_err_array.append(mp_peak_err[0])
            #
            # mp_peak_height = little_to_big_four_byte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            # mp_peak_height_array.append(mp_peak_height[0])

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(TOTAL_DP_NUM):
        dp_hist_array[mp_order_array[i]] = mp_hist_array[i]
        # dp_peak_err_array[mp_order_array[i]] = mp_peak_err_array[i]
        # dp_peak_height_array[mp_order_array[i]] = mp_peak_height_array[i]

    dp_leak = np.zeros(TOTAL_DP_NUM)

    for i in range(TOTAL_DP_NUM):
        dp_leak[i] = np.mean(dp_hist_array[i])

    return np.max(dp_leak)


def record_leak_max(path, leak_max):
    leak_max_report_path = os.path.join(path, "..", "leak_max_report.csv")
    with open(leak_max_report_path, "a") as leak_max_report:
        leak_max_report.write("{}\n".format(leak_max))
    return leak_max_report_path


def extract_vrld(fullframe):
    for i in range(600):
        if i == 0:
            ebd_vrld_abs = (fullframe[i][200]) * 256 + fullframe[i][202]
            ebd_vrld_delta = (fullframe[i][192]) * 256 + fullframe[i][194]
            if ebd_vrld_delta > ((1 << 16) / 2):
                ebd_vrld_delta = ebd_vrld_delta - (1 << 16)

            return ebd_vrld_abs, ebd_vrld_delta


def record_vrld_delta(path, vrld_delta):
    vrld_delta_report_path = os.path.join(path, "..", "vrld_delta_report.csv")
    with open(vrld_delta_report_path, "a") as vrld_delta_report:
        vrld_delta_report.write("{}\n".format(vrld_delta))
    return vrld_delta_report_path


def record_vrld_abs(path, vrld_abs):
    vrld_abs_report_path = os.path.join(path, "..", "vrld_abs_report.csv")
    with open(vrld_abs_report_path, "a") as vrld_abs_report:
        vrld_abs_report.write("{}\n".format(vrld_abs))
    return vrld_abs_report_path


def plot_vrld(vrld_report_dir_path, mode_folder_name, sn_folder_path):
    abs_path = os.path.join(vrld_report_dir_path, "vrld_abs_report.csv")
    delta_path = os.path.join(vrld_report_dir_path, "vrld_delta_report.csv")
    leak_path = os.path.join(vrld_report_dir_path, "leak_max_report.csv")
    if os.path.exists(abs_path) and os.path.exists(delta_path) and os.path.exists(leak_path):
        fig, axis = plt.subplots(2, 2)
        fig.set_figwidth(15)
        fig.set_figheight(10)

        ax1 = axis[0, 0]
        ax2 = axis[0, 1]
        axis[1, 0].axis('off')
        ax3 = axis[1, 1]

        # VRLD_ABS
        with open(abs_path, newline='') as file:
            abs_read = csv.reader(file, delimiter='\n')
            abs_list = np.array(list(abs_read), dtype=np.float32)
        ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
        ax1.tick_params(which='major', width=1.00, length=5)
        ax1.tick_params(which='minor', width=0.75, length=2.5)

        # y-axis (abs)
        ax1.set_ylim(19000, 23000)
        y_major_tick = 500
        y_minor_tick = 100
        ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
        ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

        # x-axis (frame)
        ax1.set_xlim(0, frame_len)
        if frame_len > 50:
            x_major_tick = int(int(frame_len / 50) * 10)
            x_minor_tick = int(x_major_tick / 10)
        else:
            x_major_tick = 5
            x_minor_tick = 1
        ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
        ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

        ax1.set_ylabel('VRLD_ABS (mV)')
        ax1.set_xlabel('Frame')
        ax1.set_title("VRLD_ABS")

        ax1.plot(range(len(abs_list)), abs_list)
        ax1.grid(axis='y')

        ax1.text(0.05, 0.05, "VRLD_ABS[0] = {}".format(int(abs_list[0])), ha="left", va="center", fontsize=10,
                 bbox={"facecolor": "cyan", "alpha": 0.9, "pad": 2}, transform=ax1.transAxes)

        # VRLD_DELTA
        with open(delta_path, newline='') as file:
            delta_read = csv.reader(file, delimiter='\n')
            delta_list = np.array(list(delta_read), dtype=np.float32)
        ax2.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
        ax2.tick_params(which='major', width=1.00, length=5)
        ax2.tick_params(which='minor', width=0.75, length=2.5)

        # y-axis (delta)
        y_major_tick = 200
        y_minor_tick = 40
        ax2.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
        ax2.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
        ax2.set_ylim(-1000, 1000)
        # x-axis (frame)
        ax2.set_xlim(0, frame_len)
        if frame_len > 50:
            x_major_tick = int(int(frame_len / 50) * 10)
            x_minor_tick = int(x_major_tick / 10)
        else:
            x_major_tick = 5
            x_minor_tick = 1
        ax2.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
        ax2.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

        ax2.set_ylabel('VRLD_DELTA (mV)')
        ax2.set_xlabel('Frame')

        ax2.set_title("VRLD_DELTA")

        ax2.plot(range(len(delta_list)), delta_list)
        ax2.grid(axis='y')
        ax2.axhline(y=0, linewidth=1, linestyle="--", color='g', label='axhline - full height')

        ax2.text(0.05, 0.05, "VRLD_DELTA[0] = {}".format(int(delta_list[0])), ha="left", va="center", fontsize=10,
                 bbox={"facecolor": "yellow", "alpha": 0.9, "pad": 2}, transform=ax2.transAxes)

        # LEAK_MAX
        with open(leak_path, newline='') as file:
            leak_read = csv.reader(file, delimiter='\n')
            leak_list = np.array(list(leak_read), dtype=np.float32)
        ax3.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
        ax3.tick_params(which='major', width=1.00, length=5)
        ax3.tick_params(which='minor', width=0.75, length=2.5)

        # y-axis (leak)
        if np.max(leak_list) > 10:
            y_major_tick = 10
            y_minor_tick = 2
            # ax3.set_ylim(0, np.max(leak_list) * 1.5)
            ax3.set_ylim(0, 80)
        elif 10 >= np.max(leak_list) > 5:
            y_major_tick = 2
            y_minor_tick = 0.2
            ax3.set_ylim(0, 15)
        else:
            y_major_tick = 1
            y_minor_tick = 0.2
            ax3.set_ylim(0, 5)

        ax3.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
        ax3.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

        # x-axis (frame)
        ax3.set_xlim(0, frame_len)
        if frame_len > 50:
            x_major_tick = int(int(frame_len / 50) * 10)
            x_minor_tick = int(x_major_tick / 10)
        else:
            x_major_tick = 5
            x_minor_tick = 1
        ax3.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
        ax3.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

        ax3.set_ylabel('LEAKAGE_MAX ')
        ax3.set_xlabel('Frame')

        ax3.set_title("LEAKAGE")

        ax3.plot(range(len(leak_list)), leak_list)
        ax3.grid(axis='y')
        ax3.axhline(y=0, linewidth=1, linestyle="--", color='g', label='axhline - full height')

        ax3.text(0.05, 0.05, "LEAK_MAX[0] = {}".format(int(leak_list[0])), ha="left", va="center", fontsize=10,
                 bbox={"facecolor": "green", "alpha": 0.9, "pad": 2}, transform=ax3.transAxes)

        out_png_name = "VRLD_{}.png".format(os.path.basename(mode_folder_name))
        out_png_path = os.path.join(vrld_report_dir_path, out_png_name)
        fig.savefig(out_png_path, bbox_inches="tight")
        shutil.copy2(out_png_path, sn_folder_path)

        vrld_folder_png_name = "VRLD_{}_{}.png".format(os.path.basename(mode_folder_name),
                                                       os.path.basename(sn_folder_path))
        vrld_folder_png_path = os.path.join(sn_folder_path, "..", vrld_folder_png_name)
        shutil.copy2(out_png_path, vrld_folder_png_path)
        print("Saved figure {}\n".format(vrld_folder_png_name))
        plt.close('all')


def raw2vrld_main(data_path):

    sn_folders = [f for f in os.listdir(data_path) if os.path.isdir(os.path.join(data_path, f))]
    for sn_folder in sn_folders:
        sn_folder_path = os.path.join(data_path, sn_folder)
        image_folders = [f for f in os.listdir(sn_folder_path)
                         if os.path.isdir(os.path.join(sn_folder_path, f)) and "Image" in f]
        for image_folder in image_folders:
            image_folder_path = os.path.join(sn_folder_path, image_folder)
            mode_folders = [f for f in os.listdir(image_folder_path) if os.path.isdir(os.path.join(image_folder_path, f))]
            for mode_folder in mode_folders:
                mode_folder_path = os.path.join(image_folder_path, mode_folder)
                raw_image_output_path = os.path.join(mode_folder_path, "output")
                if Path(raw_image_output_path).exists():
                    shutil.rmtree(raw_image_output_path)
                Path(raw_image_output_path).mkdir(exist_ok=True)

                images = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
                for image in images:
                    print("Processing {}".format(image))
                    full_frame = np.loadtxt(os.path.join(mode_folder_path, image), delimiter=',')
                    image_dir_path = os.path.join(raw_image_output_path, image.replace(".csv", ""))

                    vrld_abs, vrld_delta = extract_vrld(full_frame)
                    record_vrld_delta(image_dir_path, vrld_delta)
                    record_vrld_abs(image_dir_path, vrld_abs)

                    leak_max = extract_leak_max(full_frame, 8)
                    record_leak_max(image_dir_path, leak_max)

                plot_vrld(raw_image_output_path, mode_folder, sn_folder_path)

    # plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--frame-length")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None

    if args.frame_length is not None:
        frame_len = int(args.frame_length)
    else:
        frame_len = 30

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)

    raw2vrld_main(raw_data_path)








