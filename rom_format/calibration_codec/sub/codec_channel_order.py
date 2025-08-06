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
    formatting_string += "{}B".format(obj['number_of_channel']*number_of_parameters)

    if obj['parameters']:
        data = []
        for o in obj['parameters']:
            assert 'order' in o
            assert len(o['order']) == obj['number_of_channel']
            data.extend(o['order'])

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
    _, number_of_channel, number_of_parameters = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])
    parameters = []
    if number_of_parameters != 0:

        formatting_string = '<{}B'.format(number_of_parameters*number_of_channel)
        unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])

        for i in range(number_of_parameters):
            order = unpacked[i*number_of_channel:i*number_of_channel+number_of_channel]
            parameters.append({
                "order": order
            })

    return {
        'number_of_channel': number_of_channel,
        'parameters': parameters,
    }
