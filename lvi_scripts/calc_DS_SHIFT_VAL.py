from data_parser import *

def find_max_pos(filename):
    pos_list = []
    with open(filename, 'r') as file:

        csv_reader = csv.reader(file)
        row_index = 0

        for row in csv_reader:
            row_index = row_index + 1
            if row_index > 576:
                break
            row_values = [int(value) for value in row]
            max_value = max(row_values)
            if max_value < 30:
                continue
            max_column = row_values.index(max_value)
            pos_list.append(max_column)

    return float(sum(pos_list) / len(pos_list))

if __name__ == '__main__':

    results = {}
    root_path = os.path.join(os.getcwd(), "ds_shift_val")
    modules = [f for f in os.listdir(root_path) if os.path.isdir(os.path.join(root_path, f))]
    for module in modules:
        image_path = os.path.join(root_path, module, 'Image')
        sn_modes = [f for f in os.listdir(image_path) if os.path.isdir(os.path.join(image_path, f))]
        for sn_mode in sn_modes:
            print("processing " + sn_mode)
            frames = [f for f in os.listdir(os.path.join(image_path, sn_mode)) if f.endswith('.csv')]
            average_max_pos = []
            for i in range(30):
                filename = '{}_{:03d}.csv'.format(sn_mode, i)
                fullframe = np.loadtxt(os.path.join(image_path, sn_mode, filename), delimiter=',')

                # Added support for HalfRes 6Bank
                if "6Bank" in sn_mode:
                    bin_data = ExtractBinFromFullframeHalfRes(fullframe, ref_need=False)
                else:
                    bin_data = ExtractBinFromFullframe(fullframe, ref_need=False)

                max_pos_list = []
                for row in bin_data:
                    row_values = [int(value) for value in row]
                    max_value = max(row_values)
                    if max_value < 30:
                        continue
                    max_column = row_values.index(max_value)
                    max_pos_list.append(max_column)
                average_max_pos.append(float(sum(max_pos_list) / len(max_pos_list)))

            results[sn_mode] = float(sum(average_max_pos) / len(average_max_pos))
    print(results)


               















    
