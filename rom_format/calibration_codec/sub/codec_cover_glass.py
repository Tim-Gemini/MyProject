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

_formatting_header = "<H5B"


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
    assert 'number_of_channel' in obj
    assert 'number_of_lines_per_channel' in obj
    assert 'number_of_MPs_per_line' in obj
    assert 'REF_setting' in obj
    assert 'REF_EN' in obj['REF_setting']
    assert 'parameters' in obj
    assert isinstance(obj['parameters'], list)

    number_of_total_mps = obj['number_of_channel'] * obj['number_of_lines_per_channel'] * obj['number_of_MPs_per_line']
    ref_en = obj['REF_setting']['REF_EN']
    ref_setting = ref_en & 0x01

    formatting_string = _formatting_header

    if obj['parameters']:
        number_of_parameters = len(obj['parameters'])
        size_per_parameter = number_of_total_mps * 2 + 3
        formatting_string += "{}B".format(size_per_parameter*number_of_parameters)

        data = list()
        for o in obj['parameters']:
            assert 'positions' in o
            assert 'maximum_count' in o
            assert 'counts' in o
            assert len(o['positions']) == number_of_total_mps
            assert len(o['counts']) == number_of_total_mps

            positions = np.array(o['positions'])
            # if ref_en == 0:
            #     # u5.3
            #     assert np.all((0 <= positions) & (positions < 31.875 + 0.0625))
            #     positions = np.round(positions*8)
            #     positions = positions.astype(np.int32)
            #
            # elif ref_en == 1:
            # float -> s4.3
            assert np.all((-16 <= positions) & (positions < 15.875 + 0.0625))
            positions = np.round(positions*8)
            positions = positions.astype(np.int32)
            positions[positions < 0] += 256

            # else:
            #     raise AssertionError('ref setting error ref_en={}'.format(ref_en))

            data.extend(positions.tolist())
            data.append((o['maximum_count'] & 0x3F0000) >> 16)
            data.append((o['maximum_count'] & 0x00FF00) >> 8)
            data.append((o['maximum_count'] & 0x0000FF))
            data.extend(o['counts'])

        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      obj['number_of_lines_per_channel'],
                      obj['number_of_MPs_per_line'],
                      ref_setting,
                      len(obj['parameters']),       # number of parameters
                      *data)
    else:
        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      obj['number_of_lines_per_channel'],
                      obj['number_of_MPs_per_line'],
                      ref_setting,
                      len(obj['parameters']))       # number of parameters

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
    (_,
     number_of_channel,
     number_of_lines_per_channel,
     number_of_mps_per_line,
     ref_setting,
     number_of_parameters) = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])

    parameters = []
    if number_of_parameters != 0:
        ref_en = ref_setting & 0x01
        number_of_total_mps = number_of_channel * number_of_lines_per_channel * number_of_mps_per_line
        size_per_parameter = number_of_total_mps*2+3
        formatting_string = "{}B".format(size_per_parameter*number_of_parameters)
        unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])
        for i in range(number_of_parameters):
            adr = i*size_per_parameter
            tmp = unpacked[adr:adr+number_of_total_mps]
            # if ref_en == 0:
            #     # u5.3
            #     positions = (np.array(tmp)*0.125).tolist()
            #
            # elif ref_en == 1:
            # s4.3 -> float
            positions = np.array(tmp)/8
            positions[positions >= 128/8] -= 256/8
            positions = positions.tolist()

            # else:
            #     raise AssertionError('ref setting error ref_en={}'.format(ref_en))

            adr += number_of_total_mps
            tmp = unpacked[adr:adr+3]
            maximum_count = (tmp[0] << 16) | (tmp[1] << 8) | tmp[2]

            adr += 3
            counts = unpacked[adr:adr+number_of_total_mps]

            parameters.append({
                "positions": positions,
                "maximum_count": maximum_count,
                "counts": counts,
            })

    return {
        'number_of_channel': number_of_channel,
        'number_of_lines_per_channel': number_of_lines_per_channel,
        'number_of_MPs_per_line': number_of_mps_per_line,
        'REF_setting': {
            'REF_EN': (ref_setting & 0x01),
        },
        'parameters': parameters,
    }

