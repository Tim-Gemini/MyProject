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

_reserved_size = 10
_formatting_string = "<H21fH{}s".format(_reserved_size)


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
    assert 'cx' in obj
    assert 'cy' in obj
    assert 'fx' in obj
    assert 'fy' in obj
    assert 'k1' in obj
    assert 'k2' in obj
    assert 'k3' in obj
    assert 'p1' in obj
    assert 'p2' in obj
    assert 'R00' in obj
    assert 'R10' in obj
    assert 'R20' in obj
    assert 'R01' in obj
    assert 'R11' in obj
    assert 'R21' in obj
    assert 'R02' in obj
    assert 'R12' in obj
    assert 'R22' in obj
    assert 'tx' in obj
    assert 'ty' in obj
    assert 'tz' in obj
    assert 'VRLD_setting' in obj

    output = pack(_formatting_string,
                  calcsize(_formatting_string) - calcsize(_formatting_string[0:2]),     # not including itself
                  obj['cx'], obj['cy'], obj['fx'], obj['fy'],
                  obj['k1'], obj['k2'], obj['k3'], obj['p1'], obj['p2'],
                  obj['R00'], obj['R10'], obj['R20'],
                  obj['R01'], obj['R11'], obj['R21'],
                  obj['R02'], obj['R12'], obj['R22'],
                  obj['tx'], obj['ty'], obj['tz'],
                  obj['VRLD_setting'],
                  bytearray([0xFF]*_reserved_size))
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
    return {
        'cx': unpacked[1],
        'cy': unpacked[2],
        'fx': unpacked[3],
        'fy': unpacked[4],
        'k1': unpacked[5],
        'k2': unpacked[6],
        'k3': unpacked[7],
        'p1': unpacked[8],
        'p2': unpacked[9],
        'R00': unpacked[10],
        'R10': unpacked[11],
        'R20': unpacked[12],
        'R01': unpacked[13],
        'R11': unpacked[14],
        'R21': unpacked[15],
        'R02': unpacked[16],
        'R12': unpacked[17],
        'R22': unpacked[18],
        'tx': unpacked[19],
        'ty': unpacked[20],
        'tz': unpacked[21],
        'VRLD_setting': unpacked[22],
    }

