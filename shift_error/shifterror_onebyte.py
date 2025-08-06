#!Python3
# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2024 Sony Semiconductor Solutions
##

import math
import copy
import numpy as np

THRESH_MM = 10  # Allowable amount of correction [mm]
SPEED_OF_LIGHT = 299792458  # m/s
CORRECTION_THRESHOLD = math.floor((THRESH_MM / SPEED_OF_LIGHT) * 10 ** (12 - 3))  # Allowable amount of correction [psec]

# print("---THRESH_MM =", THRESH_MM, "mm")
# print("---CORRECTION_THRESHOLD =", CORRECTION_THRESHOLD, "ps")

DP_TABLE = (( 71,  24),
            ( 23,  48),
            (119,  72),
            ( 47,  96),
            (167, 120),
            ( 95, 144),
            (215, 168),
            (143, 192),
            (263, 216),
            (191, 240),
            (311, 264),
            (239, 288),
            (359, 312),
            (287, 336),
            (407, 360),
            (335, 384),
            (455, 408),
            (383, 432),
            (503, 456),
            (431, 480),
            (551, 504),
            (479, 528),
            (527, 552),
            ( -1,  -1))
CH_TABLE = (( 23,  24),
            ( 47,  48),
            ( 71,  72),
            ( 95,  96),
            (119, 120),
            (143, 144),
            (167, 168),
            (191, 192),
            (215, 216),
            (239, 240),
            (263, 264),
            (287, 288),
            (311, 312),
            (335, 336),
            (359, 360),
            (383, 384),
            (407, 408),
            (431, 432),
            (455, 456),
            (479, 480),
            (503, 504),
            (527, 528),
            (551, 552),
            ( -1,  -1))

def _collect_shift_errors(dp_shift_errors, i, i_1, force_change=False):
    def _min_check(v1, p1, v2, p2, TH):
        # print("---p1=",p1, ", p2=",p2, ", thr=", TH)
        # print("---v1[p1]=", v1[p1], ", v2[p2]", v2[p2])
        print(f"diff min = {v1[p1] - v2[p2]}")
        if v1[p1] - v2[p2] < TH:
            print(f' ----->  WARNING: unacceptable difference min. {v1[p1] - v2[p2]} = ' + str(v1[p1]) + f'(DP{p1})' +
                                                             ' - ' + str(v2[p2]) + f'(DP{p2})')
            return True
        else:
            return False
    def _max_check(v1, p1, v2, p2, TH):
        # print("---p1=", p1, ", p2=", p2, ", thr=", TH)
        # print("---v1[p1]=", v1[p1], ", v2[p2]", v2[p2])
        print(f"diff max = {v1[p1] - v2[p2]}")
        if v1[p1] - v2[p2] > TH:
            print(f' ----->  WARNING: unacceptable difference max. {v1[p1] - v2[p2]} = ' + str(v1[p1]) + f'(DP{p1})' +
                                                             ' - ' + str(v2[p2]) + f'(DP{p2})')
            return True
        else:
            return False
    new_dp_shift_errors = copy.copy(dp_shift_errors)
    diff = dp_shift_errors[i] - dp_shift_errors[i_1]
    DEF_MAX = 127
    DEF_MIN = -128
    if DEF_MAX < diff:
        # print("---diff > DEF_MAX | diff =", diff)
        if force_change:
            top = math.ceil((diff - DEF_MAX) / 2)
            btm = diff - top - DEF_MAX
            if CORRECTION_THRESHOLD < top or CORRECTION_THRESHOLD < btm:
                print('unacceptable amount of correction.', diff,
                      '=', str(dp_shift_errors[i])   + f'(DP{i})',
                      '-', str(dp_shift_errors[i_1]) + f'(DP{i_1})')
                return False, new_dp_shift_errors
            new_dp_shift_errors[i] = dp_shift_errors[i] - top
            # print("---new_dp_shift_errors[",i,"]","= dp_shift_errors[","i","] -", top)
            if not 0 == top:
                print(f'Correction value is -{top} = ' + str(dp_shift_errors[i]) + f'(DP{i})' +
                                            ' to ' + str(new_dp_shift_errors[i]) + f'(DP{i})')
            new_dp_shift_errors[i_1] = dp_shift_errors[i_1] + btm
            if not 0 == btm:
                print(f'Correction value is {btm} = ' + str(dp_shift_errors[i_1]) + f'(DP{i_1})' +
                                           ' to ' + str(new_dp_shift_errors[i_1]) + f'(DP{i_1})')
        # Check the difference between before and after the adjustment target
        if _min_check(dp_shift_errors, i+1,   new_dp_shift_errors, i,   DEF_MIN) or \
           _max_check(dp_shift_errors, i+1,   new_dp_shift_errors, i,   DEF_MAX) or \
           _min_check(dp_shift_errors, i_1-1, new_dp_shift_errors, i_1, DEF_MIN) or \
           _max_check(dp_shift_errors, i_1-1, new_dp_shift_errors, i_1, DEF_MAX):
            # Exceeded the allowable range of changes
            return False, new_dp_shift_errors
    elif diff < DEF_MIN:
        if force_change:
            top = math.ceil((DEF_MIN - diff) / 2)
            btm = -diff - top + DEF_MIN
            if CORRECTION_THRESHOLD < top or CORRECTION_THRESHOLD < btm:
                print('unacceptable amount of correction.', diff,
                      '=', str(dp_shift_errors[i])   + f'(DP{i})',
                      '-', str(dp_shift_errors[i_1]) + f'(DP{i_1})')
                return False, new_dp_shift_errors
            new_dp_shift_errors[i] = dp_shift_errors[i] + top
            if not 0 == top:
                print(f'Correction value is {top} = ' + str(dp_shift_errors[i]) + f'(DP{i})' +
                                           ' to ' + str(new_dp_shift_errors[i]) + f'(DP{i})')
            new_dp_shift_errors[i_1] = dp_shift_errors[i_1] - btm
            if not 0 == btm:
                print(f'Correction value is -{btm} = ' + str(dp_shift_errors[i_1]) + f'(DP{i_1})' +
                                            ' to ' + str(new_dp_shift_errors[i_1]) + f'(DP{i_1})')
        # Check the difference between before and after the adjustment target
        if _min_check(dp_shift_errors, i+1,   new_dp_shift_errors, i,   DEF_MIN) or \
           _max_check(dp_shift_errors, i+1,   new_dp_shift_errors, i,   DEF_MAX) or \
           _min_check(dp_shift_errors, i_1-1, new_dp_shift_errors, i_1, DEF_MIN) or \
           _max_check(dp_shift_errors, i_1-1, new_dp_shift_errors, i_1, DEF_MAX):
            # Exceeded the allowable range of changes
            return False, new_dp_shift_errors
    else:
        # No correction is needed.
        pass
    return True, new_dp_shift_errors

def force_change_1byte_error(dp_shift_errors, test=False):
    dp_shift_errors = dp_shift_errors.astype(np.int32)
    # tbl = CH_TABLE  # if input is CH order.
    tbl = DP_TABLE  # if input is DP order.
    tbl_i = 0
    for i in range(1, len(dp_shift_errors)-1):
        if tbl[tbl_i][1] == i:
            # print("---tbl[tbl_i][1]---", tbl[tbl_i][1])
            ret, new_dp_shift_errors = _collect_shift_errors(dp_shift_errors, tbl[tbl_i][1], tbl[tbl_i][0], force_change=True)
            tbl_i += 1
        else:
            ret, new_dp_shift_errors = _collect_shift_errors(dp_shift_errors, i, i-1, force_change=False)
        if not ret and not test:
            return False, dp_shift_errors

        # print old and new
        # print("---old_dp_shift_errors---", dp_shift_errors)
        # print("---new_dp_shift_errors---", new_dp_shift_errors)

        dp_shift_errors = new_dp_shift_errors
    return True, dp_shift_errors
