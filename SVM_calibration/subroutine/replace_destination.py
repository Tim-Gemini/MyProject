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
import pathlib


def replace_destination_old(new_destination, old_destination, log_dir: pathlib.WindowsPath = None):
    num_of_array = new_destination.shape[0]
    difference = np.empty(num_of_array)
    p_indices = np.zeros(num_of_array, dtype=np.int32)

    # choose nearest point of old_destination form new_destination
    for i, old_pt in enumerate(old_destination):
        dist = np.linalg.norm(new_destination-old_pt, axis=1)
        nearest_idx = dist.argmin()
        difference[i] = dist[nearest_idx]
        p_indices[i] = nearest_idx

    # check dupulicate points in new_destination
    u, counts = np.unique(p_indices, return_counts=True)
    if np.count_nonzero(counts != 1) > 0:
        print('duplicate new destination')
        output_destination = np.empty(0)
    else:
        output_destination = new_destination[p_indices]

    if log_dir is not None:
        np.save(log_dir.joinpath('difference.npy'), difference)
    return output_destination, difference.std(), difference.max()


def replace_destination(new_destination, old_destination, max_error=3, log_dir: pathlib.WindowsPath = None):
    num_of_array = old_destination.shape[0]
    difference = np.empty(num_of_array)
    replace_flag = np.full(num_of_array, False)
    p_indices = np.zeros(num_of_array, dtype=np.int32)

    print("$$$ <- max_error = {}".format(max_error))
    print("$$$ <- old_destination.shape = {}".format(old_destination.shape))
    print("$$$ <- new_destination.shape = {}".format(new_destination.shape))

    # choose nearest point of old_destination form new_destination
    for i, old_pt in enumerate(old_destination):
        dist = np.linalg.norm(new_destination-old_pt, axis=1)
        nearest_idx = dist.argmin()
        difference[i] = dist[nearest_idx]
        p_indices[i] = nearest_idx
        if difference[i] < max_error:
            replace_flag[i] = True
        if difference[i] >= max_error:
            print("\n$$$ WARNING: Exists a spot cannot find a nearest new destination in range !!!")
            print(f"$$$ WARNING: -> difference[{i}] = {difference[i]} larger than max_error ({max_error})\n")
        # print("----DPth----", i, "----nearest_idx----", nearest_idx, "----dist[nearest_idx]----", dist[nearest_idx])

    # check dupulicate points in new_destination
    u, counts = np.unique(p_indices[replace_flag], return_counts=True)
    print("$$$ -> counts", counts)
    print("$$$ -> np.count_nonzero(counts != 1)", np.count_nonzero(counts != 1))
    if np.count_nonzero(counts != 1) > 0:
        raise AssertionError('duplicate selection new destination')

    output_destination = old_destination.copy()
    output_destination[replace_flag] = new_destination[p_indices[replace_flag]]

    if log_dir is not None:
        np.savez(log_dir.joinpath('replace_destination'),
                new_destination=new_destination,
                old_destination=old_destination,
                max_error=max_error,
                difference=difference,
                output_destination=output_destination,
                p_indices=p_indices,
                replace_flag=replace_flag
                )
    return output_destination, replace_flag, difference[replace_flag].std(), np.max(difference[replace_flag])
