#!/usr/bin/env python3
"""
JARVIS Iron Man Helmet Preview
Shows the new Iron Man helmet face design
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt6.QtCore import QTimer
from ui import HudCanvas

class ImagePreview(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JARVIS - Download.jpg Image Preview")
        self.setGeometry(100, 100, 600, 600)

        # Create central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Create layout
        layout = QVBoxLayout(central)

        # Create HUD canvas with download.jpg image
        self.canvas = HudCanvas("download.jpg")  # Load the download.jpg image
        layout.addWidget(self.canvas)

        # Set up animation states for demo
        self.states = ["INITIALISING", "LISTENING", "THINKING", "SPEAKING", "PROCESSING"]
        self.current_state = 0

        # Timer to cycle through states
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.cycle_state)
        self.timer.start(3000)  # Change state every 3 seconds

    def cycle_state(self):
        self.current_state = (self.current_state + 1) % len(self.states)
        self.canvas.state = self.states[self.current_state]

        # Set speaking/muted states for demo
        if self.canvas.state == "SPEAKING":
            self.canvas.speaking = True
            self.canvas.muted = False
        elif self.canvas.state == "INITIALISING":
            self.canvas.muted = True
            self.canvas.speaking = False
        else:
            self.canvas.speaking = False
            self.canvas.muted = False

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImagePreview()
    window.show()
    sys.exit(app.exec())