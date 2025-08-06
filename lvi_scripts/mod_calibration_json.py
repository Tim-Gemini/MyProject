import os
import json
import argparse


if __name__ == '__main__':
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--in-file")
    parser.add_argument("--out-file")

    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.in_file is not None
    assert args.out_file is not None

    in_file = os.path.join(os.getcwd(), args.in_file)
    out_file = os.path.join(os.getcwd(), args.out_file)

    with open(in_file, 'r') as file:
        data = json.load(file)
        data['temperature_parameters']['TEMP_CAL_EN'] = 2
        thermal_settings = data['temperature_parameters']['parameters']
        for i, setting in enumerate(thermal_settings):
            if i == 0:
                setting['coefficients'] = [4, 0]
            elif i == 1:
                setting['coefficients'] = [5, 0]
            elif i == 2:
                setting['coefficients'] = [2, 0]
            elif i == 3:
                setting['coefficients'] = [3, 0]
            elif i == 4:
                setting['coefficients'] = [5, 0]

        with open(out_file, 'w') as file:
            json.dump(data, file, indent=4)












    
