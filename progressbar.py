from PyQt5.QtWidgets import QDialog, QProgressBar, QPushButton, QVBoxLayout, QLabel
from PyQt5.QtCore import pyqtSignal

class ProgressBarWindow(QDialog):
    cancel_signal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Импорт склада")
        self.setFixedSize(300, 150)
        layout = QVBoxLayout(self)
        self.progress_label = QLabel("Импорт: 0%", self)
        self.progress_label.setStyleSheet("font: 12px Arial; padding: 5px;")
        layout.addWidget(self.progress_label)
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setStyleSheet("font: 12px Arial;")
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        layout.addWidget(self.progress_bar)
        self.cancel_button = QPushButton("Отмена", self)
        self.cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 100px;")
        self.cancel_button.clicked.connect(self.cancel_import)
        layout.addWidget(self.cancel_button)
        layout.addStretch()

    def update_progress(self, value, total):
        percentage = int((value / total) * 100) if total > 0 else 0
        self.progress_label.setText(f"Импорт: {percentage}%")
        self.progress_bar.setValue(percentage)

    def cancel_import(self):
        self.cancel_signal.emit()
        self.close()