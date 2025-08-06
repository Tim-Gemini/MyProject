import os
import numpy as np
import csv
import pandas as pd
import matplotlib.pyplot as plt
import argparse

BIN_LENGTH=26

def ExtractBinFromFullframe(fullframe, ref_need=False):
    mp_bins = []
    ref_bins = []
    for i in range(600):
        if i % 50 == 1:
            if ref_need:
                ref_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))
        elif i % 50 > 1:
            mp_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))

    if ref_need:
        return mp_bins + ref_bins
    else:
        return mp_bins

def littleToBigFourByte(bData, exponent=19, fraction=2, signed=False):
    result = []
    denominator = 1 << fraction
    if signed:
        mask = (1 << (exponent + fraction + 1)) - 1
    else:
        mask = (1 << (exponent + fraction)) - 1

    for i in range(0, len(bData), 4):
        if i + 3 < len(bData):
            big = int(bData[i]) + (int(bData[i + 1]) << 8) + (int(bData[i + 2]) << 16) + (int(bData[i + 3]) << 24) & mask
            if big > (1 << (exponent + fraction)):
                result.append((big - (1 << (exponent + fraction + 1))) / denominator)
            else:
                result.append(big / denominator)

    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-data-dir")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.raw_data_dir is not None

name1 = ""
name2 = ""
Hist26BinData = []
PeaksInfo = []
cnt=0
path_cwd = os.getcwd()
image_path = os.path.join(os.getcwd(), args.raw_data_dir)
print("---path_image", image_path)
folders = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]
print("---folders", folders)

for folder in folders:
    csv_path = os.path.join(image_path, folder)
    print("---csv_path", csv_path)

    name1 = folder.split("_")[0]+'_HistBinData_26'
    name2 = folder.split("_")[0]+'_PeaksInfo_26'

    for i in range(50):
        csv_file_name = folder + '_{:03d}'.format(i) + '.csv'
        if os.path.exists(os.path.join(csv_path, csv_file_name)):
            fullframe = np.loadtxt(os.path.join(csv_path, csv_file_name), delimiter=',')
            bin = ExtractBinFromFullframe(fullframe, ref_need=False)

            # 迭代每一行，繪製折線圖
            for index, row in enumerate(bin):
                x = range(1, BIN_LENGTH + 1)  # Assuming you want x-axis to start from 1
                max1 = max(row[1:10])
                index_max1 = row[1:10].index(max1) + 1
                max2 = max(row[11:BIN_LENGTH])
                index_max2 = row[11:BIN_LENGTH].index(max2) + 12
                Hist26BinData.append([csv_file_name, index, row])

                if max1 > max2:
                    Err = 1
                    cnt=cnt+1
                if max1 < max2 :
                    Err = 0
                if max1 == max2 :
                    Err = 2

                PeaksInfo.append([csv_file_name, index, index_max1, max1, index_max2, max2, Err])

if cnt != 0 :
    name1 = 'NG_' + name1
    name2 = 'NG_' + name2

with open('{}.csv'.format(path_cwd + '\\' + name1), 'w', newline='') as csvfile:
    spamwriter = csv.writer(csvfile, delimiter=',')
    spamwriter.writerow(['File Location', 'index', 'row'])

    for row in Hist26BinData:
        spamwriter.writerow(row)

with open('{}.csv'.format(path_cwd + '\\' + name2), 'w', newline='') as csvfile:
    spamwriter = csv.writer(csvfile, delimiter=',')
    spamwriter.writerow(['File Location', 'index', 'Bin_Peak1', 'Peak1', 'Bin_Peak2', 'Peak2', 'Err'])

    for row in PeaksInfo:
        spamwriter.writerow(row)

print('finished, cnt=', cnt)






