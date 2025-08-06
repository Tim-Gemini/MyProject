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
_length_of_config = 4


def dumps(obj):
    """
    Pack object `obj` and return packed bytes

    Parameters
    ----------
    obj: list of dict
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
    assert isinstance(obj, list)

    number_of_config = len(obj)
    formatting_string = _formatting_header
    formatting_string += '{}B'.format(number_of_config*_length_of_config)

    data = list()
    for o in obj:
        assert 'high_low_mode' in o
        assert 'thinning_mode' in o
        assert 'channel_order_parameter' in o       # [high, low] or [normal]
        assert 'temperature_parameter' in o         # [high, low] or [normal]
        assert 'enable_disable_mp_map_parameter' in o
        assert 'offset_parameter' in o              # [high, low] or [normal]
        assert 'cover_glass_parameter' in o
        assert 'ref_peak_position_parameter' in o

        mode1 = o['high_low_mode'][0]
        mode2 = o['thinning_mode'][0]
        if len(o['channel_order_parameter']) == 1:
            ch = o['channel_order_parameter'][0]
        else:
            raise AssertionError('too many channel order parameters')
        if len(o['temperature_parameter']) == 1:
            t = o['temperature_parameter'][0]
        else:
            raise AssertionError('too many temperature parameters')
        flag = o['enable_disable_mp_map_parameter'][0]
        if len(o['offset_parameter']) == 2:
            ofs_0, ofs_1 = o['offset_parameter']
        else:
            raise AssertionError('mismatch offset parameters')
        cg = o['cover_glass_parameter'][0]
        ref = o['ref_peak_position_parameter'][0]

        data.append((mode1 << 7) | (mode2 << 6) | (ch << 3))            # config[31:24]
        print(f"\n\n((mode1 << 7) | (mode2 << 6) | (ch << 3) = {(mode1 << 7) | (mode2 << 6) | (ch << 3)}")
        data.append((t << 5) | flag)                                    # config[23:16]
        print(f"$$$$ >> t = {t}")
        print(f"$$$$ >> flag = {flag}")
        print(f"(t << 5) | flag = {(t << 5) | flag}")
        data.append((ofs_0 << 5) | (ofs_1 << 2) | cg)                   # config[15:8]
        print(f"(ofs_0 << 5) | (ofs_1 << 2) | cg = {(ofs_0 << 5) | (ofs_1 << 2) | cg}")
        data.append(ref)                                                # config[7:0]
        print(f"ref = {ref}")

    print(f"formatting_string = {formatting_string}")
    print(f"number_of_config = {number_of_config}")
    print(f"calcsize(formatting_string) = {calcsize(formatting_string)}")
    print(f"calcsize(formatting_string[0:2]) = {calcsize(formatting_string[0:2])}")
    print(f"data = {data}")
    output = pack(formatting_string,
                  calcsize(formatting_string) - calcsize(formatting_string[0:2]),     # not including itself
                  number_of_config,
                  *data)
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
    _, number_of_config = unpack(_formatting_header, packed[0:calcsize(_formatting_header)])
    formatting_string = '<{}B'.format(number_of_config*_length_of_config)
    unpacked = unpack(formatting_string, packed[calcsize(_formatting_header):])

    parameters = []
    for i in range(number_of_config):
        data = unpacked[i*_length_of_config:i*_length_of_config+_length_of_config]
        # config[31:24]
        mode1 = (data[0] >> 7) & 0b00000001
        mode2 = (data[0] >> 6) & 0b00000001
        ch = (data[0] >> 3) & 0b00000111

        # config[23:16]
        t = (data[1] >> 5) & 0b00000111
        flag = data[1] & 0b00000011

        # config[15:8]
        ofs_0 = (data[2] >> 5) & 0b00000111
        ofs_1 = (data[2] >> 2) & 0b00000111
        cg = data[2] & 0b00000011

        # config[7:0]
        ref = data[3] & 0b00000111

        parameters.append({
            "high_low_mode": [mode1],
            "thinning_mode": [mode2],
            "channel_order_parameter": [ch],
            "temperature_parameter": [t],
            "enable_disable_mp_map_parameter": [flag],
            "offset_parameter": [ofs_0, ofs_1],
            "cover_glass_parameter": [cg],
            "ref_peak_position_parameter": [ref],
        })

    return parameters
