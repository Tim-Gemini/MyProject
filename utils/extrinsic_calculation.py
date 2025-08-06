# COPYRIGHT AND CONFIDENTIALITY NOTICE
#                  SONY CONFIDENTIAL INFORMATION
#
# This code is proprietary and confidential information of Sony
# Semiconductor Solutions Corporation having its principal
# office at 4-14-1 Asahi-cho, Atsugi-shi, Kanagawa, 243-0014,
# Japan.
# All rights reserved
# Copyright (c) 2022 Sony Semiconductor Solutions

from pathlib import Path
import cv2
import numpy as np
import matplotlib.pyplot as plt

from subroutine.detect_corner_positions import detect_corner_and_circle
from subroutine.corner_selection import select_corners
from subroutine.parameter_definition import get_parameters_from_file
from subroutine.lensmodel import Intrinsics
from subroutine.function_arg_parser import detect_corner_args,select_corner_args

def detect_corner_tmp(checker_image, parameters, log_dir=None, mode = None):
    assert isinstance(checker_image, np.ndarray)
    corners, circles = detect_corner_and_circle(checker_image,log_dir=log_dir, **detect_corner_args(**parameters))
    return corners, circles 

def select_center_circle(circles):
    check_index = {
        '0':2,
        '1':0,
        '2':1,
    }
    index_base = np.array([0,1,2])
    d01 = circles[0,:] - circles[1,:]
    d12 = circles[1,:] - circles[2,:]
    d20 = circles[2,:] - circles[0,:]
    index_arr = np.array([0,np.pi/2,np.pi,-np.pi/2,-np.pi,np.pi/4,3*np.pi/4,-np.pi/4,-3*np.pi/4])
    a1 = np.argmin(np.abs(index_arr - np.arctan2(d01[1],d01[0])))
    a2 = np.argmin(np.abs(index_arr - np.arctan2(d12[1],d12[0])))
    a3 = np.argmin(np.abs(index_arr - np.arctan2(d20[1],d20[0])))
    angle_arr = np.array([a1,a2,a3])
    angle_ind = angle_arr > 4
    cc_mask = check_index['{}'.format(index_base[angle_ind][0])]
    angle = angle_arr[angle_ind]
    angle_2nd = angle_arr[cc_mask]
    if angle == 8:
        if angle_2nd == 1:
            deg = 0
        elif angle_2nd == 0:
            deg = 180
    elif angle == 5:
        if angle_2nd == 2 or angle_2nd == 4:
            deg = 0
        elif angle_2nd == 3:
            deg = 180
    elif angle == 6:
        if angle_2nd == 3:
            deg = 90
        elif angle_2nd == 0:
            deg = 270
    elif angle == 7:
        if angle_2nd == 2 or angle_2nd == 4:
            deg = 90
        elif angle_2nd == 1:
            deg = 270
    return circles[cc_mask,:],deg

def select_center_corner(corners,cc_circls):
    dist_from_cc = np.linalg.norm(corners-cc_circls,axis=1)
    cc_mask = dist_from_cc.argsort()[:4]
    return corners[cc_mask,:]

def sort_corners(corners,cc_circls):
    dist_from_cc = corners-cc_circls
    mask_0 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < np.pi,   np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= np.pi/2)
    mask_1 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < -np.pi/2,np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= -np.pi)
    mask_2 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < 0,       np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= -np.pi/2)
    mask_3 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < np.pi/2, np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= 0)
    corners_sorted = np.vstack([corners[mask_0,:],corners[mask_1,:],corners[mask_2,:],corners[mask_3,:]])
    return corners_sorted

def sort_corners_and_generate_world(corners,cc_circls,deg,cb_size):
    mask_orders = {
        '0':[2,3,0,1],
        '90':[3,0,1,2],
        '180':[0,1,2,3],
        '270':[1,2,3,0],
    }
    world_arr = {
        '0':[[ 0, 0, 0],[0,1, 0],[-1,1,0],[-1,0,0]],
        '90':[[ 0, 0, 0],[-1, 0, 0],[-1,-1,0],[0,-1,0]],
        '180':[[ 0, 0, 0],[0,-1, 0],[ 1,-1,0],[1,0,0]],
        '270':[[ 0, 0, 0],[1, 0, 0],[1,1,0],[0,1,0]],
    }
    mask_order = mask_orders['{}'.format(deg)]
    dist_from_cc = corners-cc_circls
    mask_0 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < np.pi,   np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= np.pi/2)
    mask_1 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < -np.pi/2,np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= -np.pi)
    mask_2 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < 0,       np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= -np.pi/2)
    mask_3 = np.bitwise_and(np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0]) < np.pi/2, np.arctan2(dist_from_cc[:,1],dist_from_cc[:,0])>= 0)
    mask_list = [mask_0,mask_1,mask_2,mask_3]
    corners_sorted = np.vstack([corners[mask_list[mask_order[0]],:],corners[mask_list[mask_order[1]],:],corners[mask_list[mask_order[2]],:],corners[mask_list[mask_order[3]],:]])
    world_pts = np.array(world_arr['{}'.format(deg)]).astype(np.float32)*cb_size
    return corners_sorted,world_pts

def load_data(data_root,config_name,hi_res_file_format = 'Intensity_TxOFF_ave.csv',id_hi_res = "hi_res_sample",undistortion_hi_res = True):
    config_file = config_name
    id_hi_res = id_hi_res
    undistortion_hi_res = undistortion_hi_res
    dr_obj = Path(data_root)
    ircam_obj = dr_obj.joinpath('IRCam')
    hi_res_path = ircam_obj.joinpath(hi_res_file_format)
    hi_res_checker_image = np.loadtxt(hi_res_path, delimiter=',')
    config_path = dr_obj.joinpath(config_file)
    parameters_hi_res = get_parameters_from_file(config_path, id_hi_res)

    if undistortion_hi_res:
        intrinsic = Intrinsics(**parameters_hi_res['linking']['intrinsic'])
        hi_res_checker_image = \
            cv2.undistort(hi_res_checker_image, intrinsic.camera_mtx(), intrinsic.dist_coef())
        parameters_hi_res['linking']['intrinsic']['k1'] = 0.0
        parameters_hi_res['linking']['intrinsic']['k2'] = 0.0
        parameters_hi_res['linking']['intrinsic']['k3'] = 0.0
        parameters_hi_res['linking']['intrinsic']['p1'] = 0.0
        parameters_hi_res['linking']['intrinsic']['p2'] = 0.0
    return hi_res_checker_image, parameters_hi_res, intrinsic

def main_extrinsic(data_root,config_name,cb_size=60 ,id_hi_res = "hi_res_sample",undistortion_hi_res = True,hi_res_rot = 0):
    data_root_obj = Path(data_root)
    hi_res_checker_image,parameters_hi_res,intrinsic = load_data(data_root,config_name,id_hi_res = id_hi_res,undistortion_hi_res = undistortion_hi_res)
    hi_res_checker_image = np.rot90(hi_res_checker_image, hi_res_rot)
    corners, circles = detect_corner_tmp(hi_res_checker_image, parameters_hi_res)
    cc_circls,deg = select_center_circle(circles)
    cc_corners = select_center_corner(corners,cc_circls)
    corners_sorted,world_pts = sort_corners_and_generate_world(cc_corners,cc_circls,deg,cb_size=cb_size)
    (_, rot_vec, trans_vec) = cv2.solvePnP(world_pts, corners_sorted, intrinsic.camera_mtx(), intrinsic.dist_coef(), flags=cv2.SOLVEPNP_ITERATIVE)
    
    parameters_hi_res['linking']['extrinsic']['t_vecs'] = trans_vec
    parameters_hi_res['linking']['extrinsic']['r_vecs'] = rot_vec
    result_corners = select_corners(hi_res_checker_image, corners, **select_corner_args(**parameters_hi_res))
    fig, ax1 = plt.subplots()
    ax1.imshow(hi_res_checker_image,cmap="gray")
    for i, label in enumerate(range(corners_sorted.shape[0])):
        ax1.annotate(label, (corners_sorted[i,0], corners_sorted[i,1]),color='blue')
    ax1.plot(corners[:,0],corners[:,1],'b+')
    ax1.plot(result_corners[:,0],result_corners[:,1],'r+')
    ax1.plot(circles[0,0],circles[0,1],'c+')
    ax1.plot(circles[1,0],circles[1,1],'m+')
    ax1.plot(circles[2,0],circles[2,1],'y+')
    plt.savefig(data_root_obj.joinpath('extrinsic_result.png'))
    return rot_vec, trans_vec