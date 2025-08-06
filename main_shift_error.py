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
from utils.offset_tools import Modeconfig_reader,Offset_runner

def run_calibration(**kwargs):
    input_dir = Path(kwargs['input_dir'])
    config_path = input_dir.joinpath(kwargs['mode_config'])

    if kwargs['output_dir'] is None:
        output_dir = input_dir.parent.joinpath('output')
    if not output_dir.exists():
        output_dir.mkdir(exist_ok=True,parents=True)

    mode_config = Modeconfig_reader(config_path)

    offset_r = Offset_runner(
        input_dir,
        output_dir,
        mode_config
    )
    offset_r.run_and_save()

if __name__ == '__main__':


    import time
    import argparse

    parser = argparse.ArgumentParser()
    # required
    parser.add_argument("--input_dir", help="input directory")
    # optional
    parser.add_argument("--output_dir", default=None, help="working directory")
    parser.add_argument("--mode_config", default="mode_config.json", help="working directory")
    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.input_dir is not None

    start = time.time()

    run_calibration(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        mode_config=args.mode_config
    )
    print(f'{time.time() - start:.03f} sec')