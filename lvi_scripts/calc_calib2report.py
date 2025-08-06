import argparse
import openpyxl
import numpy as np
import os
import csv
import pandas as pd

ips_mode_name = ["20m_High",
                 "20m_Low",
                 "30m_15fps",
                 "30m_30fps",
                 "40m"]


def check_if_xlsx_file_exist(name, path):
    xlsx = os.path.join(calib_backup_dir_path, excel_name)
    file_exist = False
    for f in os.listdir(path):
        if f == name:
            file_exist = True
    if not file_exist:
        workbook = openpyxl.Workbook()
        workbook.save(xlsx)
        print("Created ", xlsx)
    return xlsx


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--calib-backup-dir")
    parser.add_argument("--project")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.calib_backup_dir is not None
    assert args.project is not None

    g_mode_name = ips_mode_name

    calib_backup_dir_path = os.path.join(os.getcwd(), args.calib_backup_dir)
    excel_name = "calib_data.xlsx"
    excel_path = check_if_xlsx_file_exist(excel_name, calib_backup_dir_path)

    folders = [f for f in os.listdir(calib_backup_dir_path) if os.path.isdir(os.path.join(calib_backup_dir_path, f))]
    for folder in folders:
        print("Processing {}".format(folder))
        # Read offset_diff_val
        module_diff_max_arr = []
        module_diff_min_arr = []
        fail_cnt_pre_coc_arr = []
        # fail_cnt_post_coc_arr = []
        diff_val_dir_path = os.path.join(calib_backup_dir_path, folder, "diff_val")

        # Process all modes' diff_ori csv files
        diff_ori_files = [f for f in os.listdir(diff_val_dir_path) if f.endswith("diff_ORI.csv")]
        if len(diff_ori_files) == 0:
            for i in range(len(g_mode_name)):
                module_diff_min_arr.append("N/A")
                module_diff_max_arr.append("N/A")
                fail_cnt_pre_coc_arr.append("N/A")
        else:
            for f in diff_ori_files:
                file_path = os.path.join(diff_val_dir_path, f)
                with open(file_path, newline='') as file:
                    # Process each file
                    csv_read = csv.reader(file)
                    diff_list = np.array(list(csv_read), dtype=np.int32)
                    diff_max = -99999
                    diff_min = 99999
                    fail_cnt = 0
                    for i in range(len(diff_list)):
                        if diff_list[i] > diff_max:
                            diff_max = diff_list[i]
                        if diff_list[i] < diff_min:
                            diff_min = diff_list[i]
                        if (diff_list[i] > 127) or (diff_list[i] < -128):
                            fail_cnt = fail_cnt + 1
                    module_diff_min_arr.append(int(diff_min))
                    module_diff_max_arr.append(int(diff_max))
                    fail_cnt_pre_coc_arr.append(fail_cnt)

        # # Process all modes' diff_recalculated csv files
        # diff_recalculated_files = [f for f in os.listdir(diff_val_dir_path) if f.endswith("diff_RECALCULATED.csv")]
        # if len(diff_recalculated_files) == 0:
        #     for i in range(len(g_mode_name)):
        #         fail_cnt_post_coc_arr.append("N/A")
        # else:
        #     for f in diff_recalculated_files:
        #         file_path = os.path.join(diff_val_dir_path, f)
        #         with open(file_path, newline='') as file:
        #             # Process each file
        #             csv_read = csv.reader(file)
        #             diff_list = np.array(list(csv_read), dtype=np.int32)
        #             fail_cnt = 0
        #             for i in range(len(diff_list)):
        #                 if (diff_list[i] > 127) or (diff_list[i] < -128):
        #                     fail_cnt = fail_cnt + 1
        #             module_diff_min_arr.append(int(diff_min))
        #             module_diff_max_arr.append(int(diff_max))
        #             fail_cnt_post_coc_arr.append(fail_cnt)

        # Append lines to excel
        # print(excel_path)
        # if os.path.isfile(excel_path):
        with open(excel_path, 'r') as report:
            common_data = {'Customer': ['{}'.format(args.project)],
                           'PN': folder}
            new_data = dict(common_data)
            for i in range(len(g_mode_name)):
                # mode_data = {"{}_diff".format(g_mode_name[i]): "{}, {}".format(module_diff_min_arr[i],
                #                                                                module_diff_max_arr[i]),
                #              "{}_fail_cnt".format(g_mode_name[i]): "{}".format(fail_cnt_arr[i])
                #              }
                mode_data = {"{}_diff".format(i): "{}, {}".format(module_diff_min_arr[i], module_diff_max_arr[i]),
                             "{}_fail_cnt".format(i): "{}".format(fail_cnt_pre_coc_arr[i])
                             }
                new_data.update(mode_data)
            df_new = pd.DataFrame(new_data)
            df_existing = pd.read_excel(excel_path)
            df_combined = df_existing.append(df_new, ignore_index=True)
            df_combined.to_excel(excel_path, index=False)

        # Append 1 empty line to let the last meaningful line in correct format
        empty_str = ['']
        empty_data = {'Customer': empty_str}
        df_empty = pd.DataFrame(empty_data)
        df_existing = pd.read_excel(excel_path)
        df_combined = df_existing.append(df_empty, ignore_index=True)
        df_combined.to_excel(excel_path, index=False)






