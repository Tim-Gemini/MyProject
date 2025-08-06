import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from pathlib import Path
import os
import shutil

ROWS_PER_BANK = 50


channels = ["LD1", "LD2", "LD3", "LD4",
            "LD5", "LD6", "LD7", "LD8",
            "LD9", "LD10", "LD11", "LD12"]


def extract_pd(fullframe):
    for i in range(600):
        if i % ROWS_PER_BANK == 0:
            pd_check_1 = fullframe[i][454]
            pd_check_2 = fullframe[i][456]

            return pd_check_1, pd_check_2


def plot_pdchk(sn_folder_name, path, pdck1_array, pdck2_array, data_path):
    fig, (ax1, ax2) = plt.subplots(1, 2)
    fig.set_figwidth(15)

    fig.suptitle("{}".format(sn_folder_name))

    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5)
    ax1.tick_params(which='minor', width=0.75, length=2.5)
    # y-axis ticks
    y_major_tick = 10
    y_minor_tick = 2
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
    ax1.grid(axis='y')
    # x-axis ticks
    ax1.set_xticks(np.arange(len(channels)))
    ax1.set_xticklabels(channels)
    plt.setp(ax1.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")
    # labels, title
    ax1.set_ylabel('PD Value')
    ax1.set_xlabel('Channel')
    ax1.set_title("PDCHK1_AD (ISW = 100mA)")
    ax1.bar(range(0, len(channels)), pdck1_array)  # Change to Bar Chart for visuality

    ax2.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax2.tick_params(which='major', width=1.00, length=5)
    ax2.tick_params(which='minor', width=0.75, length=2.5)
    # y-axis ticks
    y_major_tick = 10
    y_minor_tick = 2
    ax2.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax2.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
    ax2.grid(axis='y')
    # x-axis ticks
    ax2.set_xticks(np.arange(len(channels)))
    ax2.set_xticklabels(channels)
    plt.setp(ax2.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")
    # labels, title
    ax2.set_ylabel('PD Value')
    ax2.set_xlabel('Channel')
    ax2.set_title("PDCHK2_AD (ISW = 200mA)")
    ax2.bar(range(0, len(channels)), pdck2_array)  # Change to Bar Chart for visuality

    # plt.show()
    out_png_name = "PDCHK_{}.png".format(sn_folder_name)
    out_png_path = os.path.join(path, out_png_name)
    print("Saved figure at {}".format(out_png_path))
    plt.savefig(os.path.join(path, out_png_name), bbox_inches="tight")
    shutil.copy2(out_png_path, data_path)
    print("Copied figure to {}".format(data_path))


def raw2pd_main(data_path):

    sn_folders = [f for f in os.listdir(data_path) if os.path.isdir(os.path.join(data_path, f)) and "00" in f]
    for sn_folder in sn_folders:
        sn_folder_path = os.path.join(data_path, sn_folder)
        sn_folder_output_path = os.path.join(sn_folder_path, "output")
        if Path(sn_folder_output_path).exists():
            shutil.rmtree(sn_folder_output_path)
        Path(sn_folder_output_path).mkdir(exist_ok=True)

        channel_array = []
        pdchk1_array = []
        pdchk2_array = []

        ld_folders = [f for f in os.listdir(sn_folder_path) if os.path.isdir(os.path.join(sn_folder_path, f)) and "LD" in f]
        for ld_folder in ld_folders:
            print("Folder {}".format(ld_folder))

            ld_folder_path = os.path.join(os.getcwd(), sn_folder_path, ld_folder)
            ld_start_idx = str.find(ld_folder, "LD")
            channel = ld_folder[ld_start_idx:ld_start_idx + 4]
            channel_array.append(channel)

            images = [f for f in os.listdir(ld_folder_path) if f.endswith(".csv")]
            for image in images:
                full_frame = np.loadtxt(os.path.join(ld_folder_path, image), delimiter=',')
                pdchk1, pdchk2 = extract_pd(full_frame)
                pdchk1_array.append(pdchk1)
                pdchk2_array.append(pdchk2)

        print(pdchk1_array)
        print(pdchk2_array)

        if len(channel_array) == 12:
            report_path = os.path.join(sn_folder_output_path, "pdcheck_result.txt")
            # if Path(report_path).exists():
            #     os.remove(report_path)
            with open(report_path, 'w') as fp:
                fp.write(f"Channel,PDCHK1,PDCHK2\n")
                for i in range(len(channel_array)):
                    fp.write(f"{channel_array[i]},{pdchk1_array[i]},{pdchk2_array[i]}\n")

            plot_pdchk(sn_folder, sn_folder_output_path, pdchk1_array, pdchk2_array, data_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)

    raw2pd_main(raw_data_path)







