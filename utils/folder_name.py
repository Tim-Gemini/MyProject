# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import pathlib
import re
import os
from utils.set_logger import set_logger

logger = set_logger()

def make_name(dst_name: pathlib.WindowsPath,output_root: pathlib.WindowsPath,base_name):
    if dst_name.exists():
        pattern = '.*\(old(\d{1,3})\)'
        result = re.match(pattern, dst_name.name)
        if result is not None:
            newdir = output_root.joinpath("{} (old{})".format(base_name,int(result.group(1),10)+1))
            return make_name(newdir,output_root,base_name)
        else:
            newdir = output_root.joinpath("{} (old{})".format(base_name,1))
            return make_name(newdir,output_root,base_name)
    return dst_name

def make_output_dir(path: pathlib.WindowsPath, force=False):
    renamed = False
    if path.exists() or force:
        new_path = make_name(path, path.parent,path.name)
        os.rename(path, new_path)
        logger.info('Renamed \"{}\" to \"{}\"'.format(path, new_path))
    path.mkdir(parents=True)
    return renamed
