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
_formatting_header = "<H4B"
number_of_ds_shift_val = 2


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
    assert 'parameters' in obj
    assert isinstance(obj['parameters'], list)

    formatting_string = _formatting_header

    if obj['parameters']:
        number_of_total_mps = \
            obj['number_of_channel'] * obj['number_of_lines_per_channel'] * obj['number_of_MPs_per_line']

        data = []
        for o in obj['parameters']:
            assert 'DS_SHIFT_VAL' in o
            assert 'offsets' in o
            assert len(o['offsets']) == number_of_total_mps
            formatting_string += "HHh{}b".format(number_of_total_mps - 1)

            ds_shift_val = o['DS_SHIFT_VAL']
            assert 'Main_REF' in ds_shift_val
            assert 'Electric_REF' in ds_shift_val

            offsets = np.array(o['offsets'], np.int16)
            assert -2**15 <= offsets[0] < 2**15
            diff = offsets[1:] - offsets[:-1]
            # print("---diff =", diff)
            print("-----np.min(diff) =", np.min(diff))
            print("-----np.max(diff) =", np.max(diff))
            assert -2**7 <= np.min(diff) and np.max(diff) < 2**7

            data.append(ds_shift_val['Main_REF'])
            data.append(ds_shift_val['Electric_REF'])

            # print("-----ds_shift_val['Main_REF'] =", ds_shift_val['Main_REF'])
            # print("-----ds_shift_val['Electric_REF'] =", ds_shift_val['Electric_REF'])
            # print("-----offsets[0] =", offsets[0])
            data.append(offsets[0])         # DP 0
            data.extend(diff.tolist())      # DP 1～
            # print("-----diff =", diff)
            # print("-----data =", data)

        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      obj['number_of_lines_per_channel'],
                      obj['number_of_MPs_per_line'],
                      len(obj['parameters']),       # number of parameters
                      *data)
    else:
        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      obj['number_of_channel'],
                      obj['number_of_lines_per_channel'],
                      obj['number_of_MPs_per_line'],
                      0)                            # number of parameters
    # print("-----formatting_string =", formatting_string)
    # print("-----calcsize(formatting_string) =", calcsize(formatting_string))
    # print("-----calcsize(formatting_string[0:2])) =", calcsize(formatting_string[0:2]))
    # print("-----obj['number_of_channel'] =", obj['number_of_channel'])
    # print("-----obj['number_of_lines_per_channel'] =", obj['number_of_lines_per_channel'])
    # print("-----obj['number_of_MPs_per_line'] =", obj['number_of_MPs_per_line'])
    # print("-----len(obj['parameters']) =", len(obj['parameters']))
    # print("-----output =", output)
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
     number_of_parameters) = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])

    parameters = []
    if number_of_parameters != 0:
        number_of_total_mps = number_of_channel * number_of_lines_per_channel * number_of_mps_per_line
        formatting_string = '<' + 'HHh{}b'.format(number_of_total_mps-1) * number_of_parameters

        unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])
        for i in range(number_of_parameters):
            adr = i * (number_of_total_mps + number_of_ds_shift_val)
            u = unpacked[adr:adr+number_of_ds_shift_val]
            ds_shift_val = {
                "Main_REF": u[0],
                "Electric_REF": u[1]
            }

            adr = adr + number_of_ds_shift_val
            u = unpacked[adr:adr+number_of_total_mps]
            offsets = [u[0]]
            for j in range(1, number_of_total_mps):
                offsets.append(offsets[j-1] + u[j])

            parameters.append({
                "DS_SHIFT_VAL": ds_shift_val,
                "offsets": offsets
            })

    return {
        'number_of_channel': number_of_channel,
        'number_of_lines_per_channel': number_of_lines_per_channel,
        'number_of_MPs_per_line': number_of_mps_per_line,
        'parameters': parameters,
    }
