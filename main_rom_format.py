# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import json
import os
import calibration_codec.codec as calibration_codec
import production_codec.codec as production_codec
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--production-path", default="production_data_input.json", help="input file")
parser.add_argument("--calibration-path", default="calibration_data_input.json", help="input file")
parser.add_argument("--output-path", default="production_and_calibration_data.bin", help="output file")
args = parser.parse_args()

input_production_data_path = args.production_path
input_calibration_data_path = args.calibration_path
output_bin_path = args.output_path
output_dir = os.path.dirname(output_bin_path)

# input : load json
with open(input_production_data_path) as f:
    production_data = json.load(f)
with open(input_calibration_data_path) as f:
    calibration_data = json.load(f)

os.makedirs(output_dir, exist_ok=True)
# dumps : json -> bin
output_production_bin = production_codec.dumps(production_data)
output_calibration_bin = calibration_codec.dumps(calibration_data)
output_bin = output_production_bin + output_calibration_bin
with open(output_bin_path, 'wb') as f:
    f.write(output_bin)
# print("Done write data to", output_bin_path)
# print("\n\n\n", output_production_bin)
# print("\n\n\n",output_calibration_bin)