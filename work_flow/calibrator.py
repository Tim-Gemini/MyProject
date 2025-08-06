# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import os
import shutil
import numpy as np
from step_11_run_flipud_svm_uv import main as flip_svm_coordinate
from step_20_run_mp_coordinate import main as run_mp_coordinate, save_mpxy_result
from step_31_output_svm_csv import output_svm_csv,output_svm_csv_from_data
from SVM_calibration.main import main as run_svm, read_svm_result, save_svm_result,make_svm_data, SPOT_POSITION_ERROR_FILE_NAME
from subroutine.order import generate_lut
import pathlib
import json

config_path = os.path.join(os.path.dirname(__file__),'calibrator_config.json')

with open(config_path) as f:
    cbr_config = json.load(f)

def run_calibration(sample_id: str, work_dir: pathlib.WindowsPath,**kwargs):
    config_file = kwargs['config_file']
    id_hi_res = kwargs['id_hi_res']
    id_rx = kwargs['id_rx']
    undistortion_hi_res = kwargs['undistortion_hi_res']
    debug_mode = kwargs['debug_mode']

    ###########################################################################
    #
    #                               DEFINITIONS
    #
    ###########################################################################
    input_root  = work_dir.joinpath('INPUT')
    output_root = work_dir.joinpath('OUTPUT')

    input_ir_cam_dir = input_root.joinpath('IRCam')
    input_rx_dir = input_root.joinpath('Rx')
    config_path = input_root.joinpath(config_file)

    if debug_mode:
        output_svm_dir      = output_root.joinpath('10_SVM')
        output_svm_flip_dir = output_root.joinpath('11_SVM_FLIP_UP_DOWN')
        output_mp_csv_dir   = output_root.joinpath('20_MP_COORDINATE_CSV')
        output_svm_dir.mkdir(exist_ok=True,parents=True)
        output_svm_flip_dir.mkdir(exist_ok=True,parents=True)
        output_mp_csv_dir.mkdir(exist_ok=True,parents=True)
    else:
        output_svm_dir      = None
        output_svm_flip_dir = None
        output_mp_csv_dir   = None

    ###########################################################################
    #
    #                                  SVM PART
    #
    ###########################################################################
    
    hi_res_file_format          = cbr_config['SVM']['hi_res_file_format']
    hi_res_tx_on_file_format    = cbr_config['SVM']['hi_res_tx_on_file_format']
    rx_file_format              = cbr_config['SVM']['rx_file_format']
    rx_tx_on_file_format        = cbr_config['SVM']['rx_tx_on_file_format']
    bank_num = cbr_config['SVM']['bank_num']
    label_format = 'bank{:02d}'
    hi_res_path = os.path.join(input_ir_cam_dir, hi_res_file_format)
    rx_path = os.path.join(input_rx_dir, rx_file_format)

    svm_all = []
    errors = []
    
    for bank_id in range(bank_num):
        label = label_format.format(bank_id)
        hi_res_tx_on_path = input_ir_cam_dir.joinpath(hi_res_tx_on_file_format.format(bank_id))
        rx_tx_on_path = input_rx_dir.joinpath(rx_tx_on_file_format.format(bank_id))
        print('#### start', label, '###')
        if output_svm_dir is not None:
            output_dir = output_svm_dir.joinpath(label)
        else:
            output_dir =None
        
        svm_data, replace_flag, _, _ = run_svm(
                hi_res_path=hi_res_path,
                hi_res_tx_on_path=hi_res_tx_on_path,
                rx_path=rx_path,
                rx_tx_on_path=rx_tx_on_path,
                config_path=config_path,
                id_hi_res=id_hi_res,
                id_rx=id_rx,
                undistortion_hi_res=undistortion_hi_res,
                log_dir=output_dir
            )
        svm_all.append(make_svm_data(svm_data,replace_flag))
        if output_svm_dir is not None:
            dst_csv_path = output_svm_dir.joinpath('{}_output.csv'.format(label))

            save_svm_result(dst_csv_path, svm_data, replace_flag)
            src_png_path = output_dir.joinpath('output.png')
            dst_png_path = output_svm_dir.joinpath('{}_output.png'.format(label))
            shutil.copy2(src_png_path, dst_png_path)
            # output spot position errors
            input_file = os.path.join(output_svm_dir, label, SPOT_POSITION_ERROR_FILE_NAME)
            error = np.loadtxt(input_file, delimiter=',')
            errors.append(error)
    
    if debug_mode:
        errors = np.array(errors)
        output_path = os.path.join(output_svm_dir, SPOT_POSITION_ERROR_FILE_NAME)
        with open(output_path, 'w') as f:
            f.write('bank,std,max\n')
            for i, (std_val, max_val) in enumerate(zip(errors[:, 0], errors[:, 1])):
                f.write(f'{i},{std_val},{max_val}\n')

    ###########################################################################
    #
    #                            MP COORDINATE PART
    #
    ###########################################################################
    spad_size = np.loadtxt(rx_path, delimiter=',').shape
    svm_all_flipud = []
    if output_svm_flip_dir is not None:
        # generate mp coordinate input
        flip_svm_coordinate(
            input_dir=output_svm_dir,
            output_dir=output_svm_flip_dir,
            im_size=spad_size,   # height, width
            show_fig=False,
        )
        spot_paths = output_svm_flip_dir.glob('*bank*flipud.csv')
        for spot_path in spot_paths:
            svm_all_flipud.append(read_svm_result(spot_path))
    else:
        for data in svm_all:
            data['v'] = spad_size[0] - 1 - data['v']
            svm_all_flipud.append(data)

    # generate lut
    rom_to_dp_indices = generate_lut(
        src_table_path=input_root.joinpath('table_index.csv'),   # ROM order
        dst_table_path=input_root.joinpath('table_dp.csv'),      # DP order
    )

    sorted_svm_60cm, sorted_mp_data_60cm, sorted_svm, sorted_mp_data, _ = run_mp_coordinate(
            bank_table_path     = os.path.join(input_root, 'table_bank.csv'),
            index_table_path    = os.path.join(input_root, 'table_index.csv'),
            bank_path_pattern   = os.path.join(input_rx_dir,cbr_config['MP_COORDINATE']['rx_tx_on_file_format']),
            txoff_path_pattern  = os.path.join(input_rx_dir,cbr_config['MP_COORDINATE']['rx_file_format']),
            svm_all=svm_all_flipud,
            diff_image=True,
            rom2dp=rom_to_dp_indices,
            log_dir=output_mp_csv_dir,
            **cbr_config["MP_COORDINATE"]["mp_convert"]
        )

    ###########################################################################
    #
    #                                  OUTPUT
    #
    ###########################################################################

    if debug_mode:
        output_svm_csv(
            input_path=os.path.join(output_mp_csv_dir, 'output_mp_60cm.csv'),
            output_path=os.path.join(output_root, f'svm_{sample_id}.csv'),
        )
        shutil.copy2(
            src=os.path.join(output_mp_csv_dir, 'output_mp_only_10m.csv'),
            dst=os.path.join(output_root, f'mp_{sample_id}_Low.csv'),
        )
        shutil.copy2(
            src=os.path.join(output_mp_csv_dir, 'output_mp_only_10m.csv'),
            dst=os.path.join(output_root, f'mp_{sample_id}_High.csv'),
        )
    else:
        output_svm_csv_from_data(output_root.joinpath('svm_{}.csv'.format(sample_id)),sorted_svm_60cm)
        save_mpxy_result(output_root.joinpath('mp_{}_Low.csv'.format(sample_id)),sorted_svm,sorted_mp_data)
        save_mpxy_result(output_root.joinpath('mp_{}_High.csv'.format(sample_id)),sorted_svm, sorted_mp_data)


