import argparse
import os
import csv
import time
from datetime import datetime

def little_to_big_2_byte(memory_map, idx):
    big = (int(memory_map[idx + 1]) << 8) + int(memory_map[idx])
    return big

def little_2_byte(memory_map, idx):
    little = (int(memory_map[idx]) << 8) + int(memory_map[idx + 1])
    return little

def load_memory_map(filename):
    memory_map = {}
    with open(filename, mode='r', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            address = int(row['MemIdx'], 16)
            value = int(row['Value (HEX)'], 16)
            memory_map[address] = value
    return memory_map

def update_ds_main(input_csv, output_ini):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # print(f"\n[Time] Processes started at {all_mode_start_timestamp}\n")
    # > Start Time Record

    # Store input EEPROM to dict
    memory_map = load_memory_map(input_csv)

    # for addr, val in memory_map.items():
    #     print(f"{addr}: {val}")

    # Record serial number
    serial_number = ''.join(chr(memory_map[i]) for i in range(7,17))
    print(f"sn={serial_number}")

    # Search and replace DS_Shift and Offset
    # start_address_config = little_to_big_2_byte(memory_map, 34)
    start_address_offset = little_to_big_2_byte(memory_map, 44)
    # print(f"start_address_config = {start_address_config}")
    # print(f"start_address_offset = {start_address_offset}")
    # High (mode 1)
    high_ds_shift_main_offset = 2 + 4    # Data length (2) + Common params (4)
    high_ds_shift_ele_offset = 2 + 4 + 2    # Data length (2) + Common params (4) + ds_shift_main (2)
    high_shift_error_offset = 2 + 4 + 2 + 2    # Data length (2) + Common params (4) + ds_shift_main (2) + ds_shift_ele (2)
    high_ds_shift_main = little_2_byte(memory_map, start_address_offset + high_ds_shift_main_offset)
    high_ds_shift_ele = little_2_byte(memory_map, start_address_offset + high_ds_shift_ele_offset)
    high_shift_error = little_to_big_2_byte(memory_map, start_address_offset + high_shift_error_offset)
    print("\nBEFORE")
    print(f"before_high_ds_shift_main = {high_ds_shift_main}")
    print(f"before_high_ds_shift_ele = {high_ds_shift_ele}")
    print(f"before_high_shift_error = {high_shift_error}")
    # Low (mode 2)
    low_ds_shift_main_offset = 2 + 4 + 581    # Data length (2) + Common params (4) + Mode 1 offset (581)
    low_ds_shift_ele_offset = 2 + 4 + 581 + 2    # Data length (2) + Common params (4) + Mode 1 offset (581) + ds_shift_main (2)
    low_shift_error_offset = 2 + 4 + 581 + 2 + 2    # Data length (2) + Common params (4) + Mode 1 offset (581) + ds_shift_main (2) + ds_shift_ele (2)
    low_ds_shift_main = little_2_byte(memory_map, start_address_offset + low_ds_shift_main_offset)
    low_ds_shift_ele = little_2_byte(memory_map, start_address_offset + low_ds_shift_ele_offset)
    low_shift_error = little_to_big_2_byte(memory_map, start_address_offset + low_shift_error_offset)
    print(f"before_low_ds_shift_main = {low_ds_shift_main}")
    print(f"before_low_ds_shift_ele = {low_ds_shift_ele}")
    print(f"before_low_shift_error = {low_shift_error}")

    print_text = "\nresult=no_change"

    if (high_ds_shift_main != high_ds_shift_ele) or (low_ds_shift_main != low_ds_shift_ele):
        print_text = "\nresult=error_ds_shift_main_ele_not_equal"
        print(print_text)
        return
    
    change_flag = False
    # Replace data
    if high_ds_shift_main < low_ds_shift_main:
        change_flag = True
        ds_diff = low_ds_shift_main - high_ds_shift_main
        low_ds_shift_main = high_ds_shift_main
        low_ds_shift_ele = high_ds_shift_ele
        low_shift_error = low_shift_error + 555 * ds_diff
        # Write back to dict
        memory_map[start_address_offset + low_ds_shift_main_offset] = (low_ds_shift_main & 0xFF00) >> 8
        memory_map[start_address_offset + low_ds_shift_main_offset + 1] = (low_ds_shift_main & 0x00FF)
        memory_map[start_address_offset + low_ds_shift_ele_offset] = (low_ds_shift_ele & 0xFF00) >> 8
        memory_map[start_address_offset + low_ds_shift_ele_offset + 1] = (low_ds_shift_ele & 0x00FF)
        memory_map[start_address_offset + low_shift_error_offset] = (low_shift_error & 0x00FF)
        memory_map[start_address_offset + low_shift_error_offset + 1] = (low_shift_error & 0xFF00) >> 8
        print_text = f"\nresult=low-{ds_diff}"

    if low_ds_shift_main < high_ds_shift_main:
        change_flag = True
        ds_diff = high_ds_shift_main - low_ds_shift_main
        high_ds_shift_main = low_ds_shift_main
        high_ds_shift_ele = low_ds_shift_ele
        high_shift_error = high_shift_error + 555 * ds_diff
        # Write back to dict
        memory_map[start_address_offset + high_ds_shift_main_offset] = (high_ds_shift_main & 0xFF00) >> 8
        memory_map[start_address_offset + high_ds_shift_main_offset + 1] = (high_ds_shift_main & 0x00FF)
        memory_map[start_address_offset + high_ds_shift_ele_offset] = (high_ds_shift_ele & 0xFF00) >> 8
        memory_map[start_address_offset + high_ds_shift_ele_offset + 1] = (high_ds_shift_ele & 0x00FF)
        memory_map[start_address_offset + high_shift_error_offset] = (high_shift_error & 0x00FF)
        memory_map[start_address_offset + high_shift_error_offset + 1] = (high_shift_error & 0xFF00) >> 8
        print_text = f"\nresult=high-{ds_diff}"

    print(print_text)

    print("\nAFTER")
    # High (mode 1)
    high_ds_shift_main = little_2_byte(memory_map, start_address_offset + high_ds_shift_main_offset)
    high_ds_shift_ele = little_2_byte(memory_map, start_address_offset + high_ds_shift_ele_offset)
    high_shift_error = little_to_big_2_byte(memory_map, start_address_offset + high_shift_error_offset)
    print(f"after_high_ds_shift_main = {high_ds_shift_main}")
    print(f"after_high_ds_shift_ele = {high_ds_shift_ele}")
    print(f"after_high_shift_error = {high_shift_error}")
    # Low (mode 2)
    low_ds_shift_main = little_2_byte(memory_map, start_address_offset + low_ds_shift_main_offset)
    low_ds_shift_ele = little_2_byte(memory_map, start_address_offset + low_ds_shift_ele_offset)
    low_shift_error = little_to_big_2_byte(memory_map, start_address_offset + low_shift_error_offset)
    print(f"after_low_ds_shift_main = {low_ds_shift_main}")
    print(f"after_low_ds_shift_ele = {low_ds_shift_ele}")
    print(f"after_low_shift_error = {low_shift_error}")

    # Write to new file:
    with open(output_ini, 'w') as outfile:
        outfile.write("[EEPROM]\n\n")
        sorted_addresses = sorted(memory_map.keys())
        for i, address in enumerate(sorted_addresses):
            decimal_index = str(address).zfill(4)
            value = format(memory_map[address], '02X')
            line = f"dToF_{decimal_index}={value}"
            if i < len(sorted_addresses) - 1:
                line += '\n'
            outfile.write(line)

    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes ended at {all_mode_end_timestamp}")
    # print(f"[Time] Total processing time: {all_mode_duration:.2f} seconds\n")
    # > End Time Record

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-data-map-csv")
    parser.add_argument("--output-cali-info-ini")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.input_data_map_csv is not None
    assert args.output_cali_info_ini is not None

    input_data_map_csv = os.path.join(os.getcwd(), args.input_data_map_csv)
    output_cali_info_ini = os.path.join(os.getcwd(), args.output_cali_info_ini)

    update_ds_main(input_data_map_csv, output_cali_info_ini)








