# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import numpy as np

bank2ch = [0, 6, 2, 8, 4, 10, 1, 7, 3, 9, 5, 11]


def get_selected_bank(peaks):
    peak_err_idx = 5
    peak_err = peaks[:, peak_err_idx, :]
    selected_bank = np.all(peak_err == 0, axis=0)

    # True(1) : selected bank
    # False(0) : not selected bank
    return selected_bank.astype(np.int32)


def get_ref_radial_depth(peaks, selected_bank=None):
    peak_rd_idx = 0
    peak_rd = peaks[:, peak_rd_idx, :]  # [frame, bank]

    sb = selected_bank
    if sb is None:
        sb = get_selected_bank(peaks)
    sb = sb.astype(bool)
    ref_radial_depth = peak_rd[:, sb].mean()
    return round(ref_radial_depth)


def calc_reserved_1(input_paths, output_path, en=1):
    paths = input_paths
    if isinstance(input_paths, str):
        paths = [input_paths]

    peaks = []
    for peak_path in paths:
        peak = np.loadtxt(peak_path, delimiter=',')
        peaks.append(peak)
    peaks = np.array(peaks)
    peaks = peaks[..., bank2ch]     # bank -> ch order
    ch_sel = get_selected_bank(peaks)
    radial = get_ref_radial_depth(peaks, ch_sel)

    print(f'enable: {en}')
    print(f'ch##_sel: {ch_sel}')
    print(f'radial: {radial}')

    with open(output_path, 'w') as fp:
        fp.write(f'AP_AutoZero_ENB,{en}\n')
        for ch, sel in enumerate(ch_sel):
            fp.write(f'ch{ch:02d}_sel,{sel}\n')
        fp.write(f'ref_radial_depth,{radial}\n')
