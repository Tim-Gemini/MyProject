# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import shutil
from calibrator import run_calibration as run_calibration_from_csv
from calibrator_intensity import run_calibration as run_calibration_from_csv_intensity
from utils.folder_name import make_output_dir
from utils.exceptions import InvalidCalibrationmodeException
from pathlib import Path

def run_calibration(**kwargs):
    sample_id = kwargs['sample_id']
    input_dir = Path(kwargs['input_dir'])
    work_dir = Path(kwargs['work_dir'])

    if work_dir.exists():
        make_output_dir(work_dir)
    work_input_dir  = work_dir.joinpath('INPUT')
    work_output_dir = work_dir.joinpath('OUTPUT')
    work_output_dir.mkdir(exist_ok=True,parents=True)

    shutil.copytree(input_dir, work_input_dir)
    # step3 calibration
    if kwargs['calibraton_mode'] == "fullscan":
        run_calibration_from_csv(
            sample_id=sample_id,
            work_dir=work_dir,
            logs_dir=kwargs['logs_dir'],
            config_file=kwargs['config_file'],
            id_hi_res=kwargs['id_hi_res'],
            id_rx=kwargs['id_rx'],
            undistortion_hi_res=kwargs['undistortion_hi_res'],
            debug_mode=kwargs['debug_mode'],
        )
    elif kwargs['calibraton_mode'] == "intensity":
        run_calibration_from_csv_intensity(
            sample_id=sample_id,
            work_dir=work_dir,
            logs_dir=kwargs['logs_dir'],
            config_file=kwargs['config_file'],
            id_hi_res=kwargs['id_hi_res'],
            id_rx=kwargs['id_rx'],
            undistortion_hi_res=kwargs['undistortion_hi_res'],
            debug_mode=kwargs['debug_mode'],
        )
    else:
        raise InvalidCalibrationmodeException(kwargs['calibraton_mode'])

if __name__ == '__main__':
    import time
    import argparse

    parser = argparse.ArgumentParser()
    # required
    parser.add_argument("--sample-id", help="input sample id (ex. A125)")
    parser.add_argument("--input-dir", help="input directory")
    # optional
    parser.add_argument("--mode", default="fullscan", help="select fullscan or intensity")
    parser.add_argument("--work", default=r"C:\temp\dToF\work", help="working directory")
    parser.add_argument("--logs", default=r".\sample_data\svm\logs", help="output directory")
    parser.add_argument("--config", default="config_sample.json", help="config file")
    parser.add_argument("--id-hi-res", default="hi_res_sample", help="config id for high resolution")
    parser.add_argument("--id-rx", default="rx_sample", help="config id for Rx")
    parser.add_argument("--undistort", action="store_true", help="undistort high resolution image")
    parser.add_argument("--debug", action="store_true", help="debug mode enable")
    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.sample_id is not None
    assert args.input_dir is not None

    start = time.time()
    run_calibration(
        sample_id=args.sample_id,
        input_dir=args.input_dir,
        logs_dir=args.logs,
        work_dir=args.work,
        config_file=args.config,
        id_hi_res=args.id_hi_res,
        id_rx=args.id_rx,
        undistortion_hi_res=args.undistort,
        debug_mode=args.debug,
        calibraton_mode=args.mode,
    )
    print(f'{time.time() - start:.03f} sec')
