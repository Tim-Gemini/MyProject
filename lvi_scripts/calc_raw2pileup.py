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
SPEED_OF_LIGHT = 299792458  # m/s
PLOT_LIMIT = 1000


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


def extract_xyzrh(fullframe):
    mp_x_array = []
    mp_y_array = []
    mp_z_array = []
    mp_r_array = []
    mp_h_array = []
    mp_order_array = []
    dp_x_array = np.zeros(TOTAL_DP_NUM)
    dp_y_array = np.zeros(TOTAL_DP_NUM)
    dp_z_array = np.zeros(TOTAL_DP_NUM)
    dp_r_array = np.zeros(TOTAL_DP_NUM)
    dp_h_array = np.zeros(TOTAL_DP_NUM)

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_x = little_to_big_four_byte(fullframe[i][604:608], exponent=19, fraction=2, signed=True)
            mp_x_array.append(mp_x[0])
            mp_y = little_to_big_four_byte(fullframe[i][608:612], exponent=19, fraction=2, signed=True)
            mp_y_array.append(mp_y[0])
            mp_z = little_to_big_four_byte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
            if mp_z[0] > 2000 * 1.2:
                mp_z[0] = 2000
            mp_z_array.append(mp_z[0])
            mp_r = little_to_big_four_byte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)
            mp_r_array.append(mp_r[0])
            mp_h = little_to_big_four_byte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array.append(mp_h[0])

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)

    for i in range(TOTAL_DP_NUM):
        dp_x_array[mp_order_array[i]] = mp_x_array[i]
        dp_y_array[mp_order_array[i]] = mp_y_array[i]
        dp_z_array[mp_order_array[i]] = mp_z_array[i]
        dp_r_array[mp_order_array[i]] = mp_r_array[i]
        dp_h_array[mp_order_array[i]] = mp_h_array[i]

    return dp_x_array, dp_y_array, dp_z_array, dp_r_array, dp_h_array


def svm_load_result(path):
    svm = np.loadtxt(path, delimiter=',', skiprows=1)
    return svm


def calc_shift_error(svm_xyz, mp_radial):
    r = np.linalg.norm(svm_xyz, axis=1)
    offset = mp_radial - r
    shift_error = (offset / SPEED_OF_LIGHT) * 10 ** (12 - 3)  # mm -> psec
    shift_error = shift_error * 2
    return shift_error


def calc_radial(xyz):
    x, y, z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    radial_depth = np.sqrt(x ** 2 + y ** 2 + z ** 2)
    return radial_depth


def svm_calc_target(svm, calib_target):
    x_r = svm[:, 0]
    y_r = svm[:, 1]
    z_r = np.sqrt((1 - (x_r * x_r + y_r * y_r)))
    radial = calib_target / z_r
    size = x_r.shape[0]
    target_svm_data = np.zeros([size, 3])
    target_svm_data[:, 0] = x_r * radial
    target_svm_data[:, 1] = y_r * radial
    target_svm_data[:, 2] = z_r * radial

    return target_svm_data


def plot_heatmap(fig, x_arr, y_arr, z_arr, mp_size, diff, image_path, image_name, data):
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
        xy_coor[0][dp] = int(dp / 24) * dist
        xy_coor[1][dp] = (dp % 24) * dist

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}".format(image_name), fontsize=8)

    for dp in range(TOTAL_DP_NUM):
        # ax1.text(xy_coor[0][dp], xy_coor[1][dp], str(int(z_arr[dp])), horizontalalignment='center',
        #          verticalalignment='center', fontsize=3)

        # # Display MP Size (Height, Width)
        # rect_btm_left_x = x_arr[dp] - mp_size[1][dp] * dist / 2
        # rect_btm_left_y = y_arr[dp] - mp_size[0][dp] * dist / 2
        # rect_width = mp_size[1][dp] * dist
        # rect_height = mp_size[0][dp] * dist
        # ax1.text(x_arr[dp], y_arr[dp], str(int(mp_size[0][dp])) + "x" + str(int(mp_size[1][dp])), horizontalalignment='center',
        #          verticalalignment='center', fontsize=2, color='red')
        # rect = patches.Rectangle((rect_btm_left_x, rect_btm_left_y), rect_width, rect_height, linewidth=0.2, edgecolor='green', facecolor='none')
        # ax1.add_patch(rect)

        # Display Depth (mm)
        ax1.text(x_arr[dp], y_arr[dp], str(int(data[dp])), horizontalalignment='center',
                 verticalalignment='center', fontsize=2.5, color='red')

        # Display DP# order
        ax1.text(x_arr[dp], y_arr[dp] - dist * 1.2, "DP{}".format(str(dp)), horizontalalignment='center',
                 verticalalignment='center', fontsize=1.2, color='black')
        """
        if dp < TOTAL_DP_NUM - 1 and dp % 24 != 23:
            # Display diff (ps) line segment
            line = [[(x_arr[dp], y_arr[dp]), (x_arr[dp + 1], y_arr[dp + 1])]]
            lc = mc.LineCollection(line, colors='gray', linewidths=0.2, zorder=1)
            ax1.add_collection(lc)
            mid_point_x = (x_arr[dp] + x_arr[dp + 1]) / 2
            mid_point_y = (y_arr[dp] + y_arr[dp + 1]) / 2
            ax1.text(mid_point_x, mid_point_y, str(diff[dp]), horizontalalignment='center',
                     verticalalignment='center', c='k', fontsize=2, zorder=5)

            # Display highlight diff fail DP
            if not 128 > diff[dp] > -127 or not 128 > diff[dp - 1] > -127 and dp % 24 != 0:
                circle = plt.Circle(xy=(x_arr[dp], y_arr[dp]), radius=10, color='k')
                # circle = plt.Circle(xy=(x_arr[dp], y_arr[dp]), radius=20, linewidth=0.2, edgecolor='k', facecolor='None')
                ax1.add_patch(circle)
        """
        if dp == 0:
            ax1.text(x_arr[dp] - dist * 5, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == 23:
            ax1.text(x_arr[dp] - dist * 5, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 24:
            ax1.text(x_arr[dp] + dist * 5, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)
        if dp == TOTAL_DP_NUM - 1:
            ax1.text(x_arr[dp] + dist * 5, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                     verticalalignment='center', fontsize=3)

        # Display highlight diff fail DP
        # if dp < TOTAL_DP_NUM - 1 and dp % 24 != 23 and not 128 > diff[dp] > -127 or not 128 > diff[dp-1] > -127:
        #     # circle = plt.Circle(xy=(x_arr[dp], y_arr[dp]), radius=10, color='k')
        #     circle = plt.Circle(xy=(x_arr[dp], y_arr[dp]), radius=20, linewidth=0.2, edgecolor='k', facecolor='None')
        #     ax1.add_patch(circle)

        # rect = patches.Rectangle((xy_coor[0][dp]-(dist/2), xy_coor[1][dp]-(dist/2)), dist, dist, linewidth=0.1, edgecolor='k', color=int(z_arr[dp]/255))
        # ax1.add_patch(rect)

    # mappable = ax1.scatter(xy_coor[0], xy_coor[1], c=z_arr)
    mappable = ax1.scatter(x_arr, y_arr, c=data)
    fig.colorbar(mappable, ax=ax1)

    fig.savefig(image_path, bbox_inches="tight", dpi=400)
    # print("Saved figured at {}".format(image_path))

    plt.clf()


def extract_mp_size(mpxy_path):
    input_mpxy = np.loadtxt(mpxy_path, delimiter=',', skiprows=1)

    mp_height = []
    mp_width = []
    for dp in range(TOTAL_DP_NUM):
        mp_height.append(input_mpxy[dp][5])
        mp_width.append(input_mpxy[dp][6])

    # remap from 0-0-1-1-2-2-3-3 map to 0-1-0-1-2-3-2-3 map
    new_dp_list = []
    for dp in range(TOTAL_DP_NUM):
        if int(dp / 24) % 4 == 2:
            new_dp = 24 * (int(dp / 24) - 1) + (dp % 24)
        elif int(dp / 24) % 4 == 1:
            new_dp = 24 * (int(dp / 24) + 1) + (dp % 24)
        else:
            new_dp = dp
        new_dp_list.append(new_dp)

    remap_mp_size = np.zeros((2, TOTAL_DP_NUM))  # [0] = 576x height / [1] = 576x width
    for dp in range(TOTAL_DP_NUM):
        remap_mp_size[0][new_dp_list[dp]] = mp_height[dp]
        remap_mp_size[1][new_dp_list[dp]] = mp_width[dp]

    return remap_mp_size


def raw2pileup_main(raw_data_dir_path, output_dir_path, svm_path, mpxy_path, frame_num, calib_target):
    fig = plt.figure()
    svm_data = svm_load_result(svm_path)
    svm_xyz = svm_calc_target(svm_data, calib_target)

    remap_svm_xyz = np.zeros((TOTAL_DP_NUM, 3))
    new_dp_list = []
    for dp in range(TOTAL_DP_NUM):
        if int(dp / 24) % 4 == 2:
            new_dp = 24 * (int(dp / 24) - 1) + (dp % 24)
        elif int(dp / 24) % 4 == 1:
            new_dp = 24 * (int(dp / 24) + 1) + (dp % 24)
        else:
            new_dp = dp
        new_dp_list.append(new_dp)
    for dp in range(TOTAL_DP_NUM):
        remap_svm_xyz[new_dp_list[dp]] = svm_xyz[dp]

    remap_mp_size = extract_mp_size(mpxy_path)

    mode_folders = [f for f in os.listdir(raw_data_dir_path) if os.path.isdir(os.path.join(raw_data_dir_path, f))]
    for mode_folder in mode_folders:
        mode_folder_path = os.path.join(os.getcwd(), raw_data_dir_path, mode_folder)

        result_mode_output_dir_path = os.path.join(output_dir_path, mode_folder)
        if Path(result_mode_output_dir_path).exists():
            shutil.rmtree(result_mode_output_dir_path)
        Path(result_mode_output_dir_path).mkdir(exist_ok=True)

        xyz_data = np.zeros((3, TOTAL_DP_NUM, frame_num))  # Matrix to hold Ranging Image xyz data
        frame_cnt = 0
        frames = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
        for frame in frames:
            print(frame)
            full_frame = np.loadtxt(os.path.join(mode_folder_path, frame), delimiter=',')
            dp_x, dp_y, dp_z, dp_radial, dp_height = extract_xyzrh(full_frame)  # Array of xyzrh in correct DP order for this frame
            frame_xyz = np.zeros((TOTAL_DP_NUM, 3))
            for dp in range(TOTAL_DP_NUM):
                xyz_data[0][dp][frame_cnt] = dp_x[dp]
                xyz_data[1][dp][frame_cnt] = dp_y[dp]
                xyz_data[2][dp][frame_cnt] = dp_z[dp]
                frame_xyz[dp][0] = dp_x[dp]
                frame_xyz[dp][1] = dp_y[dp]
                frame_xyz[dp][2] = dp_z[dp]
            frame_cnt = frame_cnt + 1

            # Calculate diff of 1 frame
            radial_avg = calc_radial(frame_xyz)
            shift_error = calc_shift_error(remap_svm_xyz, radial_avg)
            shift_error_int = np.array(shift_error, np.int16)
            diff = shift_error_int[1:] - shift_error_int[:-1]

            output_png_name = "depth_{}.png".format(frame[:-4])
            output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            plot_heatmap(fig, dp_x, dp_y, dp_z, remap_mp_size, diff, output_png_path, output_png_name, dp_z)

            output_png_name = "height_{}.png".format(frame[:-4])
            output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
            plot_heatmap(fig, dp_x, dp_y, dp_z, remap_mp_size, diff, output_png_path, output_png_name, dp_height)

        # xyz_avg = np.zeros((TOTAL_DP_NUM, 3))
        # for dp in range(TOTAL_DP_NUM):
        #     xyz_avg[dp][0] = np.nanmean(xyz_data[0][dp])
        #     xyz_avg[dp][1] = np.nanmean(xyz_data[1][dp])
        #     xyz_avg[dp][2] = np.nanmean(xyz_data[2][dp])
        #
        # # Calculate diff average of 30 frames
        # radial_avg = calc_radial(xyz_avg)  # Matrix to hold Ranging Image radial averaged data
        # shift_error = calc_shift_error(remap_svm_xyz,
        #                                radial_avg)  # svm_xyz still matches calib-offset produced but revert %2/%1
        # shift_error_int = np.array(shift_error, np.int16)
        # diff = shift_error_int[1:] - shift_error_int[:-1]
        #
        # x_arr = []
        # y_arr = []
        # z_arr = []
        # xyz_arr_svm = np.zeros((3, TOTAL_DP_NUM))
        # for dp in range(TOTAL_DP_NUM):
        #     x_arr.append(xyz_avg[dp][0])
        #     y_arr.append(xyz_avg[dp][1])
        #     z_arr.append(xyz_avg[dp][2])
        #     xyz_arr_svm[0][dp] = remap_svm_xyz[dp][0]
        #     xyz_arr_svm[1][dp] = remap_svm_xyz[dp][1]
        #     xyz_arr_svm[2][dp] = remap_svm_xyz[dp][2]
        #
        # plot_3d(x_arr, y_arr, z_arr, xyz_arr_svm, raw_data_dir_path, output_dir_path, mode_folder, shift_error_int,
        #         diff)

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
    raw2pileup_main(raw_data_path,
                    output_path,
                    os.path.join(os.getcwd(), args.svm_path),
                    os.path.join(os.getcwd(), args.mpxy_path),
                    frame_len,
                    int(args.calib_target))
