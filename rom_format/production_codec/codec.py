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

_sn_length = 17
_reserved_length = 5
_formatting_string = "<{}sBIB{}s".format(_sn_length, _reserved_length)


# Normal CRC-8 (x8 + x7 + x6 + x4 + x2 + 1)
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
    assert 'serial_number' in obj
    assert 'software_id' in obj
    assert 'format_version' in obj
    assert len(obj['serial_number']) == _sn_length

    crc = _compute_crc_8(data=obj['serial_number'])

    output = pack(_formatting_string,
                  obj['serial_number'].encode(),
                  crc,
                  obj['software_id'],
                  obj['format_version'],
                  bytearray([0xFF]*_reserved_length))
    return output


def dump(obj, stream):
    """
    Pack object `obj` and write it to `stream`

    Parameters
    ----------
    obj: dict
        The object to be serialized.

    stream: a ``.write()``-supporting file-like object

    Returns
    -------
    int
        The number of bytes that have been written.
    """
    packed = dumps(obj)
    stream.write(packed)
    return len(packed)


def loads(packed, enable_crc_check=False):
    """
    Unpack an object from `packed`.

    Parameters
    ----------
    packed: bytearray
    enable_crc_check:

    Returns
    -------
    dict or None
        The unpacked object or None.

    Raises
    ------
    AssertionError
    """
    serial_number, crc, software_id, format_version, _ = \
        unpack(_formatting_string, packed[0:calcsize(_formatting_string)])
    if enable_crc_check:
        assert crc == _compute_crc_8(serial_number.decode())
    return {
        'serial_number': serial_number.decode(),
        'software_id': software_id,
        'format_version': format_version
    }


def load(stream, enable_crc_check=False):
    """
    Unpack an object from `stream`.

    Parameters
    ----------
    stream: a ``.read()``-supporting file-like object
        The stream from which to unpack.
    enable_crc_check:

    Returns
    -------
    dict or None
        The unpacked object or None.

    Raises
    ------
    AssertionError
    """
    packed = stream.read(calcsize(_formatting_string))
    return loads(packed, enable_crc_check)
