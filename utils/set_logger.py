# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
from logging import Formatter, StreamHandler, FileHandler, getLogger, INFO, NOTSET
import logging

def set_logger(mode = INFO, logfile_path = None):
    handler_list = []
    formatter = Formatter("%(asctime)s %(name)s:%(lineno)s %(funcName)s [%(levelname)s]: %(message)s")
    handler = StreamHandler()
    handler.setFormatter(formatter)
    handler.setLevel(mode)
    handler_list.append(handler)

    if logfile_path is not None:
        file_handler = FileHandler(logfile_path)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(mode)
        handler_list.append(file_handler)
        
    logging.basicConfig(level=NOTSET, handlers=handler_list)
    logger = getLogger()

    return logger