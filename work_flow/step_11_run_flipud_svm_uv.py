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
import glob
import numpy as np
import matplotlib.pyplot as plt


def main(
    input_dir,
    output_dir,
    im_size,  # height, width
    show_fig,
):
    pathname = os.path.join(input_dir, 'bank**_output.csv')
    height, width = im_size
    os.makedirs(output_dir, exist_ok=True)

    # flip u,v upside down
    dtype = [('X', float), ('Y', float), ('Z', float), ('u', float), ('v', float), ('flag', bool)]
    for path in glob.glob(pathname):
        data = np.loadtxt(path, delimiter=',', dtype=dtype, skiprows=1)
        data['v'] = height - 1 - data['v']
        output_path = os.path.join(output_dir, os.path.basename(path).replace('.csv', '_flipud.csv'))
        header = ','.join(data.dtype.names)
        fmt = '%f,%f,%f,%f,%f,%d'
        np.savetxt(output_path, data, delimiter=',', fmt=fmt, header=header, comments='')

    if show_fig:
        image_pathname = os.path.join(input_dir, 'Rx', 'Bank**_Flipud.csv')
        data_pathname = os.path.join(output_dir, '*_flipud.csv')
        for image_path, data_path in zip(glob.glob(image_pathname), glob.glob(data_pathname)):
            image = np.loadtxt(image_path, delimiter=',')
            data = np.loadtxt(data_path, delimiter=',', dtype=dtype, skiprows=1)
            flag = data['flag']

            plt.imshow(image, cmap='gray')
            plt.scatter(data['u'][flag], data['v'][flag], marker='x', c='r')
            plt.scatter(data['u'][~flag], data['v'][~flag], marker='x', c='b')
            plt.tight_layout()
            plt.show()
