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
from utils.extrinsic_calculation import main_extrinsic

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    # required
    parser.add_argument("--data", help="input data")
    parser.add_argument("--outpath", help="output filepath")
    parser.add_argument("--config", default="config_sample.json", help="config file")
    args = parser.parse_args()

    rot_vec, trans_vec = main_extrinsic(
        data_root = args.data,
        config_name = args.config,
        cb_size=60 ,
        id_hi_res = "hi_res_sample",
        undistortion_hi_res = True,
        hi_res_rot = 0)

    with open(os.path.join(args.data, args.config), 'r') as f:
        data = json.load(f)
    data["linking_presets"][0]["extrinsic"]["r_vecs"] = rot_vec.squeeze().tolist()
    data["linking_presets"][0]["extrinsic"]["t_vecs"] = trans_vec.squeeze().tolist()

    #print(json.dumps(data,indent=4))
    with open(args.outpath, 'w') as f:
        json.dump(data, f,indent=4)

