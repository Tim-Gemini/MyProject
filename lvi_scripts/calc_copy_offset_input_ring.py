import argparse
from pathlib import Path
import shutil

import time
from datetime import datetime

def copy_offset_input_main(offset_input_folder, offset_output_folder, autozero_input_folder, autozero_output_folder, key):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record

    # offset folder
    src_offset_path = Path.cwd() / offset_input_folder
    dst_offset_path = Path.cwd() / offset_output_folder
    for subfolder in src_offset_path.iterdir():
        if subfolder.is_dir() and key in subfolder.name:
            dst_offset_subfolder_path = dst_offset_path / subfolder.name
            shutil.copytree(subfolder, dst_offset_subfolder_path, dirs_exist_ok=True)
            # remove keyword in dst folder
            original_name = subfolder.name
            new_name = original_name[:-4]
            new_dst_offset_subfolder = dst_offset_path / new_name
            if new_dst_offset_subfolder.exists():
                shutil.rmtree(new_dst_offset_subfolder)
            dst_offset_subfolder_path.rename(new_dst_offset_subfolder)

    # auto-zero folder
    src_autozero_path = Path.cwd() / autozero_input_folder
    dst_autozero_path = Path.cwd() / autozero_output_folder
    for subfolder in src_autozero_path.iterdir():
        if subfolder.is_dir() and key in subfolder.name:
            dst_autozero_subfolder_path = dst_autozero_path / subfolder.name
            shutil.copytree(subfolder, dst_autozero_subfolder_path, dirs_exist_ok=True)
            # remove keyword in dst folder
            original_name = subfolder.name
            new_name = original_name[:-4]
            new_dst_autozero_subfolder = dst_autozero_path / new_name
            if new_dst_autozero_subfolder.exists():
                shutil.rmtree(new_dst_autozero_subfolder)
            dst_autozero_subfolder_path.rename(new_dst_autozero_subfolder)


    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--offset-input-dir")
    parser.add_argument("--offset-output-dir")
    parser.add_argument("--autozero-input-dir")
    parser.add_argument("--autozero-output-dir")
    parser.add_argument("--keyword")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.offset_input_dir is not None
    assert args.offset_output_dir is not None
    assert args.autozero_input_dir is not None
    assert args.autozero_output_dir is not None
    assert args.keyword is not None

    offset_input_dir = args.offset_input_dir
    offset_output_dir = args.offset_output_dir
    autozero_input_dir = args.autozero_input_dir
    autozero_output_dir = args.autozero_output_dir
    keyword = args.keyword

    if keyword not in ["pw1", "pw2", "pw3", "pw4", "pw5"]:
        print("Please select options: pwN")
        assert False

    copy_offset_input_main(offset_input_dir, offset_output_dir, autozero_input_dir, autozero_output_dir, keyword)








