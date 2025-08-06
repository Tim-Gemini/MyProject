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
import PIL.Image as Image
from numpy import genfromtxt

from skimage import exposure

sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
ROWS_PER_BANK = 50
SPEED_OF_LIGHT = 299792458      # m/s


def plot_intensity_with_mpxy(fig, x_arr, y_arr, h_arr, w_arr, image_path, image_name, bmp_path, print_order, is_peak, is_enhance_contrast):

    ax1 = fig.subplots(1, 1)

    ax1.set_aspect('equal', adjustable='box')

    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=0.8, length=4, labelsize=5)
    ax1.tick_params(which='minor', width=0.2, length=2, labelsize=5)

    ax1.set_ylim(0, 170)
    y_major_tick = 10
    y_minor_tick = 1
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
    ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

    ax1.set_xlim(0, 140)
    x_major_tick = 10
    x_minor_tick = 1
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    xy_coor = np.zeros((2, TOTAL_DP_NUM))
    dist = 1
    for dp in range(TOTAL_DP_NUM):
        xy_coor[0][dp] = int(dp/24) * dist
        xy_coor[1][dp] = (dp % 24) * dist

    ax1.set_ylabel('Y', rotation=0, fontsize=8)
    ax1.set_xlabel('X', fontsize=8)
    ax1.set_title("{}".format(image_name), fontsize=8)

    for dp in range(TOTAL_DP_NUM):
        if not is_peak:
            rect_top_left_x = x_arr[dp] - dist / 2
            rect_top_left_y = y_arr[dp] - dist / 2
            rect_width = w_arr[dp] * dist
            rect_height = h_arr[dp] * dist
            # print("{}, {}".format(rect_btm_left_x, rect_btm_left_y))
            rect = patches.Rectangle((rect_top_left_x, rect_top_left_y), rect_width, rect_height, linewidth=0.3, edgecolor='green', facecolor='none', zorder=1)
            ax1.add_patch(rect)

        if w_arr[dp] <= 140 and h_arr[dp] <= 170:
            if print_order:
                if dp == 0:
                    ax1.text(x_arr[dp] - dist * 3, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                             verticalalignment='center', fontsize=2, color='white')
                if dp == 23:
                    ax1.text(x_arr[dp] - dist * 3, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                             verticalalignment='center', fontsize=2, color='white')
                if dp == TOTAL_DP_NUM - 24:
                    ax1.text(x_arr[dp] + dist * 3, y_arr[dp] + dist, "DP{}".format(str(dp)), horizontalalignment='center',
                             verticalalignment='center', fontsize=2, color='white')
                if dp == TOTAL_DP_NUM - 1:
                    ax1.text(x_arr[dp] + dist * 3, y_arr[dp] - dist, "DP{}".format(str(dp)), horizontalalignment='center',
                             verticalalignment='center', fontsize=2, color='white')

                # ax1.text(x_arr[dp], y_arr[dp], "DP{}".format(str(dp)), horizontalalignment='center',
                #          verticalalignment='center', fontsize=3, color='orange')
                ax1.text(x_arr[dp] - dist/3, y_arr[dp] - dist * 1.5, "{}".format(str(dp)), horizontalalignment='center',
                         verticalalignment='center', fontsize=1.5, color='white')

    ax1.scatter(x_arr, y_arr, s=0.1, c='red', zorder=2)

    img = np.genfromtxt(bmp_path, delimiter=',')

    if is_enhance_contrast:
        # Normalize image to [0, 1]
        p1, p99 = np.percentile(img, (1, 99))
        img_stretched = np.clip((img - p1) / (p99 - p1), 0, 1)
        # Apply CLAHE (Adaptive Histogram Equalization) for local contrast enhancement
        img_clahe = exposure.equalize_adapthist(img_stretched, clip_limit=0.03)
        ax1.imshow(img_clahe, cmap='gray')
    else:
        ax1.imshow(img, cmap='gray')
    plt.gca().invert_yaxis()
    fig.savefig(image_path, bbox_inches="tight", dpi=400)
    print("Saved figured at {}".format(image_path))

    plt.clf()


def extract_mp_size_and_loc(mpxy_path):
    input_mpxy = np.loadtxt(mpxy_path, delimiter=',', skiprows=1)

    mp_u = []
    mp_v = []
    mp_left = []
    mp_top = []
    mp_height = []
    mp_width = []

    for dp in range(TOTAL_DP_NUM):
        mp_u.append(input_mpxy[dp][0])
        mp_v.append(input_mpxy[dp][1])
        mp_left.append(input_mpxy[dp][3])
        mp_top.append(input_mpxy[dp][4])
        mp_height.append(input_mpxy[dp][5])
        mp_width.append(input_mpxy[dp][6])

    # remap from 0-0-1-1-2-2-3-3 map to 0-1-0-1-2-3-2-3 map
    new_dp_list = []
    for dp in range(TOTAL_DP_NUM):
        if int(dp/24) % 4 == 2:
            new_dp = 24 * (int(dp/24) - 1) + (dp % 24)
        elif int(dp/24) % 4 == 1:
            new_dp = 24 * (int(dp/24) + 1) + (dp % 24)
        else:
            new_dp = dp
        new_dp_list.append(new_dp)

    remap_mp = np.zeros((6, TOTAL_DP_NUM))
    for dp in range(TOTAL_DP_NUM):
        remap_mp[0][new_dp_list[dp]] = mp_u[dp]
        remap_mp[1][new_dp_list[dp]] = mp_v[dp]
        remap_mp[2][new_dp_list[dp]] = mp_left[dp]
        remap_mp[3][new_dp_list[dp]] = mp_top[dp]
        remap_mp[4][new_dp_list[dp]] = mp_height[dp]
        remap_mp[5][new_dp_list[dp]] = mp_width[dp]

    return remap_mp


def extract_find_mp_and_find_mp_10m_no_order(findmp_path):
    input_mpxy = np.loadtxt(findmp_path, delimiter=',', skiprows=0)

    lthw_map = np.zeros((4, TOTAL_DP_NUM))

    for dp in range(TOTAL_DP_NUM):
        lthw_map[0][dp] = input_mpxy[dp][0]
        lthw_map[1][dp] = input_mpxy[dp][1]
        lthw_map[2][dp] = input_mpxy[dp][2]
        lthw_map[3][dp] = input_mpxy[dp][3]

    return lthw_map


def raw2mpxy_main(bmp_path, output_dir_path, mpxy_path, find_mp_path, find_mp10_path):
    fig = plt.figure()

    if not Path(output_dir_path).exists():
        Path(output_dir_path).mkdir(exist_ok=True, parents=True)

    # [0]u,[1]v,[2]left,[3]top,[4]height,[5]width
    remap_mp = extract_mp_size_and_loc(mpxy_path)
    remap_mp_u = remap_mp[0]
    remap_mp_v = remap_mp[1]
    remap_mp_left = remap_mp[2]
    remap_mp_top = remap_mp[3]
    remap_mp_height = remap_mp[4]
    remap_mp_width = remap_mp[5]

    # Check if exceed 15 * 3x3
    size_arr = np.zeros(4, dtype=int)
    for dp in range(TOTAL_DP_NUM):
        mp_area = remap_mp[4][dp] * remap_mp[5][dp]
        if mp_area == 4:        # 2x2
            size_arr[0] += 1
        elif mp_area == 9:        # 3x3
            size_arr[3] += 1
        elif mp_area == 6 and remap_mp[4][dp] == 2:        # 2x3
            size_arr[1] += 1
        elif mp_area == 6 and remap_mp[4][dp] == 3:        # 3x2
            size_arr[2] += 1
        else:
            print("$$$ -> WARNING: Invalid mp_size")
    print(f"$$$ -> count (MP Type 0) 2x2 = {size_arr[0]}")
    print(f"$$$ -> count (MP Type 1) 2x3 = {size_arr[1]}")
    print(f"$$$ -> count (MP Type 2) 3x2 = {size_arr[2]}")
    print(f"$$$ -> count (MP Type 3) 3x3 = {size_arr[3]}")
    if sum(size_arr) == TOTAL_DP_NUM:
        print(f"$$$ -> total count = {sum(size_arr)}\n$$$ -> total count correct")
    else:
        print(f"$$$ -> WRONG total count = {sum(size_arr)}")

    if size_arr[3] > 15:
        print(f"\n$$$ -> WARNING: [3x3] count (= {size_arr[3]}) exceeds 15\n")

    output_png_name = "1_peaks_UV_as_input_float.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, remap_mp_u, remap_mp_v, remap_mp_height, remap_mp_width, output_png_path, output_png_name, bmp_path, False, True, False)

    output_png_name = "4_export_mpxy_XY_final_int.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, remap_mp_left, remap_mp_top, remap_mp_height, remap_mp_width, output_png_path, output_png_name, bmp_path, True, False, False)

    output_png_name = "4_export_mpxy_XY_final_int_ENHANCED_CONST.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, remap_mp_left, remap_mp_top, remap_mp_height, remap_mp_width, output_png_path, output_png_name, bmp_path, True, False, True)

    output_png_name = "4_export_mpxy_XY_final_int_ENHANCED_CONST_MP+2.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, remap_mp_left + 1, remap_mp_top, remap_mp_height, remap_mp_width, output_png_path, output_png_name, bmp_path, True, False, True)

    # find_mp and find_mp10
    find_mp_map = extract_find_mp_and_find_mp_10m_no_order(find_mp_path)
    find_mp_map_x = find_mp_map[0]
    find_mp_map_y = find_mp_map[1]
    find_mp_map_height = find_mp_map[2]
    find_mp_map_width = find_mp_map[3]

    find_mp10_map = extract_find_mp_and_find_mp_10m_no_order(find_mp10_path)
    find_mp10_map_x = find_mp10_map[0]
    find_mp10_map_y = find_mp10_map[1]
    find_mp10_map_height = find_mp10_map[2]
    find_mp10_map_width = find_mp10_map[3]

    output_png_name = "2_find_mp_int.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, find_mp_map_x, find_mp_map_y, find_mp_map_height, find_mp_map_width, output_png_path, output_png_name, bmp_path, False, False, False)
    output_png_name = "3_find_mp_10m_shift_projected_offset_x_int.png"
    output_png_path = os.path.join(output_dir_path, output_png_name)
    plot_intensity_with_mpxy(fig, find_mp10_map_x, find_mp10_map_y, find_mp10_map_height, find_mp10_map_width, output_png_path, output_png_name, bmp_path, False, False, False)

    plt.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--intensity-bmp")
    parser.add_argument("--mpxy-path")
    parser.add_argument("--output-dir")
    parser.add_argument("--find-mp-csv")
    parser.add_argument("--find-mp-10m-csv")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.intensity_bmp is not None

    intensity_bmp_path = os.path.join(os.getcwd(), args.intensity_bmp)
    mp_csv_path = os.path.join(os.getcwd(), args.mpxy_path)
    output_path = os.path.join(os.getcwd(), args.output_dir)

    find_mp_csv_path = os.path.join(os.getcwd(), args.find_mp_csv)
    find_mp10_csv_path = os.path.join(os.getcwd(), args.find_mp_10m_csv)

    raw2mpxy_main(intensity_bmp_path, output_path, mp_csv_path, find_mp_csv_path, find_mp10_csv_path)








