import json
import sqlite3
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame, QFileDialog, QMessageBox, QApplication
from PyQt5.QtGui import QIcon
from datetime import datetime
import pandas as pd
import numpy as np
from settings import load_settings, save_settings
from models import add_repair, add_vacuum_pump
from warehouseLogic import import_warehouse
from progressbar import ProgressBarWindow

class ImportWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Импорт")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("import_window", {"width": 600, "height": 400, "x": None, "y": None})
        width = window_settings.get("width", 600)
        height = window_settings.get("height", 400)
        x = window_settings.get("x")
        y = window_settings.get("y")
        screen = QApplication.primaryScreen().geometry()
        if x is None or y is None:
            x = max(0, (screen.width() - width) // 2)
            y = max(0, (screen.height() - height) // 2)
        else:
            x = max(0, min(x, screen.width() - width))
            y = max(0, min(y, screen.height() - height))
        self.setGeometry(x, y, width, height)
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(2)
        left_section = QWidget()
        left_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        left_layout = QVBoxLayout(left_section)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 10px;")
        button_layout = QVBoxLayout(button_frame)
        import_button = QPushButton("Импорт оборудования", button_frame)
        import_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        import_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/import.png")))
        import_button.clicked.connect(self.import_equipment)
        import_warehouse_button = QPushButton("Импорт склада", button_frame)
        import_warehouse_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        import_warehouse_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/import.png")))
        import_warehouse_button.clicked.connect(self.import_warehouse)
        import_vacuum_pumps_button = QPushButton("Импорт вакуумных насосов", button_frame)
        import_vacuum_pumps_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        import_vacuum_pumps_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/import.png")))
        import_vacuum_pumps_button.clicked.connect(self.import_vacuum_pumps)
        button_layout.addWidget(import_button)
        button_layout.addWidget(import_warehouse_button)
        button_layout.addWidget(import_vacuum_pumps_button)
        button_layout.addStretch()
        left_layout.addWidget(button_frame)
        left_layout.addStretch()
        main_layout.addWidget(left_section, stretch=1)
        right_section = QWidget()
        right_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        right_layout = QVBoxLayout(right_section)
        self.import_date_label = QLabel(right_section)
        self.import_date_label.setStyleSheet("font: 12px Arial; padding: 5px; border-radius: 3px;")
        self.import_vacuum_pumps_date_label = QLabel(right_section)
        self.import_vacuum_pumps_date_label.setStyleSheet("font: 12px Arial; padding: 5px; border-radius: 3px;")
        self.update_import_date_label()
        right_layout.addWidget(self.import_date_label)
        right_layout.addWidget(self.import_vacuum_pumps_date_label)
        right_layout.addStretch()
        main_layout.addWidget(right_section, stretch=1)
        line = QFrame()
        line.setFrameShape(QFrame.VLine)
        line.setStyleSheet("border: 1px solid #ccc;")
        main_layout.addWidget(line)
        empty_section = QWidget()
        empty_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        empty_layout = QVBoxLayout(empty_section)
        empty_layout.addStretch()
        main_layout.addWidget(empty_section, stretch=1)
        layout.addWidget(main_widget, stretch=1)

    def update_import_date_label(self):
        settings = load_settings(self.parent().settings_path)
        last_warehouse_import_date = settings.get("last_warehouse_import_date")
        last_vacuum_pumps_import_date = settings.get("last_vacuum_pumps_import_date")
        if last_warehouse_import_date:
            last_date = datetime.strptime(last_warehouse_import_date, "%Y-%m-%d")
            days_diff = (datetime.now() - last_date).days
            self.import_date_label.setStyleSheet(f"font: 12px Arial; padding: 5px; border-radius: 3px; background-color: {'#f44336' if days_diff > 7 else '#4CAF50'}; color: white;")
            self.import_date_label.setText(f"Последний импорт склада: {last_warehouse_import_date}")
        else:
            self.import_date_label.setStyleSheet("font: 12px Arial; padding: 5px; border-radius: 3px; background-color: #f44336; color: white;")
            self.import_date_label.setText("Импорт склада не выполнялся")
        if last_vacuum_pumps_import_date:
            last_date = datetime.strptime(last_vacuum_pumps_import_date, "%Y-%m-%d")
            days_diff = (datetime.now() - last_date).days
            self.import_vacuum_pumps_date_label.setStyleSheet(f"font: 12px Arial; padding: 5px; border-radius: 3px; background-color: {'#f44336' if days_diff > 7 else '#4CAF50'}; color: white;")
            self.import_vacuum_pumps_date_label.setText(f"Последний импорт вакуумных насосов: {last_vacuum_pumps_import_date}")
        else:
            self.import_vacuum_pumps_date_label.setStyleSheet("font: 12px Arial; padding: 5px; border-radius: 3px; background-color: #f44336; color: white;")
            self.import_vacuum_pumps_date_label.setText("Импорт вакуумных насосов не выполнялся")

    def import_equipment(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите Excel файл", "", "Excel Files (*.xls *.xlsx)")
        if file_path:
            try:
                df = pd.read_excel(file_path, usecols=[0, 1, 2, 3, 4], dtype={'release_year': 'object'})
                df.columns = ['manufacturer', 'equipment_name', 'serial_number', 'release_year', 'apex']
                df['release_year'].fillna('', inplace=True)
                for index, row in df.iterrows():
                    if pd.isna(row['equipment_name']) or row['equipment_name'] == '' or pd.isna(row['release_year']) or row['release_year'] == '':
                        df.drop(index, inplace=True)
                df.reset_index(drop=True, inplace=True)
                invalid_rows = []
                for index, row in df.iterrows():
                    release_year = row['release_year']
                    if pd.isna(release_year) or release_year == '':
                        continue
                    elif isinstance(release_year, float):
                        corrected_year = str(int(release_year)) if release_year.is_integer() else str(release_year)
                        if len(corrected_year) == 4 and corrected_year.isdigit():
                            df.at[index, 'release_year'] = corrected_year
                        else:
                            invalid_rows.append((index, release_year))
                    elif isinstance(release_year, (int, np.integer)):
                        corrected_year = str(release_year)
                        if len(corrected_year) == 4 and corrected_year.isdigit():
                            df.at[index, 'release_year'] = corrected_year
                        else:
                            invalid_rows.append((index, release_year))
                    else:
                        try:
                            datetime.strptime(str(release_year), '%Y')
                        except ValueError:
                            invalid_rows.append((index, release_year))
                if invalid_rows:
                    QMessageBox.critical(self, "Ошибка", "Год выпуска должен быть в формате ГГГГ (например, 2025) в строках: " + ", ".join([str(i + 2) for i, _ in invalid_rows]))
                    return
                success_count = 0
                invalid_apex_rows = []
                for index, row in df.iterrows():
                    try:
                        add_repair(self.parent().conn, row['equipment_name'], row['manufacturer'], row['serial_number'], row['release_year'], row['apex'], None)
                        success_count += 1
                    except ValueError as e:
                        if str(e).startswith("APEX"):
                            invalid_apex_rows.append(index + 2)
                self.parent().conn.commit()
                if invalid_apex_rows:
                    QMessageBox.warning(self, "Предупреждение", f"Пропущено строки с дублирующимися APEX: {', '.join(map(str, invalid_apex_rows))}")
                QMessageBox.information(self, "Успех", f"Импортировано {success_count} записей из {file_path}")
            except pd.errors.EmptyDataError:
                QMessageBox.critical(self, "Ошибка", "Файл Excel пустой!")
            except pd.errors.ParserError:
                QMessageBox.critical(self, "Ошибка", "Ошибка парсинга файла Excel!")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось импортировать файл: {str(e)}")

    def import_warehouse(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите Excel файл для склада", "", "Excel Files (*.xls *.xlsx)")
        if file_path:
            progress_window = ProgressBarWindow(self)
            progress_window.show()
            QApplication.processEvents()
            try:
                success_count, invalid_rows = import_warehouse(self.parent().conn, file_path, progress_window)
                settings = load_settings(self.parent().settings_path)
                settings["last_warehouse_import_date"] = datetime.now().strftime("%Y-%m-%d")
                with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
                progress_window.close()
                if invalid_rows:
                    QMessageBox.warning(self, "Предупреждение", f"Пропущено строки с нечисловими APEX: {', '.join(map(str, invalid_rows))}")
                if success_count > 0:
                    QMessageBox.information(self, "Успех", f"Импортировано {success_count} записей склада из {file_path}")
                    self.update_import_date_label()
                else:
                    QMessageBox.warning(self, "Предупреждение", "Импорт был отменён или не выполнено ни одной записи")
            except ValueError as e:
                progress_window.close()
                QMessageBox.critical(self, "Ошибка", str(e))

    def import_vacuum_pumps(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите Excel файл для вакуумных насосов", "", "Excel Files (*.xls *.xlsx)")
        if file_path:
            progress_window = ProgressBarWindow(self)
            progress_window.show()
            QApplication.processEvents()
            try:
                df = pd.read_excel(file_path, usecols=[0, 1, 2, 3, 4], dtype={'release_year': 'object'})
                df.columns = ['manufacturer', 'model', 'serial_number', 'release_year', 'equipment']
                df['release_year'].fillna('', inplace=True)
                for index, row in df.iterrows():
                    if pd.isna(row['manufacturer']) or row['manufacturer'] == '' or pd.isna(row['release_year']) or row['release_year'] == '':
                        df.drop(index, inplace=True)
                df.reset_index(drop=True, inplace=True)
                invalid_rows = []
                for index, row in df.iterrows():
                    release_year = row['release_year']
                    if pd.isna(release_year) or release_year == '':
                        continue
                    elif isinstance(release_year, float):
                        corrected_year = str(int(release_year)) if release_year.is_integer() else str(release_year)
                        if len(corrected_year) == 4 and corrected_year.isdigit():
                            df.at[index, 'release_year'] = corrected_year
                        else:
                            invalid_rows.append((index, release_year))
                    elif isinstance(release_year, (int, np.integer)):
                        corrected_year = str(release_year)
                        if len(corrected_year) == 4 and corrected_year.isdigit():
                            df.at[index, 'release_year'] = corrected_year
                        else:
                            invalid_rows.append((index, release_year))
                    else:
                        try:
                            datetime.strptime(str(release_year), '%Y')
                        except ValueError:
                            invalid_rows.append((index, release_year))
                if invalid_rows:
                    QMessageBox.critical(self, "Ошибка", "Год выпуска должен быть в формате ГГГГ (например, 2025) в строках: " + ", ".join([str(i + 2) for i, _ in invalid_rows]))
                    progress_window.close()
                    return
                success_count = 0
                total_rows = len(df)
                for index, row in df.iterrows():
                    progress_window.update_progress(index + 1, total_rows)
                    QApplication.processEvents()
                    try:
                        add_vacuum_pump(self.parent().conn, row['manufacturer'], row['model'], row['serial_number'], row['release_year'], row['equipment'])
                        success_count += 1
                    except ValueError:
                        continue
                self.parent().conn.commit()
                settings = load_settings(self.parent().settings_path)
                settings["last_vacuum_pumps_import_date"] = datetime.now().strftime("%Y-%m-%d")
                with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
                progress_window.close()
                QMessageBox.information(self, "Успех", f"Импортировано {success_count} записей вакуумных насосов из {file_path}")
                self.update_import_date_label()
            except pd.errors.EmptyDataError:
                progress_window.close()
                QMessageBox.critical(self, "Ошибка", "Файл Excel пустой!")
            except pd.errors.ParserError:
                progress_window.close()
                QMessageBox.critical(self, "Ошибка", "Ошибка парсинга файла Excel!")
            except Exception as e:
                progress_window.close()
                QMessageBox.critical(self, "Ошибка", f"Не удалось импортировать файл: {str(e)}")

    def closeEvent(self, event):
        settings = load_settings(self.parent().settings_path)
        settings["import_window"] = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)
        event.accept()