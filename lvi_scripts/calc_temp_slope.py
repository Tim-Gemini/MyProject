import shutil
import os
import sys
import csv
import argparse
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from data_parser import *

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--out-dir")
    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.out_dir is not None

    out_path = os.path.join(os.getcwd(), args.out_dir)
    image_path = os.path.join(os.getcwd(), args.raw_data_dir)
    folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]

    for folder in folders:
        print('processing {}'.format(folder))
        barcodeSN, mode = folder.split('_', 1)

        peaks_z = []
        temp = []
        images = [f for f in os.listdir(os.path.join(image_path, folder)) if f.endswith(".csv")]
        for image in images:
            fullframe = np.loadtxt(os.path.join(image_path, folder, image), delimiter=',')
            peak_z, _, _ = fullframe_process(fullframe, dp_ascending=True)
            peaks_z.append(peak_z)
            temp.append(int(fullframe[0][224]) - 128)

        # calc
        ave_depth = np.nanmean(peaks_z, axis=0)
        ave_center = (ave_depth[275] + ave_depth[276] + ave_depth[299] + ave_depth[300]) / 4

        ave_temp = sum(temp) / len(temp)

        if not os.path.exists(out_path):
            os.makedirs(out_path)

        temp_file_path = os.getcwd()

        # Appended new result to existed file in MI_dCalib folder
        with open(os.path.join(temp_file_path, 'temperature_{}.ini'.format(barcodeSN)), "a") as file:
            file.write('[{}]\n'.format(mode))
            file.write('temperature={:0.1f} degC\n'.format(ave_temp))
            file.write('depth_center={:0.3f}\n'.format(ave_center))
            file.write('\n')

        # Write to new file inside MI_dCalib\valid\Barcode folder
        with open(os.path.join(out_path, 'temperature_{}.ini'.format(barcodeSN)), "a") as file:
            file.write('[{}]\n'.format(mode))
            file.write('temperature={:0.1f} degC\n'.format(ave_temp))
            file.write('depth_center={:0.3f}\n'.format(ave_center))
            file.write('\n')

shutil.copytree(out_path, os.path.join(os.getcwd(), 'temp_data'))
