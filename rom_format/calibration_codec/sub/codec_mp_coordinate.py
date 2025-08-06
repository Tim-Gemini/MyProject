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
from math import ceil

_formatting_header = "<HBBBB"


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
    assert 'REF_setting' in obj
    assert 'REF_EN' in obj['REF_setting']
    assert 'SC_CALC_EN' in obj['REF_setting']
    assert 'AUTO_ZERO_MODE' in obj['REF_setting']
    assert 'VBD_setting' in obj
    assert 'VBDSEL' in obj['VBD_setting']
    assert 'REF_size' in obj
    assert 'REF_coordinates' in obj
    assert 'MP_size' in obj
    assert 'MP_coordinates' in obj
    assert 'hist_builder' in obj
    assert 'REF' in obj['hist_builder']
    assert 'MP' in obj['hist_builder']

    number_of_channel = obj['number_of_channel']
    number_of_total_mps = number_of_channel * obj['number_of_lines_per_channel'] * obj['number_of_MPs_per_line']
    length_of_ref_size = ceil(number_of_channel/4)
    length_of_ref_coordinate = number_of_channel*2
    length_of_mp_size = ceil(number_of_total_mps/4)
    length_of_mp_coordinate = number_of_total_mps*2
    assert len(obj['REF_size']) == number_of_channel
    assert len(obj['REF_coordinates']) == number_of_channel
    assert len(obj['MP_size']) == number_of_total_mps
    assert len(obj['MP_coordinates']) == number_of_total_mps
    assert len(obj['hist_builder']['REF']) == number_of_channel
    assert len(obj['hist_builder']['MP']) == number_of_total_mps

    formatting_string = _formatting_header
    formatting_string += '4B'                                                   # REF setting
    formatting_string += 'B'                                                    # VBD setting
    formatting_string += '{}B'.format(length_of_ref_size)                       # REF size
    formatting_string += '{}B'.format(length_of_ref_coordinate)                 # REF coordinate
    formatting_string += '{}B'.format(length_of_mp_size)                        # MP size
    formatting_string += '{}B'.format(length_of_mp_coordinate)                  # MP coordinate
    formatting_string += '{}B'.format(number_of_total_mps+number_of_channel)   # HB(MPs+REF)

    REF_EN = obj['REF_setting']['REF_EN']
    SC_CALC_EN = obj['REF_setting']['SC_CALC_EN']
    AUTO_ZERO_MODE = obj['REF_setting']['AUTO_ZERO_MODE']
    ref_setting = [0x00]*4
    ref_setting[0] = REF_EN
    ref_setting[1] = SC_CALC_EN
    ref_setting[3] = AUTO_ZERO_MODE

    VBDSEL = obj['VBD_setting']['VBDSEL']
    vbd_setting = VBDSEL

    ref_size = list()
    for i in range(length_of_ref_size):
        value = 0
        for j, en in enumerate(obj['REF_size'][i*4:i*4+4]):
            value += en << j*2
        ref_size.append(value)

    ref_coordinate = list()
    for i in range(number_of_channel):
        x, y = obj['REF_coordinates'][i]
        ref_coordinate.append(x)
        ref_coordinate.append(y)

    mp_size = list()
    for i in range(length_of_mp_size):
        value = 0
        for j, en in enumerate(obj['MP_size'][i*4:i*4+4]):
            value += en << j*2
        mp_size.append(value)

    mp_coordinate = list()
    for i in range(number_of_total_mps):
        x, y = obj['MP_coordinates'][i]
        mp_coordinate.append(x)
        mp_coordinate.append(y)

    hist_builder = list()
    for var in obj['hist_builder']['MP']:
        hist_builder.append(var)
    for var in obj['hist_builder']['REF']:
        hist_builder.append(var)

    output = pack(formatting_string,
                  calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                  obj['coding_version'],
                  number_of_channel,
                  obj['number_of_lines_per_channel'],
                  obj['number_of_MPs_per_line'],
                  *ref_setting,
                  vbd_setting,
                  *ref_size,
                  *ref_coordinate,
                  *mp_size,
                  *mp_coordinate,
                  *hist_builder)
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
    length_of_ref_size = ceil(number_of_channel/4)
    length_of_ref_coordinate = number_of_channel*2
    length_of_mp_size = ceil(number_of_total_mps/4)
    length_of_mp_coordinate = number_of_total_mps*2
    formatting_string = '<4B'                                                   # REF setting
    formatting_string += 'B'                                                    # VBD setting
    formatting_string += '{}B'.format(length_of_ref_size)                       # REF size
    formatting_string += '{}B'.format(length_of_ref_coordinate)                 # REF coordinate
    formatting_string += '{}B'.format(length_of_mp_size)                        # MP size
    formatting_string += '{}B'.format(length_of_mp_coordinate)                  # MP coordinate
    formatting_string += '{}B'.format(number_of_total_mps+number_of_channel)    # HB(MPs+REF)

    data = unpack(formatting_string, packed[calcsize(_formatting_header):])

    ref_setting = data[0:4]
    REF_EN = ref_setting[0]
    SC_CALC_EN = ref_setting[1]
    AUTO_ZERO_MODE = ref_setting[3]

    vbd_setting = data[4:5]
    VBDSEL = vbd_setting[0]

    pos = 5
    ref_size = list()
    for var in data[pos:pos+length_of_ref_size]:
        for j in range(4):
            value = (var >> j*2) & 0b00000011
            ref_size.append(value)
    ref_size = ref_size[0:number_of_channel]
    pos += length_of_ref_size

    ref_coordinate = np.array(data[pos:pos+length_of_ref_coordinate], np.uint8).reshape(-1, 2).tolist()
    pos += length_of_ref_coordinate

    mp_size = list()
    for var in data[pos:pos+length_of_mp_size]:
        for j in range(4):
            value = (var >> j*2) & 0b00000011
            mp_size.append(value)
    mp_size = mp_size[0:number_of_total_mps]
    pos += length_of_mp_size

    mp_coordinate = np.array(data[pos:pos+length_of_mp_coordinate], np.uint8).reshape(-1, 2).tolist()
    pos += length_of_mp_coordinate

    mp_hist_builder = data[pos:pos+number_of_total_mps]
    pos += number_of_total_mps

    ref_hist_builder = data[pos:]

    return {
        'coding_version': coding_version,
        'number_of_channel': number_of_channel,
        'number_of_lines_per_channel': number_of_lines_per_channel,
        'number_of_MPs_per_line': number_of_mps_per_line,
        'REF_setting': {
            'REF_EN': REF_EN,
            'SC_CALC_EN': SC_CALC_EN,
            'AUTO_ZERO_MODE': AUTO_ZERO_MODE
        },
        'VBD_setting': {
            'VBDSEL': VBDSEL,
        },
        'REF_size': ref_size,
        'REF_coordinates': ref_coordinate,
        'MP_size': mp_size,
        'MP_coordinates': mp_coordinate,
        'hist_builder': {
            'REF': ref_hist_builder,
            'MP': mp_hist_builder,
        }
    }
