# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import struct
from struct import pack, unpack, calcsize
from calibration_codec.sub import (
    codec_svm,
    codec_common,
    codec_offset,
    codec_temperature,
    codec_configuration,
    codec_cover_glass,
    codec_channel_order,
    codec_enable_disable_mp_map,
    codec_mp_coordinate,
    codec_ref_peak_position,
    codec_reserved_1,
    codec_reserved_2,
    codec_start_address
)

formatting_header = '<I'
production_data_size = 28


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
    assert 'common_parameters' in obj
    assert 'configurations' in obj
    assert 'channel_order_parameters' in obj
    assert 'mp_coordinate_parameters' in obj
    assert 'svm_parameters' in obj
    assert 'temperature_parameters' in obj
    assert 'offset_parameters' in obj
    assert 'cover_glass_parameters' in obj
    assert 'enable_disable_mp_map_parameters' in obj
    assert 'ref_peak_position_parameters' in obj
    assert 'reserved_1_parameters' in obj
    # assert 'reserved_2_parameters' in obj

    outputs = list()
    outputs.append(codec_common.dumps(obj['common_parameters']))
    print(f"HERE")
    outputs.append(codec_configuration.dumps(obj['configurations']))
    outputs.append(codec_channel_order.dumps(obj['channel_order_parameters']))
    outputs.append(codec_mp_coordinate.dumps(obj['mp_coordinate_parameters']))
    outputs.append(codec_svm.dumps(obj['svm_parameters']))
    outputs.append(codec_temperature.dumps(obj['temperature_parameters']))
    outputs.append(codec_offset.dumps(obj['offset_parameters']))
    outputs.append(codec_cover_glass.dumps(obj['cover_glass_parameters']))
    outputs.append(codec_enable_disable_mp_map.dumps(obj['enable_disable_mp_map_parameters']))
    outputs.append(codec_ref_peak_position.dumps(obj['ref_peak_position_parameters']))
    outputs.append(codec_reserved_1.dumps(obj['reserved_1_parameters']))
    # outputs.append(codec_reserved_2.dumps(obj['reserved_2_parameters']))

    output_start_address = codec_start_address.dumps(outputs, calcsize(formatting_header)+production_data_size)
    outputs.insert(0, output_start_address)

    output = outputs[0]
    for i in range(1, len(outputs)):
        output += outputs[i]

    # total size
    header = struct.pack(formatting_header, calcsize(formatting_header)+len(output))
    output = header + output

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

    starts_base = codec_start_address.loads(packed[calcsize(formatting_header):])
    starts = []
    for address in starts_base:
        starts.append(address-production_data_size)
    ends = starts[1:]
    common_parameters = codec_common.loads(packed[starts[0]:ends[0]])
    configurations = codec_configuration.loads(packed[starts[1]:ends[1]])
    channel_order_parameters = codec_channel_order.loads(packed[starts[2]:ends[2]])
    mp_coordinate_parameters = codec_mp_coordinate.loads(packed[starts[3]:ends[3]])
    svm_parameters = codec_svm.loads(packed[starts[4]:ends[4]])
    temperature_parameters = codec_temperature.loads(packed[starts[5]:ends[5]])
    offset_parameters = codec_offset.loads(packed[starts[6]:ends[6]])
    cover_glass_parameters = codec_cover_glass.loads(packed[starts[7]:ends[7]])
    enable_disable_mp_map_parameters = codec_enable_disable_mp_map.loads(packed[starts[8]:ends[8]])
    ref_peak_position_parameters = codec_ref_peak_position.loads(packed[starts[9]:ends[9]])
    reserved_1_parameters = codec_reserved_1.loads(packed[starts[10]:ends[10]])
    # reserved_2_parameters = codec_reserved_2.loads(packed[starts[11]:])

    return {
        'configurations': configurations,
        'common_parameters': common_parameters,
        'channel_order_parameters': channel_order_parameters,
        'mp_coordinate_parameters': mp_coordinate_parameters,
        'svm_parameters': svm_parameters,
        'temperature_parameters': temperature_parameters,
        'offset_parameters': offset_parameters,
        'cover_glass_parameters': cover_glass_parameters,
        'enable_disable_mp_map_parameters': enable_disable_mp_map_parameters,
        'ref_peak_position_parameters': ref_peak_position_parameters,
        'reserved_1_parameters': reserved_1_parameters
        # 'reserved_2_parameters': reserved_2_parameters
    }


def load(stream):
    """
    Unpack an object from `stream`.

    Parameters
    ----------
    stream: a ``.read()``-supporting file-like object
        The stream from which to unpack.

    Returns
    -------
    dict or None
        The unpacked object or None.

    Raises
    ------
    AssertionError
    """
    packed = stream.read(calcsize(formatting_header))
    length_of_data, = unpack(formatting_header, packed)
    packed = stream.read(length_of_data)
    return loads(packed)
