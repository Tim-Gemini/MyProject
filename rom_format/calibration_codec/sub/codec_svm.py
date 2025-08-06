# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
from struct import pack, unpack, calcsize
import numpy as np

# _number_of_dots = 576
# _formatting_header = "<HBBBhh{}B".format(int((_number_of_dots-1)*3))
_formatting_header = "<H4B"


def dumps(obj):
    """
    Pack object `obj` and return packed bytes

    Parameters
    ----------
    obj: dict
        The object to be serialized.

    Returns
    -------
    bytearray
        The packed bytes.

    Raises
    ------
    AssertionError
        An element is missing or doesn't have the expected size.
    """
    assert 'coding_version' in obj
    assert 'number_of_channel' in obj
    assert 'number_of_lines_per_channel' in obj
    assert 'number_of_MPs_per_line' in obj
    assert 'X/R' in obj
    assert 'Y/R' in obj

    number_of_total_mps = obj['number_of_channel'] * obj['number_of_lines_per_channel'] * obj['number_of_MPs_per_line']
    assert len(obj['X/R']) == number_of_total_mps
    assert len(obj['Y/R']) == number_of_total_mps

    formatting_string = _formatting_header
    formatting_string += 'hh{}B'.format((number_of_total_mps - 1)*3)

    # DP0
    int_x0 = int(obj['X/R'][0]*(2**15))
    int_y0 = int(obj['Y/R'][0]*(2**15))
    assert -2**15 <= int_x0 < 2**15      # int16 range check
    assert -2**15 <= int_y0 < 2**15

    # difference
    int_x = np.round(np.array(obj['X/R'])*(2**15)/2).astype(np.int16)
    int_y = np.round(np.array(obj['Y/R'])*(2**15)/2).astype(np.int16)
    diff_x = np.hstack([int_x[1:24] - int_x[0:23], int_x[24:]-int_x[:-24]])
    diff_y = np.hstack([int_y[1:24] - int_y[0:23], int_y[24:]-int_y[:-24]])
    assert -2**11 <= np.min(diff_x) and np.max(diff_x) < 2**11      # int12 range check
    assert -2**11 <= np.min(diff_y) and np.max(diff_y) < 2**11

    # compress
    compressed_data = []
    for x, y in zip(diff_x, diff_y):
        compressed_data.append((x & 0xFF0) >> 4)                            # bit7-0 : x[11:4]
        compressed_data.append(((x & 0x00F) << 4) | ((y & 0xF00) >> 8))     # bit7-0 : x[3:0], y[11:8]
        compressed_data.append(y & 0x0FF)                                   # bit7-0 : y[7:0]

    output = pack(formatting_string,
                  calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                  obj['coding_version'],
                  obj['number_of_channel'],
                  obj['number_of_lines_per_channel'],
                  obj['number_of_MPs_per_line'],
                  int_x0,
                  int_y0,
                  *compressed_data)
    return output


def loads(packed):
    """
    Unpack an object from `packed`.

    Parameters
    ----------
    packed: bytearray

    Returns
    -------
    dict or None
        The unpacked object or None.

    Raises
    ------
    AssertionError
    """
    _, coding_version, number_of_channel, number_of_lines_per_channel, number_of_mps_per_line = \
        unpack(_formatting_header, packed[0:calcsize(_formatting_header)])

    number_of_total_mps = number_of_channel * number_of_lines_per_channel * number_of_mps_per_line
    formatting_string = '<hh{}B'.format((number_of_total_mps-1)*3)
    unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])

    xr = [unpacked[0]]
    yr = [unpacked[1]]

    diff_x, diff_y = [0], [0]
    for u in [unpacked[n:n+3] for n in range(2, len(unpacked), 3)]:
        x = (u[0] << 4) | ((u[1] & 0xF0) >> 4)
        x = x if x < 2**11 else x - 2**12
        y = ((u[1] & 0x0F) << 8) | u[2]
        y = y if y < 2**11 else y - 2**12
        diff_x.append(x)
        diff_y.append(y)

    for i in range(1, 24):
        xr.append(xr[i-1]+2*diff_x[i])
        yr.append(yr[i-1]+2*diff_y[i])
    for i in range(24, len(diff_x)):
        xr.append(xr[i-24]+2*diff_x[i])
        yr.append(yr[i-24]+2*diff_y[i])

    xr = np.array(xr, np.float32) / (2**15)
    yr = np.array(yr, np.float32) / (2**15)

    assert xr.size == number_of_total_mps
    assert yr.size == number_of_total_mps

    return {
        'coding_version': coding_version,
        'number_of_channel': number_of_channel,
        'number_of_lines_per_channel': number_of_lines_per_channel,
        'number_of_MPs_per_line': number_of_mps_per_line,
        'X/R': xr.tolist(),
        'Y/R': yr.tolist(),
    }
