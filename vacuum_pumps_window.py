import json
import sqlite3
import pandas as pd
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QComboBox, QScrollArea, QMessageBox, QApplication, QDialog
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtCore import Qt
from settings import load_settings, save_settings
from models import add_vacuum_pump, update_vacuum_pump, delete_vacuum_pump
from utils import update_vacuum_pump_photo_display, add_photo, clean_filename_part

class ClickableLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.parent().close()
        super().mousePressEvent(event)

class FullScreenPhotoWindow(QDialog):
    def __init__(self, photo_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Просмотр фото")
        self.setWindowFlags(Qt.Window | Qt.WindowMaximizeButtonHint)
        self.showFullScreen()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        self.photo_label = ClickableLabel(self)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("background-color: black;")
        self.photo_path = photo_path
        if photo_path and os.path.exists(photo_path):
            pixmap = QPixmap(photo_path)
            if not pixmap.isNull():
                screen_size = QApplication.primaryScreen().availableGeometry().size()
                pixmap = pixmap.scaled(screen_size.width() - 20, screen_size.height() - 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.photo_label.setPixmap(pixmap)
        else:
            self.photo_label.setText("Фото отсутствует")
        self.photo_label.setMouseTracking(True)
        layout.addWidget(self.photo_label)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

class VacuumPumpsWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_vacuum_item_id = None
        self.current_photo_path = None
        self.setWindowTitle("Вакуумные насосы")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("vacuum_pumps_window", {"width": 1200, "height": 768, "x": None, "y": None})
        width = window_settings.get("width", 1200)
        height = window_settings.get("height", 768)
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
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QHBoxLayout(self.central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        left_frame = QWidget()
        left_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px;")
        left_layout = QVBoxLayout(left_frame)
        left_layout.setSpacing(10)
        input_frame = QWidget()
        input_frame.setStyleSheet("background-color: white; padding: 10px;")
        input_layout = QGridLayout(input_frame)
        self.entry_vacuum_manufacturer = QLineEdit(input_frame)
        self.entry_vacuum_manufacturer.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_vacuum_model = QLineEdit(input_frame)
        self.entry_vacuum_model.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_vacuum_serial_number = QLineEdit(input_frame)
        self.entry_vacuum_serial_number.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_vacuum_release_year = QLineEdit(input_frame)
        self.entry_vacuum_release_year.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_vacuum_equipment = QComboBox(input_frame)
        self.entry_vacuum_equipment.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("SELECT equipment_name, serial_number FROM repairs")
            equipment = cursor.fetchall()
        self.entry_vacuum_equipment.addItem("")
        for eq_name, serial_number in equipment:
            display_text = f"{eq_name} ({serial_number})" if serial_number else eq_name
            self.entry_vacuum_equipment.addItem(display_text, display_text)
        inputs = [
            ("Производитель:", self.entry_vacuum_manufacturer),
            ("Модель:", self.entry_vacuum_model),
            ("Серийный номер:", self.entry_vacuum_serial_number),
            ("Год выпуска:", self.entry_vacuum_release_year),
            ("Оборудование:", self.entry_vacuum_equipment)
        ]
        for i, (label_text, widget) in enumerate(inputs):
            label = QLabel(label_text, input_frame)
            label.setStyleSheet("font: 11px Arial; padding: 5px;")
            input_layout.addWidget(label, i, 0)
            input_layout.addWidget(widget, i, 1)
        left_layout.addWidget(input_frame)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 10px;")
        button_layout = QHBoxLayout(button_frame)
        add_button = QPushButton("Добавить запись", button_frame)
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        add_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_button.clicked.connect(self.add_vacuum_pump)
        self.update_button = QPushButton("Обновить запись", button_frame)
        self.update_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        self.update_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.update_button.clicked.connect(self.update_vacuum_pump)
        self.update_button.setEnabled(False)
        delete_button = QPushButton("Удалить запись", button_frame)
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_vacuum_pump)
        refresh_button = QPushButton("Обновить данные", button_frame)
        refresh_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        refresh_button.setIcon(QIcon.fromTheme("view-refresh", QIcon(":/icons/refresh.png")))
        refresh_button.clicked.connect(self.update_vacuum_pumps_table)
        button_layout.addWidget(add_button)
        button_layout.addWidget(self.update_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(refresh_button)
        left_layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_vacuum = []
        self.vacuum_pumps_headers = ["Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
        for i, header in enumerate(self.vacuum_pumps_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_vacuum_pumps_table(col, text))
            self.search_fields_vacuum.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_vacuum[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        left_layout.addWidget(search_frame)
        self.vacuum_pumps_table = QTableWidget(10, 6, self)
        self.vacuum_pumps_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.vacuum_pumps_table.setHorizontalHeaderLabels(["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"])
        self.vacuum_pumps_table.setColumnHidden(0, True)
        self.vacuum_pumps_table.setEditTriggers(QTableWidget.NoEditTriggers)
        settings = load_settings(self.parent().settings_path)
        for col, width in settings.get("tree_vacuum_pumps_columns", {
            "ID": 0, "Производитель": 150, "Модель": 150, "Серийный номер": 120, "Год выпуска": 100, "Оборудование": 150
        }).items():
            col_index = list(settings.get("tree_vacuum_pumps_columns", {}).keys()).index(col)
            if col_index > 0:
                self.vacuum_pumps_table.setColumnWidth(col_index, width)
        self.vacuum_pumps_table.cellClicked.connect(self.on_vacuum_pumps_table_click)
        self.vacuum_pumps_table.cellDoubleClicked.connect(self.on_vacuum_pumps_table_double_click)
        self.vacuum_pumps_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.vacuum_pumps_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area)
        layout.addWidget(left_frame)
        photo_frame = QWidget()
        photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px; padding: 10px;")
        photo_layout = QVBoxLayout(photo_frame)
        self.vacuum_photo_label = QLabel("Выберите запись для просмотра фото", photo_frame)
        self.vacuum_photo_label.setAlignment(Qt.AlignCenter)
        self.vacuum_photo_label.setStyleSheet("font: 12px Arial; color: #2196F3;")
        self.vacuum_photo_label.setMouseTracking(True)
        self.add_vacuum_photo_button = QPushButton("Добавить фото", photo_frame)
        self.add_vacuum_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.add_vacuum_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.add_vacuum_photo_button.clicked.connect(lambda: self.add_photo(self.current_vacuum_item_id))
        self.change_vacuum_photo_button = QPushButton("Изменить фото", photo_frame)
        self.change_vacuum_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        self.change_vacuum_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.change_vacuum_photo_button.clicked.connect(lambda: self.add_photo(self.current_vacuum_item_id))
        self.change_vacuum_photo_button.hide()
        photo_layout.addWidget(self.vacuum_photo_label)
        photo_layout.addWidget(self.add_vacuum_photo_button)
        photo_layout.addWidget(self.change_vacuum_photo_button)
        layout.addWidget(photo_frame)
        self.update_vacuum_pumps_table()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.vacuum_photo_label.underMouse():
            if self.current_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_photo_path, self)
                full_screen_window.exec_()
        super().mouseDoubleClickEvent(event)

    def update_vacuum_pumps_table(self):
        self.vacuum_pumps_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT id, manufacturer, model, serial_number, release_year, equipment FROM vacuum_pumps')
            rows = cursor.fetchall()
        self.vacuum_pumps_table.setColumnCount(6)
        self.vacuum_pumps_table.setRowCount(len(rows))
        for row, pump in enumerate(rows):
            id, manufacturer, model, serial_number, release_year, equipment = pump
            equipment_display = equipment if equipment else ""
            values = [id, manufacturer, model, serial_number, release_year, equipment_display]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value) if value else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.vacuum_pumps_table.setItem(row, col, item)
        self.vacuum_pumps_table.setHorizontalHeaderLabels(["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"])
        self.vacuum_pumps_table.setColumnHidden(0, True)
        settings = load_settings(self.parent().settings_path)
        for col, width in settings.get("tree_vacuum_pumps_columns", {
            "ID": 0, "Производитель": 150, "Модель": 150, "Серийный номер": 120, "Год выпуска": 100, "Оборудование": 150
        }).items():
            col_index = list(settings.get("tree_vacuum_pumps_columns", {}).keys()).index(col)
            if col_index > 0:
                self.vacuum_pumps_table.setColumnWidth(col_index, width)
        for i in range(self.vacuum_pumps_table.rowCount()):
            self.vacuum_pumps_table.setRowHidden(i, False)
        QApplication.processEvents()

    def on_vacuum_pumps_table_click(self, row, col):
        self.vacuum_pumps_table.clearSelection()
        self.vacuum_pumps_table.selectRow(row)
        item_id = self.vacuum_pumps_table.item(row, 0)
        if item_id:
            self.current_vacuum_item_id = item_id.text()
            self.current_photo_path = None
            self.vacuum_photo_label.setText("Выберите запись для просмотра фото")
            self.vacuum_photo_label.setPixmap(QPixmap())
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("SELECT manufacturer, model, serial_number, release_year, equipment FROM vacuum_pumps WHERE id = ?", (self.current_vacuum_item_id,))
                result = cursor.fetchone()
                if result:
                    manufacturer, model, serial_number, release_year, equipment = result
                    manufacturer = manufacturer.strip() if manufacturer else "None"
                    model = model.strip() if model else ""
                    serial_number = serial_number.strip() if serial_number else ""
                    release_year = str(release_year).strip() if release_year else ""
                    equipment = equipment.strip() if equipment else ""
                    self.entry_vacuum_manufacturer.setText(manufacturer or "")
                    self.entry_vacuum_model.setText(model or "")
                    self.entry_vacuum_serial_number.setText(serial_number or "")
                    self.entry_vacuum_release_year.setText(release_year or "")
                    for i in range(self.entry_vacuum_equipment.count()):
                        if self.entry_vacuum_equipment.itemText(i) == equipment:
                            self.entry_vacuum_equipment.setCurrentIndex(i)
                            break
                    else:
                        self.entry_vacuum_equipment.setCurrentIndex(0)
                    self.entry_vacuum_manufacturer.setEnabled(False)
                    self.entry_vacuum_model.setEnabled(False)
                    self.entry_vacuum_serial_number.setEnabled(False)
                    self.entry_vacuum_release_year.setEnabled(False)
                    self.entry_vacuum_equipment.setEnabled(False)
                    self.update_button.setEnabled(True)
                    manufacturer_clean = clean_filename_part(manufacturer)
                    model_clean = clean_filename_part(model)
                    serial_number_clean = clean_filename_part(serial_number)
                    base_name = f"{manufacturer_clean}_{model_clean}_{serial_number_clean}"
                    photo_found = False
                    for dir_path in [self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto")]:
                        for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                            filename = f"{base_name}{ext}"
                            file_path = os.path.join(dir_path, filename)
                            if os.path.exists(file_path):
                                self.current_photo_path = file_path
                                pixmap = QPixmap(file_path)
                                if not pixmap.isNull():
                                    pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                                    self.vacuum_photo_label.setPixmap(pixmap)
                                    self.vacuum_photo_label.update()
                                    photo_found = True
                                    break
                        if photo_found:
                            break
                    if not photo_found:
                        self.vacuum_photo_label.setText("Фото отсутствует")
                    from utils import update_vacuum_pump_photo_display
                    update_vacuum_pump_photo_display(self, self.current_vacuum_item_id, self.vacuum_photo_label, self.add_vacuum_photo_button, self.change_vacuum_photo_button, self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto"), cleaned_data={"manufacturer": manufacturer_clean, "model": model_clean, "serial_number": serial_number_clean})
        else:
            self.current_vacuum_item_id = None
            self.current_photo_path = None
            self.vacuum_photo_label.setText("Выберите запись для просмотра фото")
            self.add_vacuum_photo_button.show()
            self.change_vacuum_photo_button.hide()
            self.entry_vacuum_manufacturer.clear()
            self.entry_vacuum_model.clear()
            self.entry_vacuum_serial_number.clear()
            self.entry_vacuum_release_year.clear()
            self.entry_vacuum_equipment.setCurrentIndex(0)
            self.update_button.setEnabled(False)

    def on_vacuum_pumps_table_double_click(self, row, col):
        self.vacuum_pumps_table.clearSelection()
        self.vacuum_pumps_table.selectRow(row)
        item_id = self.vacuum_pumps_table.item(row, 0)
        if item_id:
            self.current_vacuum_item_id = item_id.text()
            self.current_photo_path = None
            self.vacuum_photo_label.setText("Выберите запись для просмотра фото")
            self.vacuum_photo_label.setPixmap(QPixmap())
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("SELECT manufacturer, model, serial_number, release_year, equipment FROM vacuum_pumps WHERE id = ?", (self.current_vacuum_item_id,))
                result = cursor.fetchone()
                if result:
                    manufacturer, model, serial_number, release_year, equipment = result
                    manufacturer = manufacturer.strip() if manufacturer else ""
                    model = model.strip() if model else ""
                    serial_number = serial_number.strip() if serial_number else ""
                    release_year = str(release_year).strip() if release_year else ""
                    equipment = equipment.strip() if equipment else ""
                    self.entry_vacuum_manufacturer.setText(manufacturer or "")
                    self.entry_vacuum_model.setText(model or "")
                    self.entry_vacuum_serial_number.setText(serial_number or "")
                    self.entry_vacuum_release_year.setText(release_year or "")
                    for i in range(self.entry_vacuum_equipment.count()):
                        if self.entry_vacuum_equipment.itemText(i) == equipment:
                            self.entry_vacuum_equipment.setCurrentIndex(i)
                            break
                    else:
                        self.entry_vacuum_equipment.setCurrentIndex(0)
                    self.entry_vacuum_manufacturer.setEnabled(True)
                    self.entry_vacuum_model.setEnabled(True)
                    self.entry_vacuum_serial_number.setEnabled(True)
                    self.entry_vacuum_release_year.setEnabled(True)
                    self.entry_vacuum_equipment.setEnabled(True)
                    self.update_button.setEnabled(True)
                    manufacturer_clean = clean_filename_part(manufacturer)
                    model_clean = clean_filename_part(model)
                    serial_number_clean = clean_filename_part(serial_number)
                    base_name = f"{manufacturer_clean}_{model_clean}_{serial_number_clean}"
                    photo_found = False
                    for dir_path in [self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto")]:
                        for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                            filename = f"{base_name}{ext}"
                            file_path = os.path.join(dir_path, filename)
                            if os.path.exists(file_path):
                                self.current_photo_path = file_path
                                pixmap = QPixmap(file_path)
                                if not pixmap.isNull():
                                    pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                                    self.vacuum_photo_label.setPixmap(pixmap)
                                    self.vacuum_photo_label.update()
                                    photo_found = True
                                    break
                        if photo_found:
                            break
                    if not photo_found:
                        self.vacuum_photo_label.setText("Фото отсутствует")
                    from utils import update_vacuum_pump_photo_display
                    update_vacuum_pump_photo_display(self, self.current_vacuum_item_id, self.vacuum_photo_label, self.add_vacuum_photo_button, self.change_vacuum_photo_button, self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto"), cleaned_data={"manufacturer": manufacturer_clean, "model": model_clean, "serial_number": serial_number_clean})
        else:
            self.current_vacuum_item_id = None
            self.current_photo_path = None
            self.vacuum_photo_label.setText("Выберите запись для просмотра фото")
            self.add_vacuum_photo_button.show()
            self.change_vacuum_photo_button.hide()
            self.entry_vacuum_manufacturer.clear()
            self.entry_vacuum_model.clear()
            self.entry_vacuum_serial_number.clear()
            self.entry_vacuum_release_year.clear()
            self.entry_vacuum_equipment.setCurrentIndex(0)
            self.update_button.setEnabled(False)

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            headers = ["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
            if logicalIndex < len(headers):
                settings["tree_vacuum_pumps_columns"] = settings.get("tree_vacuum_pumps_columns", {})
                settings["tree_vacuum_pumps_columns"][headers[logicalIndex]] = newSize
            with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def add_vacuum_pump(self):
        manufacturer = self.entry_vacuum_manufacturer.text()
        model = self.entry_vacuum_model.text()
        serial_number = self.entry_vacuum_serial_number.text()
        release_year = self.entry_vacuum_release_year.text()
        equipment = self.entry_vacuum_equipment.currentText() if self.entry_vacuum_equipment.currentText() else ""
        if not manufacturer or not release_year:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: Производитель, Год выпуска!")
            return
        try:
            add_vacuum_pump(self.parent().conn, manufacturer, model, serial_number, release_year, equipment)
            QMessageBox.information(self, "Успех", f"Добавлен вакуумный насос: {manufacturer} {model}")
            self.entry_vacuum_manufacturer.clear()
            self.entry_vacuum_model.clear()
            self.entry_vacuum_serial_number.clear()
            self.entry_vacuum_release_year.clear()
            self.entry_vacuum_equipment.setCurrentIndex(0)
            self.update_vacuum_pumps_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def update_vacuum_pump(self):
        selected_items = self.vacuum_pumps_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для обновления!")
            return
        item_id = self.vacuum_pumps_table.item(selected_items[0].row(), 0).text()
        manufacturer = self.entry_vacuum_manufacturer.text()
        model = self.entry_vacuum_model.text()
        serial_number = self.entry_vacuum_serial_number.text()
        release_year = self.entry_vacuum_release_year.text()
        equipment = self.entry_vacuum_equipment.currentText() if self.entry_vacuum_equipment.currentText() else ""
        if not manufacturer or not release_year:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: Производитель, Год выпуска!")
            return
        try:
            update_vacuum_pump(self.parent().conn, item_id, manufacturer, model, serial_number, release_year, equipment)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} обновлена")
            self.entry_vacuum_manufacturer.clear()
            self.entry_vacuum_model.clear()
            self.entry_vacuum_serial_number.clear()
            self.entry_vacuum_release_year.clear()
            self.entry_vacuum_equipment.setCurrentIndex(0)
            self.update_button.setEnabled(False)
            self.vacuum_pumps_table.clearSelection()
            self.update_vacuum_pumps_table()
            QApplication.processEvents()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {str(e)}")

    def delete_vacuum_pump(self):
        selected_items = self.vacuum_pumps_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для удаления!")
            return
        item_id = self.vacuum_pumps_table.item(selected_items[0].row(), 0).text()
        try:
            delete_vacuum_pump(self.parent().conn, item_id)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} удалена")
            self.update_vacuum_pumps_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def filter_vacuum_pumps_table(self, column, text):
        self.update_vacuum_pumps_table()
        if not text:
            return
        col_index = self.vacuum_pumps_headers.index(column)
        for row in range(self.vacuum_pumps_table.rowCount()):
            item = self.vacuum_pumps_table.item(row, col_index + 1)
            if item and text.lower() not in item.text().lower():
                self.vacuum_pumps_table.setRowHidden(row, True)
            else:
                self.vacuum_pumps_table.setRowHidden(row, False)

    def add_photo(self, item_id):
        if not item_id:
            QMessageBox.critical(self, "Ошибка", "Выберите запись в таблице для добавления фото!")
            return
        from utils import add_photo
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("SELECT manufacturer, model, serial_number FROM vacuum_pumps WHERE id = ?", (item_id,))
            result = cursor.fetchone()
            if result:
                manufacturer, model, serial_number = result
                manufacturer = manufacturer.strip() if manufacturer else "None"
                model = model.strip() if model else ""
                serial_number = serial_number.strip() if serial_number else ""
                manufacturer_clean = clean_filename_part(manufacturer)
                model_clean = clean_filename_part(model)
                serial_number_clean = clean_filename_part(serial_number)
                base_name = f"{manufacturer_clean}_{model_clean}_{serial_number_clean}"
                vac_labels_dir = os.path.join(self.parent().project_dir, "VacLabels")
                if not os.path.exists(vac_labels_dir):
                    os.makedirs(vac_labels_dir)
                add_photo(self, item_id, "vacuum_pumps", vac_labels_dir, base_name=base_name)
                update_vacuum_pump_photo_display(self, item_id, self.vacuum_photo_label, self.add_vacuum_photo_button, self.change_vacuum_photo_button, self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto"), cleaned_data={"manufacturer": manufacturer_clean, "model": model_clean, "serial_number": serial_number_clean})

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "vacuum_pumps_window", window_settings)
        event.accept()