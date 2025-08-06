import os
import sys
import csv
import argparse
import pandas as pd
from data_parser import *


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path", type=str)
    parser.add_argument("--format", type=str)
    parser.add_argument("--tx-off", type=str)
    parser.add_argument("--output-file", type=str)
    parser.add_argument("--update-csv", action="store_true")
    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.input_path is not None
    assert args.format is not None
    assert args.tx_off is not None
    assert args.output_file is not None

    Log_file = ".\sub_ref_log.txt"

    max_indexs = []
    out_data = []
    dark_ref = np.loadtxt(os.path.join(os.getcwd(), args.input_path, args.tx_off), delimiter=',')
    for bank in range(12):
        source_file = os.path.join(os.getcwd(), args.input_path, args.format.format(bank))
        if not os.path.exists(source_file):
            with open(Log_file, "w") as text_file:
                text_file.write('Ret=FAIL\n{} does not exist.\n'.format(source_file))
            sys.exit()
        sub_ref = np.loadtxt(source_file, delimiter=',')
        diff = sub_ref - dark_ref
        vertical_sum = [sum(column) for column in zip(*diff)]
        line = ['Bank{:02d}'.format(bank)] + vertical_sum
        out_data.append(line)

        sum_3x3 = [vertical_sum[i] + vertical_sum[i + 1] + vertical_sum[i + 2] for i in range(len(vertical_sum) - 2)]
        max_indexs.append([sum_3x3.index(max(sum_3x3)), 2, 3, 3])

    df = pd.DataFrame(out_data, columns=[''] + [i for i in range(32)])
    df.to_csv(os.path.join(os.getcwd(), args.output_file), index=False, float_format='%.2f')

    if args.update_csv:
        # save to sub_ref_sample.csv
        header = 'mp_left,mp_top,mp_height,mp_width'
        np.savetxt(os.path.join(os.getcwd(), 'sample_data', 'mpxy', 'input', 'sub_ref_sample.csv'),
                   max_indexs, header=header, delimiter=',', comments='', fmt='%d')

    # Finish
    with open(Log_file, "w") as text_file:
        text_file.write('Ret=SUCCESS\n')











    
