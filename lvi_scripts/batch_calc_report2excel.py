import argparse
import openpyxl
import pandas as pd
import shutil
import os
import datetime

ips_mode_name = ["20m_SH_12B_30FPS",
                 "20m_SL_12B_30FPS",
                 "30m_SH_12B_15FPS",
                 "30m_SH_12B_30FPS",
                 "30m_SH_6B_30FPS",
                 "40m_SH_12B_15FPS"]
google_mode_name = ["7p5m_1Bur_SH",
                    "7p5m_1Bur_SL",
                    "7p5m_4Bur_SH",
                    "7p5m_4Bur_SL"]
campus_mode_name = ["7p5m_1Bur_SH",
                    "7p5m_1Bur_SL",
                    "R20m_1Bur_SH",
                    "R20m_1Bur_SL",
                    "R20m_4Bur_SH",
                    "R20m_4Bur_SL"]
qualcomm_mode_name = ["7p5m_1Bur_SH",
                      "7p5m_1Bur_SL"]

index_per_mode = 18  # 18 if include fuse_id, 16 if not include fuse_id


def append_one_line(xlsx, valid_dir):
    module_folder = os.path.join(valid_dir, str(args.barcode))
    print(module_folder)
    for file in os.listdir(module_folder):
        if file.endswith(".txt"):
            report_file_path = os.path.join(module_folder, file)
            shutil.copy2(report_file_path, g_save_report_dir)
            with open(report_file_path, 'r') as report:
                content = report.read()
                content_str = (content.replace('=', '\n')).split('\n')
                common_data = {'Customer': ['{}'.format(args.project)],
                               'PN': args.barcode}
                new_data = dict(common_data)
                for i in range(len(g_mode_name)):
                    mode_data = {'accCen_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 4],
                                 'accCor_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 6],
                                 'preCen_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 8],
                                 'preCor_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 10],
                                 'uniMax_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 12],
                                 'peakCenter_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 14],
                                 'leakage_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 16]
                                 }
                    new_data.update(mode_data)

                time_data = {'test_time': g_time_now}
                new_data.update(time_data)

                df_new = pd.DataFrame(new_data)
                df_existing = pd.read_excel(xlsx)
                df_combined = df_existing.append(df_new, ignore_index=True)
                df_combined.to_excel(xlsx, index=False)


def add_all(xlsx):
    outer_sn_folders = [f for f in os.listdir(g_valid_dir_path) if os.path.isdir(os.path.join(g_valid_dir_path, f))]
    print("outer_sn_folders", outer_sn_folders)

    for outer_sn_folder in outer_sn_folders:
        outer_sn_folder_path = os.path.join(g_valid_dir_path, outer_sn_folder)
        sn_folders = [f for f in os.listdir(outer_sn_folder_path) if
                      os.path.isdir(os.path.join(outer_sn_folder_path, f))]
        for sn_folder in sn_folders:
            sn_folder_path = os.path.join(outer_sn_folder_path, sn_folder)
            output_folder_path = sn_folder_path
            report_file = [f for f in os.listdir(os.path.join(outer_sn_folder_path, output_folder_path)) if
                           f.endswith(".txt")]
            print("report_file", report_file)
            report_file_name = ''.join(report_file)
            report_file_path = os.path.join(output_folder_path, report_file_name)
            print("report_file_path", report_file_path)
            if os.path.isfile(report_file_path):
                shutil.copy2(report_file_path, g_save_report_dir)
                with open(report_file_path, 'r') as report:
                    content = report.read()
                    content_str = (content.replace('=', '\n')).split('\n')
                    common_data = {'Customer': ['{}'.format(args.project)],
                                   'PN': sn_folder}
                    new_data = dict(common_data)
                    for i in range(len(g_mode_name)):
                        mode_data = {'accCen_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 4],
                                     'accCor_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 6],
                                     'preCen_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 8],
                                     'preCor_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 10],
                                     'uniMax_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 12],
                                     'peakCenter_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 14],
                                     'leakage_{}'.format(g_mode_name[i]): content_str[i * index_per_mode + 16]
                                     }
                        new_data.update(mode_data)

                    df_new = pd.DataFrame(new_data)
                    df_existing = pd.read_excel(xlsx)
                    df_combined = df_existing.append(df_new, ignore_index=True)
                    df_combined.to_excel(xlsx, index=False)


def add_empty_line(xlsx):
    # Add an empty row at the end (otherwise the last meaningful row produced above would look a bit off format)
    empty_str = ['']
    empty_data = {'Customer': empty_str}
    df_empty = pd.DataFrame(empty_data)
    df_existing = pd.read_excel(xlsx)
    df_combined = df_existing.append(df_empty, ignore_index=True)
    df_combined.to_excel(xlsx, index=False)


def check_xlsx_file_with_string_exist(string, path):
    file_exist = False
    xlsx = os.path.join(path, "{}.xlsx".format(string))
    for file in os.listdir(g_output_dir_path):
        if (string in file) and file.endswith(".xlsx"):
            file_exist = True
    if not file_exist:
        workbook = openpyxl.Workbook()
        workbook.save(xlsx)
        print("Created ", xlsx)
    return xlsx


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir")
    parser.add_argument("--output-dir")
    parser.add_argument("--mode")
    parser.add_argument("--project")
    parser.add_argument("--barcode")
    parser.add_argument("--time-now-year")
    parser.add_argument("--time-now-month")
    parser.add_argument("--time-now-day")
    parser.add_argument("--time-now-hour")
    parser.add_argument("--time-now-minute")
    parser.add_argument("--time-now-second")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.input_dir is not None
    assert args.mode is not None

    g_valid_dir_path = os.path.join(os.getcwd(), args.input_dir)
    print("g_valid_dir_path", g_valid_dir_path)
    g_output_dir_path = os.path.join(os.getcwd(), args.output_dir)
    g_save_report_dir = os.path.join(g_output_dir_path, "report")
    os.makedirs(g_save_report_dir, exist_ok=True)
    # g_time_now = '{}:{}:{}'.format(args.time_now_hour, args.time_now_minute, args.time_now_second)    # Maico GetTime

    now = datetime.datetime.now()
    g_time_now = '{:02d}:{:02d}:{:02d}'.format(now.hour, now.minute, now.second)

    if args.project == "IPS":
        g_mode_name = ips_mode_name
    elif args.project == "GOOGLE":
        g_mode_name = google_mode_name
    elif args.project == "CAMPUS":
        g_mode_name = campus_mode_name
    elif args.project == "QUALCOMM":
        g_mode_name = qualcomm_mode_name
    else:
        print("Please insert --project, \"IPS\", \"GOOGLE\", \"CAMPUS\" or \"QUALCOMM\"")
        assert False

    if args.mode == "append":
        # today_string = "{}_valid_{}{}{}".format(args.project, args.time_now_year, args.time_now_month,
        #                                         args.time_now_day)                                    # Maico GetTime
        today_string = "{}_valid_{:04d}{:02d}{:02d}".format(args.project, now.year, now.month, now.day)
        excel_path = check_xlsx_file_with_string_exist(today_string, g_output_dir_path)
        append_one_line(excel_path, g_valid_dir_path)
        add_empty_line(excel_path)
    elif args.mode == "all":
        all_string = "{}_valid_ALL".format(args.project)
        excel_path = check_xlsx_file_with_string_exist(all_string, g_output_dir_path)
        add_all(excel_path)
        add_empty_line(excel_path)
    else:
        print("Please insert --mode, \"append\" or \"all\" ")
        assert False
