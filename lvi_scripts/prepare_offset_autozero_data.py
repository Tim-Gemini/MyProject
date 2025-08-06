import os
import sys
import csv
import argparse
from data_parser import *
import time
from datetime import datetime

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

    if args.pdc_output_enable:
        assert args.pdc_output_dir is not None

    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record



    Log_file = 'ResultLog.ini'
    image_path = os.path.join(os.getcwd(), args.raw_data_dir)
    folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]

    for folder in folders:
        print('Converting {}'.format(folder))
        xyz_out_path = os.path.join(os.getcwd(), args.offset_input_dir, folder)
        os.makedirs(xyz_out_path, exist_ok=True)

        peak_out_path = os.path.join(os.getcwd(), args.peak_input_dir, folder)
        os.makedirs(peak_out_path, exist_ok=True)

        # pdc
        if args.pdc_output_enable:
            pdc_out_path = os.path.join(os.getcwd(), args.pdc_output_dir, folder)
            os.makedirs(pdc_out_path, exist_ok=True)

        images = [f for f in os.listdir(os.path.join(image_path, folder)) if f.endswith(".csv")]

        count = 0

        # pdc
        if args.pdc_output_enable:
            max_pdc_sum = 0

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

            # pdc
            if args.pdc_output_enable:
                pdc = extract_pdc_from_full_frame(fullframe)
                # print(pdc)
                # print("---len(pdc) = {}".format(len(pdc)))
                np.savetxt(os.path.join(pdc_out_path, 'PDC_{}'.format(image)), pdc, delimiter=',', fmt='%d')
                # print("---max(average_pdc) = {}".format(max(pdc)))
                max_pdc_sum += max(pdc)

        # pdc
        if args.pdc_output_enable:
            max_pdc_average = max_pdc_sum / 30
            # print("---max_pdc_average = {0:0.2f}".format(max_pdc_average))

    # Finish
    with open(Log_file, "w") as text_file:
        text_file.write('Ret=SUCCESS\n')



    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record







    
