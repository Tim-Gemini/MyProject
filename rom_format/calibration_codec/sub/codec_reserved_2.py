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

_formatting_header = "<HB"
NUMBER_OF_PARAMETERS = 7


def _compute_crc_8(data):
    crc = 0
    for d in data:
        crc ^= ord(d)
        for j in range(0, 8):
            if crc & 0x80 != 0:
                crc = ((crc << 1) ^ 0xD5) & 0xff
            else:
                crc <<= 1

    return crc


def _is_empty(obj):
    length = 0
    for o in obj['parameters']:
        length += len(o['data'])
    is_empty = False
    if length == 0:
        is_empty = True
    return is_empty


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
    assert isinstance(obj['parameters'], list)

    # Length of Reserved 2
    total_length = 2    # size of number of parameters plus size of crc
    for o in obj['parameters']:
        # size of parameter ## and size of length
        total_length += len(o['data']) + 1

    # Number of parameters
    number_of_parameters = NUMBER_OF_PARAMETERS
    assert number_of_parameters == len(obj['parameters']) - 1

    # Parameter ##
    output = pack(_formatting_header, total_length, number_of_parameters)
    if obj['parameters']:
        for o in obj['parameters']:
            assert 'data' in o
            data = o['data']
            length = len(data)
            output += pack('<B{}B'.format(length), length, *data)

    # CRC
    text = [chr(o) for o in output]
    crc = _compute_crc_8(text)
    if _is_empty(obj):
        crc += 1
    output += pack('<B', crc)

    return output


def loads(packed, enable_crc_check=False):
    """
    Unpack an object from `packed`.

    Parameters
    ----------
    packed: bytearray
    enable_crc_check: bool

    Returns
    -------
    dict or None
        The unpacked object or None.

    Raises
    ------
    AssertionError
    """
    total_length, number_of_parameters = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])
    number_of_parameters += 1     # add common parameter
    parameters = []
    if number_of_parameters:
        start = calcsize(_formatting_header)
        for i in range(number_of_parameters):
            # Length of the laser adjustment data for parameter ##
            format_string = '<B'
            length, = unpack(format_string, packed[start:start + calcsize(format_string)])
            start += calcsize(format_string)

            # parameter ##
            format_string = f'<{length}B'
            unpacked = unpack(format_string, packed[start:start + calcsize(format_string)])
            data = list(unpacked)
            start += calcsize(format_string)

            parameters.append({
                "data": data,
            })

        crc = packed[start]
        if enable_crc_check:
            text = [chr(o) for o in packed[:-1]]
            assert crc == _compute_crc_8(text)

    return {
        'parameters': parameters,
    }
