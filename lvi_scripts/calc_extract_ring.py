import argparse
from pathlib import Path
import shutil
import os
import cv2

import time
from datetime import datetime
from PIL import Image
import pytesseract

def recreate_if_folder_exist(folder_path):
    if Path(folder_path).exists():
        shutil.rmtree(folder_path)
    Path(folder_path).mkdir(exist_ok=True)

# Optional: set tesseract path if not in PATH
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Fixed coordinates
DIGIT_TOP_LEFT = (742, 204)
DIGIT_BOTTOM_RIGHT = (785, 220)

CROP_TOP_LEFT = (20, 88)
CROP_BOTTOM_RIGHT = (603, 671)

def extract_digit_from_full_frame(full_frame, frame_name, debug_dir=None):
    x1, y1 = DIGIT_TOP_LEFT
    x2, y2 = DIGIT_BOTTOM_RIGHT
    roi = full_frame[y1:y2, x1:x2]

    if roi.size == 0:
        return "X"

    if debug_dir:
        cv2.imwrite(str(debug_dir / f"{frame_name}_ocr.jpg"), roi)

    # No resizing, no hist equalization
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    config = '--psm 7 -c tessedit_char_whitelist=0123456789'
    text = pytesseract.image_to_string(binary, config=config).strip()

    return text if text.isdigit() else "X"

def process_video(video_path, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    debug_dir = output_dir / "debug_ocr"
    debug_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"Error: Cannot open video {video_path}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    second = 0

    while True:
        frame_num = int(second * fps)
        if frame_num >= total_frames:
            break

        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = cap.read()
        if not ret:
            break

        frame_label = f"{video_path.stem}_s{second:04d}"

        # Step 1: OCR from full frame, save ROI to debug folder
        digit = extract_digit_from_full_frame(frame, frame_label, debug_dir)

        # Step 2: Crop region to save
        x1, y1 = CROP_TOP_LEFT
        x2, y2 = CROP_BOTTOM_RIGHT
        cropped = frame[y1:y2, x1:x2]

        # Step 3: Save cropped region with digit in filename
        out_filename = f"{frame_label}_{digit}.jpg"
        cv2.imwrite(str(output_dir / out_filename), cropped)

        # Check if digit is near a target
        try:
            digit_int = int(digit)
            target_values = list(range(600, 781, 20))  # 600, 620, ..., 780
            tolerance = 3

            for target in target_values:
                if abs(digit_int - target) <= tolerance:
                    close_dir = output_dir / "close_matches"
                    close_dir.mkdir(exist_ok=True)
                    cv2.imwrite(str(close_dir / out_filename), cropped)
                    break
        except ValueError:
            pass  # Skip non-integer digits like "X"

        print(f"Saved: {out_filename}")
        second += 1

    cap.release()

def process_video_folder(input_folder, output_root):
    input_folder = Path(input_folder)
    output_root = Path(output_root)

    for video_path in input_folder.glob("*"):
        if video_path.suffix.lower() not in {".mp4", ".avi", ".mov", ".mkv"}:
            continue
        process_video(video_path, output_root / video_path.stem)


def extract_ring_main(video_dir_path, output_dir):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record
    # ------------------------------------------------------------------------------
    print(video_dir_path)
    print(output_dir)
    recreate_if_folder_exist(output_dir)
    process_video_folder(video_dir_path, output_dir)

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
    parser.add_argument("--input-video-dir")
    parser.add_argument("--output-dir")

    args = parser.parse_args()
    for arg in vars(args):
        print(f"{arg}={getattr(args, arg)}")

    assert args.input_video_dir is not None
    assert args.output_dir is not None

    output_dir_path = Path.cwd() / args.output_dir
    input_video_folder_path = Path.cwd() / args.input_video_dir

    extract_ring_main(input_video_folder_path, output_dir_path)








