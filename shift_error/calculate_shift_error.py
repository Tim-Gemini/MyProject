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
from subroutine.order import generate_lut

SPEED_OF_LIGHT = 299792458      # m/s
DISTANCE = 600

def calculate_shift_error(svm, radial_depth):
    
    assert isinstance(svm, np.ndarray)
    assert isinstance(radial_depth, np.ndarray)

    r = np.linalg.norm(svm, axis=1)

    offset = radial_depth - r    # mm

    shift_error = (offset / SPEED_OF_LIGHT) * 10**(12-3)    # mm -> psec
    shift_error = shift_error * 2

    return shift_error


def image2radial_depth(input_path, output_path):
    image = np.loadtxt(input_path, delimiter=',')
    radial_depth = image.flatten('F')
    xyz = np.empty((radial_depth.size, 3), dtype=radial_depth.dtype)
    xyz[:, 0] = 0
    xyz[:, 1] = 0
    xyz[:, 2] = radial_depth
    np.savetxt(output_path, xyz, delimiter=',', fmt='%f')


def main(
    svm_path,
    h2d_path,
    dp_table_path,
    rom_table_path,
    output_order_path,
    radial_depth_calculation_using_xyz_enable=False,
    calibration_target = DISTANCE,
):
    dp2rom = generate_lut(dp_table_path, rom_table_path)
    svm_data = np.loadtxt(svm_path, delimiter=',', skiprows=1)

    X_R = svm_data[:,0]
    Y_R = svm_data[:,1]
    Z_R = np.sqrt((1-(X_R*X_R + Y_R*Y_R)))
    R = calibration_target / Z_R

    size = svm_data.shape[0]
    new_svm_data = np.zeros([size,3])

    new_svm_data[:,0] = X_R * R
    new_svm_data[:,1] = Y_R * R
    new_svm_data[:,2] = Z_R * R

    xyz = np.loadtxt(h2d_path, delimiter=',')
    if radial_depth_calculation_using_xyz_enable:
        x, y, z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
        radial_depth = np.sqrt(x**2 + y**2 + z**2)
    else:
        radial_depth = xyz[:, 2]
    radial_depth = radial_depth[dp2rom]

    shift_error = calculate_shift_error(new_svm_data, radial_depth)     # rom order

    rom2out = generate_lut(rom_table_path, output_order_path)
    shift_error = shift_error[rom2out]
    shift_error[np.isnan(shift_error)] = 0
    return shift_error