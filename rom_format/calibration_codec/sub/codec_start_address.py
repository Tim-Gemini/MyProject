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

_length_of_data = 11
_length_of_reserve = 4
_formatting_string = '<{}H{}s'.format(_length_of_data, _length_of_reserve)


def dumps(obj, offset):
    """
    Pack object `obj` and return packed bytes

    Parameters
    ----------
    obj: list
        The object to be serialized.
    offset:
        offset address

    Returns
    -------
    str
        The packed bytes.

    Raises
    ------
    AssertionError
        An element is missing or doesn't have the expected size.
    """
    assert isinstance(obj, list)
    assert len(obj) == _length_of_data

    data = list()
    address = calcsize(_formatting_string) + offset
    data.append(address)
    for o in obj[:-1]:
        address += len(o)
        data.append(address)

    output = pack(_formatting_string,
                  *data,
                  bytearray([0xFF]*_length_of_reserve))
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
    unpacked = unpack(_formatting_string, packed[0:calcsize(_formatting_string)])

    return list(unpacked[:-1])
