import os
import argparse
import shutil

def house_keeping():

    # delete .\sample_data
    print('delete sample_data...')
    sample_dir = os.path.join(os.getcwd(), 'sample_data')
    if os.path.exists(sample_dir):
        shutil.rmtree(sample_dir)

    # copy sample_data_clean to sample_data
    print('copy sample_data...')
    clean_sample_dir = os.path.join(os.getcwd(), 'sample_data_clean')
    if os.path.exists(clean_sample_dir):
        shutil.copytree(os.path.join(os.getcwd(), 'sample_data_clean'), os.path.join(os.getcwd(), 'sample_data'))

    return True

def save_result(sample_id, backup_path):
    if sample_id is None or backup_path is None:
        return False
    src_dir = os.path.join(os.getcwd(), 'sample_data')
    dst_dir = os.path.join(os.getcwd(), backup_path, sample_id)
    if os.path.exists(dst_dir):
        shutil.rmtree(dst_dir)
    os.makedirs(dst_dir, exist_ok=True)

    if os.path.exists(src_dir):
        if os.path.exists(dst_dir):
            shutil.rmtree(dst_dir)
        shutil.copytree(src_dir, dst_dir)

    return True

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--function")
    parser.add_argument("--sample_id")
    parser.add_argument("--backup_path")
    args = parser.parse_args()

    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")
    assert args.function is not None

    ret = False
    if args.function == 'save_result':
        ret = save_result(args.sample_id, args.backup_path)
    elif args.function == 'house_keeping':
        ret = house_keeping()
        
