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
from pathlib import Path

from calibration_codec.sub import codec_svm,codec_offset,codec_temperature

from csv2dict import csv2dict_for_svm
from def2dict import def2dict_ds_shift_val
from csv2dict import csv2dict_for_offset
from csv2dict import csv2dict_for_temperature
from calibration_result2json import read_mode_design

class MakeCalib2(object):
    def __init__(
        self,
        mode_design_path:str,
        svm_filepath:str,
        offset_filepath:str = None,
        dsshiftval_filepath:str = None,
        temp_filepath:str = None,
        mode:str = "validation"
        ) -> None:
        super(MakeCalib2, self).__init__()
        self.mode = mode
        self.header = read_mode_design([mode_design_path])[0]
        self.header["Number_Of_Configurations"] = 1
        self.header["Number_Of_Parameters_Offset"] = 1
        self.header["Number_Of_Parameters_Temperature"] = 1
        assert svm_filepath is not None
        svm_packed = codec_svm.dumps(csv2dict_for_svm(svm_filepath,self.header))
        self.svm_valstr = self.read_svm_regvalue(svm_packed)

        if self.mode == "validation":
            assert offset_filepath is not None
            assert dsshiftval_filepath is not None
            assert temp_filepath is not None
            ds_shift_val_list = def2dict_ds_shift_val(dsshiftval_filepath)
            ofs_packed = codec_offset.dumps(csv2dict_for_offset([offset_filepath], self.header, ds_shift_val_list))
            self.ds_shiftval_str,self.offsets_str = self.read_ofs_regvalue(ofs_packed)

            temp_packed = codec_temperature.dumps(csv2dict_for_temperature([temp_filepath], self.header))
            self.temp_val_str,self.temp_cal_en = self.read_temp_regvalue(temp_packed)

    def read_svm_regvalue(self,svm_packed):
        _formatting_header = codec_svm._formatting_header
        return svm_packed[struct.calcsize(_formatting_header):].hex()

    def read_ofs_regvalue(self,ofs_packed,mode_iter = 0):
        _formatting_header = codec_offset._formatting_header
        ofs_wohead = ofs_packed[struct.calcsize(_formatting_header):]
        (_,
        number_of_channel,
        number_of_lines_per_channel,
        number_of_mps_per_line,
        _) = struct.unpack(_formatting_header, ofs_packed[0:struct.calcsize(_formatting_header)])
        number_of_total_mps = number_of_channel * number_of_lines_per_channel * number_of_mps_per_line
        number_of_ds_shift_val = codec_offset.number_of_ds_shift_val
        ds_shiftval_adr = mode_iter * ((number_of_total_mps-1) + 2 + number_of_ds_shift_val*2)
        ds_shiftval_str = ofs_wohead[ds_shiftval_adr:ds_shiftval_adr+number_of_ds_shift_val*2].hex()
        offsets_adr = ds_shiftval_adr + number_of_ds_shift_val*2
        offsets_str = ofs_wohead[offsets_adr:offsets_adr+(number_of_total_mps-1) + 2].hex()
        return ds_shiftval_str,offsets_str

    def read_temp_regvalue(self,temp_packed,mode_iter = 0):
        _formatting_header = codec_temperature._formatting_header
        _number_of_elements = codec_temperature._number_of_elements
        _, _, temp_cal_en = struct.unpack(_formatting_header, temp_packed[0:struct.calcsize(_formatting_header)])
        temp_wohead = temp_packed[struct.calcsize(_formatting_header):]
        temp_val_str = temp_wohead[mode_iter*_number_of_elements*4:mode_iter*_number_of_elements*4+_number_of_elements*4].hex()
        return temp_val_str,temp_cal_en

    def make_csv(self,sample_id, outputdir:Path,TEMP_SEL_for_calib = 2):
        addr_CALIB_PARAM_SVM = 0x93D0
        addr_TEMP_SEL = 0x0248
        addr_TEMP = 0x0238
        addr_dssftv_param1 = 0x00FC
        addr_offset_param1 = 0xA5D0
        addr_offset_param2 = 0xABD0

        with open(outputdir.joinpath('Calib_Param_2_{}.csv'.format(sample_id)), "w", newline='') as wf:
                for add_iter,val_iter in enumerate(range(0,len(self.svm_valstr),2)):
                    val_CALIB_PARAM_SVM = int(self.svm_valstr[val_iter:val_iter+2],16)
                    wf.write("0x{:04X},0x{:02X}\n".format(addr_CALIB_PARAM_SVM+add_iter,val_CALIB_PARAM_SVM))

                if self.mode == "validation":
                    for reg_iter,val_iter in enumerate(range(0,len(self.temp_val_str),2)):
                        val_TEMP = int(self.temp_val_str[val_iter:val_iter+2],16)
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_TEMP+reg_iter,val_TEMP))
                    
                    val_TEMP_SEL = self.temp_cal_en
                    wf.write("0x{:04X},0x{:02X}\n".format(addr_TEMP_SEL,val_TEMP_SEL))

                    for add_iter,val_iter in enumerate(range(0,len(self.ds_shiftval_str),2)):
                        val_DSsft = int(self.ds_shiftval_str[val_iter:val_iter+2],16)
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_dssftv_param1+add_iter,val_DSsft))

                    for add_iter,val_iter in enumerate(range(0,4,2)):
                        val_ofs1 = int(self.offsets_str[val_iter:val_iter+2],16)
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_offset_param1,val_ofs1))
                        addr_offset_param1 += 1
                        end_adr = val_iter+2

                    for add_iter,val_iter in enumerate(range(0,575*2,2)):
                        val_ofs1 = int(self.offsets_str[end_adr + val_iter:end_adr + val_iter + 2],16)
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_offset_param1,val_ofs1))
                        addr_offset_param1 += 1
                else:
                    val_TEMP_SEL = TEMP_SEL_for_calib
                    val_TEMP = 0 # for calib
                    val_offset_param1 = 0 # for calib
                    val_offset_param2 = 0 # for calib

                    for add_iter in range(0,16): # 4bytes x 4contents [SENSOR_COEF,LDD_COEF,SENSOR_REF_TEMP,LDD_REF_TEMP]
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_TEMP+add_iter,val_TEMP))
                    wf.write("0x{:04X},0x{:02X}\n".format(addr_TEMP_SEL,val_TEMP_SEL))

                    for add_iter in range(0,577): # param for DP0 2bytes + other DPs 575bytes
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_offset_param1+add_iter,val_offset_param1))
                    for add_iter in range(0,577):
                        wf.write("0x{:04X},0x{:02X}\n".format(addr_offset_param2+add_iter,val_offset_param2))


