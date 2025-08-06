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
    assert 'number_of_row' in obj
    assert 'parameters' in obj
    assert isinstance(obj['parameters'], list)

    formatting_string = _formatting_header

    if obj['parameters']:
        number_of_parameters = len(obj['parameters'])
        number_of_row = obj['number_of_row']
        length_of_parameter = ceil(number_of_row/8)
        formatting_string += "{}B".format(number_of_parameters*length_of_parameter)

        data = []
        for o in obj['parameters']:
            assert 'row_enable' in o
            assert len(o['row_enable']) == obj['number_of_row']

            for i in range(length_of_parameter):
                value = 0
                for j, en in enumerate(o['row_enable'][i*8:i*8+8]):
                    value += en << j
                data.append(value)

        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      len(obj['parameters']),       # number of parameters
                      obj['number_of_row'],
                      *data)
    else:
        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      0,                            # number of parameters
                      obj['number_of_row'])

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
    pos = calcsize(_formatting_header)
    _, number_of_parameters, number_of_row = unpack(_formatting_header, packed[0:pos])
    parameters = []
    if number_of_parameters != 0:
        for n in range(number_of_parameters):
            length_of_parameter = ceil(number_of_row/8)
            formatting_string = '<{}B'.format(length_of_parameter)
            unpacked = unpack(formatting_string, packed[pos:pos+calcsize(formatting_string)])
            pos += calcsize(formatting_string)

            row_enable = []
            for en in unpacked:
                for j in range(8):
                    flag = (en >> j) & 0b00000001
                    row_enable.append(flag)
            row_enable = row_enable[0:number_of_row]

            parameters.append({
                "row_enable": row_enable
            })

    return {
        'number_of_row': number_of_row,
        'parameters': parameters,
    }
