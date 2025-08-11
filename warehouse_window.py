import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QComboBox, QScrollArea, QMessageBox, QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from settings import load_settings, save_settings
from models import add_warehouse_item, update_warehouse_item, delete_warehouse_item
from utils import update_warehouse_photo_display, rename_photo, add_photo

class WarehouseWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Склад")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("warehouse_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        self.warehouse_entry_apex = QLineEdit(input_frame)
        self.warehouse_entry_apex.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_part_number = QLineEdit(input_frame)
        self.warehouse_entry_part_number.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_name = QLineEdit(input_frame)
        self.warehouse_entry_name.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_description = QLineEdit(input_frame)
        self.warehouse_entry_description.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_quantity = QLineEdit(input_frame)
        self.warehouse_entry_quantity.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_unit = QComboBox(input_frame)
        self.warehouse_entry_unit.addItems(["шт", "кг", "л", "м"])
        self.warehouse_entry_unit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_required_stock = QLineEdit(input_frame)
        self.warehouse_entry_required_stock.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_supplier = QLineEdit(input_frame)
        self.warehouse_entry_supplier.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_manufacturer = QLineEdit(input_frame)
        self.warehouse_entry_manufacturer.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        self.warehouse_entry_equipment = QLineEdit(input_frame)  # Змінено на QLineEdit замість QComboBox
        self.warehouse_entry_equipment.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        inputs = [
            ("APEX:", self.warehouse_entry_apex),
            ("Партийный номер:", self.warehouse_entry_part_number),
            ("Название:", self.warehouse_entry_name),
            ("Описание:", self.warehouse_entry_description),
            ("Количество:", self.warehouse_entry_quantity),
            ("Единица измерения:", self.warehouse_entry_unit),
            ("Необходимый остаток:", self.warehouse_entry_required_stock),
            ("Поставщик:", self.warehouse_entry_supplier),
            ("Производитель:", self.warehouse_entry_manufacturer),
            ("Привязка к оборудованию:", self.warehouse_entry_equipment)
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
        add_button.clicked.connect(self.add_warehouse_item)
        delete_button = QPushButton("Удалить запись", button_frame)
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_warehouse_item)
        update_button = QPushButton("Обновить запись", button_frame)
        update_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        update_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        update_button.clicked.connect(self.update_warehouse_record)
        refresh_button = QPushButton("Обновить данные", button_frame)
        refresh_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        refresh_button.setIcon(QIcon.fromTheme("view-refresh", QIcon(":/icons/refresh.png")))
        refresh_button.clicked.connect(self.update_warehouse_table)
        button_layout.addWidget(add_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(update_button)
        button_layout.addWidget(refresh_button)
        left_layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_warehouse = []
        self.warehouse_headers = ["APEX", "Партийный номер", "Название", "Описание", "Количество", "Единица измерения", "Необходимый остаток", "Поставщик", "Производитель", "Привязка к оборудованию"]
        for i, header in enumerate(self.warehouse_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_warehouse_table(col, text))
            self.search_fields_warehouse.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_warehouse[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        left_layout.addWidget(search_frame)
        self.warehouse_table = QTableWidget(10, 11, self)
        self.warehouse_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.warehouse_table.setHorizontalHeaderLabels(["ID", "APEX", "Партийный номер", "Название", "Описание", "Количество", "Единица измерения", "Необходимый остаток", "Поставщик", "Производитель", "Привязка к оборудованию"])
        self.warehouse_table.setColumnHidden(0, True)
        self.warehouse_table.setEditTriggers(QTableWidget.NoEditTriggers)
        settings = load_settings(self.parent().settings_path)
        for col, width in settings["tree_warehouse_columns"].items():
            col_index = list(settings["tree_warehouse_columns"].keys()).index(col)
            if col_index > 0 and col_index < 11:
                self.warehouse_table.setColumnWidth(col_index, width)
        self.warehouse_table.cellClicked.connect(self.on_warehouse_table_click)
        self.warehouse_table.cellDoubleClicked.connect(self.on_warehouse_table_double_click)
        self.warehouse_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.warehouse_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area)
        layout.addWidget(left_frame)
        photo_frame = QWidget()
        photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px; padding: 10px;")
        photo_layout = QVBoxLayout(photo_frame)
        self.warehouse_photo_label = QLabel("Выберите запись для просмотра фото", photo_frame)
        self.warehouse_photo_label.setAlignment(Qt.AlignCenter)
        self.warehouse_photo_label.setStyleSheet("font: 12px Arial; color: #2196F3;")
        self.add_warehouse_photo_button = QPushButton("Добавить фото", photo_frame)
        self.add_warehouse_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.add_warehouse_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.add_warehouse_photo_button.clicked.connect(lambda: self.add_photo(self.current_warehouse_item_id))
        self.change_warehouse_photo_button = QPushButton("Изменить фото", photo_frame)
        self.change_warehouse_photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        self.change_warehouse_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.change_warehouse_photo_button.clicked.connect(lambda: self.add_photo(self.current_warehouse_item_id))
        self.change_warehouse_photo_button.hide()
        photo_layout.addWidget(self.warehouse_photo_label)
        photo_layout.addWidget(self.add_warehouse_photo_button)
        photo_layout.addWidget(self.change_warehouse_photo_button)
        layout.addWidget(photo_frame)
        self.update_warehouse_table()

    def update_warehouse_table(self):
        self.warehouse_table.setRowCount(0)
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT id, apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment FROM warehouse')
                rows = cursor.fetchall()
            self.warehouse_table.setColumnCount(11)
            self.warehouse_table.setRowCount(len(rows))
            for row, item in enumerate(rows):
                for col, value in enumerate(item):
                    table_item = QTableWidgetItem(str(value) if value else "")
                    table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                    self.warehouse_table.setItem(row, col, table_item)
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

    def add_warehouse_item(self):
        apex = self.warehouse_entry_apex.text()
        part_number = self.warehouse_entry_part_number.text()
        name = self.warehouse_entry_name.text()
        description = self.warehouse_entry_description.text()
        quantity = self.warehouse_entry_quantity.text()
        unit = self.warehouse_entry_unit.currentText()
        required_stock = self.warehouse_entry_required_stock.text()
        supplier = self.warehouse_entry_supplier.text()
        manufacturer = self.warehouse_entry_manufacturer.text()
        equipment = self.warehouse_entry_equipment.text()  # Змінено на .text() замість .currentText()
        if not apex or not name or not quantity or not required_stock:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: APEX, Название, Количество, Необходимый остаток!")
            return
        try:
            float(apex)
            quantity = float(quantity)
            required_stock = float(required_stock)
            if quantity < 0 or required_stock < 0:
                raise ValueError("Количество и Необходимый остаток не могут быть отрицательными!")
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "APEX, Количество и Необходимый остаток должны быть числовыми и неотрицательными!")
            return
        try:
            add_warehouse_item(self.parent().conn, apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment)
            self.warehouse_entry_apex.clear()
            self.warehouse_entry_part_number.clear()
            self.warehouse_entry_name.clear()
            self.warehouse_entry_description.clear()
            self.warehouse_entry_quantity.clear()
            self.warehouse_entry_unit.setCurrentIndex(0)
            self.warehouse_entry_required_stock.clear()
            self.warehouse_entry_supplier.clear()
            self.warehouse_entry_manufacturer.clear()
            self.warehouse_entry_equipment.clear()
            self.update_warehouse_table()
            QMessageBox.information(self, "Успех", f"Добавлена запись: {name}")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить запись: {str(e)}")
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"База данных заблокирована: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def update_warehouse_record(self):
        selected_items = self.warehouse_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для обновления!")
            return
        item_id = self.warehouse_table.item(selected_items[0].row(), 0).text()
        apex = self.warehouse_entry_apex.text()
        part_number = self.warehouse_entry_part_number.text()
        name = self.warehouse_entry_name.text()
        description = self.warehouse_entry_description.text()
        quantity = self.warehouse_entry_quantity.text()
        unit = self.warehouse_entry_unit.currentText()
        required_stock = self.warehouse_entry_required_stock.text()
        supplier = self.warehouse_entry_supplier.text()
        manufacturer = self.warehouse_entry_manufacturer.text()
        equipment = self.warehouse_entry_equipment.text()  # Змінено на .text() замість .currentText()
        if not apex or not name or not quantity or not required_stock:
            QMessageBox.critical(self, "Ошибка", "Заполните обязательные поля: APEX, Название, Количество, Необходимый остаток!")
            return
        try:
            float(apex)
            quantity = float(quantity)
            required_stock = float(required_stock)
            if quantity < 0 or required_stock < 0:
                raise ValueError("Количество и Необходимый остаток не могут быть отрицательными!")
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "APEX, Количество и Необходимый остаток должны быть числовыми и неотрицательными!")
            return
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("SELECT apex FROM warehouse WHERE id = ?", (item_id,))
                result = cursor.fetchone()
                if not result:
                    raise ValueError("Запись не найдена!")
                old_apex = result[0]
                update_warehouse_item(self.parent().conn, item_id, apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment)
                if old_apex != apex:
                    rename_photo(self, item_id, old_apex, apex, os.path.join(self.parent().project_dir, "WarehouseLabels"))
            self.warehouse_entry_apex.clear()
            self.warehouse_entry_part_number.clear()
            self.warehouse_entry_name.clear()
            self.warehouse_entry_description.clear()
            self.warehouse_entry_quantity.clear()
            self.warehouse_entry_unit.setCurrentIndex(0)
            self.warehouse_entry_required_stock.clear()
            self.warehouse_entry_supplier.clear()
            self.warehouse_entry_manufacturer.clear()
            self.warehouse_entry_equipment.clear()
            self.update_warehouse_table()
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} обновлена")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {str(e)}")
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"База данных заблокирована: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def delete_warehouse_item(self):
        selected_items = self.warehouse_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для удаления!")
            return
        item_id = self.warehouse_table.item(selected_items[0].row(), 0).text()
        try:
            delete_warehouse_item(self.parent().conn, item_id)
            self.update_warehouse_table()
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} удалена")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {str(e)}")
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"База данных заблокирована: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def on_warehouse_table_click(self, row, col):
        self.warehouse_table.clearSelection()
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.current_warehouse_item_id = item_id.text()
            update_warehouse_photo_display(self, self.current_warehouse_item_id, self.warehouse_photo_label, self.add_warehouse_photo_button, self.change_warehouse_photo_button, os.path.join(self.parent().project_dir, "WarehouseLabels"))
            self.warehouse_entry_apex.setText(self.warehouse_table.item(row, 1).text() if self.warehouse_table.item(row, 1) else "")
            self.warehouse_entry_part_number.setText(self.warehouse_table.item(row, 2).text() if self.warehouse_table.item(row, 2) else "")
            self.warehouse_entry_name.setText(self.warehouse_table.item(row, 3).text() if self.warehouse_table.item(row, 3) else "")
            self.warehouse_entry_description.setText(self.warehouse_table.item(row, 4).text() if self.warehouse_table.item(row, 4) else "")
            self.warehouse_entry_quantity.setText(self.warehouse_table.item(row, 5).text() if self.warehouse_table.item(row, 5) else "")
            self.warehouse_entry_unit.setCurrentText(self.warehouse_table.item(row, 6).text() if self.warehouse_table.item(row, 6) else "")
            self.warehouse_entry_required_stock.setText(self.warehouse_table.item(row, 7).text() if self.warehouse_table.item(row, 7) else "")
            self.warehouse_entry_supplier.setText(self.warehouse_table.item(row, 8).text() if self.warehouse_table.item(row, 8) else "")
            self.warehouse_entry_manufacturer.setText(self.warehouse_table.item(row, 9).text() if self.warehouse_table.item(row, 9) else "")
            self.warehouse_entry_equipment.setText(self.warehouse_table.item(row, 10).text() if self.warehouse_table.item(row, 10) else "")  # Змінено на .text()
            self.warehouse_entry_apex.setEnabled(False)
            self.warehouse_entry_part_number.setEnabled(False)
            self.warehouse_entry_name.setEnabled(False)
            self.warehouse_entry_description.setEnabled(False)
            self.warehouse_entry_quantity.setEnabled(False)
            self.warehouse_entry_unit.setEnabled(False)
            self.warehouse_entry_required_stock.setEnabled(False)
            self.warehouse_entry_supplier.setEnabled(False)
            self.warehouse_entry_manufacturer.setEnabled(False)
            self.warehouse_entry_equipment.setEnabled(False)
        else:
            self.current_warehouse_item_id = None
            self.warehouse_photo_label.setText("Выберите запись для просмотра фото")
            self.add_warehouse_photo_button.show()
            self.change_warehouse_photo_button.hide()

    def on_warehouse_table_double_click(self, row, col):
        self.warehouse_table.clearSelection()
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.current_warehouse_item_id = item_id.text()
            update_warehouse_photo_display(self, self.current_warehouse_item_id, self.warehouse_photo_label, self.add_warehouse_photo_button, self.change_warehouse_photo_button, os.path.join(self.parent().project_dir, "WarehouseLabels"))
            self.warehouse_entry_apex.setText(self.warehouse_table.item(row, 1).text() if self.warehouse_table.item(row, 1) else "")
            self.warehouse_entry_part_number.setText(self.warehouse_table.item(row, 2).text() if self.warehouse_table.item(row, 2) else "")
            self.warehouse_entry_name.setText(self.warehouse_table.item(row, 3).text() if self.warehouse_table.item(row, 3) else "")
            self.warehouse_entry_description.setText(self.warehouse_table.item(row, 4).text() if self.warehouse_table.item(row, 4) else "")
            self.warehouse_entry_quantity.setText(self.warehouse_table.item(row, 5).text() if self.warehouse_table.item(row, 5) else "")
            self.warehouse_entry_unit.setCurrentText(self.warehouse_table.item(row, 6).text() if self.warehouse_table.item(row, 6) else "")
            self.warehouse_entry_required_stock.setText(self.warehouse_table.item(row, 7).text() if self.warehouse_table.item(row, 7) else "")
            self.warehouse_entry_supplier.setText(self.warehouse_table.item(row, 8).text() if self.warehouse_table.item(row, 8) else "")
            self.warehouse_entry_manufacturer.setText(self.warehouse_table.item(row, 9).text() if self.warehouse_table.item(row, 9) else "")
            self.warehouse_entry_equipment.setText(self.warehouse_table.item(row, 10).text() if self.warehouse_table.item(row, 10) else "")  # Змінено на .text()
            self.warehouse_entry_apex.setEnabled(True)
            self.warehouse_entry_part_number.setEnabled(True)
            self.warehouse_entry_name.setEnabled(True)
            self.warehouse_entry_description.setEnabled(True)
            self.warehouse_entry_quantity.setEnabled(True)
            self.warehouse_entry_unit.setEnabled(True)
            self.warehouse_entry_required_stock.setEnabled(True)
            self.warehouse_entry_supplier.setEnabled(True)
            self.warehouse_entry_manufacturer.setEnabled(True)
            self.warehouse_entry_equipment.setEnabled(True)
        else:
            self.current_warehouse_item_id = None
            self.warehouse_photo_label.setText("Выберите запись для просмотра фото")
            self.add_warehouse_photo_button.show()
            self.change_warehouse_photo_button.hide()

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            headers = ["ID", "APEX", "Партийный номер", "Название", "Описание", "Количество", "Единица измерения", "Необходимый остаток", "Поставщик", "Производитель", "Привязка к оборудованию"]
            if logicalIndex < len(headers):
                settings["tree_warehouse_columns"][headers[logicalIndex]] = newSize
            with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def filter_warehouse_table(self, column, text):
        self.update_warehouse_table()
        if not text:
            return
        col_index = self.warehouse_headers.index(column)
        for row in range(self.warehouse_table.rowCount()):
            item = self.warehouse_table.item(row, col_index + 1)
            if item and text.lower() not in item.text().lower():
                self.warehouse_table.setRowHidden(row, True)
            else:
                self.warehouse_table.setRowHidden(row, False)

    def add_photo(self, item_id):
        if not item_id:
            QMessageBox.critical(self, "Ошибка", "Выберите запись в таблице для добавления фото!")
            return
        # Діагностика: виводимо директорію для перевірки
        photo_dir = os.path.join(self.parent().project_dir, "WarehouseLabels")
        print(f"Attempting to add photo to: {photo_dir}")
        add_photo(self, item_id, "warehouse", self.parent().labels_dir, self.parent().vac_labels_dir, photo_dir)
        # Оновлюємо відображення після додавання фото
        update_warehouse_photo_display(self, item_id, self.warehouse_photo_label, self.add_warehouse_photo_button, self.change_warehouse_photo_button, photo_dir)

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "warehouse_window", window_settings)
        event.accept()