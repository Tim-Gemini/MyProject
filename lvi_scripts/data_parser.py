import os
import csv
import numpy as np

bank_order = [0, 12, 1, 13, 4, 16, 5, 17, 8, 20, 9, 21, 2, 14, 3, 15, 6, 18, 7, 19, 10, 22, 11, 23]

TRUE_DEPTH = 600
ROWS_PER_BANK = 50
SPOTS_PER_LINE = 24

PLOT_BIN_LEN = 26

def print_string(str):
    print(str)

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

def US8littleToUS192(bData):

    b0 = int(bData[0]) & 0xFF
    b1 = int(bData[1]) << 8
    b2 = (int(bData[2]) & 0x1F) << 16

    result = (b0 + b1 + b2) / 4.0

    return result

def US8littleToS192(bData):

    i32 = int(bData[0]) & 0xFF + (int(bData[1]) << 8) + ((int(bData[2]) & 0x3F) << 16)
    if i32 > (1 << 21) - 1:
        return float(i32 - (1 << 22)) / 4.0
    else:
        return float(i32) / 4.0

def ExtractXYZFromFullframeHalfRes(fullframe, dp_ascending=True):
    xyz_mp = []
    xyz_dp = []
    mp_dp_idx = []
    for i in range(300):
        tmp = []
        if i % ROWS_PER_BANK >= 2:
            nBank = i // ROWS_PER_BANK
            nMp = (i % ROWS_PER_BANK) - 2
            tmp += littleToBigFourByte(fullframe[i][604:612], exponent=19, fraction=2, signed=True)
            tmp += littleToBigFourByte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
            xyz_mp.append(tmp)

    if dp_ascending:
        for bank in bank_order_half_res:
            for dp in range(24):
                xyz_dp.append(xyz_mp[bank * 24 + dp])

        return xyz_dp
    else:
        return xyz_mp

def ExtractXYZFromFullframe(fullframe, dp_ascending=True):
    xyz_mp = []
    xyz_dp = []
    mp_dp_idx = []
    for i in range(600):
        tmp = []
        if i % ROWS_PER_BANK >= 2:
            nBank = i // ROWS_PER_BANK
            nMp = (i % ROWS_PER_BANK) - 2

            tmp += littleToBigFourByte(fullframe[i][604:612], exponent=19, fraction=2, signed=True)
            tmp += littleToBigFourByte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
            xyz_mp.append(tmp)

    if dp_ascending:
        for bank in bank_order:
            for dp in range(24):
                xyz_dp.append(xyz_mp[bank * 24 + dp])
        return xyz_dp
    else:
        return xyz_mp

def ExreactEbdFromFullframe(fullframe):
    ebd_data_set = {}
    ebd_data_set['AUTO_ZERO_MODE'] = int(fullframe[0][26])
    ebd_data_set['SC_CALC_EN'] = int(fullframe[0][22])
    ebd_data_set['GATINGMODE_IMG_1'] = int(fullframe[0][244])
    ebd_data_set['GATINGMODE_IMG_2'] = int(fullframe[0][246])
    ebd_data_set['TEMPERATURE_VAL'] = int(fullframe[0][224])
    ebd_data_set['LTNUM'] = int(fullframe[0][60])
    ebd_data_set['FLOOP1'] = (int(fullframe[0][34]) << 8) + int(fullframe[0][36])
    ebd_data_set['FLOOP2'] = (int(fullframe[0][38]) << 8) + int(fullframe[0][40])
    ebd_data_set['NUM_PRI'] = ((int(fullframe[0][64]) & 0x0F) << 16) + (int(fullframe[0][66]) << 8 ) + int(fullframe[0][68])
    ebd_data_set['NUM_DUMPRI'] = int(fullframe[0][116])
    ebd_data_set['TDCRES'] = int(fullframe[0][120])
    return ebd_data_set


def extract_pdc_from_full_frame(full_frame):
    pdc_array = []
    # extract pdc from each mp
    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            pdc_row_1 = littleToBigFourByte(full_frame[i][580:584], exponent=18, fraction=0, signed=False)
            pdc_row_2 = littleToBigFourByte(full_frame[i][584:588], exponent=18, fraction=0, signed=False)
            pdc_row_3 = littleToBigFourByte(full_frame[i][588:592], exponent=18, fraction=0, signed=False)
            # pdc = pdc_row_1[0] + pdc_row_2[0] + pdc_row_3[0]
            pdc = max([pdc_row_1[0], pdc_row_2[0], pdc_row_3[0]])
            pdc_array.append(pdc)
    # re-arrange pdc_array 1x576 into 24x24 cell

    return pdc_array


def ExtractPeakFromFullframe(fullframe):
    peak_table = []
    for i in range(600):
        if i % ROWS_PER_BANK == 1:
            line = []
            # 1st peak radial
            line += littleToBigFourByte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)
            # dummy
            line += [0] * 3
            # 1st peak height
            line += littleToBigFourByte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            # 1st peak err
            line += littleToBigFourByte(fullframe[i][620:624], exponent=2, fraction=0, signed=False)
            # dummy
            line += [0] * 12
            peak_table.append(line)

    return np.transpose(peak_table)

def ExtractBinFromFullframeHalfRes(fullframe, ref_need=False):
    mp_bins = []
    ref_bins = []
    for i in range(300):
        if i % ROWS_PER_BANK == 1:
            if ref_need:
                ref_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))
        elif i % ROWS_PER_BANK > 1:
            mp_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))

    if ref_need:
        return mp_bins + ref_bins
    else:
        return mp_bins

def ExtractBinFromFullframe(fullframe, ref_need=False):
    mp_bins = []
    ref_bins = []
    for i in range(600):
        if i % ROWS_PER_BANK == 1:
            if ref_need:
                ref_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))
        elif i % ROWS_PER_BANK > 1:
            mp_bins.append(littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False))

    if ref_need:
        return mp_bins + ref_bins
    else:
        return mp_bins

def fullframe_process(fullframe, dp_ascending=True):
    peak_z = []
    peakHeight = []
    bins = []
    for i in range(600):
        #if i % ROWS_PER_BANK >= 1:
            # calc peakHeight(Leakage): find the highest value around 7bin
            #bin = littleToBigFourByte(fullframe[i][4: 4 + (PLOT_BIN_LEN + 1) * 4], exponent=18, fraction=0, signed=False)
            #bins.append(bin)

        if i % ROWS_PER_BANK >= 2:
            if fullframe[i][620] != 0:
                peak_z.append(np.nan)
                peakHeight.append(np.nan)
            else:
                #peak_z.append(US8littleToUS192(fullframe[i][612:616]))
                peak_z += littleToBigFourByte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)
                peakHeight += littleToBigFourByte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            
            # bins
            bin = littleToBigFourByte(fullframe[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            # print("---bin = ", bin)
            bins.append(bin)

    if dp_ascending:
        dp_order = [bank * SPOTS_PER_LINE + dp for bank in bank_order for dp in range(SPOTS_PER_LINE)]
        #return np.array(peak_z[dp_order]), np.array(peakHeight[dp_order]), np.array(leakage[dp_order])
        return np.array([peak_z[i] for i in dp_order], dtype=np.float32), \
               np.array([peakHeight[i] for i in dp_order], dtype=np.float32), \
               np.array(bins)
    else:
        return np.array(peak_z), np.array(peakHeight), np.array(hist_peak_1), np.array(hist_peak_2)


def extract_ref_histogram(fullframe):
    ref_hist_array = []
    ref_peak_err_array = []
    ref_peak_height_array = []
    for i in range(600):
        if i % ROWS_PER_BANK == 1:
            ref_hist = littleToBigFourByte(fullframe[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            ref_hist_array.append(ref_hist)
            ref_peak_err = littleToBigFourByte(fullframe[i][620:624], exponent=2, fraction=0, signed=False)
            ref_peak_err_array.append(ref_peak_err)
            ref_peak_height = littleToBigFourByte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)
            ref_peak_height_array.append(ref_peak_height)

    return np.array(ref_hist_array), np.array(ref_peak_err_array), np.array(ref_peak_height_array)


def extract_mp_histogram(fullframe):
    mp_hist_array = []
    mp_peak_err_array = []
    for i in range(600):
        if i % ROWS_PER_BANK >= 2:
            mp_hist = littleToBigFourByte(fullframe[i][4: 4 + PLOT_BIN_LEN * 4], exponent=18, fraction=0, signed=False)
            mp_hist_array.append(mp_hist)
            mp_peak_err = littleToBigFourByte(fullframe[i][620:624], exponent=2, fraction=0, signed=False)
            mp_peak_err_array.append(mp_peak_err)

    return np.array(mp_hist_array), np.array(mp_peak_err_array)


def parse_fullframe(fullframe):

    header = []
    for i in range(144):
        header.append('bin{}'.format(i))

    header += ['Noise Level']
    header += ['1st Peak(R)', '1st Peak(X)', '1st Peak(Y)', '1st Peak(Z)', '1st Peak(Height)', '1st Peak(err)']
    header += ['2nd Peak(R)', '2nd Peak(X)', '2nd Peak(Y)', '2nd Peak(Z)', '2nd Peak(Height)', '2nd Peak(err)']
    header += ['3rd Peak(R)', '3rd Peak(X)', '3rd Peak(Y)', '3rd Peak(Z)', '3rd Peak(Height)', '3rd Peak(err)']

    data = []
    data.append(header)
    for i in range(600):
        row = []
        if i % 50 != 0 and i % 50 != 1:
            # bin0 ~ bin143: unsigned 18.0
            row += littleToBigFourByte(fullframe[i][4:580], exponent=18, fraction=0, signed=False)

            # noise level: unsigned 22.2
            row += littleToBigFourByte(fullframe[i][596:600], exponent=22, fraction=2, signed=False)

            # 1st peak radial: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][600:604], exponent=19, fraction=2, signed=False)

            # 1st peak xy: signed 19.2
            row += littleToBigFourByte(fullframe[i][604:612], exponent=19, fraction=2, signed=True)

            # 1st peak z: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][612:616], exponent=19, fraction=2, signed=False)

            # 1st peak height: signed 22.2
            row += littleToBigFourByte(fullframe[i][616:620], exponent=22, fraction=2, signed=True)

            # 1st peak err:
            #row += fullframe[i][620]
            row += littleToBigFourByte(fullframe[i][620:624], exponent=8, fraction=0, signed=False)

            # 2nd peak radial: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][624:628], exponent=19, fraction=2, signed=False)

            # 2nd peak xy: signed 19.2
            row += littleToBigFourByte(fullframe[i][628:636], exponent=19, fraction=2, signed=True)

            # 2nd peak z: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][636:640], exponent=19, fraction=2, signed=False)

            # 2nd peak height: signed 22.2
            row += littleToBigFourByte(fullframe[i][640:644], exponent=22, fraction=2, signed=True)

            # 2nd peak err:
            #row += fullframe[i][644]
            row += littleToBigFourByte(fullframe[i][644:648], exponent=8, fraction=0, signed=False)

            # 3rd peak radial: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][648:652], exponent=19, fraction=2, signed=False)

            # 3rd peak xy: signed 19.2
            row += littleToBigFourByte(fullframe[i][652:660], exponent=19, fraction=2, signed=True)

            # 3rd peak z: unsigned 19.2
            row += littleToBigFourByte(fullframe[i][660:664], exponent=19, fraction=2, signed=False)

            # 3rd peak height: signed 22.2
            row += littleToBigFourByte(fullframe[i][664:668], exponent=22, fraction=2, signed=True)

            # 3rd peak err:
            #row += fullframe[i][668]
            row += littleToBigFourByte(fullframe[i][668:672], exponent=8, fraction=0, signed=False)

            data.append(row)

    return np.array(data)


def calc_accuracy(depth_array, true_depth = 600):

    ave_depth = np.nanmean(depths, axis=0)
    accuracy_all = ave_depth - true_depth
    accuracy_center = (accuracy_all[275] + accuracy_all[276] + accuracy_all[299] + accuracy_all[300]) / 4
    accuracy_corner = (accuracy_all[0] + accuracy_all[23] + accuracy_all[552] + accuracy_all[575]) / 4

    #('accuracy_center: {}'.format(accuracy_center))
    #print('accuracy_corner: {}'.format(accuracy_corner))
    return accuracy_all

def calc_uniformity(depth_array):

    ave_depth = np.nanmean(depths, axis=0)

    ave_center = (ave_depth[275] + ave_depth[276] + ave_depth[299] + ave_depth[300]) / 4
    uniformity_all = ave_depth - ave_center
    #print(uniformity_all)
    return uniformity_all

def calc_precision(depth_array):

    ave_depth = np.nanmean(depths, axis=0)
    std = np.nanstd(depths, axis=0)
    precision_all = 100 * std / ave_depth

    precision_center = (precision_all[275] + precision_all[276] + precision_all[299] + precision_all[300] ) / 4
    precision_corner = (precision_all[0] + precision_all[23] + precision_all[552] + precision_all[575]) / 4
    #print(precision_corner)
    return precision_all

def calc_performance_indices(depthmaps, true_depth):

    ave_depth = np.nanmean(depthmaps, axis=0)

    # accuracy
    accuracy_all = ave_depth - float(true_depth)

    # uniformity
    ave_center = (ave_depth[275] + ave_depth[276] + ave_depth[299] + ave_depth[300]) / 4
    uniformity_all = ave_depth - ave_center

    # precision
    std = np.nanstd(depthmaps, axis=0)
    precision_all = 100 * std / ave_depth

    return accuracy_all, uniformity_all, precision_all








    
