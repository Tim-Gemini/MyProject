# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions

from pathlib import Path
from utils.make_calib2reg import MakeCalib2

def make_calib2reg_for_calib(sample_id,svm_filepath,input_mdesign,outputdir):
    mc2 = MakeCalib2(
        input_mdesign,
        svm_filepath,
        mode="calibration"
    )
    mc2.make_csv(sample_id,outputdir)

def make_calib2reg_for_valid(sample_id,svm_filepath,input_mdesign,offset_filepath,dsshiftval_filepath,temp_filepath,outputdir):
    mc2 = MakeCalib2(
        input_mdesign,
        svm_filepath,
        offset_filepath,
        dsshiftval_filepath,
        temp_filepath,
        mode="validation"
    )
    mc2.make_csv(sample_id,outputdir)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample_id", help="input sample id (ex. A125)")
    parser.add_argument("--input_svm", help="svm result csv path")
    parser.add_argument("--input_mdesign", help="svm result csv path")
    parser.add_argument("--output_dir",help="output dir path")
    parser.add_argument("--input_ofs",default=None, help="offset result path")
    parser.add_argument("--input_dsv",default=None, help="dsshiftval result path")
    parser.add_argument("--input_tmp",default=None, help="temp result path")
    args = parser.parse_args()
    outputdir = Path(args.output_dir)

    assert args.input_svm is not None

    if not outputdir.exists():
        outputdir.mkdir(exist_ok=True,parents=True)
        
    if args.input_ofs is None:
        print("make calib_param2_reg for calib")
        make_calib2reg_for_calib(args.sample_id,args.input_svm,args.input_mdesign,outputdir)
    else:
        assert args.input_ofs is not None
        assert args.input_dsv is not None
        assert args.input_tmp is not None
        print("make calib_param2_reg for valid")
        make_calib2reg_for_valid(args.sample_id,args.input_svm,args.input_mdesign,args.input_ofs,args.input_dsv,args.input_tmp,outputdir)