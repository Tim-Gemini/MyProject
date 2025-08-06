import argparse
import shutil
import os
import sys

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample_id")
    parser.add_argument("--output_svm")
    parser.add_argument("--offset_folder")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.sample_id is not None
    assert args.output_svm is not None
    assert args.offset_folder is not None

    Log_file = 'ResultLog.ini'
    target_path = os.path.join(os.getcwd(), 'sample_data', 'result2json', 'input')

    # MPxy__%BarcodeSN%__High.def
    filename = 'MPxy__{}__High.def'.format(args.sample_id)
    source_file = os.path.join(os.getcwd(), 'sample_data', 'mpxy', 'output', filename)
    destination_file = os.path.join(target_path, filename)
    if os.path.exists(source_file):
        shutil.copy2(source_file, destination_file)
        print('{} copied.'.format(filename))
    else:
        with open(Log_file, "w") as text_file:
            text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
        sys.exit()

    # svm_%BarcodeSN%.csv
    filename = 'svm_{}.csv'.format(args.sample_id)
    source_file = os.path.join(os.getcwd(), args.output_svm, filename)
    destination_file = os.path.join(target_path, filename)
    if os.path.exists(source_file):
        shutil.copy2(source_file, destination_file)
        print('{} copied.'.format(filename))
    else:
        with open(Log_file, "w") as text_file:
            text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
        sys.exit()

    mode_include_dual = ["7p5m_1Burst_Single_High",
                         "7p5m_1Burst_Single_Low",
                         "R20m_1Burst_Single_High",
                         "R20m_4Burst_Single_High",
                         "7p5m_1Burst_Dual",
                         "R20m_1Burst_Single_Low",
                         "R20m_1Burst_Dual"]
    mode_not_include_dual = ["7p5m_1Burst_Single_High",
                             "7p5m_1Burst_Single_Low",
                             "R20m_1Burst_Single_High",
                             "R20m_4Burst_Single_High",
                             "R20m_1Burst_Single_Low"]

    for i in range(len(mode_include_dual)):
        # temp__%BarcodeSN%__ModeName.csv
        filename = 'temp__{}__{}.csv'.format(args.sample_id, mode_include_dual[i])

        source_file = os.path.join(os.getcwd(), 'sample_data', args.offset_folder, 'output', 'calib', filename)
        destination_file = os.path.join(target_path, filename)
        if os.path.exists(source_file):
            shutil.copy2(source_file, destination_file)
            print('{} copied.'.format(filename))
        else:
            with open(Log_file, "w") as text_file:
                text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
            sys.exit()

    for i in range(len(mode_not_include_dual)):
        # shiftErrCoef__%BarcodeSN%__ModeName.csv
        filename = 'shiftErrCoef__{}__{}.csv'.format(args.sample_id, mode_not_include_dual[i])
        source_file = os.path.join(os.getcwd(), 'sample_data', args.offset_folder, 'output', 'calib', filename)
        destination_file = os.path.join(target_path, filename)
        if os.path.exists(source_file):
            shutil.copy2(source_file, destination_file)
            print('{} copied.'.format(filename))
        else:
            with open(Log_file, "w") as text_file:
                text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
            sys.exit()

        # reserved_1__%BarcodeSN%__ModeName.csv
        filename = 'reserved_1__{}__{}.csv'.format(args.sample_id, mode_not_include_dual[i])
        source_file = os.path.join(os.getcwd(), 'sample_data', 'AP_AutoZero', 'output', filename)
        destination_file = os.path.join(target_path, filename)
        if os.path.exists(source_file):
            shutil.copy2(source_file, destination_file)
            print('{} copied.'.format(filename))
        else:
            with open(Log_file, "w") as text_file:
                text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
            sys.exit()

    # Finish
    with open(Log_file, "w") as text_file:
        text_file.write('Ret=SUCCESS\n')
