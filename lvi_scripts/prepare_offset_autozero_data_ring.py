import os
import sys
import csv
import argparse
from data_parser import *
import time
from datetime import datetime
from pathlib import Path
import shutil

def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")
    parser.add_argument("--offset-input-dir")
    parser.add_argument("--peak-input-dir")
    parser.add_argument("--half-resolution", action="store_true")
    parser.add_argument("--pdc-output-enable", action="store_true")
    parser.add_argument("--pdc-output-dir")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None
    assert args.offset_input_dir is not None
    assert args.peak_input_dir is not None

    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record

    Log_file = 'ResultLog.ini'

    # exclude_keywords = {"pw1", "pw2", "pw3", "pw4", "pw5"}
    keyword = "pw"

    # offset
    output_bins_calib_path = Path.cwd() / args.offset_input_dir
    recreate_if_folder_exist(output_bins_calib_path)

    # autozero
    autozero_input_path = Path.cwd() / args.peak_input_dir
    print(f"autozero_input_path = {autozero_input_path}")
    recreate_if_folder_exist(autozero_input_path)


    image_path = os.path.join(os.getcwd(), args.raw_data_dir)
    folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]
    for folder in folders:
        print('Converting {}'.format(folder))
        xyz_out_path = os.path.join(os.getcwd(), args.offset_input_dir, folder)
        os.makedirs(xyz_out_path, exist_ok=True)

        peak_out_path = os.path.join(os.getcwd(), args.peak_input_dir, folder)
        os.makedirs(peak_out_path, exist_ok=True)


        images = [f for f in os.listdir(os.path.join(image_path, folder)) if f.endswith(".csv")]

        count = 0


        for image in images:
            fullframe = np.loadtxt(os.path.join(image_path, folder, image), delimiter=',')

            # Get XYZ.csv
            if args.half_resolution:
                dp = ExtractXYZFromFullframeHalfRes(fullframe)
            else:
                dp = ExtractXYZFromFullframe(fullframe)
            np.savetxt(os.path.join(xyz_out_path, 'XYZ_{}'.format(image)), dp, delimiter=',', fmt='%.2f')

            # Get ebd.csv
            ebd = ExreactEbdFromFullframe(fullframe)
            ebd_filename = image.replace('.csv', '_ebd.csv')
            with open(os.path.join(xyz_out_path, ebd_filename), 'w', newline='') as csvfile:
                csv_writer = csv.writer(csvfile)
                for key, value in ebd.items():
                    line = [key, '', value, '//']
                    csv_writer.writerow(line)

            # peak
            if args.half_resolution:
                peak = ExtractPeakFromFullframeHalfRes(fullframe)
            else:
                peak = ExtractPeakFromFullframe(fullframe)
            np.savetxt(os.path.join(peak_out_path, 'peak_{:03d}.csv'.format(count)), peak, delimiter=',', fmt='%.2f')
            count += 1






    # Finish
    with open(Log_file, "w") as text_file:
        text_file.write('Ret=SUCCESS\n')


    # Move out offset folders
    offset_ring_folder_path = output_bins_calib_path.parent / "ring"
    recreate_if_folder_exist(offset_ring_folder_path)
    for folder in folders:
        # if any(keyword in folder for keyword in exclude_keywords):
        if keyword in folder :
            src_xyz_out_path = Path.cwd() / args.offset_input_dir / folder
            dst_xyz_out_path = offset_ring_folder_path / folder
            shutil.move(str(src_xyz_out_path), str(dst_xyz_out_path))
            print(f"moved to {dst_xyz_out_path}")

    # Move out autozero folders
    autozero_ring_folder_path = autozero_input_path.parent / "ring"
    recreate_if_folder_exist(autozero_ring_folder_path)
    for folder in folders:
        # if any(keyword in folder for keyword in exclude_keywords):
        if keyword in folder :
            src_xyz_out_path = Path.cwd() / args.peak_input_dir / folder
            dst_xyz_out_path = autozero_ring_folder_path / folder
            shutil.move(str(src_xyz_out_path), str(dst_xyz_out_path))
            print(f"moved to {dst_xyz_out_path}")

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record







    
