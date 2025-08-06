import argparse
import shutil
import os
import sys


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--ldd_version")
    parser.add_argument("--old_setting_path")
    parser.add_argument("--new_setting_path")
    parser.add_argument("--batch_path")
    parser.add_argument("--def_path")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.ldd_version is not None
    assert args.old_setting_path is not None
    assert args.new_setting_path is not None
    assert args.batch_path is not None
    assert args.def_path is not None

    Log_file = 'ResultLog.ini'

    version = args.ldd_version.upper()
    old_setting_path = os.path.join(os.getcwd(), args.old_setting_path)
    new_setting_path = os.path.join(os.getcwd(), args.new_setting_path)
    batch_path = os.path.join(os.getcwd(), args.batch_path)
    print(batch_path)
    def_path = os.path.join(os.getcwd(), args.def_path)

    if version.endswith('B9') or version.endswith('BE') or version.endswith('BD') or version.endswith('C3'):
        src_path = new_setting_path
    else:
        with open(Log_file, "w") as text_file:
            text_file.write('Ret=FAIL\nUnsupported LDD version: {}'.format(version))
        sys.exit()

    sensor_settings_mode = ["1Burst_7p5m_Single_High",
                            "1Burst_7p5m_Single_Low",
                            "1Burst_R20m_Single_High",
                            "4Burst_R20m_Single_High",
                            "1Burst_R20m_Single_Low"]

    ds_shift_path_mode = ["7p5m_1Burst_Single_High",
                          "7p5m_1Burst_Single_Low",
                          "R20m_1Burst_Single_High",
                          "R20m_4Burst_Single_High",
                          "R20m_1Burst_Single_Low"]

    for i in range(len(sensor_settings_mode)):
        # SensorSetting_IMX611_1Burst_7p5m_Single_High.ini
        filename = 'SensorSetting_IMX611_{}.ini'.format(sensor_settings_mode[i])
        source_file = os.path.join(src_path, filename)
        destination_file = os.path.join(batch_path, filename)
        if os.path.exists(source_file):
            shutil.copy2(source_file, destination_file)
            print('{} copied.'.format(filename))
        else:
            with open(Log_file, "w") as text_file:
                text_file.write('Ret=FAIL\n{} dose not exist.'.format(source_file))
            sys.exit()

    for i in range(len(ds_shift_path_mode)):
        # ds_shift_val__sample01__7p5m_1Burst_Single_High.def
        filename = 'ds_shift_val__sample01__{}.def'.format(ds_shift_path_mode[i])
        source_file = os.path.join(src_path, filename)
        destination_file = os.path.join(def_path, filename)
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












    
