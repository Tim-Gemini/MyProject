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
from csv2jdict_for_mp import csv2dict_for_mp_and_ref_coordinate
from MPxy_generator.make_mpxy_def import make_mpxy_def,make_setting_csv
from hist_builder.assign_hb import assign_hb_from_dict
from calibration_result2json import read_mode_design


def main(mp_path, ref_path, mode_design_path, output_path,output_path_csv, output_path_csv_noshift, output_path_csv_twoshift):
    # get mp coordinates and ref coordinates
    data_dict = csv2dict_for_mp_and_ref_coordinate(mp_path, ref_path)

    # load mode design
    mode_design = read_mode_design([mode_design_path])[0]

    # add hist builder numbers from data_dict
    data_dict = assign_hb_from_dict(data_dict, mode_design)

    # make MPxy.def
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    make_mpxy_def(output_path, data_dict)
    make_setting_csv(output_path_csv, data_dict)

    # [Extra] +0 mp shift (cancel mp shift) csv
    for i in range(576):
        data_dict['MP_coordinates'][i][0] -= 1
    make_setting_csv(output_path_csv_noshift, data_dict)

    # [Extra] +2 mp shift csv
    for i in range(576):
        data_dict['MP_coordinates'][i][0] += 2
    make_setting_csv(output_path_csv_twoshift, data_dict)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--mp-path", help="input file (csv)")
    parser.add_argument("--ref-path", help="input file (csv)")
    parser.add_argument("--mode-design-path", help="input file (csv)")
    parser.add_argument("--output-path", help="output file (def)")
    parser.add_argument("--output-path-csv", help="output file (csv)")
    parser.add_argument("--output-path-csv-noshift", help="output file (csv) for no shift")
    parser.add_argument("--output-path-csv-twoshift", help="output file (csv) for 2-pixel shift")
    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.mp_path is not None
    assert args.ref_path is not None
    assert args.mode_design_path is not None
    assert args.output_path is not None
    assert args.output_path_csv is not None
    assert args.output_path_csv_noshift is not None
    assert args.output_path_csv_twoshift is not None

    main(
        mp_path=args.mp_path,
        ref_path=args.ref_path,
        mode_design_path=args.mode_design_path,
        output_path=args.output_path,
        output_path_csv=args.output_path_csv,
        output_path_csv_noshift=args.output_path_csv_noshift,
        output_path_csv_twoshift = args.output_path_csv_twoshift
    )
