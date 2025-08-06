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
from pathlib import Path
import csv
import numpy as np

from calculate_shift_error import calculate_shift_error
from subroutine.order import generate_lut
from utils.set_logger import set_logger
from utils.folder_name import make_output_dir
from shifterror_onebyte import force_change_1byte_error
logger = set_logger()

# To print the full array without truncation
np.set_printoptions(threshold=np.inf)
# To not print in scientific notation
np.set_printoptions(suppress=True)

class Modeconfig_reader(object):
    def __init__(
            self,
            mode_config_filepath
            ):
        config_dict = self.file_load(mode_config_filepath)
        mode_config = config_dict["modes"]
        calib_config = config_dict["calibration"]
        try:
            self.modes = list(dict.fromkeys(mode_config))
            self.commons = self.get_common(mode_config)
            self.keys = self.get_modekey(mode_config)
            self.config_all = mode_config
            self.calib_target = calib_config["target_distance"]
        except:
            return None
        
    def file_load(self, file_path):
        with open(file_path) as f:
            mode_config = json.load(f)
        return mode_config

    def get_common(self,mode_config:dict):
        return [mode_config[k]['common'] for k in mode_config.keys()]

    def get_modekey(self,mode_config:dict):
        return [mode_config[k]['mode'] for k in mode_config.keys()]

    def parse_sampleid_and_mode(self, csv_folder: Path):
        sampleid = csv_folder.name.split('_')[0]
        mode = csv_folder.name.replace(sampleid + '_', '')
        if not mode in self.modes:
            logger.error("fail to parse mode. please check mode-name and sample-id -> parse result sample-id:{} mode:{}".format(sampleid,mode))
            assert False
        return sampleid, mode

class Offset_runner(object):
    def __init__(
        self,
        input_dir:Path,
        output_dir:Path,
        mode_config:Modeconfig_reader,
        zerocount_th=2,
        radial_depth_calculation_using_xyz_enable = True,
        table_path=r'params\table',
        svm_result_path = r'params\svm',
        ) -> None:
        super(Offset_runner, self).__init__()

        self.result_dict = {}
        self.calibrated_ids = []
        self.input_dir = input_dir
        bins_calib_path = input_dir.joinpath('bins_calib')
        output_root = output_dir.joinpath('calib')
        make_output_dir(output_root)

        # self.mode_config = mode_config
        self.configured_modes = mode_config
        self.calib_target = mode_config.calib_target
        self.tmp_conf = mode_config.config_all

        logger.info("calibration target distance setting {} mm".format(self.calib_target))

        # need one or more {ID}_{MODE} folders in bins folder
        self.capture_folders = [fp for fp in bins_calib_path.glob('*') if fp.is_dir()]
        self.outcalib_dir = output_root

        self.radial_depth_calculation_using_xyz_enable = radial_depth_calculation_using_xyz_enable
        self.zerocount_th = zerocount_th
        self.dp_to_rom_indices = generate_lut(
            src_table_path=input_dir.joinpath(table_path,'table_dp.csv'),
            dst_table_path=input_dir.joinpath(table_path,'table_index.csv'),
        )
        checkresult, calibrated_ids = self.xyz_file_check(self.capture_folders,svm_result_path)
        if checkresult:
            self.calibrated_ids = calibrated_ids
    
    def xyz_file_check(self,capture_folders,svm_result_path):
        def load_svm_result(svm_path):
            svm = np.loadtxt(svm_path, delimiter=',', skiprows=1)
            return svm
        
        def calc_target_svm(svm):
            X_R = svm[:,0]
            Y_R = svm[:,1]
            Z_R = np.sqrt((1-(X_R*X_R + Y_R*Y_R)))
            R = self.calib_target / Z_R
            size = X_R.shape[0]
            target_svm_data = np.zeros([size,3])
            target_svm_data[:,0] = X_R * R
            target_svm_data[:,1] = Y_R * R
            target_svm_data[:,2] = Z_R * R
            return target_svm_data
        
        captured_ids = []
        csv_counts = []
        for mode_folder in capture_folders:
            id,mode = self.configured_modes.parse_sampleid_and_mode(mode_folder)
            if not id in captured_ids:
                self.result_dict[id]= {}
                
                svm_path = self.input_dir.joinpath(svm_result_path,'svm_{}.csv'.format(id))
                assert svm_path.exists()
                
                svm = load_svm_result(svm_path)
                self.result_dict[id]['svm'] = svm

                target_svm_data = calc_target_svm(svm)
                self.result_dict[id]['target_svm_data'] = target_svm_data

                captured_ids.append(id)

            csv_files = list(mode_folder.glob('XYZ_*.csv'))
            logger.info('sample-id: {}\tfound mode: {}\tfiles counts:{} '.format(id,mode,len(csv_files)))
            csv_counts.append(len(csv_files))

            self.result_dict[id][mode] = {}
            
        unique_list = list(dict.fromkeys(csv_counts))
        if 1 == len(unique_list):
            pass # OK
        else:
            value  = 'csv files counts are not same number. please check.'
            logger.warning(value)
            ret = input('+++ Do you want to abort processing? (y or n) +++: ')
            if 'y' == ret:
                logger.error("file num error")
                return False,None
        return True,captured_ids


    def calc_result(self,capture_folders,resultcheck=True):
        def find_nan(datas, thresh):
            map = np.isnan(datas)
            nan_counts = np.sum(map == True, axis=0)
            nan_addrs = np.where(nan_counts != 0)
            nans = {}
            nans['OK'] = {}
            nans['NG'] = {}
            for i in range(len(nan_addrs[0])):
                key = nan_addrs[0][i]
                nan_count = nan_counts[nan_addrs[0][i], nan_addrs[1][i]]
                if nan_count <= thresh:
                    okng = 'OK'
                else:
                    okng = 'NG'
                if not key in nans[okng]:
                    nans[okng][key] = 0
                if nans[okng][key] < nan_count:
                    nans[okng][key] = nan_count
            return nans

        def nanmean(datas, nans, axis=0):
            if 0 == len(nans):
                return np.mean(datas, axis=axis)
            else:
                nanave = np.nanmean(datas, axis=axis)
                ave = np.mean(datas, axis=axis)
                for key in nans:
                    ave[key] = nanave[key]
                return ave
            
        def get_temperature_from_csv(file):
            with open(file) as f:
                reader = csv.reader(f)
                for row in reader:
                    if 'TEMPERATURE_VAL' in row:
                        value = int(row[2])
                        return value
                    
        def average_xyz(input_dir: Path, zerocount_th=2):
            xyz_data = np.array([np.loadtxt(x,delimiter=',') for x in list(input_dir.glob('XYZ_*.csv'))])
            xyz_data[xyz_data[:, :, -1] == 0,:] = np.nan # replace 0 to nan
            nans = find_nan(xyz_data, zerocount_th)
            print(f"(average_xyz nans = {nans}")
            xyz_ave = nanmean(xyz_data, nans['OK'], axis=0)
            return xyz_ave

        def averaging_temperture(data, mode, tmp_conf):
            tempuerture = round(np.array(data).mean()) - 127
            if 0 > tempuerture:
                tempuerture = 0
            try:
                items = [['TEMP_CAL_EN', tmp_conf[mode]['temperature']['TEMP_CAL_EN']],
                        ['SENSOR_SLOPE[ps/degC]', tmp_conf[mode]['temperature']['SENSOR_SLOPE[ps/degC]']],
                        ['LDD_SLOPE[ps/degC]', tmp_conf[mode]['temperature']['LDD_SLOPE[ps/degC]']],
                        ['SENSOR_REF[deg]', tempuerture],
                        ['LDD_REF[deg]', tmp_conf[mode]['temperature']['LDD_REF[deg]']]]
            except:
                logger.warning('temperature param not found')
                items = [['TEMP_CAL_EN', 0],
                        ['SENSOR_SLOPE[ps/degC]', 0],
                        ['LDD_SLOPE[ps/degC]', 0],
                        ['SENSOR_REF[deg]', tempuerture],
                        ['LDD_REF[deg]', 0]]
            return items

        def calc_radial(xyz, radial_depth_calculation_using_xyz_enable=True):
            if radial_depth_calculation_using_xyz_enable:
                x, y, z = xyz[:,0],xyz[:,1],xyz[:,2]
                radial_depth = np.sqrt(x**2 + y**2 + z**2)
            else:
                radial_depth = xyz[:,2]
            return radial_depth

        for mode_folder in capture_folders:
            id, mode = self.configured_modes.parse_sampleid_and_mode(mode_folder)
            print(f"\nProcessing mode {mode}")
            temperature_data = [get_temperature_from_csv(file) for file in mode_folder.glob('*_ebd.csv')]
            xyz_ave = average_xyz(mode_folder,self.zerocount_th)
            temp_items = averaging_temperture(temperature_data, mode, self.tmp_conf)
            self.result_dict[id][mode]['xyz_average'] = xyz_ave
            self.result_dict[id][mode]['radial_average'] = calc_radial(xyz_ave,self.radial_depth_calculation_using_xyz_enable)
            self.result_dict[id][mode]['temperature'] = temp_items
            shift_error_tmp = calculate_shift_error(self.result_dict[id]['target_svm_data'], self.result_dict[id][mode]['radial_average'][self.dp_to_rom_indices])
            shift_error_tmp[np.isnan(shift_error_tmp)] = 0
            ret, shift_error = force_change_1byte_error(shift_error_tmp)
            if ret:
                logger.info('Success. force_change_1byte_error()')
                self.result_dict[id][mode]['shift_error'] = shift_error
            else:
                if resultcheck:
                    zero_count = np.count_nonzero(~(shift_error == 0))
                    if (len(shift_error) - zero_count) != 0:
                        logger.warning('!!!Warning!!!: {} {} contains {} Zero value'.format(id, mode, len(shift_error) - zero_count))
                    offsets = np.array(shift_error, np.int16)
                    if not (-2**15 <= offsets[0] < 2**15):
                        logger.warning('!!!Warning!!!: offset parameter for DP0 is too big')
                    diff = offsets[1:] - offsets[:-1]
                    print(f"--> np.min(diff) = {np.min(diff)}")
                    print(f"--> np.max(diff) = {np.max(diff)}")
                    if not (-2**7 <= np.min(diff) and np.max(diff) < 2**7):
                        logger.warning('!!!Warning!!!: the difference data is greater than expected value')
                # assert False, 'Exceeded the allowable range.' # 20250602 Turn off for test, use 128_check at rom_format
    
    def save_result(self, outcalib_dir, result_dict, calibrated_ids):
        def read_temp_result(items):
            for row in items:
                if 'SENSOR_REF[deg]' in row:
                    return int(row[1])

        def save_temperature_to_csv(path, items):
            with open(path, 'w', newline='') as f:
                writer = csv.writer(f)
                for item in items:
                    writer.writerow(item)

        for configured_mode, configured_value in self.configured_modes.config_all.items():
            if "Dual" not in configured_value['mode']:
                for id in calibrated_ids:
                    offset_path = outcalib_dir.joinpath('shiftErrCoef__{}__{}.csv'.format(id, configured_mode))
                    temp_path = outcalib_dir.joinpath('temp__{}__{}.csv'.format(id,configured_mode))
                    np.savetxt(offset_path, result_dict[id][configured_mode]['shift_error'], delimiter=',', fmt='%d')
                    save_temperature_to_csv(temp_path,result_dict[id][configured_mode]['temperature'])
                    logger.info('Created. {}'.format(offset_path))
                    logger.info('Created. {}'.format(temp_path))
            else: # search dual mode: if dual mode in mode_config
                logger.info("{} mode found in mode_config".format(configured_mode))
                for id in calibrated_ids:
                    dual_tmp = []
                    for single_mode, single_value in self.configured_modes.config_all.items():
                        try:
                            if "Dual" not in single_value['mode'] and configured_value['common'] == single_value['common']:
                                dual_tmp.append(read_temp_result(result_dict[id][single_mode]['temperature']))
                            else:
                                continue
                        except:
                            logger.warning('fail to find :{} {}'.format(id, single_mode))
                    if len(dual_tmp) == 0:
                        logger.warning('making dual temperature skipped')
                    else:
                        dual_path = outcalib_dir.joinpath('temp__{}__{}.csv'.format(id,configured_mode))
                        tempuerture = round(np.array(dual_tmp).mean())
                        if 0 > tempuerture:
                            tempuerture = 0
                        try:
                            items = [['TEMP_CAL_EN', self.tmp_conf[configured_mode]['temperature']['TEMP_CAL_EN']],
                                    ['SENSOR_SLOPE[ps/degC]', self.tmp_conf[configured_mode]['temperature']['SENSOR_SLOPE[ps/degC]']],
                                    ['LDD_SLOPE[ps/degC]', self.tmp_conf[configured_mode]['temperature']['LDD_SLOPE[ps/degC]']],
                                    ['SENSOR_REF[deg]', tempuerture],
                                    ['LDD_REF[deg]', self.tmp_conf[configured_mode]['temperature']['LDD_REF[deg]']]]
                        except:
                            logger.warning('temperature param not found')
                            items = [['TEMP_CAL_EN', 0],
                                    ['SENSOR_SLOPE[ps/degC]', 0],
                                    ['LDD_SLOPE[ps/degC]', 0],
                                    ['SENSOR_REF[deg]', tempuerture],
                                    ['LDD_REF[deg]', 0]]
                        save_temperature_to_csv(dual_path,items)
                        logger.info("Created. : {} ".format(dual_path))
        
    def run_and_save(self,resultcheck = True):
        self.calc_result(self.capture_folders,resultcheck)
        self.save_result(self.outcalib_dir, self.result_dict, self.calibrated_ids)  