import argparse
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from pathlib import Path
import shutil
import os
from matplotlib import collections as mc
import plotly.graph_objects as go

sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50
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

    ax1.set_ylim(-800, 800)
    y_major_tick = 200
    y_minor_tick = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

    ax1.set_xlim(-800, 800)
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


def svm_load_result(path):
    svm = np.loadtxt(path, delimiter=',', skiprows=1)
    return svm


def plot_z(fig, dp_x, dp_y, data_z, out_image_path, mode_name, data_path, title):

    ax1 = fig.subplots(1, 1)

    ax1.set_aspect('equal', adjustable='box')

    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.tick_params(which='minor', width=0.75, length=2.5, labelsize=8)

    ax1.set_ylim(-800, 800)
    y_major_tick = 200
    y_minor_tick = 50
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

    ax1.set_xlim(-800, 800)
    x_major_tick = 200
    x_minor_tick = 50
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}_{}".format(title, mode_name), fontsize=8)

    ax1.scatter(dp_x, dp_y, marker='o', c='cyan', edgecolor='gray', lw=0.1, zorder=2)

    for i in range(TOTAL_DP_NUM):
        ax1.text(dp_x[i], dp_y[i], str(int(data_z[i])), horizontalalignment='center',
                 verticalalignment='center', fontsize=3, zorder=3)
        if i < TOTAL_DP_NUM - 1 and i % 24 != 23:
            line = [[(dp_x[i], dp_y[i]), (dp_x[i+1], dp_y[i+1])]]
            lc = mc.LineCollection(line, colors='gray', linewidths=0.2, zorder=1)
            ax1.add_collection(lc)

            # mid_point_x = (dp_x[i] + dp_x[i+1]) / 2
            # mid_point_y = (dp_y[i] + dp_y[i+1]) / 2
            # ax1.text(mid_point_x, mid_point_y, str(std_z[i]), horizontalalignment='center',
            #          verticalalignment='center', c='k', fontsize=2, zorder=5)

    fig.savefig(out_image_path, bbox_inches="tight", dpi=400)
    shutil.copy2(out_image_path, data_path)

    plt.clf()


def plot_3d(x_array, y_array, z_array, svm_mat, data_path, mode_folder, offset, diff):

    trace1 = go.Scatter3d(x=x_array, y=y_array, z=z_array,
                          mode='markers', marker=dict(size=5, color='blue'), name='Ranging Capture')
    trace2 = go.Scatter3d(x=svm_mat[0], y=svm_mat[1], z=svm_mat[2],
                          mode='markers', marker=dict(size=5, color='red'), name='SVM Target')

    x_lines = list()
    y_lines = list()
    z_lines = list()
    for i in range(TOTAL_DP_NUM):
        x_lines.append(0)
        x_lines.append(x_array[i])
        y_lines.append(0)
        y_lines.append(y_array[i])
        z_lines.append(0)
        z_lines.append(z_array[i])
    trace3 = go.Scatter3d(x=x_lines, y=y_lines, z=z_lines,
                          mode='lines', line=dict(color='gray'), name='Radial Depth Lines')
    str_list = []
    for i in range(0, 576):
        str_list.append(str(i))
    trace4 = go.Scatter3d(x=x_array, y=y_array, z=z_array, text=str_list,
                          mode='text', marker=dict(size=5, color='blue'), name='Depth Point Label')

    offset_str_list = [str(0)]
    for i in range(0, 575):
        offset_str_list.append(str(offset[i]))
    trace5 = go.Scatter3d(x=x_array, y=y_array, z=z_array, text=offset_str_list,
                          mode='text', marker=dict(size=5, color='blue'), name='Shift Error (ps) Label')

    diff_str_list = [str(0)]
    for i in range(0, 575):
        diff_str_list.append(str(diff[i]))
    trace6 = go.Scatter3d(x=x_array, y=y_array, z=z_array, text=diff_str_list,
                          mode='text', marker=dict(size=5, color='blue'), name='Diff (ps) Label')

    fig = go.Figure(data=[trace1, trace2, trace3, trace4, trace5, trace6])
    x_axis_range = [-1000, 1000]
    y_axis_range = [-1000, 1000]
    z_axis_range = [0, 5000]
    fig.update_layout(scene=dict(xaxis=dict(title='X', range=x_axis_range),
                                 yaxis=dict(title='Y', range=y_axis_range),
                                 zaxis=dict(title='Depth', range=z_axis_range)
                                 ),
                      title="{}".format(mode_folder),
                      )

    out_html_file_name = "plot3d_{}.html".format(mode_folder)
    out_html_file_path = os.path.join(data_path, out_html_file_name)

    fig.write_html(out_html_file_path)


def calc_shift_error(svm_xyz, mp_radial):
    r = np.linalg.norm(svm_xyz, axis=1)
    offset = mp_radial - r
    shift_error = (offset / SPEED_OF_LIGHT) * 10**(12-3)    # mm -> psec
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


def raw2depth_main(data_path, svm_path, frame_num, calib_target):
    fig = plt.figure()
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
    # print(remap_svm_xyz)                                    # svm_xyz matched calib produced

    mode_folders = [f for f in os.listdir(data_path) if os.path.isdir(os.path.join(data_path, f))]
    for mode_folder in mode_folders:
        mode_folder_path = os.path.join(os.getcwd(), data_path, mode_folder)

        raw_image_output_path = os.path.join(mode_folder_path, "output")
        if Path(raw_image_output_path).exists():
            shutil.rmtree(raw_image_output_path)
        Path(raw_image_output_path).mkdir(exist_ok=True)

        xyz_data = np.zeros((3, TOTAL_DP_NUM, frame_num))           # Matrix to hold Ranging Image xyz data
        frame_cnt = 0
        frames = [f for f in os.listdir(mode_folder_path) if f.endswith(".csv")]
        for frame in frames:
            print(frame)
            full_frame = np.loadtxt(os.path.join(mode_folder_path, frame), delimiter=',')
            dp_x, dp_y, dp_z, dp_radial = extract_xyzr(full_frame)
            for dp in range(TOTAL_DP_NUM):
                xyz_data[0][dp][frame_cnt] = dp_x[dp]
                xyz_data[1][dp][frame_cnt] = dp_y[dp]
                xyz_data[2][dp][frame_cnt] = dp_z[dp]
            frame_cnt = frame_cnt + 1

        xyz_avg = np.zeros((TOTAL_DP_NUM, 3))
        for dp in range(TOTAL_DP_NUM):
            xyz_avg[dp][0] = np.nanmean(xyz_data[0][dp])
            xyz_avg[dp][1] = np.nanmean(xyz_data[1][dp])
            xyz_avg[dp][2] = np.nanmean(xyz_data[2][dp])

        radial_avg = calc_radial(xyz_avg)                        # Matrix to hold Ranging Image radial averaged data

        shift_error = calc_shift_error(remap_svm_xyz, radial_avg)       # svm_xyz still matched calib-offset produced but revert %2/%1
        shift_error_int = np.array(shift_error, np.int16)
        diff = shift_error_int[1:] - shift_error_int[:-1]

        x_arr = []
        y_arr = []
        z_arr = []
        xyz_arr_svm = np.zeros((3, TOTAL_DP_NUM))
        for dp in range(TOTAL_DP_NUM):
            x_arr.append(xyz_avg[dp][0])
            y_arr.append(xyz_avg[dp][1])
            z_arr.append(xyz_avg[dp][2])
            xyz_arr_svm[0][dp] = remap_svm_xyz[dp][0]
            xyz_arr_svm[1][dp] = remap_svm_xyz[dp][1]
            xyz_arr_svm[2][dp] = remap_svm_xyz[dp][2]

        plot_3d(x_arr, y_arr, z_arr, xyz_arr_svm, data_path, mode_folder, shift_error_int, diff)

        # z_max_data = []
        # z_min_data = []
        # z_std_data = []

        # x_mean_data = []
        # y_mean_data = []

        # dp_order_array = np.arange(start=0, stop=576, step=1)

        # for dp in range(TOTAL_DP_NUM):
        #     z_max_data.append(np.max(xyz_data[2][dp]))
        #     z_min_data.append(np.min(xyz_data[2][dp]))
        #     z_std_data.append(np.std(xyz_data[2][dp]))

            # x_mean_data.append(np.mean(x_data[dp]))
            # y_mean_data.append(np.mean(y_data[dp]))

        # z_std_title = "z_std"
        # z_max_title = "z_max"
        # z_min_title = "z_min"
        # z_order_title = "order"
        #
        # std_z_output_png_path = os.path.join(raw_image_output_path, "{}_{}.png".format(mode_folder, z_std_title))
        # max_z_output_png_path = os.path.join(raw_image_output_path, "{}_{}.png".format(mode_folder, z_max_title))
        # min_z_output_png_path = os.path.join(raw_image_output_path, "{}_{}.png".format(mode_folder, z_min_title))
        # order_z_output_png_path = os.path.join(raw_image_output_path, "{}_{}.png".format(mode_folder, z_order_title))

        # Select plot (max, min, std, order)
        # plot_z(fig, x_mean_data, y_mean_data, z_std_data, std_z_output_png_path, mode_folder, data_path, z_std_title)
        # plot_z(fig, x_mean_data, y_mean_data, z_max_data, max_z_output_png_path, mode_folder, data_path, z_max_title)
        # plot_z(fig, x_mean_data, y_mean_data, z_min_data, min_z_output_png_path, mode_folder, data_path, z_min_title)
        # plot_z(fig, x_mean_data, y_mean_data, dp_order_array, order_z_output_png_path, mode_folder, data_path, z_order_title)

        # x_arr = []
        # y_arr = []
        # z_arr = []
        # for dp in range(TOTAL_DP_NUM):
        #     x_arr.append(x_data[dp][0])
        #     y_arr.append(y_data[dp][0])
        #     z_arr.append(z_data[dp][0])

        # plot_3d(x_arr, y_arr, z_arr, svm_mat, data_path, mode_folder, shift_error_int)

    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--svm-path")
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
    raw2depth_main(raw_data_path, os.path.join(os.getcwd(), args.svm_path), frame_len, int(args.calib_target))








