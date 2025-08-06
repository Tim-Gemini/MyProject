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

ips_mode_name = ["20m_SH_12B_30FPS",
                 "20m_SL_12B_30FPS",
                 "30m_SH_12B_15FPS",
                 "30m_SH_12B_30FPS",
                 "30m_SH_6B_30FPS",
                 "40m_SH_12B_15FPS"]
campus_mode_name = ["7p5m_H",
                    "7p5m_L",
                    "R20m_1B_H",
                    "R20m_1B_L",
                    "R20m_4B_H"]
qualcomm_mode_name = ["7p5m_H",
                      "7p5m_L"]

import csv

import time
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from PIL import Image, ImageDraw, ImageFont

TOTAL_DP_NUM = 576
DIFF_PLOT_RANGE = 200
LARGE_FONT = 10
SMALL_FONT = 8
UPPER_SPEC = 127
LOWER_SPEC = -128
SPEED_OF_LIGHT = 299792458      # m/s

NEW_DP_ORDER = []
for dp in range(TOTAL_DP_NUM):
    if int(dp / 24) % 4 == 2:
        new_dp = 24 * (int(dp / 24) - 1) + (dp % 24)
    elif int(dp / 24) % 4 == 1:
        new_dp = 24 * (int(dp / 24) + 1) + (dp % 24)
    else:
        new_dp = dp
    NEW_DP_ORDER.append(new_dp)

def plot_line_map(shift_data_array, ds_shift, image_path, image_name):
    fig = Figure()
    FigureCanvas(fig)
    ax1 = fig.subplots(1, 1)

    # Titles
    ax1.set_title("{}".format(image_name), fontsize=LARGE_FONT)
    ax1.set_xlim(0, TOTAL_DP_NUM)
    if image_name[8:12] == "Diff":
        ax1.set_ylabel('Shift Error Difference [ps]')
    elif "Svm" in image_name:
        ax1.set_ylabel('SVM Target Radial [ps]')
    elif "Ranging" in image_name:
        ax1.set_ylabel('Ranging Radial [ps]')
    elif "RadialError" in image_name:
        ax1.set_ylabel('Radial Error [ps]')
    else:
        ax1.set_ylabel('Shift Error [ps]')
    ax1.set_xlabel('DP')

    # Ticks
    ax1.tick_params(top=False, labeltop=False, bottom=True, labelbottom=True)
    ax1.tick_params(which='major', width=1.00, length=5)
    ax1.tick_params(which='minor', width=0.75, length=2.5)

    # x-axis ticks (DP number)
    x_major_tick = 48
    x_minor_tick = 24
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(x_major_tick))
    ax1.xaxis.set_minor_locator(ticker.MultipleLocator(x_minor_tick))

    if image_name[8:12] == "Diff":
        ax1.set_ylim(-DIFF_PLOT_RANGE, DIFF_PLOT_RANGE)

        # Y-axis ticks (Shift Error Diff)
        y_major_tick = 50
        y_minor_tick = 10
        ax1.yaxis.set_major_locator(ticker.MultipleLocator(y_major_tick))
        ax1.yaxis.set_minor_locator(ticker.MultipleLocator(y_minor_tick))

        # [-128, 127] horizontal lines
        y = UPPER_SPEC
        ax1.axhline(y=y, linewidth=1.0, linestyle="-", color='gray', label='127', zorder=0)
        ax1.text(x=TOTAL_DP_NUM - 20, y=y, s=f"{int(y):+}", ha="center", va="bottom", fontsize=SMALL_FONT, color="black")
        y = LOWER_SPEC
        ax1.axhline(y=y, linewidth=1.0, linestyle="-", color='gray',label='-128', zorder=0)
        ax1.text(x=TOTAL_DP_NUM - 20, y=y, s=f"{int(y):+}", ha="center", va="bottom", fontsize=SMALL_FONT, color="black")

        # Result
        x = TOTAL_DP_NUM - 40
        y = DIFF_PLOT_RANGE * (x/TOTAL_DP_NUM)
        if np.max(shift_data_array) <= UPPER_SPEC and np.min(shift_data_array) >= LOWER_SPEC:
            ax1.text(x=x, y=y, s=f"Result: PASS", ha="right", va="top",
                     fontsize=LARGE_FONT, color="black", bbox={"facecolor": "springgreen", "alpha": 0.9, "pad": 2})
        else:
            ax1.text(x=x, y=y, s=f"Result: FAIL", ha="right", va="top",
                     fontsize=LARGE_FONT, color="black", bbox={"facecolor": "salmon", "alpha": 0.9, "pad": 2})

    # if "Svm" in image_name:
        # ax1.set_ylim(400, 1000)

    # Edge DP vertical line indicator
    for x in range(0, TOTAL_DP_NUM, 24):
        ax1.axvline(x=x, linewidth=0.8, linestyle="--", color='lightgray', label='127', zorder=0)

    # Line Plot Max
    x_min = -1
    x_max = TOTAL_DP_NUM
    y = np.max(shift_data_array)
    ax1.hlines(y=y, xmin=x_min, xmax=x_max, linewidth=1.0, linestyle="--", color='black', zorder=2)
    ax1.text(x=int(TOTAL_DP_NUM/2), y=y, s=f"Max = {int(y)}", ha="center", va="bottom",
             fontsize=LARGE_FONT, color="black", bbox={"facecolor": "turquoise", "alpha": 0.9, "pad": 2})

    # Line Plot Min
    x_min = -1
    x_max = TOTAL_DP_NUM
    y = np.min(shift_data_array)
    ax1.hlines(y=y, xmin=x_min, xmax=x_max, linewidth=1.0, linestyle="--", color='black', zorder=2)
    ax1.text(x=int(TOTAL_DP_NUM/2), y=y, s=f"Min = {int(y)}", ha="center", va="bottom",
             fontsize=LARGE_FONT, color="black", bbox={"facecolor": "aquamarine", "alpha": 0.9, "pad": 2})

    # Print ds_shift
    if "shiftErr" in image_name:
        y = np.max(shift_data_array)
        ax1.text(x=int(TOTAL_DP_NUM * 0.75), y=y, s=f"ds = 0x{ds_shift:02x}", ha="center", va="bottom",
                 fontsize=LARGE_FONT, color="black", bbox={"facecolor": "lightgray", "alpha": 0.9, "pad": 2})

    ax1.plot(range(len(shift_data_array)), shift_data_array, linewidth=1.0, zorder=1)
    fig.savefig(image_path, dpi=400)

def is_shift_err_diff_fail(shift_err_diff_data):
    ret = 1
    for i in range(len(shift_err_diff_data)):
        if shift_err_diff_data[i] > UPPER_SPEC or shift_err_diff_data[i] < LOWER_SPEC:
            ret = 0
    return ret

def which_mp_fail(shift_err_diff_data):
    ret = []
    fail_flag = False
    for i in range(len(shift_err_diff_data)):
        if shift_err_diff_data[i] > UPPER_SPEC or shift_err_diff_data[i] < LOWER_SPEC:
            fail_flag = True
            text = f"MP{i} ({int(shift_err_diff_data[i])})"
            ret.append(text)
    if not fail_flag:
        ret.append("None")
    return ret

def reorder_mp(input_array):
    remap_array = np.zeros(TOTAL_DP_NUM)
    for idx in range(TOTAL_DP_NUM):
        remap_array[NEW_DP_ORDER[idx]] = input_array[idx]
    return remap_array

def find_nan(datas, thresh):
    map = np.isnan(datas)
    nan_counts = np.sum(map == True, axis=0)
    nan_addrs = np.where(nan_counts != 0)
    nans = {}
    nans['OK'] = {}
    nans['NG'] = {}
    for i in range(len(nan_addrs[0])):
        key = nan_addrs[0][i]
        nan_count = nan_counts[nan_addrs[0][i], nan_addrs[1][i]]
        if nan_count <= thresh:
            okng = 'OK'
        else:
            okng = 'NG'
        if not key in nans[okng]:
            nans[okng][key] = 0
        if nans[okng][key] < nan_count:
            nans[okng][key] = nan_count
    return nans

def nanmean(datas, nans, axis=0):
    if 0 == len(nans):
        return np.mean(datas, axis=axis)
    else:
        nanave = np.nanmean(datas, axis=axis)
        ave = np.mean(datas, axis=axis)
        for key in nans:
            ave[key] = nanave[key]
        return ave

def radial_mm_to_ps(input_array):
    return (input_array / SPEED_OF_LIGHT) * 10 ** (12 - 3) * 2

def read_and_process_frame(shift_err_path, shift_err_result, ds_shift_path, bins_calib_dir_path, svm_target_radial_array, input_mode_name, result_mode_output_dir_path):
    print(f"Start csv {shift_err_result}")
    input_csv_path = os.path.join(shift_err_path, shift_err_result)

    # Extract ranging_radial from ranging xyz
    mode_xyz_folder = [f for f in os.listdir(bins_calib_dir_path) if input_mode_name in f]
    mode_xyz_folder_path = os.path.join(bins_calib_dir_path, mode_xyz_folder[0])
    mode_xyz_folder_path = Path(mode_xyz_folder_path)
    xyz_data = np.array([np.loadtxt(x, delimiter=',') for x in list(mode_xyz_folder_path.glob('XYZ_*.csv'))])
    # xyz_data[xyz_data[:, :, -1] == 0, :] = np.nan  # replace 0 to nan
    # nans = find_nan(xyz_data, 2)
    xyz_ave = np.mean(xyz_data, axis=0)
    ranging_radial_array_mm = calc_radial(xyz_ave)
    ranging_radial_array = radial_mm_to_ps(ranging_radial_array_mm)

    # Extract ds_shift_val
    hex_values = []
    with open(ds_shift_path, 'r') as file:
        for line in file:
            if line[:2] == "DS":
                hex_values.append(line[-13:-11])

    bytes_int = [int(h, 16) for h in hex_values]
    ds_main_ref = (bytes_int[0] << 8) | bytes_int[1]
    ds_sub_ele = (bytes_int[2] << 8) | bytes_int[3]
    if ds_main_ref != ds_sub_ele:
        assert ds_main_ref == ds_sub_ele

    # Extract shift_err
    shift_err_data_tmp = np.loadtxt(input_csv_path, delimiter=',')

    # Reorder from 0213 to 0123
    shift_err_data = reorder_mp(shift_err_data_tmp)

    # 1st-order difference
    shift_err_diff_data = shift_err_data[1:] - shift_err_data[:-1]

    # Plot shift_err
    output_result_name = shift_err_result[14:-4]    # Folder name ~ Mode name
    output_png_name = "shiftErr_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(shift_err_data, ds_main_ref, output_png_path, output_png_name)

    # Plot shift_err_diff
    output_png_name = "shiftErrDiff_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(shift_err_diff_data, ds_main_ref, output_png_path, output_png_name)

    # Plot ranging_radial (Self-cal)
    output_png_name = "inRangingRadial_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(ranging_radial_array, ds_main_ref, output_png_path, output_png_name)

    # Plot svm_target_radial (Self-cal)
    output_png_name = "inSvmTargetRadial_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(svm_target_radial_array, ds_main_ref, output_png_path, output_png_name)

    # Plot radial_error (Self-cal)
    radial_error_array = ranging_radial_array - svm_target_radial_array
    output_png_name = "outRadialError_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(radial_error_array, ds_main_ref, output_png_path, output_png_name)

    # Plot shift_err (Self-cal)
    radial_error_array = ranging_radial_array - svm_target_radial_array
    output_png_name = "outShiftErr_{}.png".format(output_result_name)
    output_png_path = os.path.join(result_mode_output_dir_path, output_png_name)
    plot_line_map(radial_error_array, ds_main_ref, output_png_path, output_png_name)

    # Append each mode PASS/FAIL result to csv
    is_fail = is_shift_err_diff_fail(shift_err_diff_data)
    result = [output_result_name, is_fail]
    result_csv_path = os.path.join(result_mode_output_dir_path, "Result.csv")
    with open(result_csv_path, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(result)

    # Append each mode MP_Fail_List result to csv
    fail_list = which_mp_fail(shift_err_diff_data)
    result = [output_result_name, fail_list]
    list_csv_path = os.path.join(result_mode_output_dir_path, "Fail_MP_List.csv")
    with open(list_csv_path, mode='a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(result)

def create_plot_process(shift_err_path, shift_err_result, ds_shift_path, offset_bins_calib_path, svm_target_radial, input_mode_name, result_mode_output_dir_path):
    p = Process(target=read_and_process_frame, args=(shift_err_path, shift_err_result, ds_shift_path, offset_bins_calib_path, svm_target_radial, input_mode_name, result_mode_output_dir_path))
    p.start()
    return p

def draw_grid(input_image_path, input_dir_name, output_dir_path, sorted_mode_result, mode_names):
    # Draw grid image
    image_folder = input_image_path
    print(image_folder)
    image_files = sorted(image_folder.glob("*.png"))  # sort for reproducible order
    if not image_files:
        raise SystemExit("No PNG files found!")

    # Grid title
    title_text = input_dir_name
    title_h = 400
    subtitle_text = mode_names
    subtitle_h = 200
    font_path = "arial.ttf"  # Change if needed

    # Load images
    n = len(image_files)
    if n % 5 != 0:
        raise ValueError("Number of images must be divisible by 5 for 5-row layout.")

    fifth = n // 5
    row1_files = image_files[:fifth]
    row2_files = image_files[fifth:2 * fifth]
    row3_files = image_files[2 * fifth:3 * fifth]
    row4_files = image_files[3 * fifth:4 * fifth]
    row5_files = image_files[4 * fifth:]

    row1_images = [Image.open(f) for f in row1_files]
    row2_images = [Image.open(f) for f in row2_files]
    row3_images = [Image.open(f) for f in row3_files]
    row4_images = [Image.open(f) for f in row4_files]
    row5_images = [Image.open(f) for f in row5_files]

    # Calculate grid image size
    w, h = row1_images[0].size  # Assume all images are the same size
    grid_w = fifth * w
    grid_h = title_h + subtitle_h + 5 * h  # 5 rows

    # Create grid image
    canvas = Image.new("RGB", (grid_w, grid_h), color="white")
    draw = ImageDraw.Draw(canvas)

    # Load fonts
    title_font = ImageFont.truetype(font_path, size=200)
    subtitle_font = ImageFont.truetype(font_path, size=150)

    # Draw title
    bbox = draw.textbbox((0, 0), title_text, font=title_font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text(
        ((grid_w - text_w) // 2, (title_h - text_h) // 2),
        title_text,
        fill="black",
        font=title_font
    )

    # Draw subtitle background boxes
    pad = 60
    subtitle_bg_color_gray = "#e0e0e0"
    subtitle_bg_color_green = "#C8FFB3"
    subtitle_bg_color_red = "#FF6B5E"

    for i in range(fifth):
        subtitle = subtitle_text[i] if i < len(subtitle_text) else f"Col {i + 1}"
        bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        x_center = i * w + w // 2
        x_text = x_center - text_w // 2
        y_text = title_h + (subtitle_h - text_h) // 2

        rect_x0 = x_text - pad
        rect_y0 = y_text - pad
        rect_x1 = x_text + text_w + pad
        rect_y1 = y_text + text_h + pad

        if sorted_mode_result[i] == 0:
            color = subtitle_bg_color_red
        else:
            color = subtitle_bg_color_green
        draw.rectangle((rect_x0, rect_y0, rect_x1, rect_y1), fill=color)
        draw.text((x_text, y_text), subtitle, fill="black", font=subtitle_font)

    # Paste images to grid
    for i in range(fifth):
        x = i * w
        y1 = title_h + subtitle_h
        y2 = y1 + h
        y3 = y2 + h
        y4 = y3 + h
        y5 = y4 + h

        canvas.paste(row1_images[i], (x, y1))  # Row 1
        canvas.paste(row2_images[i], (x, y2))  # Row 2
        canvas.paste(row3_images[i], (x, y3))  # Row 3
        canvas.paste(row4_images[i], (x, y4))  # Row 4
        canvas.paste(row5_images[i], (x, y5))  # Row 5

    # Save grid image
    out_path_name = f"{input_dir_name}.png"
    out_path = Path(os.path.join(output_dir_path,out_path_name))
    canvas.save(out_path, optimize=True)
    print(f"Saved: {out_path.resolve()}")


def shifterr2grid_with_svm_main(raw_data_dir_path, offset_dir_path, svm_dir_path, output_dir_path, is_batch, mode_names, calib_target):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record

    # Process svm_target_radial
    svm_data = svm_load_result(svm_dir_path)
    svm_xyz = svm_calc_target(svm_data, calib_target)
    remap_svm_xyz = np.zeros((TOTAL_DP_NUM, 3))
    for idx in range(TOTAL_DP_NUM):
        remap_svm_xyz[NEW_DP_ORDER[idx]] = svm_xyz[idx]
    svm_target_radial_mm = calc_radial(remap_svm_xyz)
    svm_target_radial = radial_mm_to_ps(svm_target_radial_mm)

    # Process ranging_radial
    offset_bins_calib_path = Path(offset_dir_path) / "input\\bins_calib"
    print(f"offset_bins_calib_path = {offset_bins_calib_path}")

    # Batch processing
    if is_batch != 0:
        sub_folders = [f for f in os.listdir(raw_data_dir_path)]
        # # for each SN folder
        # for sub_folder in sub_folders:
        #     sub_folder_path = os.path.join(raw_data_dir_path, sub_folder)
        #
        #     output_sub_dir_path = os.path.join(output_dir_path, sub_folder)
        #     if not Path(output_sub_dir_path).exists():
        #         Path(output_sub_dir_path).mkdir(exist_ok=True, parents=True)
        #
        #     # Extract DS_Shift_Val
        #     ds_shift_path = os.path.join(sub_folder_path, "result2json\\input")
        #     ds_shift_files = [f for f in os.listdir(ds_shift_path)  if f.endswith(".def") and "ds_shift_val" in f]
        #     ds_shift_paths = []
        #     for ds_shift_file in ds_shift_files:
        #         ds_shift_file_path = os.path.join(ds_shift_path, ds_shift_file)
        #         ds_shift_paths.append(ds_shift_file_path)
        #     # Extract Shift Err
        #     shift_err_path = os.path.join(sub_folder_path, "offset\\output\\calib")
        #     shift_err_results = [f for f in os.listdir(shift_err_path) if f.endswith(".csv") and "shiftErrCoef" in f]
        #
        #     # Clean csv file to write result
        #     result_csv_path = os.path.join(output_sub_dir_path, "Result.csv")
        #     if Path(result_csv_path).exists():
        #         Path(result_csv_path).unlink()
        #
        #     list_csv_path = os.path.join(output_sub_dir_path, "Fail_MP_List.csv")
        #     if Path(list_csv_path).exists():
        #         Path(list_csv_path).unlink()
        #
        #     if len(shift_err_results) == len(ds_shift_files) and shift_err_results:
        #         processes = []
        #         for i in range(len(shift_err_results)):
        #             p = create_plot_process(shift_err_path, shift_err_results[i], ds_shift_paths[i], output_sub_dir_path)
        #             processes.append(p)
        #
        #         for p in processes:
        #             p.join()
        #
        #     # Read back result csv
        #     read_csv_data = []
        #     with open(result_csv_path, mode='r', newline='') as f:
        #         reader = csv.reader(f)
        #         for row in reader:
        #             mode_name = row[0]
        #             mode_result = int(row[1])
        #             read_csv_data.append((mode_name, mode_result))
        #
        #     sorted_input_data = sorted(read_csv_data, key=lambda x: x[0])
        #     sorted_mode_result = [x[1] for x in sorted_input_data]
        #     print(sorted_mode_result)
        #
        #     # Draw grid image
        #     input_folder_path = Path(output_dir_path) / sub_folder
        #     output_folder_path = output_dir_path
        #     draw_grid(input_folder_path, sub_folder, output_folder_path, sorted_mode_result, mode_names)

    # Single sample_data processing
    else:
        sample_data_folder_path = Path(raw_data_dir_path).parent
        output_sub_dir_path = os.path.join(output_dir_path, "shifterr")
        if not Path(output_sub_dir_path).exists():
            Path(output_sub_dir_path).mkdir(exist_ok=True, parents=True)

        # Clean csv file to write result
        result_csv_path = os.path.join(output_sub_dir_path, "Result.csv")
        if Path(result_csv_path).exists():
            Path(result_csv_path).unlink()

        list_csv_path = os.path.join(output_sub_dir_path, "Fail_MP_List.csv")
        if Path(list_csv_path).exists():
            Path(list_csv_path).unlink()

        # Extract DS_Shift_Val
        # ds_shift_path = os.path.join(sub_folder_path, "result2json\\input")
        ds_shift_path = Path(sample_data_folder_path) / "result2json\\input"
        ds_shift_files = [f for f in os.listdir(ds_shift_path) if f.endswith(".def") and "ds_shift_val" in f]
        ds_shift_paths = []
        for ds_shift_file in ds_shift_files:
            ds_shift_file_path = os.path.join(ds_shift_path, ds_shift_file)
            ds_shift_paths.append(ds_shift_file_path)
        # Extract Shift Err
        shift_err_path = Path(offset_dir_path) / "output\\calib"
        shift_err_results = [f for f in os.listdir(shift_err_path) if f.endswith(".csv") and "shiftErrCoef" in f]

        print(f"len(shift_err_results) = {len(shift_err_results)}")
        print(f"len(ds_shift_files) = {len(ds_shift_files)}")

        if len(shift_err_results) == len(ds_shift_files) and shift_err_results:
            serial_number = shift_err_results[0][14:24]
            grid_name = serial_number + "_30-frame-ave"
            processes = []
            for i in range(len(shift_err_results)):
                input_mode_name = shift_err_results[i][26:-4]
                p = create_plot_process(shift_err_path, shift_err_results[i], ds_shift_paths[i], offset_bins_calib_path, svm_target_radial, input_mode_name, output_sub_dir_path)
                processes.append(p)

            for p in processes:
                p.join()

            # Read back result csv
            read_csv_data = []
            with open(result_csv_path, mode='r', newline='') as f:
                reader = csv.reader(f)
                for row in reader:
                    mode_name = row[0]
                    mode_result = int(row[1])
                    read_csv_data.append((mode_name, mode_result))

            sorted_input_data = sorted(read_csv_data, key=lambda x: x[0])
            sorted_mode_result = [x[1] for x in sorted_input_data]
            print(sorted_mode_result)

            # Draw grid image
            input_image_path = Path(output_sub_dir_path)
            output_image_path = output_dir_path
            if not Path(output_image_path).exists():
                Path(output_image_path).mkdir(exist_ok=True, parents=True)
            draw_grid(input_image_path, grid_name, output_image_path, sorted_mode_result, mode_names)

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--offset-dir")
    parser.add_argument("--svm-path")
    parser.add_argument("--output-dir")
    parser.add_argument("--calib-target")
    parser.add_argument("--project-name")
    parser.add_argument("--is-batch")
    parser.add_argument("--batch-input-dir")
    parser.add_argument("--batch-output-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.offset_dir is not None
    assert args.svm_path is not None
    assert args.output_dir is not None
    assert args.calib_target is not None
    assert args.is_batch is not None
    assert args.project_name is not None

    project = args.project_name

    project_code = 0
    if project == "CAMPUS":
        project_code = 1
        mode_name = campus_mode_name
    elif project == "QUALCOMM":
        project_code = 2
        mode_name = qualcomm_mode_name
    elif project == "IPS":
        project_code = 3
        mode_name = ips_mode_name
    else:
        assert project == "IPS" or project == "CAMPUS" or project == "QUALCOMM"

    is_batch_flag = int(args.is_batch)
    # Batch processing
    if is_batch_flag != 0:
        raw_data_path = os.path.join(os.getcwd(), args.batch_input_dir)
        offset_path = os.path.join(os.getcwd(), args.offset_dir)
        output_path = os.path.join(os.getcwd(), args.batch_output_dir)
    # Single sample_data processing
    else:
        raw_data_path = os.path.join(os.getcwd(), args.raw_data_dir)
        offset_path = os.path.join(os.getcwd(), args.offset_dir)
        output_path = os.path.join(os.getcwd(), args.output_dir)

    svm_path = os.path.join(os.getcwd(), args.svm_path)
    calib_target = int(args.calib_target)
    shifterr2grid_with_svm_main(raw_data_path, offset_path, svm_path, output_path, is_batch_flag, mode_name, calib_target)








