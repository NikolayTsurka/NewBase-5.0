import sys
import os
import sqlite3
import zipfile
from datetime import datetime
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QPushButton, QMessageBox, QLabel
from PyQt5.QtGui import QIcon, QPalette
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSize
from settings import load_settings, save_settings
from models import initialize_database, migrate_database
from equipment_window import EquipmentWindow
from vacuum_pumps_window import VacuumPumpsWindow
from scales_window import ScalesWindow
from warehouse_window import WarehouseWindow
from maintenance_window import MaintenanceWindow
from settings_window import SettingsWindow
from import_window import ImportWindow
from export_window import ExportWindow
from reports_window import ReportsWindow
from vacuum_repair_window import VacuumRepairWindow
from scales_repair_window import ScalesRepairWindow
from vacuum_pyschedule_window import YearSelectionDialog, VacuumPyScheduleWindow
from scales_pyschedule_window import ScalesYearSelectionDialog, ScalesPyScheduleWindow
from maintenance_history_window import MaintenanceHistoryWindow
from equipment_repair_window import EquipmentRepairWindow
from equipment_pyschedule_window import EquipmentPyScheduleWindow, YearSelectionDialog as EquipmentYearSelectionDialog
from operating_hours_window import OperatingHoursWindow
from parts_order_window import PartsOrderWindow

print("Starting application...")

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def create_database_backup(db_path, backup_dir):
    print(f"Creating backup for {db_path} in {backup_dir}...")
    try:
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"repair_database_v2_{timestamp}.zip"
        backup_path = os.path.join(backup_dir, backup_filename)
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(db_path, os.path.basename(db_path))
        print(f"Backup created at {backup_path}")
    except Exception as e:
        print(f"Backup failed: {str(e)}")

class AnimatedButton(QPushButton):
    def __init__(self, text, icon_path, parent=None):
        super().__init__(text, parent)
        self.setIcon(QIcon(icon_path))
        self.setMinimumSize(QSize(200, 60))
        self.default_size = QSize(200, 60)
        self.setStyleSheet("""
            QPushButton {
                font: bold 14px Arial;
                padding: 10px;
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #4CAF50, stop: 1 #45a049);
                color: white;
                border-radius: 10px;
                border: 2px solid #388E3C;
            }
            QPushButton:hover {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #66BB6A, stop: 1 #4CAF50);
                border: 2px solid #2E7D32;
            }
            QPushButton:pressed {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 #388E3C, stop: 1 #2E7D32);
                border: 2px solid #1B5E20;
            }
        """)
        self.animation = QPropertyAnimation(self, b"minimumSize")
        self.animation.setDuration(200)
        self.animation.setEasingCurve(QEasingCurve.OutQuad)
        self.animation.finished.connect(self.reset_size)

    def enterEvent(self, event):
        if self.animation.state() == QPropertyAnimation.Stopped:
            self.animation.stop()
            self.animation.setStartValue(self.minimumSize())
            self.animation.setEndValue(self.minimumSize() + QSize(10, 10))
            self.animation.start()

    def leaveEvent(self, event):
        if self.animation.state() == QPropertyAnimation.Stopped:
            self.animation.stop()
            self.animation.setStartValue(self.minimumSize())
            self.animation.setEndValue(self.default_size)
            self.animation.start()

    def reset_size(self):
        if self.minimumSize() != self.default_size:
            self.setMinimumSize(self.default_size)

class DocumentationWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Документація")
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        label = QLabel("Це тимчасова документація. Тут буде опис функціоналу програми.\nДодайте вміст пізніше!", self)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font: 14px Arial; color: #333; padding: 20px; background-color: white; border-radius: 5px;")
        layout.addWidget(label)
        self.resize(800, 600)
        self.show()

class MainWindow(QMainWindow):
    def __init__(self):
        print("Initializing MainWindow...")
        super().__init__()
        self.setWindowTitle("Учёт ремонта оборудования")
        self.project_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = resource_path('repair_database_v2.db')
        self.settings_path = resource_path('settings.json')
        self.labels_dir = resource_path('Labels')
        self.vac_labels_dir = resource_path('VacLabels')
        self.scales_labels_dir = resource_path('ScalesLabels')
        self.warehouse_foto_dir = resource_path('WarehouseFoto')
        self.backup_dir = resource_path('Backup')
        self.equipment_labels_dir = resource_path('EquipmentLabels')
        try:
            print(f"Attempting to create backup and connect to database at {self.db_path}...")
            create_database_backup(self.db_path, self.backup_dir)
            self.conn = sqlite3.connect(self.db_path, timeout=10)
            print("Database connection established.")
            initialize_database(self.conn)
            print("Database initialized.")
            migrate_database(self.conn)
            print("Database migrated.")
        except sqlite3.Error as e:
            print(f"Database error: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось инициализировать базу данных: {str(e)}")
            sys.exit(1)
        settings = load_settings(self.settings_path)
        window_settings = settings.get("main_window", {"width": 1200, "height": 600, "x": None, "y": None})
        width = window_settings.get("width", 1200)
        height = window_settings.get("height", 600)
        x = window_settings.get("x")
        y = window_settings.get("y")
        screen = QApplication.primaryScreen().geometry()
        top_offset = 50
        if x is None or y is None:
            x = max(0, (screen.width() - width) // 2)
            y = max(top_offset, (screen.height() - height) // 2 + top_offset)
        else:
            x = max(0, min(x, screen.width() - width))
            y = max(top_offset, min(y + top_offset, screen.height() - height))
        self.setGeometry(x, y, width, height)
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        main_layout = QHBoxLayout(self.main_widget)
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter)
        scales_widget = QWidget()
        scales_layout = QVBoxLayout(scales_widget)
        scales_layout.setContentsMargins(5, 5, 5, 5)
        scales_layout.setSpacing(5)
        self.scales_btn = AnimatedButton("Весы", ":/icons/edit.png")
        self.scales_btn.clicked.connect(self.open_scales_window)
        scales_layout.addWidget(self.scales_btn)
        self.scales_repair_btn = AnimatedButton("Обслуживание весов", ":/icons/open.png")
        self.scales_repair_btn.clicked.connect(self.open_scales_repair_window)
        scales_layout.addWidget(self.scales_repair_btn)
        self.schedule_btn_scales = AnimatedButton("Графики обслуживания весов", ":/icons/reports.png")
        self.schedule_btn_scales.clicked.connect(self.open_scales_pyschedule_window)
        scales_layout.addWidget(self.schedule_btn_scales)
        scales_layout.addStretch()
        splitter.addWidget(scales_widget)
        vacuum_widget = QWidget()
        vacuum_layout = QVBoxLayout(vacuum_widget)
        vacuum_layout.setContentsMargins(5, 5, 5, 5)
        vacuum_layout.setSpacing(5)
        self.vacuum_pumps_btn = AnimatedButton("Вакуумные насосы", ":/icons/edit.png")
        self.vacuum_pumps_btn.clicked.connect(self.open_vacuum_pumps_window)
        vacuum_layout.addWidget(self.vacuum_pumps_btn)
        self.vacuum_repair_btn = AnimatedButton("Обслуживание вакуумных насосов", ":/icons/open.png")
        self.vacuum_repair_btn.clicked.connect(self.open_vacuum_repair_window)
        vacuum_layout.addWidget(self.vacuum_repair_btn)
        self.schedule_btn_vac = AnimatedButton("Графики обслуживания насосов", ":/icons/reports.png")
        self.schedule_btn_vac.clicked.connect(self.open_vacuum_pyschedule_window)
        vacuum_layout.addWidget(self.schedule_btn_vac)
        vacuum_layout.addStretch()
        splitter.addWidget(vacuum_widget)
        equipment_widget = QWidget()
        equipment_layout = QVBoxLayout(equipment_widget)
        equipment_layout.setContentsMargins(5, 5, 5, 5)
        equipment_layout.setSpacing(5)
        self.equipment_btn = AnimatedButton("Оборудование", ":/icons/new.png")
        self.equipment_btn.clicked.connect(self.open_equipment_window)
        equipment_layout.addWidget(self.equipment_btn)
        self.maintenance_btn = AnimatedButton("Обслуживание оборудования", ":/icons/open.png")
        self.maintenance_btn.clicked.connect(self.open_equipment_repair_window)
        equipment_layout.addWidget(self.maintenance_btn)
        self.schedule_btn_equip = AnimatedButton("Графики обслуживания оборудования", ":/icons/reports.png")
        self.schedule_btn_equip.clicked.connect(self.open_equipment_pyschedule_window)
        equipment_layout.addWidget(self.schedule_btn_equip)
        equipment_layout.addStretch()
        splitter.addWidget(equipment_widget)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(5)
        buttons = [
            ("Склад", self.open_warehouse_window, ":/icons/open.png"),
            ("Таблица история ремонтов/обслуживания", self.open_maintenance_history_window, ":/icons/history.png"),
            ("Настройки", self.open_settings_window, ":/icons/settings.png"),
            ("Импорт", self.open_import_window, ":/icons/open.png"),
            ("Экспорт", self.open_export_window, ":/icons/save.png"),
            ("Отчеты", self.open_reports_window, ":/icons/reports.png")
        ]
        for text, slot, icon in buttons:
            button = AnimatedButton(text, icon)
            button.clicked.connect(slot)
            right_layout.addWidget(button)
        self.operating_hours_btn = AnimatedButton("Часы наработки", ":/icons/clock.png")
        self.operating_hours_btn.clicked.connect(self.open_operating_hours_window)
        right_layout.addWidget(self.operating_hours_btn)
        self.documentation_btn = AnimatedButton("Документація", ":/icons/help.png")
        self.documentation_btn.clicked.connect(self.open_documentation_window)
        right_layout.addStretch()
        right_layout.addWidget(self.documentation_btn)
        self.parts_order_btn = AnimatedButton("Заказ запчастей", ":/icons/open.png")
        self.parts_order_btn.clicked.connect(self.open_parts_order_window)
        right_layout.addWidget(self.parts_order_btn)
        right_layout.addStretch()
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)
        splitter.setStretchFactor(3, 1)
        self.equipment_window = None
        self.vacuum_pumps_window = None
        self.scales_window = None
        self.warehouse_window = None
        self.maintenance_window = None
        self.vacuum_repair_window = None
        self.scales_repair_window = None
        self.maintenance_history_window = None
        self.settings_window = None
        self.import_window = None
        self.export_window = None
        self.reports_window = None
        self.vacuum_pyschedule_window = None
        self.scales_pyschedule_window = None
        self.equipment_repair_window = None
        self.equipment_pyschedule_window = None
        self.operating_hours_window = None
        self.documentation_window = None
        self.parts_order_window = None
        print("MainWindow initialized successfully.")
        print("Showing MainWindow...")
        self.show()

    def open_equipment_window(self):
        if not self.equipment_window:
            self.equipment_window = EquipmentWindow(self)
            self.equipment_window.show()
        elif not self.equipment_window.isVisible():
            self.equipment_window.show()
            self.equipment_window.raise_()
        else:
            self.equipment_window.raise_()

    def open_vacuum_pumps_window(self):
        if not self.vacuum_pumps_window:
            self.vacuum_pumps_window = VacuumPumpsWindow(self)
            self.vacuum_pumps_window.show()
        elif not self.vacuum_pumps_window.isVisible():
            self.vacuum_pumps_window.show()
            self.vacuum_pumps_window.raise_()
        else:
            self.vacuum_pumps_window.raise_()

    def open_scales_window(self):
        if not self.scales_window:
            self.scales_window = ScalesWindow(self)
            self.scales_window.show()
        elif not self.scales_window.isVisible():
            self.scales_window.show()
            self.scales_window.raise_()
        else:
            self.scales_window.raise_()

    def open_warehouse_window(self):
        if not self.warehouse_window:
            self.warehouse_window = WarehouseWindow(self)
            self.warehouse_window.show()
        elif not self.warehouse_window.isVisible():
            self.warehouse_window.show()
            self.warehouse_window.raise_()
        else:
            self.warehouse_window.raise_()

    def open_maintenance_window(self):
        if not self.maintenance_window:
            self.maintenance_window = MaintenanceWindow(self)
            self.maintenance_window.show()
        elif not self.maintenance_window.isVisible():
            self.maintenance_window.show()
            self.maintenance_window.raise_()
        else:
            self.maintenance_window.raise_()

    def open_vacuum_repair_window(self):
        if not self.vacuum_repair_window:
            self.vacuum_repair_window = VacuumRepairWindow(self)
            self.vacuum_repair_window.show()
        elif not self.vacuum_repair_window.isVisible():
            self.vacuum_repair_window.show()
            self.vacuum_repair_window.raise_()
        else:
            self.vacuum_repair_window.raise_()

    def open_scales_repair_window(self):
        if not self.scales_repair_window:
            self.scales_repair_window = ScalesRepairWindow(self)
            self.scales_repair_window.show()
        elif not self.scales_repair_window.isVisible():
            self.scales_repair_window.show()
            self.scales_repair_window.raise_()
        else:
            self.scales_repair_window.raise_()

    def open_equipment_repair_window(self):
        if not self.equipment_repair_window:
            self.equipment_repair_window = EquipmentRepairWindow(self)
            self.equipment_repair_window.show()
        elif not self.equipment_repair_window.isVisible():
            self.equipment_repair_window.show()
            self.equipment_repair_window.raise_()
        else:
            self.equipment_repair_window.raise_()

    def open_maintenance_history_window(self):
        print("Opening MaintenanceHistoryWindow...")
        if not self.maintenance_history_window:
            try:
                self.maintenance_history_window = MaintenanceHistoryWindow(self, self.conn, self.project_dir)
                self.maintenance_history_window.show()
                print("MaintenanceHistoryWindow initialized and shown.")
            except Exception as e:
                print(f"Error initializing MaintenanceHistoryWindow: {str(e)}")
                QMessageBox.critical(self, "Ошибка", f"Не удалось открыть историю ремонтов: {str(e)}")
        elif not self.maintenance_history_window.isVisible():
            self.maintenance_history_window.show()
            self.maintenance_history_window.raise_()
            print("MaintenanceHistoryWindow raised.")
        else:
            self.maintenance_history_window.raise_()
            print("MaintenanceHistoryWindow already visible, raised.")

    def open_settings_window(self):
        if not self.settings_window:
            self.settings_window = SettingsWindow(self)
            self.settings_window.show()
        elif not self.settings_window.isVisible():
            self.settings_window.show()
            self.settings_window.raise_()
        else:
            self.settings_window.raise_()

    def open_import_window(self):
        if not self.import_window:
            self.import_window = ImportWindow(self)
            self.import_window.show()
        elif not self.import_window.isVisible():
            self.import_window.show()
            self.import_window.raise_()
        else:
            self.import_window.raise_()

    def open_export_window(self):
        if not self.export_window:
            self.export_window = ExportWindow(self)
            self.export_window.show()
        elif not self.export_window.isVisible():
            self.export_window.show()
            self.export_window.raise_()
        else:
            self.export_window.raise_()

    def open_reports_window(self):
        if not self.reports_window:
            self.reports_window = ReportsWindow(self)
            self.reports_window.show()
        elif not self.reports_window.isVisible():
            self.reports_window.show()
            self.reports_window.raise_()
        else:
            self.reports_window.raise_()

    def open_vacuum_pyschedule_window(self):
        dialog = YearSelectionDialog(self)
        if dialog.exec_():
            year = dialog.get_selected_year()
            if not self.vacuum_pyschedule_window:
                self.vacuum_pyschedule_window = VacuumPyScheduleWindow(self, year)
                self.vacuum_pyschedule_window.show()
            elif not self.vacuum_pyschedule_window.isVisible():
                self.vacuum_pyschedule_window = VacuumPyScheduleWindow(self, year)
                self.vacuum_pyschedule_window.show()
            else:
                self.vacuum_pyschedule_window.close()
                self.vacuum_pyschedule_window = VacuumPyScheduleWindow(self, year)
                self.vacuum_pyschedule_window.show()

    def open_scales_pyschedule_window(self):
        dialog = ScalesYearSelectionDialog(self)
        if dialog.exec_():
            year = dialog.get_selected_year()
            if not self.scales_pyschedule_window:
                self.scales_pyschedule_window = ScalesPyScheduleWindow(self, year)
                self.scales_pyschedule_window.show()
            elif not self.scales_pyschedule_window.isVisible():
                self.scales_pyschedule_window = ScalesPyScheduleWindow(self, year)
                self.scales_pyschedule_window.show()
            else:
                self.scales_pyschedule_window.close()
                self.scales_pyschedule_window = ScalesPyScheduleWindow(self, year)
                self.scales_pyschedule_window.show()

    def open_equipment_pyschedule_window(self):
        dialog = EquipmentYearSelectionDialog(self)
        if dialog.exec_():
            year = dialog.get_selected_year()
            if not self.equipment_pyschedule_window:
                self.equipment_pyschedule_window = EquipmentPyScheduleWindow(self, year)
                self.equipment_pyschedule_window.show()
            elif not self.equipment_pyschedule_window.isVisible():
                self.equipment_pyschedule_window = EquipmentPyScheduleWindow(self, year)
                self.equipment_pyschedule_window.show()
            else:
                self.equipment_pyschedule_window.close()
                self.equipment_pyschedule_window = EquipmentPyScheduleWindow(self, year)
                self.equipment_pyschedule_window.show()

    def refresh_maintenance_history(self):
        if not self.maintenance_history_window:
            self.maintenance_history_window = MaintenanceHistoryWindow(self, self.conn, self.project_dir)
            self.maintenance_history_window.show()
        elif not self.maintenance_history_window.isVisible():
            self.maintenance_history_window.show()
            self.maintenance_history_window.raise_()
        else:
            self.maintenance_history_window.raise_()
        self.maintenance_history_window.update_history_table()

    def open_operating_hours_window(self):
        if not self.operating_hours_window:
            self.operating_hours_window = OperatingHoursWindow(self, self.conn, self.project_dir)
            self.operating_hours_window.show()
        elif not self.operating_hours_window.isVisible():
            self.operating_hours_window.show()
            self.operating_hours_window.raise_()
        else:
            self.operating_hours_window.raise_()

    def open_documentation_window(self):
        if not self.documentation_window:
            self.documentation_window = DocumentationWindow(self)
            self.documentation_window.show()
        elif not self.documentation_window.isVisible():
            self.documentation_window.show()
            self.documentation_window.raise_()
        else:
            self.documentation_window.raise_()

    def open_parts_order_window(self):
        if not self.parts_order_window:
            self.parts_order_window = PartsOrderWindow(self)
            self.parts_order_window.show()
        elif not self.parts_order_window.isVisible():
            self.parts_order_window.show()
            self.parts_order_window.raise_()
        else:
            self.parts_order_window.raise_()

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self, self.settings_path, "main_window", window_settings)
        self.conn.close()
        print("Application closed.")
        event.accept()

if __name__ == '__main__':
    print("Launching QApplication...")
    app = QApplication(sys.argv)
    print("Creating MainWindow instance...")
    window = MainWindow()
    print("Starting app event loop...")
    try:
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Application crashed: {str(e)}")