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
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50
SPEED_OF_LIGHT = 299792458      # m/s
PLOT_LIMIT = 600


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


def extract_xyzr(fullframe):
    mp_x_array = []
    mp_y_array = []
    mp_z_array = []
    mp_r_array = []
    mp_order_array = []
    dp_x_array = np.zeros(TOTAL_DP_NUM)
    dp_y_array = np.zeros(TOTAL_DP_NUM)
    dp_z_array = np.zeros(TOTAL_DP_NUM)
    dp_r_array = np.zeros(TOTAL_DP_NUM)

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_x = little_to_big_four_byte(fullframe[i][604:608], exponent=19, fraction=2, signed=True)
            mp_x_array.append(mp_x[0])
            mp_y = little_to_big_four_byte(fullframe[i][608:612], exponent=19, fraction=2, signed=True)
            mp_y_array.append(mp_y[0])
            mp_z = little_to_big_four_byte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array.append(mp_z[0])
            mp_r = little_to_big_four_byte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)
            mp_r_array.append(mp_r[0])

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(TOTAL_DP_NUM):
        dp_x_array[mp_order_array[i]] = mp_x_array[i]
        dp_y_array[mp_order_array[i]] = mp_y_array[i]
        dp_z_array[mp_order_array[i]] = mp_z_array[i]
        dp_r_array[mp_order_array[i]] = mp_r_array[i]

    return dp_x_array, dp_y_array, dp_z_array, dp_r_array


def plot_heatmap(fig, x_arr, y_arr, data_arr, image_path, image_name):
    ax1 = fig.subplots(1, 1)
    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)

    ax1.set_ylim(-PLOT_LIMIT, PLOT_LIMIT)
    y_major_tick = 200
    y_minor_tick = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))
    ax1.set_xlim(-PLOT_LIMIT, PLOT_LIMIT)
    x_major_tick = 200
    x_minor_tick = 50
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    xy_coor = np.zeros((2, TOTAL_DP_NUM))
    dist = 10
    for dp in range(TOTAL_DP_NUM):
        xy_coor[0][dp] = int(dp/24) * dist
        xy_coor[1][dp] = (dp % 24) * dist

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}".format(image_name), fontsize=8)

    for dp in range(TOTAL_DP_NUM):
        ax1.text(x_arr[dp], y_arr[dp], "{}".format(str(int(data_arr[dp]))), horizontalalignment='center',
                 verticalalignment='center', fontsize=2, color='red')
        if dp == 0:
            ax1.text(x_arr[dp] - dist * 3, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == 23:
            ax1.text(x_arr[dp] - dist * 3, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 24:
            ax1.text(x_arr[dp] + dist * 3, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 1:
            ax1.text(x_arr[dp] + dist * 3, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)

    mappable = ax1.scatter(x_arr, y_arr, c=data_arr)
    fig.colorbar(mappable, ax=ax1)

    fig.savefig(image_path, bbox_inches="tight", dpi=400)

    plt.clf()


def calc_performance_indices(z_arr, true_depth):
    ave_depth = np.nanmean(z_arr, axis=0)
    # accuracy
    accuracy_all = ave_depth - float(true_depth)
    # uniformity
    ave_center = (ave_depth[275] + ave_depth[276] + ave_depth[299] + ave_depth[300]) / 4
    uniformity_all = ave_depth - ave_center
    # precision
    std = np.nanstd(z_arr, axis=0)
    precision_all = 100 * std / ave_depth

    return accuracy_all, uniformity_all, precision_all


def plot_line_chart(fig, data, output_file, mode, histogram_len):
    ax1 = fig.subplots(1, 1)
    for index, row in enumerate(data):
        x = range(0, histogram_len)  # Assuming you want x-axis to start from 1
        ax1.plot(x, row[:histogram_len], label=f'Row {index + 1}')

    ax1.set_xlim(0, histogram_len - 1)
    x_major_tick = 5
    x_minor_tick = 1
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))
    for xloc in range(0, histogram_len - 1):
        ax1.axvline(x=xloc, linewidth=0.2, color='gray', label='axvline - full height')

    ax1.set_title(mode)
    ax1.set_xlabel('Bin Position')
    ax1.set_ylabel('PDC')

    fig.savefig(output_file)
    plt.clf()


def raw2valid_main(raw_data_dir_path, output_dir_path, frame_num, leak_bin_len, true_depth, fuse_id, histogram_len):
    fig = plt.figure()

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    for mode_folder in mode_folders:
        mode_folder_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)

        # result_mode_output_dir_path = os.path.join(output_dir_path, mode_folder)
        # if Path(result_mode_output_dir_path).exists():
        #     shutil.rmtree(result_mode_output_dir_path)
        # Path(result_mode_output_dir_path).mkdir(exist_ok=True)

        # histogram matrices (New: max of all 30 frame * [576 dp * 8 bins])
        input_histograms = np.zeros((frame_num, TOTAL_DP_NUM, histogram_len))
        output_histograms = np.zeros((TOTAL_DP_NUM, histogram_len, frame_num))
        frame_cnt = 0

        # Extra: histogram (Old: max of [576 dp * 8 bins] after 30-frame-average)
        old_histograms = np.zeros((TOTAL_DP_NUM, histogram_len))

        # xy data for plot leakage
        xyz_data = np.zeros((3, TOTAL_DP_NUM))

        all_frame_z = []
        all_frame_peak_height = []

        frames = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
        for frame in frames:

            full_frame = np.loadtxt(os.path.join(mode_folder_path, frame), delimiter=',')
            histogram, peak_err, peak_height = extract_mp_histogram(full_frame, histogram_len)
            input_histograms[frame_cnt] = histogram
            frame_cnt = frame_cnt + 1

            # Extra: histogram (Old: max of [576 dp * 8 bins] after 30-frame-average)
            old_histograms += histogram

            # extract for validation criteria
            dp_x, dp_y, dp_z, dp_radial = extract_xyzr(full_frame)  # Array of xyz in correct DP order for this frame
            all_frame_z.append(dp_z)
            all_frame_peak_height.append(peak_height)

            # # print each frame 576 DP max leak (bin0->7) (reserved)
            # one_frame_leakages = []
            # for dp in range(TOTAL_DP_NUM):
            #     one_frame_leakages.append(np.max(histogram[dp][:leak_len]))
            # output_png_name = "{}.png".format(frame[:-4])
            # output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            # plot_heatmap(fig, dp_x, dp_y, one_frame_leakages, output_png_path, output_png_name)

            # add up xyz data for later average in plotting all frame
            xyz_data[0] = xyz_data[0] + dp_x
            xyz_data[1] = xyz_data[1] + dp_y
            xyz_data[2] = xyz_data[2] + dp_z

        for frame in range(frame_num):
            for dp in range(TOTAL_DP_NUM):
                for bin_cnt in range(histogram_len):
                    output_histograms[dp][bin_cnt][frame] = input_histograms[frame][dp][bin_cnt]

        # # (debug only) print
        # for dp in range(TOTAL_DP_NUM):
        #     for bin_cnt in range(leak_len):
        #         print(f"MAX dp[{dp}][{bin_cnt}] = {np.max(output_histograms[dp][bin_cnt])}")

        # print all frame 576 DP max leak (bin0->7) with average xy
        xyz_data[0] = xyz_data[0] / frame_num
        xyz_data[1] = xyz_data[1] / frame_num
        xyz_data[2] = xyz_data[2] / frame_num

        all_frame_leakages = []
        for dp in range(TOTAL_DP_NUM):
            all_frame_leakages.append(np.max(output_histograms[dp][:leak_bin_len]))
        leakage_png_name = "leakage_{}.png".format(mode_folder)
        leakage_png_path = os.path.join(output_dir_path, leakage_png_name)
        plot_heatmap(fig, xyz_data[0], xyz_data[1], all_frame_leakages, leakage_png_path, leakage_png_name[:-4])

        # calculate final leakage
        leakages = np.max(all_frame_leakages)
        print(f"$$$ -> [{mode_folder}] leakages = {leakages}")

        # calculate validation criteria
        acc, uni, pre = calc_performance_indices(all_frame_z, true_depth)
        acc_center = (acc[275] + acc[276] + acc[299] + acc[300]) / 4.0
        acc_corner = (acc[0] + acc[23] + acc[552] + acc[575]) / 4.0
        pre_center = (pre[275] + pre[276] + pre[299] + pre[300]) / 4.0
        pre_corner = (pre[0] + pre[23] + pre[552] + pre[575]) / 4.0
        uni_max = max(abs(x) for x in uni)
        peak_ave = np.nanmean(all_frame_peak_height, axis=0)
        peak_center = (peak_ave[275] + peak_ave[276] + peak_ave[299] + peak_ave[300]) / 4

        # Extra: histogram (Old: max of [576 dp * 8 bins] after 30-frame-average)
        old_histogram_ave = old_histograms / len(frames)
        old_leakages = np.max(old_histogram_ave[:, :leak_bin_len], axis=1)

        # Extra: plot z-depth heatmap
        depth_png_name = "depth_{}.png".format(mode_folder)
        depth_png_path = os.path.join(output_dir_path, depth_png_name)
        plot_heatmap(fig, xyz_data[0], xyz_data[1], xyz_data[2], depth_png_path, depth_png_name[:-4])

        # write report
        out_path = os.path.join(os.getcwd(), output_dir_path)
        if not os.path.exists(out_path):
            os.makedirs(out_path)
        barcode, mode = mode_folder.split('_', 1)
        with open(os.path.join(out_path, 'performance_{}.txt'.format(barcode)), "a") as file:
            file.write('[{}]\n'.format(mode))
            file.write('fuse_id={}\n'.format(fuse_id))
            file.write('acc_center={:0.3f}\n'.format(acc_center))
            file.write('acc_corner={:0.3f}\n'.format(acc_corner))
            file.write('pre_center={:0.3f}\n'.format(pre_center))
            file.write('pre_corner={:0.3f}\n'.format(pre_corner))
            file.write('uni_max={:0.3f}\n'.format(uni_max))
            file.write('peak_center={:0.3f}\n'.format(peak_center))
            file.write('leakage={:0.3f}\n'.format(max(old_leakages)))
            file.write('all_bin_max_leakage={:0.3f}\n'.format(leakages))
            file.write('\n')

        # Plot histogram line graphs
        new_histograms = np.zeros((TOTAL_DP_NUM, histogram_len))
        for dp in range(TOTAL_DP_NUM):
            for bin_cnt in range(histogram_len):
                new_histograms[dp][bin_cnt] = np.max(output_histograms[dp][bin_cnt])

        plot_line_chart(fig, new_histograms, os.path.join(out_path, 'histogram_{}.png'.format(mode_folder)), mode_folder, histogram_len)
        # print(output_histograms.shape)
        # print(old_histogram_ave.shape)

        # Extra: histogram (Old: max of [576 dp * 8 bins] after 30-frame-average)
        plot_line_chart(fig, old_histogram_ave, os.path.join(out_path, 'old_histogram_{}.png'.format(mode_folder)), mode_folder, histogram_len)

    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--fuse-id")
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--out-dir")
    parser.add_argument("--true-depth")
    parser.add_argument("--frame-length")
    parser.add_argument("--histogram-length")
    parser.add_argument("--leakage-bin-length")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.fuse_id is not None
    assert args.raw_data_dir is not None
    assert args.true_depth is not None
    assert args.out_dir is not None
    assert args.frame_length is not None
    assert args.histogram_length is not None
    assert args.leakage_bin_length is not None

    if args.frame_length is not None:
        frame_len = int(args.frame_length)
    else:
        frame_len = 30

    if args.leakage_bin_length is not None:
        leak_length = int(args.leakage_bin_length)
    else:
        leak_length = 8

    raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
    output_path = os.path.join(os.getcwd(), args.out_dir)
    raw2valid_main(raw_data_path, output_path, frame_len, leak_length, args.true_depth, args.fuse_id, int(args.histogram_length))








