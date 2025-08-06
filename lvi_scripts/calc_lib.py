import numpy as np


sub_bank_order = [0, 2, 12, 14, 4, 6, 16, 18, 8, 10, 20, 22, 1, 3, 13, 15, 5, 7, 17, 19, 9, 11, 21, 23]
TOTAL_DP_NUM = 576
TOTAL_REF_NUM = 12
ROWS_PER_BANK = 50
SPEED_OF_LIGHT = 299792458      # m/s
PLOT_BIN_LEN = 26
REF_ORDER_ARRAY = [0, 6, 2, 8, 4, 10, 1, 7, 3, 9, 5, 11]

def compute_mp_order_array():
    mp_order_array = np.zeros(576, dtype=np.int32)
    for dp in range(576):
        bank = dp // 24
        offset = dp % 24
        mp_order_array[dp] = sub_bank_order[bank] * 24 + offset
    return mp_order_array

# Precompute once
MP_ORDER_ARRAY = compute_mp_order_array()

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

def extract_frame(full_frame):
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
            mp_x = little_to_big_four_byte(full_frame[i][604:608], exponent=19, fraction=2, signed=True)
            mp_x_array.append(mp_x[0])
            mp_y = little_to_big_four_byte(full_frame[i][608:612], exponent=19, fraction=2, signed=True)
            mp_y_array.append(mp_y[0])
            mp_z = little_to_big_four_byte(full_frame[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array.append(mp_z[0])
            mp_r = little_to_big_four_byte(full_frame[i][600:604], exponent=19, fraction=2, signed=False)
            mp_r_array.append(mp_r[0])
            mp_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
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
        if int(dp/24) % 4 == 2:
            new_dp = 24 * (int(dp/24) - 1) + (dp % 24)
        elif int(dp/24) % 4 == 1:
            new_dp = 24 * (int(dp/24) + 1) + (dp % 24)
        else:
            new_dp = dp
        new_dp_list.append(new_dp)

    remap_mp_size = np.zeros((2, TOTAL_DP_NUM))         # [0] = 576x height / [1] = 576x width
    for dp in range(TOTAL_DP_NUM):
        remap_mp_size[0][new_dp_list[dp]] = mp_height[dp]
        remap_mp_size[1][new_dp_list[dp]] = mp_width[dp]

    return remap_mp_size

def extract_valid_frame(full_frame):
    mp_z_array = []
    mp_h_array = []
    mp_bin_array = []
    mp_order_array = []
    dp_z_array = np.zeros(TOTAL_DP_NUM)
    dp_h_array = np.zeros(TOTAL_DP_NUM)
    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_z = little_to_big_four_byte(full_frame[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array.append(mp_z[0])
            mp_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array.append(mp_h[0])

            mp_bin = little_to_big_four_byte(full_frame[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            mp_bin_array.append(mp_bin)

    for dp in range(TOTAL_DP_NUM):
        true_sub_bank = sub_bank_order[int(dp / 24)]
        true_position = true_sub_bank * 24 + dp % 24
        mp_order_array.append(true_position)
    for i in range(TOTAL_DP_NUM):
        dp_z_array[mp_order_array[i]] = mp_z_array[i]
        dp_h_array[mp_order_array[i]] = mp_h_array[i]
    return dp_z_array, dp_h_array, mp_bin_array

def extract_valid_frame_numpy(full_frame):
    mp_z_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_h_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_bin_array = np.zeros((TOTAL_DP_NUM, 26), dtype=np.int32)

    valid_row_idx = 0

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:

            target_idx = MP_ORDER_ARRAY[valid_row_idx]

            mp_z = little_to_big_four_byte(full_frame[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array[target_idx] = mp_z[0]
            mp_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array[target_idx] = mp_h[0]
            mp_bin = little_to_big_four_byte(full_frame[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            mp_bin_array[target_idx] = mp_bin

            valid_row_idx += 1

    return mp_z_array, mp_h_array, mp_bin_array

def extract_frame_histogram(full_frame, bin_len):
    mp_z_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_peak_error_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_h_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_bin_array = np.zeros((TOTAL_DP_NUM, 26), dtype=np.int32)

    valid_row_idx = 0

    for i in range(600):
        if i % ROWS_PER_BANK >= 2:

            target_idx = MP_ORDER_ARRAY[valid_row_idx]

            mp_z = little_to_big_four_byte(full_frame[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array[target_idx] = mp_z[0]
            mp_peak_error = little_to_big_four_byte(full_frame[i][620:624], exponent=2, fraction=0, signed=False)
            mp_peak_error_array[target_idx] = mp_peak_error[0]
            mp_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array[target_idx] = mp_h[0]
            mp_bin = little_to_big_four_byte(full_frame[i][4: 4 + bin_len * 4], exponent=18, fraction=0, signed=False)
            mp_bin_array[target_idx] = mp_bin

            valid_row_idx += 1

    return mp_z_array, mp_peak_error_array, mp_h_array, mp_bin_array


def extract_valid_frame_numpy_with_ref(full_frame):
    mp_z_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_h_array = np.zeros(TOTAL_DP_NUM, dtype=np.float32)
    mp_bin_array = np.zeros((TOTAL_DP_NUM, 26), dtype=np.int32)
    ref_h_array = np.zeros(TOTAL_REF_NUM, dtype=np.float32)
    ref_r_array = np.zeros(TOTAL_REF_NUM, dtype=np.float32)

    valid_row_idx = 0

    for i in range(600):
        if i % ROWS_PER_BANK == 1:    # REF
            channel_idx = int(valid_row_idx / 48)
            target_idx = REF_ORDER_ARRAY[channel_idx]
            ref_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
            ref_h_array[target_idx] = ref_h[0]
            ref_r = little_to_big_four_byte(full_frame[i][600:604], exponent=19, fraction=2, signed=False)
            ref_r_array[target_idx] = ref_r[0]

        if i % ROWS_PER_BANK >= 2:    # MP

            target_idx = MP_ORDER_ARRAY[valid_row_idx]

            mp_z = little_to_big_four_byte(full_frame[i][612:616], exponent=19, fraction=2, signed=False)
            mp_z_array[target_idx] = mp_z[0]
            mp_h = little_to_big_four_byte(full_frame[i][616:620], exponent=22, fraction=2, signed=True)
            mp_h_array[target_idx] = mp_h[0]
            mp_bin = little_to_big_four_byte(full_frame[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            mp_bin_array[target_idx] = mp_bin

            valid_row_idx += 1

    # Temperature
    temp = full_frame[0][224] - 128

    return mp_z_array, mp_h_array, mp_bin_array, ref_h_array, ref_r_array, temp