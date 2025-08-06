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
import numpy as np
from SVM_calibration.main import main as run_svm
from subroutine.order import generate_lut
import pathlib
import json
import matplotlib.pyplot as plt
import csv

from subroutine.detect_spot_positions import make_diff_image
from find_mp_coordinate import (
    find_mp,
    find_mp_10m
)

config_path = os.path.join(os.path.dirname(__file__),'calibrator_intensity_config.json')

with open(config_path) as f:
    cbr_config = json.load(f)

def load_file(file_path):
    return np.loadtxt(file_path, delimiter=',')

def csv_write(csv_path, data):
    with open(csv_path, 'w', newline='') as csvfile:
        for item in range(data.shape[0]):
            csv_writer = csv.writer(csvfile)
            line = [data[item][0], data[item][1], data[item][2], data[item][3]]
            csv_writer.writerow(line)
    print(f"$$$ -> Saved data at {csv_path}")

class Intensity_MPrunner(object):
    def __init__(
            self,
            rx_checker_and_spot_image,
            rx_checker_image,
            svm_data,
            replace_flag,
            dp_to_rom_indices,
            num_spot_2d = (24,24),
            select_retry=True,
            max_dist=2,
            search_margin=24,
            max_retry=10000,
            im_size = (170,140),
            **mp_convert_conf
        ) -> None:
        super(Intensity_MPrunner, self).__init__()
        self.height,self.width = im_size
        self.dp_to_rom_indices = dp_to_rom_indices
        self.num_spot_per_col,self.num_spot_per_row = num_spot_2d
        self.select_retry = select_retry
        self.max_dist = max_dist
        self.search_margin = search_margin
        self.max_retry = max_retry
        self.svm_and_mp_data, self.spot_coordinate = self.setup_for_mpcoordinate(rx_checker_and_spot_image, rx_checker_image, svm_data, replace_flag,**mp_convert_conf)

    def find_mp_all(self, bank_image, bank_spot, rx_flag,**mp_convert_conf):
        bank_spot_rx = bank_spot.copy()
        print("\n$$$ Change error spot to nan:")
        # print("$$$ <- (BEFORE) bank_spot_rx:\n{}".format(bank_spot_rx))
        # print("$$$ <- rx_flag:\n{}".format(rx_flag))
        bank_spot_rx[~rx_flag] = np.nan
        # print("$$$ -> (AFTER) bank_spot_rx:\n{}".format(bank_spot_rx))
        ###############################################################################
        # decide MP size
        ###############################################################################
        print("\n$$$ Find MP:")
        bank_mp_data = find_mp(bank_image, bank_spot_rx)
        csv_write("sample_data/svm_intensity/bank_mp.csv", bank_mp_data)

        print("\n$$$ Find MP at 10m (Projected):")
        bank_mp_data_10m = find_mp_10m(bank_spot_rx, bank_mp_data, **mp_convert_conf)
        csv_write("sample_data/svm_intensity/bank_mp_10m.csv", bank_mp_data_10m)

        return np.array(bank_mp_data), np.array(bank_mp_data_10m)

    def setup_for_mpcoordinate(self, rx_checker_and_spot_image, rx_checker_image, svm_data, replace_flag,**mp_convert_conf):
        print("\n$$$ Step 9: Setup for MPxy")
        spot_image_mp = np.flipud(make_diff_image(rx_checker_and_spot_image, rx_checker_image, gain_adjustment_to_diff_images=False, sigma=None)) # flip

        dtype = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
        svm_all = np.zeros(svm_data.source.shape[0], dtype=dtype)
        svm_all['X'] = svm_data.source[:, 0]
        svm_all['Y'] = svm_data.source[:, 1]
        svm_all['Z'] = svm_data.source[:, 2]
        svm_all['u'] = svm_data.destination[:, 0]
        svm_all['v'] = self.height - 1 - svm_data.destination[:, 1] # flip
        svm_all['flag'] = replace_flag
        print("$$$ <- svm_all['u'] = svm_data.destination[:, 0]")
        print("$$$ <- svm_all['v'] = self.height - 1 - svm_data.destination[:, 1] # flip")
        spot_coordinate = np.array([svm_all['u'], svm_all['v']]).T
        print("$$$ -> spot_coordinate = np.array([svm_all['u'], svm_all['v']]).T")
        rx_flags = svm_all['flag']
        _, mp_data = self.find_mp_all(spot_image_mp, spot_coordinate, rx_flags,**mp_convert_conf)
        # print("$$$ -> [setup_for_mpcoordinate] mp_data:\n{}".format(mp_data))
        svm_and_mp_data = np.zeros((576,10))
        svm_and_mp_data[:,0] = svm_all['X']
        svm_and_mp_data[:,1] = svm_all['Y']
        svm_and_mp_data[:,2] = svm_all['Z']
        svm_and_mp_data[:,3] = svm_all['u']
        svm_and_mp_data[:,4] = svm_all['v']
        svm_and_mp_data[:,5] = svm_all['flag']
        svm_and_mp_data[:,6] = mp_data[:,0]
        svm_and_mp_data[:,7] = mp_data[:,1]
        svm_and_mp_data[:,8] = mp_data[:,2]
        svm_and_mp_data[:,9] = mp_data[:,3]
        svm_and_mp_data = svm_and_mp_data[svm_all['v'].argsort(),:] # sort by row
        spot_coordinate = spot_coordinate[svm_all['v'].argsort(),:] # sort by row
        return svm_and_mp_data, spot_coordinate
    
    def sort_svm_and_mp(self,svm_and_mp_data,spot_coordinate,num_spot_per_col,num_spot_per_row, select_retry = True , max_dist=2, search_margin = 2, max_retry=10000):
        #this sort may not work well on other HW systems(especially distortion)
        def conv_to_int(x,y):
            return int(x), int(y)
        
        def check_spot_dist_ok(select_spots,num_spot_per_col,max_dist):
            x, y = np.squeeze(np.split(select_spots, 2, 1))
            a, b, c = np.polyfit(y, x, 2)
            x_th = a*(y**2) + b*y + c
            mask_1st = np.bitwise_and(x - x_th <= max_dist,x - x_th > -1 * max_dist) # Check if spot is within threshold
            if np.count_nonzero(mask_1st)  != num_spot_per_col:
                return False,mask_1st
            else:
                return True,None
            
        even_l = []
        odd_l = []
        coord_int = np.array([conv_to_int(x,y) for x,y in spot_coordinate])
        u_sort_idx = np.lexsort((coord_int[:,1], coord_int[:,0])) #sort by "u", then by "v"
        index_2d = np.zeros((num_spot_per_col,num_spot_per_row),dtype=np.int32)
        
        spot_coord_sortu = spot_coordinate[u_sort_idx,:]
        for row_iter in range(num_spot_per_row):
            select_idx = range(num_spot_per_col)
            col_data = spot_coord_sortu[select_idx,:] # first, select one col of ch spots
            col_data_int = np.array([conv_to_int(x,y) for x,y in col_data])

            check_ok,spot_mask = check_spot_dist_ok(col_data,num_spot_per_col,max_dist)
            if not check_ok:
                if select_retry:
                    num_outlier = np.count_nonzero(spot_mask!=True)
                    select_ok = np.array(select_idx)[spot_mask]
                    for i in range(max_retry):
                        random_idx = np.random.choice(range(num_spot_per_col,num_spot_per_col+search_margin), num_outlier, replace=False)
                        new_idx = np.concatenate([select_ok,random_idx])
                        col_data = spot_coord_sortu[new_idx[new_idx.argsort()],:]
                        check_ok,_ = check_spot_dist_ok(col_data,num_spot_per_col,max_dist)
                        if check_ok:
                            col_data_int = np.array([conv_to_int(x,y) for x,y in col_data])
                            select_idx = new_idx[new_idx.argsort()]
                            print("spot_select retry{:02d} end".format(i))
                            break
                else:
                    print("spot_select failed")
                    break
                
            sort_idx_col = np.lexsort((col_data_int[:,0],col_data_int[:,1])) + num_spot_per_col*row_iter #sort by row, then by col in select col
            if row_iter//2%2 == 0:
                even_l.append(sort_idx_col)
            else:
                odd_l.append(sort_idx_col)

            spot_coord_sortu = np.delete(spot_coord_sortu, select_idx, axis=0)
            
        index_2d[0::2,:] = np.array(even_l)
        index_2d[1::2,:] = np.array(odd_l)
        
        sort_idx = index_2d.flatten()
        sorted_data = svm_and_mp_data[u_sort_idx,:][sort_idx,:]
        return sorted_data
    
    def run_and_save(self,output_root,sample_id):
        def make_mpoutput(output_path,sorted_data):
            dtype_mp = [('u', float), ('v', float), ('flag', int),('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
            output_mp = np.core.records.fromarrays(sorted_data[:,3:].T, dtype=dtype_mp)
            header = ','.join(output_mp.dtype.names)
            np.savetxt(output_path, output_mp,
                    delimiter=',', fmt='%f,%f,%d,%d,%d,%d,%d', header=header, comments='')

        def output_svm_csv(output_path,sorted_data):
            r = np.linalg.norm(sorted_data[:, 0:3], axis=1)

            output = np.empty(sorted_data.shape[0], dtype=[('X/R', float), ('Y/R', float)])
            output['X/R'] = sorted_data[:, 0] / r
            output['Y/R'] = sorted_data[:, 1] / r

            np.savetxt(output_path, output, fmt='%f,%f', delimiter=',', header=','.join(output.dtype.names), comments='')

            fig = plt.figure()
            ax = fig.add_subplot(111)
            mappable = plt.scatter(sorted_data[:, 0], sorted_data[:, 1], c=sorted_data[:, 3])
            plt.xlim(-400, 400)
            plt.ylim(-400, 400)
            fig.colorbar(mappable, ax=ax)
            plt.savefig("Rx.png")
            plt.close()

        sorted_data = self.sort_svm_and_mp(
            self.svm_and_mp_data,
            self.spot_coordinate,
            self.num_spot_per_col,
            self.num_spot_per_row,
            self.select_retry,
            self.max_dist,
            self.search_margin,
            self.max_retry
            )

        make_mpoutput(output_root.joinpath('mp_{}_Low.csv'.format(sample_id)),sorted_data)
        make_mpoutput(output_root.joinpath('mp_{}_High.csv'.format(sample_id)),sorted_data)
        output_svm_csv(output_root.joinpath('svm_{}.csv'.format(sample_id)),sorted_data)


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
        output_svm_dir      = output_root.joinpath('10_SVM')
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

    for bank_id in range(bank_num):
        label = label_format.format(bank_id)
        hi_res_tx_on_path = input_ir_cam_dir.joinpath(hi_res_tx_on_file_format)
        rx_tx_on_path = input_rx_dir.joinpath(rx_tx_on_file_format)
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
    
    # for intensity mode
    dp_to_rom_indices = generate_lut(
        src_table_path=input_root.joinpath('table_dp.csv'),
        dst_table_path=input_root.joinpath('table_index.csv'),
    )

    rx_checker_and_spot_image = load_file(rx_tx_on_path)
    rx_checker_image = load_file(rx_path)

    intmp_r = Intensity_MPrunner(
        rx_checker_and_spot_image,
        rx_checker_image,
        svm_data,
        replace_flag,
        dp_to_rom_indices,
        **cbr_config["MP_COORDINATE"]["mp_convert"]
    )
    intmp_r.run_and_save(output_root,sample_id)
    