import argparse

import numpy as np
from pathlib import Path

import os
from multiprocessing import Process


import time
from datetime import datetime


def read_and_process_frame(input_dir_path, bin_name, csv_dir_output_path):
    print(f"Start bin {bin_name}")
    serial_number = bin_name[:-10]
    bin_file_path = os.path.join(input_dir_path, bin_name)
    print(f"bin_file_path = {bin_file_path}")

    with open(bin_file_path, 'rb') as file:
        data = file.read()

    cleaned_data = data.replace(b'\r\n', b'')
    newline_data = cleaned_data.replace(b',', b'\r\n')

    out_txt_name = f"{serial_number}_bin.txt"
    out_txt_path = os.path.join(csv_dir_output_path, out_txt_name)
    with open(out_txt_path, 'wb') as file:
        file.write(newline_data)


def create_plot_process(input_dir_path, bin_name, csv_dir_output_path):
    p = Process(target=read_and_process_frame, args=(input_dir_path, bin_name, csv_dir_output_path))
    p.start()
    return p

def bin2csv_main(input_dir_path, output_dir_path):
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")

    bin_files = [f for f in os.listdir(input_dir_path) if f.endswith(".txt") and "bin" in f]

    csv_dir_output_path = os.path.join(output_dir_path, "bin2csv")
    if not Path(csv_dir_output_path).exists():
        Path(csv_dir_output_path).mkdir(exist_ok=True, parents=True)

    print(csv_dir_output_path)

    processes = []
    for bin_file in bin_files:
        p = create_plot_process(input_dir_path, bin_file, csv_dir_output_path)
        processes.append(p)

    for p in processes:
        p.join()

    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir")
    parser.add_argument("--output-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.input_dir is not None

    input_path = os.path.join(os.getcwd(), args.input_dir)
    output_path = os.path.join(os.getcwd(), args.output_dir)
    bin2csv_main(input_path, output_path)








