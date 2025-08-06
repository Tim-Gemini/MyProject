# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions
from subroutine.link_world_pints_full_use_lensmodel import (
    link_world_points as link_world_points_use_lensmodel
)
from subroutine.link_world_pints_full_nearest_scan import (
    link_world_points as link_world_points_nearest_scan
)
from enum import IntEnum
from subroutine.lensmodel import Intrinsics, Extrinsics, LensModel


class LinkMethod(IntEnum):
    LensModel = 0,
    NearestScan = 1


def link_world_points(corners, circles, im_size, log_dir=None, **kwargs):
    method = kwargs['method']
    if method == LinkMethod.LensModel:
        intrinsic = Intrinsics(
            fx=kwargs['intrinsic']['fx'],
            fy=kwargs['intrinsic']['fy'],
            cx=kwargs['intrinsic']['cx'],
            cy=kwargs['intrinsic']['cy'],
            k1=kwargs['intrinsic']['k1'],
            k2=kwargs['intrinsic']['k2'],
            k3=kwargs['intrinsic']['k3'],
            p1=kwargs['intrinsic']['p1'],
            p2=kwargs['intrinsic']['p2']
        )
        extrinsic = Extrinsics(
            r_vecs=kwargs['extrinsic']['r_vecs'],
            t_vecs=kwargs['extrinsic']['t_vecs']
        )
        lensmodel = LensModel(intrinsics=intrinsic, extrinsics=extrinsic)
        return link_world_points_use_lensmodel(
            corners,
            kwargs['square_size'],
            kwargs['board_size'],
            kwargs['origin_position'],
            lensmodel,
            kwargs['error_max'],
            im_size,
            log_dir = log_dir
        )
    elif method == LinkMethod.NearestScan:
        return link_world_points_nearest_scan(
            corners,
            circles,
            kwargs['square_size'],
            kwargs['angle_limits'],
            kwargs['n1'],
            kwargs['n2'],
            log_dir = log_dir
        )
    else:
        raise NotImplementedError('not implemented method. ()'.format(method))
