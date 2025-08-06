# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
import numpy as np


class MappingFrom2DTo2D:
    def __init__(self, source, destination):
        assert isinstance(source, np.ndarray) and source.ndim == 2 and source.shape[1] == 2
        assert isinstance(destination, np.ndarray) and destination.ndim == 2 and destination.shape[1] == 2
        self.source = source
        self.destination = destination


class MappingFrom3DTo2D:
    def __init__(self, source, destination):
        assert isinstance(source, np.ndarray) and source.ndim == 2 and source.shape[1] == 3
        assert isinstance(destination, np.ndarray) and destination.ndim == 2 and destination.shape[1] == 2
        self.source = source
        self.destination = destination
