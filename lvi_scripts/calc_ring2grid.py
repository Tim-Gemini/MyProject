import argparse
import shutil

import time
from datetime import datetime
from pathlib import Path
from PIL import Image
import re

def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)


def draw_image_grid(root_dir, output_path):
    root_dir = Path(root_dir)
    subfolders = sorted(
        [f for f in root_dir.iterdir() if f.is_dir() and re.match(r"\d+_", f.name)],
        key=lambda x: int(x.name.split('_')[0])
    )

    image_rows = []

    for folder in subfolders:
        match_folder = folder / "close_matches"
        if not match_folder.exists():
            continue

        images = sorted(match_folder.glob("*.jpg"))
        if len(images) != 10:
            print(f"Warning: {match_folder} does not contain 10 images.")
            continue

        image_row = [Image.open(img).convert("RGB") for img in images]
        image_rows.append(image_row)

    if not image_rows:
        print("No valid image rows found.")
        return

    img_width, img_height = 583, 583
    num_rows = len(image_rows)
    num_cols = 10

    grid_img = Image.new("RGB", (num_cols * img_width, num_rows * img_height))

    for row_idx, row in enumerate(image_rows):
        for col_idx, img in enumerate(row):
            grid_img.paste(img, (col_idx * img_width, row_idx * img_height))

    output_file_path = output_path / "output.png"

    grid_img.save(output_file_path)
    print(f"Saved grid image to {output_path}")

def ring2grid_main(video_dir_path, output_dir):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record
    # ------------------------------------------------------------------------------

    draw_image_grid(video_dir_path, output_dir)

    # ------------------------------------------------------------------------------
    # End Time Record <
    all_mode_end_time = time.time()
    all_mode_end_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    all_mode_duration = all_mode_end_time - all_mode_start_time
    print(f"\n[Time] Processes (All modes) ended at {all_mode_end_timestamp}")
    print(f"[Time] Total processing time (All modes): {all_mode_duration:.2f} seconds\n")
    # > End Time Record



if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-image-dir")
    parser.add_argument("--output-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.input_image_dir is not None
    assert args.output_dir is not None

    output_dir_path = Path.cwd() / args.output_dir
    input_image_folder_path = Path.cwd() / args.input_image_dir

    ring2grid_main(input_image_folder_path, output_dir_path)








