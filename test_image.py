#!/usr/bin/env python3
"""
Simple test to verify download.jpg displays in JARVIS interface
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLabel
from PyQt6.QtCore import QTimer
from ui import HudCanvas

class SimpleTest(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JARVIS - Download.jpg Test")
        self.setGeometry(100, 100, 600, 600)

        # Create central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Create layout
        layout = QVBoxLayout(central)

        # Create HUD canvas with download.jpg
        self.canvas = HudCanvas("download.jpg")
        layout.addWidget(self.canvas)

        # Add status label
        self.status_label = QLabel("Testing download.jpg image display...")
        layout.addWidget(self.status_label)

        # Check if image loaded
        QTimer.singleShot(1000, self.check_image_loaded)

    def check_image_loaded(self):
        if self.canvas._face_px is not None:
            self.status_label.setText("✅ download.jpg loaded and displayed successfully!")
        else:
            self.status_label.setText("❌ download.jpg failed to load")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimpleTest()
    window.show()
    sys.exit(app.exec())