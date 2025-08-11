import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QComboBox, QScrollArea, QMessageBox, QApplication, QDialog, QSizePolicy
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtCore import Qt
from datetime import datetime
from settings import load_settings, save_settings
from models import add_repair, delete_repair, get_or_create_location
from utils import update_photo_display, rename_photo, add_photo, clean_filename_part  # Імпорт clean_filename_part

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
                self.photo_label.setText("Ошибка загрузки фото")
        else:
            self.photo_label.setText("Фото отсутствует")
        self.photo_label.setMouseTracking(True)
        layout.addWidget(self.photo_label)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

class EquipmentWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_item_id = None
        self.current_photo_path = None
        self.setWindowTitle("Оборудование")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("equipment_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        input_frame = QWidget()
        input_frame.setStyleSheet("background-color: white; padding: 10px;")
        input_layout = QGridLayout(input_frame)
        self.entry_equipment = QLineEdit(input_frame)
        self.entry_equipment.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_manufacturer = QLineEdit(input_frame)
        self.entry_manufacturer.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_serial_number = QLineEdit(input_frame)
        self.entry_serial_number.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_release_year = QLineEdit(input_frame)
        self.entry_release_year.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.entry_apex = QLineEdit(input_frame)
        self.entry_apex.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.combo_location = QComboBox(input_frame)
        self.combo_location.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.update_location_combo()
        inputs = [
            ("Оборудование:", self.entry_equipment),
            ("Производитель:", self.entry_manufacturer),
            ("Серийный номер:", self.entry_serial_number),
            ("Год выпуска:", self.entry_release_year),
            ("APEX:", self.entry_apex),
            ("Местоположение:", self.combo_location)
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
        add_button.clicked.connect(self.add_repair)
        delete_button = QPushButton("Удалить запись", button_frame)
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_repair)
        update_button = QPushButton("Обновить запись", button_frame)
        update_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        update_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        update_button.clicked.connect(self.update_repair)
        refresh_button = QPushButton("Обновить данные", button_frame)
        refresh_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        refresh_button.setIcon(QIcon.fromTheme("view-refresh", QIcon(":/icons/refresh.png")))
        refresh_button.clicked.connect(self.update_main_table)
        button_layout.addWidget(add_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(update_button)
        button_layout.addWidget(refresh_button)
        left_layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_main = []
        self.main_table_headers = ["Оборудование", "Производитель", "Серийный номер", "Год выпуска", "APEX", "Местоположение"]
        for i, header in enumerate(self.main_table_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_main_table(col, text))
            self.search_fields_main.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_main[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        left_layout.addWidget(search_frame)
        self.main_table = QTableWidget(10, 7, self)
        self.main_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.main_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "APEX", "Местоположение"])
        self.main_table.setColumnHidden(0, True)
        self.main_table.setEditTriggers(QTableWidget.NoEditTriggers)
        settings = load_settings(self.parent().settings_path)
        for col, width in settings["tree_main_columns"].items():
            col_index = list(settings["tree_main_columns"].keys()).index(col)
            if col_index > 0:
                self.main_table.setColumnWidth(col_index, width)
        self.main_table.cellClicked.connect(self.on_main_table_click)
        self.main_table.cellDoubleClicked.connect(self.on_main_table_double_click)
        self.main_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.main_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area)
        layout.addWidget(left_frame)
        photo_frame = QWidget()
        photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px; padding: 10px;")
        photo_frame.setFixedWidth(250)
        photo_layout = QVBoxLayout(photo_frame)
        photo_layout.setContentsMargins(5, 5, 5, 5)
        photo_layout.setSpacing(10)
        photo_layout.setAlignment(Qt.AlignCenter)
        photo_layout.addStretch()
        self.photo_label = QLabel("Выберите запись для просмотра фото", photo_frame)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("font: 12px Arial; color: #2196F3; background-color: white; border: 1px solid #ddd; padding: 5px;")
        self.photo_label.setMaximumSize(200, 200)
        self.photo_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.photo_label.setMouseTracking(True)
        photo_layout.addWidget(self.photo_label)
        self.add_photo_button = QPushButton("Добавить фото", photo_frame)
        self.add_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.add_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.add_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id))
        self.change_photo_button = QPushButton("Изменить фото", photo_frame)
        self.change_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        self.change_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.change_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id))
        self.change_photo_button.hide()
        photo_layout.addWidget(self.add_photo_button)
        photo_layout.addWidget(self.change_photo_button)
        photo_layout.addStretch()
        layout.addWidget(photo_frame)
        self.update_main_table()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.photo_label.underMouse():
            if self.current_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_photo_path, self)
                full_screen_window.exec_()
            else:
                QMessageBox.warning(self, "Предупреждение", "Фото для выбранной записи не найдено!")
        super().mouseDoubleClickEvent(event)

    def update_location_combo(self):
        self.combo_location.clear()
        self.combo_location.addItem("", None)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT name FROM locations')
            locations = cursor.fetchall()
        for location in locations:
            self.combo_location.addItem(location[0], location[0])

    def update_main_table(self):
        self.main_table.setRowCount(0)
        search_texts = [edit.text() for edit in self.search_fields_main]
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute('''
                SELECT repairs.id, repairs.equipment_name, repairs.manufacturer, repairs.serial_number, 
                       repairs.release_year, repairs.apex, locations.name
                FROM repairs
                LEFT JOIN locations ON repairs.location_id = locations.id
            ''')
            rows = cursor.fetchall()
        self.main_table.setColumnCount(7)
        self.main_table.setRowCount(len(rows))
        for row, repair in enumerate(rows):
            for col, value in enumerate(repair):
                item = QTableWidgetItem(str(value) if value else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.main_table.setItem(row, col, item)
        self.main_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "APEX", "Местоположение"])
        self.main_table.setColumnHidden(0, True)
        settings = load_settings(self.parent().settings_path)
        for col, width in settings["tree_main_columns"].items():
            col_index = list(settings["tree_main_columns"].keys()).index(col)
            if col_index > 0:
                self.main_table.setColumnWidth(col_index, width)
        for i in range(self.main_table.rowCount()):
            self.main_table.setRowHidden(i, False)
        for i, text in enumerate(search_texts):
            if text:
                self.search_fields_main[i].setText(text)
                self.filter_main_table(self.main_table_headers[i], text)

    def on_main_table_click(self, row, col):
        self.main_table.clearSelection()
        self.main_table.selectRow(row)
        item_id = self.main_table.item(row, 0)
        if item_id:
            self.current_item_id = item_id.text()
            self.current_photo_path = None
            try:
                equipment = self.main_table.item(row, 1).text() if self.main_table.item(row, 1) else ""
                manufacturer = self.main_table.item(row, 2).text() if self.main_table.item(row, 2) else ""
                serial_number = self.main_table.item(row, 3).text() if self.main_table.item(row, 3) else ""
                apex = self.main_table.item(row, 5).text() if self.main_table.item(row, 5) else ""
                # Очищаємо дані перед формуванням base_name
                equipment_clean = clean_filename_part(equipment)
                manufacturer_clean = clean_filename_part(manufacturer)
                serial_number_clean = clean_filename_part(serial_number)
                apex_clean = clean_filename_part(apex)
                base_name = f"{equipment_clean}_{manufacturer_clean}_{serial_number_clean}_{apex_clean}"
                print(f"Debug - equipment: '{equipment}', manufacturer: '{manufacturer}', serial_number: '{serial_number}', apex: '{apex}', base_name: '{base_name}'")
                self.current_photo_path = update_photo_display(self, self.current_item_id, self.photo_label, self.add_photo_button, self.change_photo_button,
                                                             self.parent().labels_dir, self.parent().equipment_labels_dir,
                                                             os.path.join(self.parent().project_dir, "RepairFoto"), self.parent().vac_labels_dir,
                                                             cleaned_data={"equipment_name": equipment_clean, "manufacturer": manufacturer_clean, "serial_number": serial_number_clean, "apex": apex_clean})
                self.entry_equipment.setText(equipment)
                self.entry_manufacturer.setText(manufacturer)
                self.entry_serial_number.setText(serial_number)
                self.entry_release_year.setText(self.main_table.item(row, 4).text() if self.main_table.item(row, 4) else "")
                self.entry_apex.setText(apex)
                self.combo_location.setCurrentText(self.main_table.item(row, 6).text() if self.main_table.item(row, 6) else "")
                self.entry_equipment.setEnabled(False)
                self.entry_manufacturer.setEnabled(False)
                self.entry_serial_number.setEnabled(False)
                self.entry_release_year.setEnabled(False)
                self.entry_apex.setEnabled(False)
                self.combo_location.setEnabled(False)
            except Exception as e:
                self.photo_label.setText("Ошибка загрузки фото")
                self.current_photo_path = None
                print(f"on_main_table_click: error - {str(e)}")
        else:
            self.current_item_id = None
            self.current_photo_path = None
            self.photo_label.setText("Выберите запись для просмотра фото")
            self.add_photo_button.show()
            self.change_photo_button.hide()

    def on_main_table_double_click(self, row, col):
        self.main_table.clearSelection()
        self.main_table.selectRow(row)
        item_id = self.main_table.item(row, 0)
        if item_id:
            self.current_item_id = item_id.text()
            self.current_photo_path = None
            try:
                equipment = self.main_table.item(row, 1).text() if self.main_table.item(row, 1) else ""
                manufacturer = self.main_table.item(row, 2).text() if self.main_table.item(row, 2) else ""
                serial_number = self.main_table.item(row, 3).text() if self.main_table.item(row, 3) else ""
                apex = self.main_table.item(row, 5).text() if self.main_table.item(row, 5) else ""
                # Очищаємо дані перед формуванням base_name
                equipment_clean = clean_filename_part(equipment)
                manufacturer_clean = clean_filename_part(manufacturer)
                serial_number_clean = clean_filename_part(serial_number)
                apex_clean = clean_filename_part(apex)
                base_name = f"{equipment_clean}_{manufacturer_clean}_{serial_number_clean}_{apex_clean}"
                print(f"Debug - equipment: '{equipment}', manufacturer: '{manufacturer}', serial_number: '{serial_number}', apex: '{apex}', base_name: '{base_name}'")
                self.current_photo_path = update_photo_display(self, self.current_item_id, self.photo_label, self.add_photo_button, self.change_photo_button,
                                                             self.parent().labels_dir, self.parent().equipment_labels_dir,
                                                             os.path.join(self.parent().project_dir, "RepairFoto"), self.parent().vac_labels_dir,
                                                             cleaned_data={"equipment_name": equipment_clean, "manufacturer": manufacturer_clean, "serial_number": serial_number_clean, "apex": apex_clean})
                self.entry_equipment.setText(equipment)
                self.entry_manufacturer.setText(manufacturer)
                self.entry_serial_number.setText(serial_number)
                self.entry_release_year.setText(self.main_table.item(row, 4).text() if self.main_table.item(row, 4) else "")
                self.entry_apex.setText(apex)
                self.combo_location.setCurrentText(self.main_table.item(row, 6).text() if self.main_table.item(row, 6) else "")
                self.entry_equipment.setEnabled(True)
                self.entry_manufacturer.setEnabled(True)
                self.entry_serial_number.setEnabled(True)
                self.entry_release_year.setEnabled(True)
                self.entry_apex.setEnabled(True)
                self.combo_location.setEnabled(True)
            except Exception as e:
                self.photo_label.setText("Ошибка загрузки фото")
                self.current_photo_path = None
                print(f"on_main_table_double_click: error - {str(e)}")
        else:
            self.current_item_id = None
            self.current_photo_path = None
            self.photo_label.setText("Выберите запись для просмотра фото")
            self.add_photo_button.show()
            self.change_photo_button.hide()

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            headers = ["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "APEX", "Местоположение"]
            if logicalIndex < len(headers):
                settings["tree_main_columns"][headers[logicalIndex]] = newSize
            with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def add_repair(self):
        equipment = self.entry_equipment.text()
        manufacturer = self.entry_manufacturer.text()
        serial_number = self.entry_serial_number.text()
        release_year = self.entry_release_year.text()
        apex = self.entry_apex.text()
        location_name = self.combo_location.currentText()
        if not equipment or not release_year:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: Оборудование, Год выпуска!")
            return
        try:
            datetime.strptime(release_year, '%Y')
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "Год выпуска должен быть в формате ГГГГ (например, 2025)!")
            return
        location_id = get_or_create_location(self.parent().conn, location_name) if location_name else None
        try:
            add_repair(self.parent().conn, equipment, manufacturer, serial_number, release_year, apex, location_id)
            QMessageBox.information(self, "Успех", f"Добавлена запись: {equipment}")
            self.entry_equipment.clear()
            self.entry_manufacturer.clear()
            self.entry_serial_number.clear()
            self.entry_release_year.clear()
            self.entry_apex.clear()
            self.combo_location.setCurrentIndex(0)
            self.update_main_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def update_repair(self):
        selected_items = self.main_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для обновления!")
            return
        item_id = self.main_table.item(selected_items[0].row(), 0).text()
        equipment = self.entry_equipment.text()
        manufacturer = self.entry_manufacturer.text()
        serial_number = self.entry_serial_number.text()
        release_year = self.entry_release_year.text()
        apex = self.entry_apex.text()
        location_name = self.combo_location.currentText()
        if not equipment or not release_year:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: Оборудование, Год выпуска!")
            return
        try:
            datetime.strptime(release_year, '%Y')
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "Год выпуска должен быть в формате ГГГГ (например, 2025)!")
            return
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("SELECT apex, equipment_name, serial_number FROM repairs WHERE id = ?", (item_id,))
                result = cursor.fetchone()
                if not result:
                    QMessageBox.critical(self, "Ошибка", "Запись не найдена!")
                    return
                old_apex, old_equipment_name, old_serial_number = result
                location_id = get_or_create_location(self.parent().conn, location_name) if location_name else None
                cursor.execute('''
                    UPDATE repairs
                    SET equipment_name = ?, manufacturer = ?, serial_number = ?, release_year = ?, apex = ?, location_id = ?
                    WHERE id = ?
                ''', (equipment, manufacturer, serial_number, release_year, apex, location_id, item_id))
                if cursor.rowcount == 0:
                    raise ValueError("Запись не найдена!")
                if old_apex != apex or old_equipment_name != equipment or old_serial_number != serial_number:
                    rename_photo(self, item_id, old_apex, apex, self.parent().labels_dir)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} обновлена")
            self.entry_equipment.clear()
            self.entry_manufacturer.clear()
            self.entry_serial_number.clear()
            self.entry_release_year.clear()
            self.entry_apex.clear()
            self.combo_location.setCurrentIndex(0)
            self.update_main_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {str(e)}")

    def delete_repair(self):
        selected_items = self.main_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для удаления!")
            return
        item_id = self.main_table.item(selected_items[0].row(), 0).text()
        try:
            delete_repair(self.parent().conn, item_id)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} удалена")
            self.update_main_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def filter_main_table(self, column, text):
        if not text:
            for row in range(self.main_table.rowCount()):
                self.main_table.setRowHidden(row, False)
            return
        col_index = self.main_table_headers.index(column)
        for row in range(self.main_table.rowCount()):
            item = self.main_table.item(row, col_index + 1)
            if item and text.lower() not in item.text().lower():
                self.main_table.setRowHidden(row, True)
            else:
                self.main_table.setRowHidden(row, False)

    def add_photo(self, item_id):
        if not item_id:
            QMessageBox.critical(self, "Ошибка", "Выберите запись в таблице для добавления фото!")
            return
        from utils import add_photo
        # Використовуємо labels_dir як основну директорію для збереження фото
        labels_dir = self.parent().labels_dir
        print(f"Attempting to save photo to: {labels_dir}")
        if not os.path.exists(labels_dir):
            os.makedirs(labels_dir)
            print(f"Created directory: {labels_dir}")
        new_photo_path = add_photo(self, item_id, "repairs", self.parent().labels_dir, self.parent().equipment_labels_dir,
                                  os.path.join(self.parent().project_dir, "RepairFoto"), self.parent().vac_labels_dir,
                                  labels_dir)  # labels_dir як остання директорія для збереження
        if new_photo_path:
            self.current_photo_path = new_photo_path
            update_photo_display(self, item_id, self.photo_label, self.add_photo_button, self.change_photo_button,
                                self.parent().labels_dir, self.parent().equipment_labels_dir,
                                os.path.join(self.parent().project_dir, "RepairFoto"), self.parent().vac_labels_dir,
                                cleaned_data={"equipment_name": clean_filename_part(self.entry_equipment.text() or ""),
                                              "manufacturer": clean_filename_part(self.entry_manufacturer.text() or ""),
                                              "serial_number": clean_filename_part(self.entry_serial_number.text() or ""),
                                              "apex": clean_filename_part(self.entry_apex.text() or "")})

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "equipment_window", window_settings)
        event.accept()