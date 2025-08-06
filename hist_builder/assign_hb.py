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
from collections import deque
from hb_def import HB_Y_MIN, HB_Y_MAX, get_hb_orders
from enum import IntEnum
from MPxy_generator.make_mpxy_def import MPData
INVALID = 0xFF


class AZM(IntEnum):    # Auto Zero Mode
    MAIN_REF = 0
    SUB_REF = 1
    ELECTRICAL_REF = 2


def _assign_hb(mp_order, hb_order):

    in_mp_que = deque(mp_order)
    in_hb_que = deque(hb_order)

    out_hb = deque()
    while len(in_mp_que) != 0:
        mp = in_mp_que.popleft()

        while True:
            if len(in_hb_que) == 0:
                raise AssertionError

            hb = in_hb_que.popleft()
            if HB_Y_MIN[hb] <= mp <= HB_Y_MAX[hb]:
                out_hb.append(hb)
                break

    return np.array(out_hb)


def _assign_hb_without_sorting(mp_list, hb_order):
    """
    :param mp_list: unsorted mp list
    :param hb_order: 
    :return: return mp list after assigning hb back to unsorted order 
    """
    # sort y-axis
    ind = mp_list.argsort()
    mp_order = mp_list[ind]

    # assign
    hb_tmp = _assign_hb(mp_order, hb_order)

    # sort by input order (mp_list)
    hb_tmp = hb_tmp[ind.argsort()]

    return hb_tmp


def _assign_hb_including_invalid(mp_list, hb_order):
    """
    Invalid MP assign 0xFF to HB
    :param mp_list:
    :param hb_order:
    :return: assigning hb result 
    """
    assert isinstance(mp_list, np.ndarray)
    # pick up invalid MP
    ind = np.where(mp_list != INVALID)
    mp_list_valid = mp_list[ind]

    hb_valid = _assign_hb_without_sorting(mp_list_valid, hb_order)

    # set HB (invalid -> 0xFF, valid -> hb_valid)
    out_hb = np.full(mp_list.size, INVALID)
    out_hb[ind] = hb_valid

    return out_hb


def _get_mp_lists(dp_y, ref_y, ch_num, line_num, mp_num, use_ref):
    mp_array = dp_y.reshape(ch_num, -1)
    if use_ref:
        tmp = ref_y.reshape(ch_num, -1)
        mp_array = np.hstack([mp_array, tmp])

    mp_lists = []
    for mp1d in mp_array:
        if line_num == 1:
            mp_lists.append([mp1d])
        elif line_num == 2:
            mp_lists.append([mp1d[:mp_num], mp1d[mp_num:]])
        else:
            raise AssertionError(f'not supported line_num ({line_num})')

    return mp_lists


def _assign_hb_all(dp_y, ref_y, ch_num, line_num, mp_num, use_ref):
    hb_orders_per_lines = get_hb_orders(line_num, use_ref)
    mp_lists_all_ch = _get_mp_lists(dp_y, ref_y, ch_num, line_num, mp_num, use_ref)
    hb_data = []
    for ch_idx in range(ch_num):
        hbs = np.array([])
        for mp_lists, hb_orders in zip(mp_lists_all_ch[ch_idx], hb_orders_per_lines):
            hb_line = _assign_hb_including_invalid(mp_lists, hb_orders)
            hbs = np.hstack((hbs, hb_line))
        hb_data.append(hbs)
    hb_data = np.array(hb_data, np.int32)

    ref_hb = []
    dp_hb = []
    for hb_ch in hb_data:
        if use_ref:
            dp_hb.extend(hb_ch[:-1].tolist())
            ref_hb.append(hb_ch[-1])
        else:
            dp_hb.extend(hb_ch.tolist())

    return np.array(dp_hb, np.int32), np.array(ref_hb, np.int32)


def _assign_ref_hb_enable(ref_hb, hb_enable):
    return (hb_enable << 7) | ref_hb


def assign_hb_from_dict(data_dict, mode_design):
    # input data
    data = MPData(data_dict)

    # expand design
    ch_num = mode_design['Number_Of_Channels']
    line_num = mode_design['Number_Of_Lines_Per_Channel']
    mp_num = mode_design['Number_Of_MPs_Per_Line']
    auto_zero_mode = mode_design['AUTO_ZERO_MODE']

    # use ref data
    use_ref = False
    if auto_zero_mode == AZM.MAIN_REF:
        use_ref = True

    # assign HB number
    dp_hb, ref_hb = _assign_hb_all(data.dp_y, data.ref_y, ch_num, line_num, mp_num, use_ref)

    # update only REF HB number
    if auto_zero_mode == AZM.MAIN_REF:
        ref_hb_enable = np.empty(ch_num, np.int32)
        for n in range(ch_num):
            ref_hb_enable[n] = mode_design[f'Main_REF_HB_Enable_Disable_Flag_{n + 1:02d}']
        # assign Main REF HB enable/disable flag
        ref_hb = _assign_ref_hb_enable(ref_hb, ref_hb_enable)

    elif auto_zero_mode == AZM.SUB_REF or auto_zero_mode == AZM.ELECTRICAL_REF:
        # assign fixed value
        ref_hb = np.full(ch_num, 0b110001, dtype=np.int32)

    else:
        raise AssertionError

    data.dp_hb = dp_hb
    data.ref_hb = ref_hb

    return data.to_dict()

