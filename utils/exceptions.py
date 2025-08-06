# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
class InvalidCalibrationmodeException(Exception):
    def __init__(self, arg=""):
        self.arg = arg

    def __str__(self):
        return (
            "Invalid Calibration mode {}".format(self.arg)
        )
