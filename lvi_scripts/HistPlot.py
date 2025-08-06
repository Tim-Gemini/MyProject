import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BIN_LENGTH=26

def plot_line_chart(data, output_file):
    # 設定圖表大小
    plt.figure(figsize=(10, 6))

    # 迭代每一行，繪製折線圖
    for index, row in enumerate(data):
        x = range(1, BIN_LENGTH + 1)  # Assuming you want x-axis to start from 1
        plt.plot(x, row[:BIN_LENGTH], label=f'Row {index + 1}')

    # 設定圖表標題和標籤
    plt.title('Line Charts of CSV Data')
    plt.xlabel('Index')
    plt.ylabel('Value')

    # 顯示圖例
    #plt.legend()

    # 儲存圖片為PNG檔案
    plt.savefig(output_file)
    plt.close()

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

path_cwd = os.getcwd()
folders = [f for f in os.listdir() if os.path.isdir(f)]
for folder in folders:
    csv_path = os.path.join(os.getcwd(), folder)
    png_path = os.path.join(os.getcwd(), folder, 'hist_plot')
    os.makedirs(png_path, exist_ok=True)

    for i in range(50):
        csv_file_name = folder + '_{:03d}'.format(i) + '.csv'
        png_file_name = folder + '_{:03d}'.format(i) + '.png'
        if os.path.exists(os.path.join(csv_path, csv_file_name)):
            fullframe = np.loadtxt(os.path.join(csv_path, csv_file_name), delimiter=',')
            bin = ExtractBinFromFullframe(fullframe, ref_need=False)
            plot_line_chart(bin, os.path.join(png_path, png_file_name))

print('finished')






