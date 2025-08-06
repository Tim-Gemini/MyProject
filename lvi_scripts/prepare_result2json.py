import argparse
import os
import shutil

string_to_check = ["temp__sample01",
                   "shiftErrCoef__sample01",
                   "reserved_1__sample01",
                   "MPxy__sample01",
                   "svm_sample01"]

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir")
    parser.add_argument("--sn-first-three-digit")
    parser.add_argument("--sn-length")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.data_dir is not None
    assert args.sn_first_three_digit is not None
    assert args.sn_length is not None

    data_dir_path = os.path.join(os.getcwd(), args.data_dir)
    sn_folders = [f for f in os.listdir(data_dir_path) if os.path.isdir(os.path.join(data_dir_path, f))]
    for sn_folder in sn_folders:
        sn_folder_path = os.path.join(data_dir_path, sn_folder)

        # Remove all files in SN folder
        output_files = [f for f in os.listdir(sn_folder_path) if os.path.isfile(os.path.join(sn_folder_path, f))]
        for file in output_files:
            file_path = os.path.join(sn_folder_path, file)
            os.remove(file_path)

        section_folders = [f for f in os.listdir(sn_folder_path) if os.path.isdir(os.path.join(sn_folder_path, f))]
        for section_folder in section_folders:
            section_folder_path = os.path.join(sn_folder_path, section_folder)

            if section_folder != "result2json":
                # Remove all folders in SN folder but result2json folder
                shutil.rmtree(os.path.join(section_folder_path))
            else:
                # PROCESS "output" folder
                result2json_output_path = os.path.join(section_folder_path, "output")
                output_files = [f for f in os.listdir(result2json_output_path) if os.path.isfile(os.path.join(result2json_output_path, f))]
                # Copy the calibration.json file in "output" to the SN folder
                for json_file in output_files:
                    src_json_file_path = os.path.join(result2json_output_path, json_file)
                    dst_json_file_path = os.path.join(sn_folder_path, json_file)
                    shutil.copy2(src_json_file_path, dst_json_file_path)
                    print("Copied {} to {}".format(src_json_file_path, dst_json_file_path))

                # PROCESS "input" folder
                result2json_input_path = os.path.join(section_folder_path, "input")
                input_files = [f for f in os.listdir(result2json_input_path) if os.path.isfile(os.path.join(result2json_input_path, f))]
                for file in input_files:
                    # Remove unused "sample01" files
                    if any(string in file for string in string_to_check):
                        file_path = os.path.join(result2json_input_path, file)
                        os.remove(file_path)
                        print("Removed {}".format(file_path))

    sn_folders = [f for f in os.listdir(data_dir_path) if os.path.isdir(os.path.join(data_dir_path, f))]
    for sn_folder in sn_folders:
        sn_start_idx = str.find(sn_folder, args.sn_first_three_digit)
        sn_len = str.__len__(sn_folder)
        if sn_start_idx != 0 or sn_len > int(args.sn_length):
            new_sn_folder_name = sn_folder[sn_start_idx:sn_start_idx + int(args.sn_length)]
            old_sn_folder_path = os.path.join(data_dir_path, sn_folder)
            new_sn_folder_path = os.path.join(data_dir_path, new_sn_folder_name)
            shutil.move(old_sn_folder_path, new_sn_folder_path)
            print("Renamed {} to {}".format(sn_folder, new_sn_folder_name))



