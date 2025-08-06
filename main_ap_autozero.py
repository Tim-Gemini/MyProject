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
from AP_AutoZero.peak import calc_reserved_1
import argparse

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", help="input directory")
    parser.add_argument("--output-path", help="output file")
    parser.add_argument("--en", type=int, default=1, help="AP_AutoZero enable")              # option
    parser.add_argument("--filter", default="*peak*.csv", help="input filename filter")     # option
    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.input_dir is not None
    assert args.output_path is not None
    output_path = args.output_path
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    filename_filter = args.filter

    input_paths = glob.glob(os.path.join(args.input_dir, filename_filter))
    assert len(input_paths) != 0

    calc_reserved_1(input_paths, output_path, args.en)

    
