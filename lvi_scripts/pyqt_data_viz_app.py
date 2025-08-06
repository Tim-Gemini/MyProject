import argparse
import shutil
import time
from datetime import datetime
from pathlib import Path

import os
import glob
import sys
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import dask.dataframe as dd
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QGridLayout,
    QFileDialog, QComboBox, QTextEdit, QScrollArea
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from calc_lib import extract_frame

TOTAL_DP_NUM = 576

# for plot fix square
X = [x for x in range(24) for _ in range(24)]
Y = [y % 24 for y in range(576)]


def plot_heatmap(data_array, image_name):
    fig = Figure(figsize=(6, 5))
    canvas = FigureCanvas(fig)
    ax1 = fig.subplots()

    side = 1
    ax1.xaxis.tick_top()
    ax1.set_aspect('equal', adjustable='box')
    ax1.tick_params(which='major', width=1.00, length=5, labelsize=8)
    ax1.set_title("{}".format(image_name), fontsize=10)

    mappable1 = ax1.scatter(X, Y, c=data_array, cmap='viridis')
    fig.colorbar(mappable1, ax=ax1)

    for dp in range(TOTAL_DP_NUM):
        loc_x = side * int(dp / 24)
        loc_y = side * (dp % 24)
        val = int(data_array[dp])
        if val > 9999:
            ax1.text(loc_x, loc_y, f"{val // 1000}K", ha='center', va='center', fontsize=4, color='white')
        else:
            ax1.text(loc_x, loc_y, str(val), ha='center', va='center', fontsize=4, color='white')

        text_offset_x = side * 0.42
        text_offset_y = side * 0.32
        ax1.text(loc_x + text_offset_x, loc_y - text_offset_y, f"DP{dp}", ha='center', va='center', fontsize=2, color='black')

    ax1.invert_yaxis()
    return canvas


class DataVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt Folder-Based Data Visualizer")
        self.setMinimumSize(1000, 700)

        self.df = None
        self.selected_folder = None
        self.group_cache = {}

        # Layouts
        self.main_layout = QVBoxLayout()
        self.controls_layout = QGridLayout()
        self.plot_layout = QVBoxLayout()


        # Widgets
        self.folder_button = QPushButton("Select Folder")
        self.folder_button.clicked.connect(self.select_folder)

        self.subfolder_dropdown = QComboBox()
        self.subfolder_dropdown.currentIndexChanged.connect(self.load_subfolder_csvs)

        self.note_box = QTextEdit()
        self.note_box.setPlaceholderText("Enter a note here")

        self.x_dropdown = QComboBox()
        self.y_dropdown = QComboBox()
        self.heatmap_dropdown = QComboBox()

        self.plot_button = QPushButton("Plot Data")
        self.plot_button.clicked.connect(self.plot_data)

        # Arrange controls using GridLayout
        self.controls_layout.addWidget(QLabel("Note:"), 0, 0)
        self.controls_layout.addWidget(self.note_box, 0, 1, 1, 3)

        self.controls_layout.addWidget(QLabel("Ranging Mode:"), 1, 0)
        self.controls_layout.addWidget(self.subfolder_dropdown, 1, 1)

        # Select Mode & Frame
        self.display_mode_dropdown = QComboBox()
        self.display_mode_dropdown.addItems(["30-frame-average", "single-frame"])
        self.display_mode_dropdown.currentTextChanged.connect(self.toggle_frame_selector)

        self.frame_selector_dropdown = QComboBox()
        self.frame_selector_dropdown.addItems([f"{i:03}" for i in range(30)])
        self.frame_selector_dropdown.setVisible(False)  # Hidden by default

        self.controls_layout.addWidget(QLabel("Display Mode:"), 2, 0)
        self.controls_layout.addWidget(self.display_mode_dropdown, 2, 1)

        self.frame_selector_label = QLabel("Select Frame:")
        self.controls_layout.addWidget(self.frame_selector_label, 2, 2)
        self.controls_layout.addWidget(self.frame_selector_dropdown, 2, 3)
        self.frame_selector_label.setVisible(False)  # hide initially


        self.controls_layout.addWidget(self.folder_button, 5, 0)
        self.controls_layout.addWidget(self.plot_button, 5, 1)

        self.main_layout.addLayout(self.controls_layout)

        # Scrollable area for plots
        self.scroll = QScrollArea()
        self.plot_container = QWidget()
        self.plot_container.setLayout(self.plot_layout)
        self.scroll.setWidget(self.plot_container)
        self.scroll.setWidgetResizable(True)
        self.main_layout.addWidget(self.scroll)

        # Debug log output
        self.debug_log = QTextEdit()
        self.debug_log.setReadOnly(True)
        self.debug_log.setStyleSheet("background-color: #f0f0f0; font-family: monospace;")
        self.debug_log.setMinimumHeight(100)
        self.main_layout.addWidget(QLabel("Debug Log:"))
        self.main_layout.addWidget(self.debug_log)

        self.setLayout(self.main_layout)

    def log(self, message):
        self.debug_log.append(message)

    def toggle_frame_selector(self, mode):
        is_single = mode == "single-frame"
        self.frame_selector_label.setVisible(is_single)
        self.frame_selector_dropdown.setVisible(is_single)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Data Folder")
        if folder:
            self.selected_folder = folder
            subfolders = [f for f in os.listdir(folder) if os.path.isdir(os.path.join(folder, f))]
            self.subfolder_dropdown.clear()
            self.subfolder_dropdown.addItems(sorted(subfolders))

    def load_subfolder_csvs(self):
        if not self.selected_folder:
            return

        subfolder_name = self.subfolder_dropdown.currentText()
        if not subfolder_name:
            return

        if subfolder_name in self.group_cache:
            self.df = self.group_cache[subfolder_name]
            self.populate_dropdowns()
            return

        full_path = os.path.join(self.selected_folder, subfolder_name)
        try:
            # Load all CSVs using Dask and convert to Pandas
            dask_df = dd.read_csv(os.path.join(full_path, "*.csv"))
            self.df = dask_df.compute()  # Fast multicore read
            self.group_cache[subfolder_name] = self.df  # Cache
            self.populate_dropdowns()
        except Exception as e:
            self.log(f"Error reading CSVs from {full_path}: {e}")

    def populate_dropdowns(self):
        numeric_cols = self.df.select_dtypes(include='number').columns
        self.x_dropdown.clear()
        self.y_dropdown.clear()
        self.heatmap_dropdown.clear()
        self.x_dropdown.addItems(numeric_cols)
        self.y_dropdown.addItems(numeric_cols)
        self.heatmap_dropdown.addItems(numeric_cols)

    def plot_data(self):
        for i in reversed(range(self.plot_layout.count())):
            widget = self.plot_layout.itemAt(i).widget()
            self.plot_layout.removeWidget(widget)
            widget.deleteLater()

        if self.df is None:
            return

        # Convert and plot heatmap section
        display_mode = self.display_mode_dropdown.currentText()
        if display_mode == "30-frame-average":
            plot_df = self.df.groupby(level=0).mean(numeric_only=True) if self.df.index.nlevels > 1 else self.df
        else:  # single-frame
            self.log(f"Selected single-frame")
            selected_frame = int(self.frame_selector_dropdown.currentText())
            plot_df = self.df[self.df.index % 30 == selected_frame] if "index" in self.df else self.df.iloc[selected_frame::30]

            self.log(f"Type of plot_df: {type(plot_df)}")
            # Slice a specific frame from the cached data frame
            frame_idx = int(self.frame_selector_dropdown.currentText())  # 0..29
            total_rows = self.df.shape[0]
            print(f"total_rows = {total_rows}")
            start_row = frame_idx * 600
            frame_df = self.df.iloc[start_row : start_row + 600]  # Select 600 rows, all columns
            if len(frame_df) < 600:
                self.log(f"Warning: frame {frame_idx} has only {len(frame_df)} rows, expected 600.")
                return
            full_frame = frame_df.to_numpy(dtype=np.uint8)
            dp_x, dp_y, dp_z, dp_r, dp_height = extract_frame(full_frame)

            # Create the heatmap canvas widget
            canvas = plot_heatmap(dp_z, "Current Frame")

            # Add to your layout
            self.plot_layout.addWidget(canvas)



    # def plot_heatmap(self, frame_index):
    #     # Clear old plot widgets
    #     while self.plot_layout.count():
    #         widget = self.plot_layout.takeAt(0).widget()
    #         if widget:
    #             widget.setParent(None)
    #
    #     dp_z = self.all_frames_data[frame_index]
    #     canvas = self.plot_heatmap_fix_square_widget(dp_z, f"Frame {frame_index:03}")
    #     self.plot_layout.addWidget(canvas)

def app_visualize(video_dir_path, output_dir):
    # Start Time Record <
    all_mode_start_time = time.time()
    all_mode_start_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"\n[Time] Processes (All modes) started at {all_mode_start_timestamp}\n")
    # > Start Time Record
    # ------------------------------------------------------------------------------


    app = QApplication(sys.argv)
    window = DataVisualizer()
    window.show()
    sys.exit(app.exec_())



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

    app_visualize(input_image_folder_path, output_dir_path)








