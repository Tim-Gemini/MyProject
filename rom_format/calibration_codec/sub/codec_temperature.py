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
from enum import IntEnum

_formatting_header = "<HBB"
_number_of_elements = 4


class ID(IntEnum):
    Sensor = 0
    LDD = 1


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
    assert 'TEMP_CAL_EN' in obj
    assert 'parameters' in obj
    assert isinstance(obj['parameters'], list)

    setting = obj['TEMP_CAL_EN']

    if obj['parameters']:
        formatting_data = ">{}f".format(len(obj['parameters'])*_number_of_elements)
        data = []
        for o in obj['parameters']:
            assert 'coefficients' in o and len(o['coefficients']) == 2
            assert 'reference_temperatures' in o and len(o['reference_temperatures']) == 2
            data.append(o['coefficients'][ID.Sensor])
            data.append(o['coefficients'][ID.LDD])
            data.append(o['reference_temperatures'][ID.Sensor])
            data.append(o['reference_temperatures'][ID.LDD])

        formatting_string = _formatting_header
        output = pack(formatting_string,
                      calcsize(formatting_data) + calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      len(obj['parameters']),       # number of set of parameters
                      setting)                      # bit0 : TEMP_CAL_EN

        output += pack(formatting_data, *data)

    else:
        formatting_string = _formatting_header
        output = pack(formatting_string,
                      calcsize(formatting_string) - calcsize(formatting_string[0:2]),
                      0,                    # number of set of parameters
                      setting)              # bit0 : TEMP_CAL_EN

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
    _, number_of_parameters, temp_cal_en = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])
    parameters = []
    if number_of_parameters != 0:
        formatting_string = '>{}f'.format(number_of_parameters * _number_of_elements)
        unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])
        for i in range(number_of_parameters):
            u = unpacked[i*_number_of_elements:i*_number_of_elements+_number_of_elements]
            parameters.append({
                "coefficients": [u[0], u[1]],
                "reference_temperatures": [u[2], u[3]],
            })

    return {
        'TEMP_CAL_EN': temp_cal_en,
        'parameters': parameters,
    }
