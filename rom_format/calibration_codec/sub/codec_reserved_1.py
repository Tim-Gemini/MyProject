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
from math import ceil
import numpy as np

_formatting_header = "<HBB"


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
    assert 'parameters' in obj
    assert 'number_of_channel' in obj
    assert isinstance(obj['parameters'], list)

    formatting_string = _formatting_header
    number_of_parameters = len(obj['parameters'])
    data_length = int(ceil(obj['number_of_channel']/8.0))
    formatting_string += "B{}Bh".format(data_length)*number_of_parameters

    if obj['parameters']:
        data = []
        for o in obj['parameters']:
            assert 'AP_AutoZero_ENB' in o
            setting = o['AP_AutoZero_ENB'] & 0b00000001
            data.append(setting)

            assert 'selected_bank' in o
            assert len(o['selected_bank']) == obj['number_of_channel']

            selected_bank = np.array(o['selected_bank'])
            for i in range(data_length):
                s = i * 8
                e = i * 8 + 8
                sc = 0
                for shift, ch in enumerate(selected_bank[s:e]):
                    sc = sc | (ch << shift)
                data.append(sc)

            assert 'ref_radial_depth' in o
            data.append(o['ref_radial_depth'])

        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      len(obj['parameters']),       # number of parameters
                      *data)
    else:
        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      0)                            # number of parameters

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
    _, number_of_channel, number_of_parameters = \
        unpack(_formatting_header, packed[0:calcsize(_formatting_header)])
    parameters = []
    if number_of_parameters != 0:
        data_length = int(ceil(number_of_channel / 8.0))
        formatting_string = '<'
        formatting_string += 'B{}Bh'.format(data_length)*number_of_parameters
        unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])

        for i in range(number_of_parameters):
            p_size = 1 + data_length + 1
            setting = unpacked[i*p_size]
            ap_auto_zero_enb = setting & 0b00000001

            read_data = unpacked[i*p_size+1:i*p_size+1+data_length]
            bits = []
            for rd in read_data:
                bits.append((rd & 0b00000001) >> 0)
                bits.append((rd & 0b00000010) >> 1)
                bits.append((rd & 0b00000100) >> 2)
                bits.append((rd & 0b00001000) >> 3)
                bits.append((rd & 0b00010000) >> 4)
                bits.append((rd & 0b00100000) >> 5)
                bits.append((rd & 0b01000000) >> 6)
                bits.append((rd & 0b10000000) >> 7)

            sb = []
            for ch in range(number_of_channel):
                sb.append(bits[ch])

            ref_radial_depth = unpacked[i*p_size+1+data_length]

            parameters.append({
                "AP_AutoZero_ENB": ap_auto_zero_enb,
                "selected_bank": sb,
                "ref_radial_depth": ref_radial_depth
            })

    return {
        'number_of_channel': number_of_channel,
        'parameters': parameters,
    }
