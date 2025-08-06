# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import numpy as np
import numpy.lib.recfunctions as rfn

def output_svm_csv(input_path, output_path):
    data = np.loadtxt(input_path, delimiter=',', skiprows=1)

    r = np.linalg.norm(data[:, 0:3], axis=1)

    output = np.empty(data.shape[0], dtype=[('X/R', float), ('Y/R', float)])
    output['X/R'] = data[:, 0] / r
    output['Y/R'] = data[:, 1] / r

    np.savetxt(output_path, output, fmt='%f,%f', delimiter=',', header=','.join(output.dtype.names), comments='')

def output_svm_csv_from_data(output_path,data):
    svm_data = rfn.structured_to_unstructured(data)
    r = np.linalg.norm(svm_data[:, 0:3], axis=1)

    output = np.empty(svm_data.shape[0], dtype=[('X/R', float), ('Y/R', float)])
    output['X/R'] = svm_data[:, 0] / r
    output['Y/R'] = svm_data[:, 1] / r

    np.savetxt(output_path, output, fmt='%f,%f', delimiter=',', header=','.join(output.dtype.names), comments='')


def output_svm_dp_order_csv(input_path, output_path, rom2dp):
    data = np.loadtxt(input_path, delimiter=',', skiprows=1)

    r = np.linalg.norm(data[:, 0:3], axis=1)

    output = np.empty(data.shape[0], dtype=[('DP No.', int), ('X', float), ('Y', float)])
    output['X'] = data[:, 0] / r
    output['Y'] = data[:, 1] / r

    output_dp = output[rom2dp]
    output_dp['DP No.'] = np.arange(data.shape[0])
    np.savetxt(
        output_path,
        output_dp,
        fmt='%d,%f,%f',
        delimiter=',',
        header=','.join(output.dtype.names),
        comments=''
    )


def convert_svm_z(input_path, output_path, dist_z):
    dtype_svm = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
    dtype_mp = [('mp_left', int), ('mp_top', int), ('mp_height', int), ('mp_width', int)]
    dtype = dtype_svm + dtype_mp
    data = np.loadtxt(input_path, delimiter=',', dtype=dtype, skiprows=1)
    data['X'] = (data['X'] / data['Z']) * dist_z
    data['Y'] = (data['Y'] / data['Z']) * dist_z
    data['Z'] = dist_z
    header = ','.join(data.dtype.names)
    np.savetxt(output_path, data,
               delimiter=',', fmt='%f,%f,%f,%f,%f,%d,%d,%d,%d,%d', header=header, comments='')
