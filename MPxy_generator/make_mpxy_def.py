# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import json
import numpy as np
from subroutine.encoder import NumpyEncoder
START_ADDRESS = 0x80D9
HI_ADDRESS = 2100

class MPData:
    def __init__(self, data=None):
        self._ref_size = None
        self._ref_x = None
        self._ref_y = None
        self._ref_hb = None
        self._dp_size = None
        self._dp_x = None
        self._dp_y = None
        self._dp_hb = None
        if data is not None:
            _data = self.squeeze(data)
            self.validate(_data)
            self.from_dict(_data)

    @staticmethod
    def squeeze(data):
        if not isinstance(data, dict):
            raise AssertionError
        if 'mp_coordinate_parameters' in data:
            return data['mp_coordinate_parameters']
        return data

    @staticmethod
    def validate(data):
        if not isinstance(data, dict):
            raise AssertionError
        if not (
            'REF_size' in data or
            'REF_coordinates' in data or
            'MP_size' in data or
            'MP_coordinates' in data or
            'hist_builder' in data
        ):
            raise AssertionError

    # getter
    @property
    def ref_length(self):
        return self._ref_size.size

    @property
    def ref_size(self):
        return self._ref_size

    @property
    def ref_x(self):
        return self._ref_x

    @property
    def ref_y(self):
        return self._ref_y

    @property
    def ref_hb(self):
        return self._ref_hb

    @property
    def dp_length(self):
        return self._dp_size.size

    @property
    def dp_size(self):
        return self._dp_size

    @property
    def dp_x(self):
        return self._dp_x

    @property
    def dp_y(self):
        return self._dp_y

    @property
    def dp_hb(self):
        return self._dp_hb

    # setter
    @ref_hb.setter
    def ref_hb(self, value):
        self._ref_hb = value

    @dp_hb.setter
    def dp_hb(self, value):
        self._dp_hb = value

    def from_dict(self, data):
        if 'REF_size' in data:
            self._ref_size = np.array(data['REF_size'], np.int32)
        if 'REF_coordinates' in data:
            self._ref_x = np.array(data['REF_coordinates'], np.int32)[:, 0]
            self._ref_y = np.array(data['REF_coordinates'], np.int32)[:, 1]
        if 'MP_size' in data:
            self._dp_size = np.array(data['MP_size'], np.int32)
        if 'MP_coordinates' in data:
            self._dp_x = np.array(data['MP_coordinates'], np.int32)[:, 0]
            self._dp_y = np.array(data['MP_coordinates'], np.int32)[:, 1]
        if 'hist_builder' in data:
            self._ref_hb = np.array(data['hist_builder']['REF'], np.int32)
            self._dp_hb = np.array(data['hist_builder']['MP'], np.int32)

    def to_dict(self):
        data = dict()
        if self._ref_size is not None:
            data['REF_size'] = self._ref_size
        if self._ref_x is not None and self._ref_y is not None:
            data['REF_coordinates'] = np.vstack([self._ref_x, self._ref_y]).T
        if self._dp_size is not None:
            data['MP_size'] = self._dp_size
        if self._dp_x is not None and self._dp_y is not None:
            data['MP_coordinates'] = np.vstack([self._dp_x, self._dp_y]).T
        if self._ref_hb is not None and self._dp_hb is not None:
            data['hist_builder'] = {
                'REF': self._ref_hb,
                'MP': self._dp_hb
            }
        return data

    def from_file(self, filepath):
        with open(filepath) as fp:
            data = json.load(fp)
        data = self.squeeze(data)
        self.validate(data)
        self.from_dict(data)

    def to_file(self, filepath):
        data = dict(mp_coordinate_parameters=self.to_dict())
        with open(filepath, 'w') as fp:
            json.dump(data, fp, indent=4, cls=NumpyEncoder)


def _make_size_values(sizes):
    assert isinstance(sizes, np.ndarray)

    length = sizes.size // 4
    outputs = np.empty(length)
    for i, s in enumerate(np.split(sizes, length)):
        outputs[i] = (s[3] << 6) | (s[2] << 4) | (s[1] << 2) | s[0]

    return outputs.astype(np.int32)


def make_mpxy_def(output_name, dict_data):
    inputs = MPData(dict_data)

    # make rom write order DP name
    add_num = 0
    name_list_l = []
    name_list_r = []
    for ch_count in range(12):
        name_list_l += ["DP{:03d}".format(i + add_num) for i in range(0, 24)]
        name_list_r += ["DP{:03d}".format(i + add_num) for i in range(48, 72)]
        add_num += 72 if (ch_count + 1) % 2 == 0 else 24

    size_line = []
    x_line = []
    y_line = []
    hb_line = []
    for line in range(len(name_list_r) // 12):
        if line % 2 == 0:
            for i in range(6):
                x_line += ["{}_X[7:0]".format(name_list_l[i * 4 + (line // 2) * 24]),
                           "{}_X[7:0]".format(name_list_l[i * 4 + 1 + (line // 2) * 24]),
                           "{}_X[7:0]".format(name_list_l[i * 4 + 2 + (line // 2) * 24]),
                           "{}_X[7:0]".format(name_list_l[i * 4 + 3 + (line // 2) * 24])]
                y_line += ["{}_Y[7:0]".format(name_list_l[i * 4 + (line // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_l[i * 4 + 1 + (line // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_l[i * 4 + 2 + (line // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_l[i * 4 + 3 + (line // 2) * 24])]
                hb_line += ["HB_number_for_{}[5:0]".format(name_list_l[i * 4 + (line // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_l[i * 4 + 1 + (line // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_l[i * 4 + 2 + (line // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_l[i * 4 + 3 + (line // 2) * 24])]
                format_z = "{}_Size,{}_Size,{}_Size,{}_Size[7:0]".format(
                    name_list_l[i * 4 + 3 + (line // 2) * 24], name_list_l[i * 4 + 2 + (line // 2) * 24],
                    name_list_l[i * 4 + 1 + (line // 2) * 24], name_list_l[i * 4 + (line // 2) * 24])
                size_line.append(format_z)
        else:
            for i in range(6):
                x_line += ["{}_X[7:0]".format(name_list_r[i * 4 + ((line - 1) // 2) * 24]),
                           "{}_X[7:0]".format(name_list_r[i * 4 + 1 + ((line - 1) // 2) * 24]),
                           "{}_X[7:0]".format(name_list_r[i * 4 + 2 + ((line - 1) // 2) * 24]),
                           "{}_X[7:0]".format(name_list_r[i * 4 + 3 + ((line - 1) // 2) * 24])]
                y_line += ["{}_Y[7:0]".format(name_list_r[i * 4 + ((line - 1) // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_r[i * 4 + 1 + ((line - 1) // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_r[i * 4 + 2 + ((line - 1) // 2) * 24]),
                           "{}_Y[7:0]".format(name_list_r[i * 4 + 3 + ((line - 1) // 2) * 24])]
                hb_line += ["HB_number_for_{}[5:0]".format(name_list_r[i * 4 + ((line - 1) // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_r[i * 4 + 1 + ((line - 1) // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_r[i * 4 + 2 + ((line - 1) // 2) * 24]),
                            "HB_number_for_{}[5:0]".format(name_list_r[i * 4 + 3 + ((line - 1) // 2) * 24])]
                format_z = "{}_Size,{}_Size,{}_Size,{}_Size[7:0]".format(
                    name_list_r[i * 4 + 3 + ((line - 1) // 2) * 24], name_list_r[i * 4 + 2 + ((line - 1) // 2) * 24],
                    name_list_r[i * 4 + 1 + ((line - 1) // 2) * 24], name_list_r[i * 4 + ((line - 1) // 2) * 24])
                size_line.append(format_z)

    with open(output_name, "w", newline='') as f:
        f.write(f"HiAddress {HI_ADDRESS}\n")

        n = inputs.ref_length
        current_addr = START_ADDRESS
        for ch, data in zip(range(n // 4), _make_size_values(inputs.ref_size)):
            format_z = "REF{:02d}_Size,REF{:02d}_Size,REF{:02d}_Size,REF{:02d}_Size[7:0]\t{:02X}h\t{:04X}\t0\t8\n"\
                .format(ch * 4 + 3, ch * 4 + 2, ch * 4 + 1, ch * 4, data, current_addr)
            f.write(format_z)
            current_addr += 1

        for ch, x, y in zip(range(n), inputs.ref_x, inputs.ref_y):
            format_x = "REF{:02d}_X[7:0]\t{:02X}h\t{:04X}\t0\t8\n".format(ch, x, current_addr)
            f.write(format_x)
            current_addr += 1

            format_y = "REF{:02d}_Y[7:0]\t{:02X}h\t{:04X}\t0\t8\n".format(ch, y, current_addr)
            f.write(format_y)
            current_addr += 1

        for dp, data in zip(size_line, _make_size_values(inputs.dp_size)):
            format_z = "{}\t{:02X}h\t{:04X}\t0\t8\n".format(dp, data, current_addr)
            f.write(format_z)
            current_addr += 1

        for dpx, dpy, x, y in zip(x_line, y_line, inputs.dp_x, inputs.dp_y):
            format_x = "{}\t{:02X}h\t{:04X}\t0\t8\n".format(dpx, x, current_addr)
            f.write(format_x)
            current_addr += 1

            format_y = "{}\t{:02X}h\t{:04X}\t0\t8\n".format(dpy, y, current_addr)
            f.write(format_y)
            current_addr += 1

        for dp, data in zip(hb_line, inputs.dp_hb):
            format_x = "{}\t{:02X}h\t{:04X}\t0\t8\n".format(dp, data, current_addr)
            f.write(format_x)
            current_addr += 1

        for ch, data in zip(range(n), inputs.ref_hb):
            format_x = "HB_number_for_Main_REF{:02d}[7:0]\t{:02X}h\t{:04X}\t0\t8\n".format(ch, data, current_addr)
            f.write(format_x)
            current_addr += 1


def make_setting_csv(output_name, dict_data):
    inputs = MPData(dict_data)

    with open(output_name, "w", newline='') as f:
        n = inputs.ref_length
        current_addr = START_ADDRESS
        clb_iter = 0
        param_iter = 217
        for data in _make_size_values(inputs.ref_size):
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, data))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0
        
        for x, y in zip(inputs.ref_x, inputs.ref_y):
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, x))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, y))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0

        for data in _make_size_values(inputs.dp_size):
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, data))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0

        for x, y in zip(inputs.dp_x, inputs.dp_y):
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, x))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, y))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0

        for data in inputs.dp_hb:
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, data))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0

        for data in inputs.ref_hb:
            f.write("0x{:04X},0x{:02X}\n".format(current_addr, data))
            current_addr += 1
            param_iter += 1
            if param_iter == 256:
                clb_iter += 1
                param_iter = 0


def make_dummy_data_for_debug(m, n):
    def make_dummy_size(length):
        sizes = np.zeros(length)
        sizes[0::4] = np.arange(length // 4)
        return sizes.astype(np.int32)

    def make_dummy_coordinates(length):
        xy = np.empty((length, 2))
        xy[:, 0] = np.arange(length) % 140   # x
        xy[:, 1] = np.arange(length) % 140   # y
        return xy.astype(np.int32)

    def make_dummy_hb(length):
        hb = np.arange(length) % 48
        return hb.astype(np.int32)

    return {
        "REF_size": make_dummy_size(n),
        "REF_coordinates": make_dummy_coordinates(n),
        "MP_size": make_dummy_size(m),
        "MP_coordinates": make_dummy_coordinates(m),
        "hist_builder": {
            "REF": make_dummy_hb(n),
            "MP": make_dummy_hb(m),
        }
    }
