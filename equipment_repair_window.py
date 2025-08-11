import json
import sqlite3
import os
from datetime import datetime, timedelta
import math
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QTableWidget, QTableWidgetItem, QLineEdit, QLabel, QScrollArea, QApplication, QPushButton, QDialog, QComboBox, QDateEdit, QMessageBox, QFormLayout, QHeaderView
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QPixmap, QIcon
from settings import load_settings, save_settings
from models import get_equipment_maintenance, add_equipment_maintenance, update_equipment_maintenance, delete_equipment_maintenance, add_equipment_maintenance_material, get_equipment_maintenance_materials, delete_equipment_maintenance_material, copy_maintenance_materials_to_history
from utils import update_photo_display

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
            pixmap = QPixmap(self.photo_path)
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

class YearSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выбор года")
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.setFixedSize(250, 150)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        label = QLabel("Выберите год для графика:")
        label.setStyleSheet("font: 12px Arial; color: #333;")
        layout.addWidget(label)
        self.year_combo = QComboBox(self)
        self.year_combo.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px;")
        years = [str(year) for year in range(2020, 2060)]
        self.year_combo.addItems(years)
        self.year_combo.setCurrentText("2025")
        layout.addWidget(self.year_combo)
        button_layout = QHBoxLayout()
        ok_button = QPushButton("ОК")
        ok_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 80px;")
        ok_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 80px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        layout.addStretch()
    def get_selected_year(self):
        return int(self.year_combo.currentText())

class AddMaterialDialog(QDialog):
    def __init__(self, parent=None, conn=None, maintenance_id=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить материал")
        self.conn = conn
        self.maintenance_id = maintenance_id
        self.setFixedSize(600, 400)
        layout = QVBoxLayout(self)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields = []
        self.warehouse_headers = ["APEX", "Название", "Описание"]
        for i, header in enumerate(self.warehouse_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_warehouse_table(col, text))
            self.search_fields.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        layout.addWidget(search_frame)
        self.warehouse_table = QTableWidget(0, 4)
        self.warehouse_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.warehouse_table.setHorizontalHeaderLabels(["ID", "APEX", "Название", "Описание"])
        self.warehouse_table.setColumnHidden(0, True)
        self.warehouse_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.warehouse_table.setSelectionMode(QTableWidget.SingleSelection)
        self.warehouse_table.setSelectionBehavior(QTableWidget.SelectRows)
        header = self.warehouse_table.horizontalHeader()
        header.setSectionResizeMode(1, header.Stretch)
        header.setSectionResizeMode(2, header.Stretch)
        header.setSectionResizeMode(3, header.Stretch)
        self.warehouse_table.cellClicked.connect(self.on_warehouse_table_click)
        self.warehouse_table.cellDoubleClicked.connect(self.on_warehouse_table_double_click)
        scroll_area = QScrollArea()
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.warehouse_table)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        quantity_frame = QWidget()
        quantity_layout = QHBoxLayout(quantity_frame)
        quantity_label = QLabel("Количество:")
        quantity_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.quantity_edit = QLineEdit()
        self.quantity_edit.setPlaceholderText("Введите количество")
        self.quantity_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
        quantity_layout.addWidget(quantity_label)
        quantity_layout.addWidget(self.quantity_edit)
        layout.addWidget(quantity_frame)
        button_layout = QHBoxLayout()
        self.add_button = QPushButton("Добавить")
        self.add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.add_button.setEnabled(False)
        self.add_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.add_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        self.selected_warehouse_id = None
        self.quantity_edit.textChanged.connect(self.validate_input)
        self.update_warehouse_table()

    def update_warehouse_table(self):
        self.warehouse_table.setRowCount(0)
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute('SELECT id, apex, name, description FROM warehouse')
            rows = cursor.fetchall()
        self.warehouse_table.setRowCount(len(rows))
        for row, item in enumerate(rows):
            for col, value in enumerate(item):
                table_item = QTableWidgetItem(str(value) if value else "")
                table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                self.warehouse_table.setItem(row, col, table_item)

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

    def on_warehouse_table_click(self, row, col):
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.selected_warehouse_id = item_id.text()
            self.validate_input()

    def on_warehouse_table_double_click(self, row, col):
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.selected_warehouse_id = item_id.text()
            self.validate_input()
            self.accept()

    def validate_input(self):
        quantity_text = self.quantity_edit.text().strip()
        try:
            quantity = float(quantity_text) if quantity_text else 0
            is_enabled = self.selected_warehouse_id is not None and quantity > 0
            self.add_button.setEnabled(is_enabled)
        except ValueError:
            self.add_button.setEnabled(False)

    def get_selected_data(self):
        return {
            "warehouse_id": self.selected_warehouse_id,
            "quantity": self.quantity_edit.text()
        }

class EditMaterialsDialog(QDialog):
    def __init__(self, parent=None, maintenance_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать материалы")
        self.maintenance_id = maintenance_id
        self.conn = conn
        layout = QVBoxLayout(self)
        self.materials_table = QTableWidget(0, 7)
        self.materials_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.materials_table.setHorizontalHeaderLabels(["ID", "APEX", "Название", "Артикул", "Количество", "Ед. изм.", "Описание"])
        self.materials_table.setColumnHidden(0, True)
        self.materials_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.materials_table.setSelectionMode(QTableWidget.SingleSelection)
        self.materials_table.setSelectionBehavior(QTableWidget.SelectRows)
        header = self.materials_table.horizontalHeader()
        header.setSectionResizeMode(1, header.Stretch)
        header.setSectionResizeMode(2, header.Stretch)
        header.setSectionResizeMode(3, header.Stretch)
        header.setSectionResizeMode(4, header.Stretch)
        header.setSectionResizeMode(5, header.Stretch)
        header.setSectionResizeMode(6, header.Stretch)
        self.materials_table.cellClicked.connect(self.on_materials_table_click)
        layout.addWidget(self.materials_table)
        button_layout = QHBoxLayout()
        add_button = QPushButton("Добавить материал")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        add_button.clicked.connect(self.add_material)
        delete_button = QPushButton("Удалить материал")
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.clicked.connect(self.delete_material)
        save_button = QPushButton("Сохранить")
        save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        save_button.clicked.connect(self.accept)
        button_layout.addWidget(add_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(save_button)
        layout.addLayout(button_layout)
        self.update_materials_table()

    def update_materials_table(self):
        self.materials_table.setRowCount(0)
        with self.conn:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT emm.id, w.apex, w.name, w.part_number, emm.quantity, w.unit, w.description
                FROM equipment_maintenance_materials emm
                JOIN warehouse w ON emm.warehouse_id = w.id
                WHERE emm.maintenance_id = ?
            ''', (self.maintenance_id,))
            rows = cursor.fetchall()
        self.materials_table.setRowCount(len(rows))
        for row, item in enumerate(rows):
            for col, value in enumerate(item):
                table_item = QTableWidgetItem(str(value) if value else "")
                table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                self.materials_table.setItem(row, col, table_item)

    def on_materials_table_click(self, row, col):
        self.materials_table.selectRow(row)

    def add_material(self):
        if not self.maintenance_id:
            QMessageBox.critical(self, "Ошибка", "Не указан ID записи обслуживания!")
            return
        dialog = AddMaterialDialog(self, self.conn, self.maintenance_id)
        if dialog.exec_():
            data = dialog.get_selected_data()
            try:
                quantity_text = data["quantity"].strip()
                if not quantity_text:
                    raise ValueError("Количество не может быть пустым!")
                quantity = float(quantity_text)
                if quantity <= 0:
                    raise ValueError("Количество должно быть положительным!")
                add_equipment_maintenance_material(self.conn, self.maintenance_id, data["warehouse_id"], quantity)
                self.update_materials_table()
            except ValueError:
                QMessageBox.critical(self, "Ошибка", "Неверное количество")
            except sqlite3.OperationalError:
                QMessageBox.critical(self, "Ошибка", "База данных заблокирована")
            except:
                QMessageBox.critical(self, "Ошибка", "Неожиданная ошибка")

    def delete_material(self):
        selected_items = self.materials_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите материал для удаления!")
            return
        row = selected_items[0].row()
        id_item = self.materials_table.item(row, 0)
        if id_item:
            material_id = id_item.text()
            try:
                delete_equipment_maintenance_material(self.conn, material_id)
                self.update_materials_table()
            except ValueError:
                QMessageBox.critical(self, "Ошибка", "Не удалось удалить материал")
            except sqlite3.Error:
                QMessageBox.critical(self, "Ошибка", "Ошибка базы данных")

    def get_materials_text(self):
        materials = get_equipment_maintenance_materials(self.conn, self.maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[7] or 'N/A'}): {m[6]} {m[5]}" for m in materials])

class EditMaintenanceDialog(QDialog):
    def __init__(self, parent=None, repairs=None, maintenance_periods=None, current_data=None, maintenance_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать запись" if maintenance_id else "Добавить запись")
        self.repairs = repairs or []
        self.maintenance_periods = maintenance_periods or []
        self.current_data = current_data or {}
        self.maintenance_id = maintenance_id
        self.conn = conn
        self.temp_maintenance_id = None
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.repair_combo = QComboBox()
        self.repair_combo.addItem("")
        for r_id, r_equipment_name, r_manufacturer, r_serial_number in self.repairs:
            display_text = f"{r_equipment_name} ({r_serial_number}) {r_manufacturer}" if r_manufacturer else f"{r_equipment_name} ({r_serial_number})"
            self.repair_combo.addItem(display_text, r_id)
        if current_data.get("repair_id"):
            for index in range(self.repair_combo.count()):
                if self.repair_combo.itemData(index) == current_data["repair_id"]:
                    self.repair_combo.setCurrentIndex(index)
                    break
        form_layout.addRow("Оборудование:", self.repair_combo)
        self.periodicity_combo = QComboBox()
        self.periodicity_combo.addItem("")
        self.periodicity_combo.addItem("Единоразово", -1)
        for mp_id, mp_period, mp_unit in self.maintenance_periods:
            self.periodicity_combo.addItem(f"{mp_period} {mp_unit}", mp_id)
        if current_data.get("is_one_time"):
            self.periodicity_combo.setCurrentText("Единоразово")
        elif current_data.get("maintenance_period_id"):
            for index in range(self.periodicity_combo.count()):
                if self.periodicity_combo.itemData(index) == current_data["maintenance_period_id"]:
                    self.periodicity_combo.setCurrentIndex(index)
                    break
        form_layout.addRow("Периодичность:", self.periodicity_combo)
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        try:
            date = QDate.fromString(current_data.get("planned_date", ""), "yyyy-MM-dd")
            self.date_edit.setDate(date if date.isValid() else QDate.currentDate())
        except:
            self.date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Запланированная дата:", self.date_edit)
        self.type_combo = QComboBox()
        self.update_type_options()
        self.repair_combo.currentIndexChanged.connect(self.update_type_options)
        type_text = current_data.get("type", "Обслуживание")
        self.type_combo.setCurrentText(type_text)
        self.type_combo.currentTextChanged.connect(self.on_type_changed)
        form_layout.addRow("Тип:", self.type_combo)
        self.repair_number_edit = QLineEdit()
        self.repair_number_edit.setText(str(current_data.get("repair_number", "")) if current_data.get("repair_number") is not None else "")
        self.repair_number_edit.setPlaceholderText("Номер ремонта")
        self.repair_number_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px;")
        form_layout.addRow("Номер ремонта:", self.repair_number_edit)
        materials_layout = QHBoxLayout()
        self.materials_edit = QLineEdit()
        self.materials_edit.setText(self.get_materials_text())
        self.materials_edit.setReadOnly(True)
        materials_layout.addWidget(self.materials_edit)
        edit_materials_button = QPushButton("Редактировать материалы")
        edit_materials_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px;")
        edit_materials_button.clicked.connect(self.edit_materials)
        materials_layout.addWidget(edit_materials_button)
        form_layout.addRow("Материалы:", materials_layout)
        layout.addLayout(form_layout)
        button_layout = QHBoxLayout()
        save_button = QPushButton("Сохранить")
        save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def update_type_options(self):
        self.type_combo.clear()
        selected_repair_id = self.repair_combo.currentData()
        base_types = ["Ремонт", "Запланированный Ремонт", "Обслуживание"]
        self.type_combo.addItems(base_types)
        if selected_repair_id:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute("SELECT equipment_name, serial_number FROM repairs WHERE id = ?", (selected_repair_id,))
                repair_data = cursor.fetchone()
                if repair_data:
                    equipment_name, serial_number = repair_data
                    cursor.execute("SELECT COUNT(*) FROM operating_hours WHERE equipment_name = ? AND serial_number = ?", (equipment_name, serial_number))
                    has_operating_hours = cursor.fetchone()[0] > 0
                    if has_operating_hours:
                        self.type_combo.addItem("Периодичность по счетчику оборудования")

    def on_type_changed(self, text):
        if text == "Периодичность по счетчику оборудования":
            selected_repair_id = self.repair_combo.currentData()
            if selected_repair_id:
                dialog = AverageHoursDialog(self, self.conn, selected_repair_id)
                if dialog.exec_():
                    periodicity_data = dialog.get_periodicity_data()
                    if periodicity_data and periodicity_data["period"] is not None:
                        calculated_months = periodicity_data["period"]
                        start_date = periodicity_data["start_date"]
                        if calculated_months <= 0:
                            QMessageBox.warning(self, "Ошибка", "Периодичность должна быть положительным числом!")
                            return
                        found = False
                        for i in range(self.periodicity_combo.count()):
                            current_text = self.periodicity_combo.itemText(i)
                            if current_text.startswith(str(calculated_months)) and current_text.endswith("Месяц"):
                                self.periodicity_combo.setCurrentIndex(i)
                                found = True
                                break
                        if not found:
                            with self.conn:
                                cursor = self.conn.cursor()
                                unit_to_use = 'Месяц'
                                try:
                                    cursor.execute("INSERT INTO maintenance_periods (period, unit) VALUES (?, ?)", (calculated_months, unit_to_use))
                                    self.conn.commit()
                                    new_period_id = cursor.lastrowid
                                    self.periodicity_combo.addItem(f"{calculated_months} {unit_to_use}", new_period_id)
                                    self.periodicity_combo.setCurrentText(f"{calculated_months} {unit_to_use}")
                                except sqlite3.Error:
                                    QMessageBox.critical(self, "Ошибка", "Не удалось добавить период")
                                    return
                        self.date_edit.setDate(start_date)

    def edit_materials(self):
        if not self.repair_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Сначала выберите оборудование!")
            return
        if not self.maintenance_id and not self.temp_maintenance_id:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    INSERT INTO equipment_maintenance (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (self.repair_combo.currentData(), None, 0, QDate.currentDate().toString("yyyy-MM-dd"), "", "Обслуживание", self.generate_first_free_repair_number()))
                self.temp_maintenance_id = cursor.lastrowid
                self.conn.commit()
        maintenance_id = self.maintenance_id if self.maintenance_id else self.temp_maintenance_id
        dialog = EditMaterialsDialog(self, maintenance_id, self.conn)
        if dialog.exec_():
            self.materials_edit.setText(dialog.get_materials_text())

    def get_materials_text(self):
        maintenance_id = self.maintenance_id if self.maintenance_id else self.temp_maintenance_id
        if not maintenance_id:
            return ""
        materials = get_equipment_maintenance_materials(self.conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[7] or 'N/A'}): {m[6]} {m[5]}" for m in materials])

    def get_data(self):
        repair_number_text = self.repair_number_edit.text().strip()
        try:
            repair_number = int(repair_number_text) if repair_number_text.isdigit() else None
        except ValueError:
            repair_number = None
        if not repair_number:
            repair_number = self.generate_first_free_repair_number()
        type_value = self.type_combo.currentText()
        if type_value == "Периодичность по счетчику оборудования":
            type_value = "Периодичность по счетчику оборудования"
        return {
            "repair_id": self.repair_combo.currentData(),
            "maintenance_period_id": self.periodicity_combo.currentData() if self.periodicity_combo.currentData() != -1 else None,
            "is_one_time": self.periodicity_combo.currentData() == -1,
            "planned_date": self.date_edit.date().toString("yyyy-MM-dd"),
            "materials": self.materials_edit.text(),
            "type": type_value,
            "repair_number": repair_number
        }

    def accept(self):
        if not self.repair_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Выберите оборудование!")
            return
        try:
            with self.conn:
                cursor = self.conn.cursor()
                data = self.get_data()
                cursor.execute('''
                    SELECT COUNT(*) 
                    FROM (SELECT repair_number FROM vacuum_maintenance 
                          UNION SELECT repair_number FROM equipment_maintenance 
                          UNION SELECT repair_number FROM maintenance_history) 
                    WHERE repair_number = ? AND repair_number IS NOT NULL
                ''', (data["repair_number"],))
                count = cursor.fetchone()[0]
                if count > 0 and (not self.maintenance_id or data["repair_number"] != self.current_data.get("repair_number")):
                    QMessageBox.critical(self, "Ошибка", f"Номер ремонта {data['repair_number']} уже существует!")
                    return
                if not self.maintenance_id and not self.temp_maintenance_id:
                    cursor.execute('''
                        INSERT INTO equipment_maintenance (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (data["repair_id"], data["maintenance_period_id"], data["is_one_time"], data["planned_date"], data["materials"], data["type"], data["repair_number"]))
                    self.temp_maintenance_id = cursor.lastrowid
                    self.conn.commit()
                else:
                    update_equipment_maintenance(
                        self.conn,
                        self.maintenance_id if self.maintenance_id else self.temp_maintenance_id,
                        data["repair_id"],
                        data["maintenance_period_id"],
                        data["is_one_time"],
                        data["planned_date"],
                        data["materials"],
                        data["type"],
                        data["repair_number"]
                    )
            super().accept()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

    def reject(self):
        if self.temp_maintenance_id:
            try:
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('DELETE FROM equipment_maintenance_materials WHERE maintenance_id = ?', (self.temp_maintenance_id,))
                    cursor.execute('DELETE FROM equipment_maintenance WHERE id = ?', (self.temp_maintenance_id,))
                    self.conn.commit()
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
        super().reject()

    def generate_first_free_repair_number(self):
        with self.conn:
            cursor = self.conn.cursor()
            number = 1
            while True:
                cursor.execute("SELECT COUNT(*) FROM vacuum_maintenance WHERE repair_number = ?", (number,))
                vacuum_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM equipment_maintenance WHERE repair_number = ?", (number,))
                equipment_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM maintenance_history WHERE repair_number = ?", (number,))
                history_count = cursor.fetchone()[0]
                if vacuum_count == 0 and equipment_count == 0 and history_count == 0:
                    break
                number += 1
            return number

class AverageHoursDialog(QDialog):
    def __init__(self, parent=None, conn=None, repair_id=None):
        super().__init__(parent)
        self.conn = conn
        self.repair_id = repair_id
        self.average_hours = 0
        self.setWindowTitle("Средняя наработка")
        layout = QVBoxLayout(self)
        self.average_label = QLabel("Средняя наработка оборудования за месяц: ")
        layout.addWidget(self.average_label)
        self.calculate_average_hours()
        periodicity_label = QLabel("Периодичность:")
        self.periodicity_edit = QLineEdit()
        self.periodicity_edit.setPlaceholderText("Введите число")
        self.periodicity_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 200px;")
        layout.addWidget(periodicity_label)
        layout.addWidget(self.periodicity_edit)
        start_date_label = QLabel("Дата Начала обслуживания:")
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDisplayFormat("dd.MM.yyyy")
        self.start_date_edit.setDate(QDate.currentDate())
        self.start_date_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px;")
        layout.addWidget(start_date_label)
        layout.addWidget(self.start_date_edit)
        button_layout = QHBoxLayout()
        assign_button = QPushButton("Назначить обслуживание")
        assign_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        assign_button.clicked.connect(self.assign_maintenance)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(assign_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def calculate_average_hours(self):
        if self.repair_id:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute("SELECT equipment_name, serial_number FROM repairs WHERE id = ?", (self.repair_id,))
                repair_data = cursor.fetchone()
                if repair_data:
                    equipment_name, serial_number = repair_data
                    cursor.execute('''
                        SELECT hours, date_added
                        FROM operating_hours
                        WHERE equipment_name = ? AND serial_number = ?
                        ORDER BY date_added DESC
                        LIMIT 2
                    ''', (equipment_name, serial_number))
                    hours_data = cursor.fetchall()
                    if len(hours_data) >= 2:
                        latest_hours, latest_date = hours_data[0]
                        prev_hours, prev_date = hours_data[1]
                        hours_diff = latest_hours - prev_hours
                        latest_dt = datetime.strptime(latest_date, "%Y-%m-%d")
                        prev_dt = datetime.strptime(prev_date, "%Y-%m-%d")
                        months_diff = (latest_dt.year - prev_dt.year) * 12 + latest_dt.month - prev_dt.month
                        months_diff = max(1, months_diff)
                        self.average_hours = hours_diff / months_diff
                        self.average_label.setText(f"Средняя наработка оборудования за месяц: {self.average_hours:.2f} единиц")
                    else:
                        self.average_hours = 0
                        self.average_label.setText("Средняя наработка оборудования за месяц: Недостаточно данных")

    def assign_maintenance(self):
        try:
            periodicity_input = self.periodicity_edit.text().strip()
            if not periodicity_input:
                QMessageBox.warning(self, "Ошибка", "Пожалуйста, введите периодичность!")
                return
            periodicity_value = float(periodicity_input)
            if periodicity_value <= 0:
                QMessageBox.warning(self, "Ошибка", "Периодичность должна быть положительным числом!")
                return
            calculated_period = periodicity_value / self.average_hours if self.average_hours > 0 else periodicity_value
            calculated_months = math.floor(calculated_period)
            start_date = self.start_date_edit.date()
            if self.parent():
                self.parent().periodicity_combo.setCurrentText(f"{calculated_months} Месяц")
                self.parent().date_edit.setDate(start_date)
            self.accept()
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Неверное значение периодичности")
        except:
            QMessageBox.critical(self, "Ошибка", "Неожиданная ошибка")

    def get_periodicity_data(self):
        try:
            periodicity_input = self.periodicity_edit.text().strip()
            if not periodicity_input:
                return None
            periodicity_value = float(periodicity_input)
            calculated_period = periodicity_value / self.average_hours if self.average_hours > 0 else periodicity_value
            calculated_months = math.floor(calculated_period)
            return {"period": calculated_months, "start_date": self.start_date_edit.date()}
        except ValueError:
            return None

class EquipmentRepairWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Обслуживание оборудования")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("equipment_repair_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        top_frame = QWidget()
        top_layout = QHBoxLayout(top_frame)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)
        left_frame = QWidget()
        left_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px;")
        left_layout = QVBoxLayout(left_frame)
        left_layout.setSpacing(0)
        self.equipment_repair_table = QTableWidget(0, 6)
        self.equipment_repair_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.equipment_repair_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "Местоположение"])
        self.equipment_repair_table.setColumnHidden(0, True)
        self.equipment_repair_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.equipment_repair_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.equipment_repair_table.horizontalHeader().setStretchLastSection(False)
        valid_headers = ["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "Местоположение"]
        for col, width in settings.get("equipment_repair_table_columns", {
            "ID": 0, "Оборудование": 150, "Производитель": 150, "Серийный номер": 120, "Год выпуска": 100, "Местоположение": 150
        }).items():
            if col in valid_headers:
                col_index = valid_headers.index(col)
                if col_index > 0:
                    self.equipment_repair_table.setColumnWidth(col_index, width)
        self.equipment_repair_table.horizontalHeader().sectionResized.connect(lambda logicalIndex, oldSize, newSize: self.save_column_widths("equipment_repair_table", logicalIndex, newSize))
        self.equipment_repair_table.cellClicked.connect(self.on_equipment_repair_table_click)
        scroll_area = QScrollArea()
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.equipment_repair_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_equipment_repair = []
        self.equipment_repair_headers = ["Оборудование", "Производитель", "Серийный номер", "Год выпуска", "Местоположение"]
        for i, header in enumerate(self.equipment_repair_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit()
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_equipment_repair_table(col, text))
            self.search_fields_equipment_repair.append(search_edit)
            clear_button = QPushButton()
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_equipment_repair[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        left_layout.addWidget(search_frame)
        left_layout.addStretch()
        top_layout.addWidget(left_frame, stretch=2)
        photo_frame = QWidget()
        photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 5px; padding: 10px;")
        photo_layout = QVBoxLayout(photo_frame)
        self.equipment_repair_photo_label = QLabel("Выберите запись для просмотра фото")
        self.equipment_repair_photo_label.setAlignment(Qt.AlignCenter)
        self.equipment_repair_photo_label.setStyleSheet("font: 11px Arial; color: #2196F3;")
        self.equipment_repair_photo_label.setMouseTracking(True)
        self.current_photo_path = None
        photo_layout.addWidget(self.equipment_repair_photo_label)
        photo_layout.addStretch()
        top_layout.addWidget(photo_frame, stretch=1)
        layout.addWidget(top_frame)
        maintenance_frame = QWidget()
        maintenance_layout = QVBoxLayout(maintenance_frame)
        maintenance_layout.setContentsMargins(0, 0, 0, 0)
        maintenance_layout.setSpacing(10)
        maintenance_button_frame = QWidget()
        maintenance_button_frame.setStyleSheet("background-color: white; padding: 10px;")
        maintenance_button_layout = QHBoxLayout(maintenance_button_frame)
        add_button = QPushButton("Добавить запись")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        add_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_button.clicked.connect(self.add_maintenance_record)
        edit_button = QPushButton("Редактировать запись")
        edit_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        edit_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        edit_button.clicked.connect(self.edit_maintenance_record)
        delete_button = QPushButton("Удалить запись")
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_maintenance_record)
        maintenance_button_layout.addWidget(add_button)
        maintenance_button_layout.addWidget(edit_button)
        maintenance_button_layout.addWidget(delete_button)
        maintenance_layout.addWidget(maintenance_button_frame)
        self.maintenance_table = QTableWidget(0, 7)
        self.maintenance_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер ремонта"])
        self.maintenance_table.setColumnHidden(0, True)
        self.maintenance_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.maintenance_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.maintenance_table.horizontalHeader().setStretchLastSection(False)
        valid_maintenance_headers = ["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер ремонта"]
        for col, width in settings.get("maintenance_table_columns", {
            "ID": 0, "Оборудование": 150, "Периодичность": 150, "Запланированная дата": 150, "Материалы": 150, "Тип": 150, "Номер ремонта": 150
        }).items():
            if col in valid_maintenance_headers:
                col_index = valid_maintenance_headers.index(col)
                if col_index > 0:
                    self.maintenance_table.setColumnWidth(col_index, width)
        self.maintenance_table.horizontalHeader().sectionResized.connect(lambda logicalIndex, oldSize, newSize: self.save_column_widths("maintenance_table", logicalIndex, newSize))
        self.maintenance_table.cellClicked.connect(self.on_maintenance_table_click)
        scroll_area_maintenance = QScrollArea()
        scroll_area_maintenance.setStyleSheet("border: none;")
        scroll_area_maintenance.setWidget(self.maintenance_table)
        scroll_area_maintenance.setWidgetResizable(True)
        scroll_area_maintenance.setMinimumHeight(300)
        maintenance_layout.addWidget(scroll_area_maintenance)
        layout.addWidget(maintenance_frame, stretch=1)
        self.update_equipment_repair_table()
        self.update_maintenance_table()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.equipment_repair_photo_label.underMouse():
            if self.current_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_photo_path, self)
                full_screen_window.exec_()
        super().mouseDoubleClickEvent(event)

    def on_maintenance_table_click(self, row, col):
        self.maintenance_table.clearSelection()
        self.maintenance_table.selectRow(row)

    def update_equipment_repair_table(self):
        self.equipment_repair_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT id, equipment_name, manufacturer, serial_number, release_year, location_id FROM repairs')
            rows = cursor.fetchall()
            self.equipment_repair_table.setColumnCount(6)
            self.equipment_repair_table.setRowCount(len(rows))
            for row, repair in enumerate(rows):
                id, equipment_name, manufacturer, serial_number, release_year, location_id = repair
                cursor.execute("SELECT name FROM locations WHERE id = ?", (location_id,))
                location = cursor.fetchone()
                location_name = location[0] if location else ""
                for col, value in enumerate([id, equipment_name, manufacturer, serial_number, release_year, location_name]):
                    item = QTableWidgetItem(str(value) if value else "")
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    self.equipment_repair_table.setItem(row, col, item)
        self.equipment_repair_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "Местоположение"])
        self.equipment_repair_table.setColumnHidden(0, True)

    def update_maintenance_table(self):
        self.maintenance_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("PRAGMA table_info(equipment_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            rows = get_equipment_maintenance(self.parent().conn)
            cursor.execute('SELECT id, equipment_name, manufacturer, serial_number FROM repairs')
            repairs = cursor.fetchall()
            cursor.execute('SELECT id, period, unit FROM maintenance_periods')
            maintenance_periods = cursor.fetchall()
        self.maintenance_table.setRowCount(len(rows))
        for row, maintenance in enumerate(rows):
            id, equipment_name, period, unit, is_one_time, planned_date, materials, type, repair_number = maintenance
            serial_number = next((r[3] for r in repairs if r[1] == equipment_name), "")
            equipment_display = f"{equipment_name} ({serial_number})" if serial_number else f"{equipment_name}"
            equipment_item = QTableWidgetItem(equipment_display)
            equipment_item.setFlags(equipment_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 1, equipment_item)
            periodicity_display = "Единоразово" if is_one_time else f"{period} {unit}" if period and unit else ""
            periodicity_item = QTableWidgetItem(periodicity_display)
            periodicity_item.setFlags(periodicity_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 2, periodicity_item)
            date_item = QTableWidgetItem(planned_date)
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 3, date_item)
            materials_item = QTableWidgetItem(materials if materials else "")
            materials_item.setFlags(materials_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 4, materials_item)
            type_item = QTableWidgetItem(type)
            type_item.setFlags(type_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 5, type_item)
            repair_number_item = QTableWidgetItem(str(repair_number) if repair_number else "")
            repair_number_item.setFlags(repair_number_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 6, repair_number_item)
            id_item = QTableWidgetItem(str(id))
            id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 0, id_item)
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер ремонта"])
        self.maintenance_table.setColumnHidden(0, True)

    def on_equipment_repair_table_click(self, row, col):
        self.equipment_repair_table.clearSelection()
        self.equipment_repair_table.selectRow(row)
        item_id = self.equipment_repair_table.item(row, 0)
        if item_id:
            self.current_equipment_repair_item_id = item_id.text()
            self.current_photo_path = None
            self.current_photo_path = update_photo_display(self, self.current_equipment_repair_item_id, self.equipment_repair_photo_label, None, None,
                                                         self.parent().labels_dir, self.parent().equipment_labels_dir,
                                                         os.path.join(self.parent().project_dir, "RepairFoto"), self.parent().vac_labels_dir,
                                                         self.parent().warehouse_foto_dir)
        else:
            self.current_equipment_repair_item_id = None
            self.current_photo_path = None
            self.equipment_repair_photo_label.setText("Выберите запись для просмотра фото")

    def add_maintenance_record(self):
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT id, equipment_name, manufacturer, serial_number FROM repairs')
                repairs = cursor.fetchall()
                cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                maintenance_periods = cursor.fetchall()
                if not repairs:
                    QMessageBox.critical(self, "Ошибка", "Нет доступного оборудования для добавления записи!")
                    return
                dialog = EditMaintenanceDialog(self, repairs, maintenance_periods, {}, None, self.parent().conn)
                if dialog.exec_():
                    data = dialog.get_data()
                    if data["type"] == "Периодичность по счетчику оборудования":
                        data["type"] = "Периодичность по счетчику оборудования"
                    if not data["maintenance_period_id"] and data["type"] == "Периодичность по счетчику оборудования":
                        QMessageBox.critical(self, "Ошибка", "Для обслуживания по счетчику необходимо указать периодичность!")
                        return
                    if dialog.temp_maintenance_id:
                        update_equipment_maintenance(
                            self.parent().conn,
                            dialog.temp_maintenance_id,
                            data["repair_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            data["repair_number"]
                        )
                    else:
                        add_equipment_maintenance(
                            self.parent().conn,
                            data["repair_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            data["repair_number"]
                        )
                    self.update_maintenance_table()
                    QMessageBox.information(self, "Успех", "Запись добавлена")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить запись: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def edit_maintenance_record(self):
        selected_items = self.maintenance_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для редактирования!")
            return
        row = selected_items[0].row()
        id_item = self.maintenance_table.item(row, 0)
        if not id_item:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить ID записи!")
            return
        maintenance_id = id_item.text()
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT id, equipment_name, manufacturer, serial_number FROM repairs')
                repairs = cursor.fetchall()
                cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                maintenance_periods = cursor.fetchall()
                cursor.execute('''
                    SELECT repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number
                    FROM equipment_maintenance WHERE id = ?
                ''', (maintenance_id,))
                current_data = cursor.fetchone()
                if not current_data:
                    QMessageBox.critical(self, "Ошибка", f"Запись с ID {maintenance_id} не найдена в базе данных!")
                    return
                current_data = {
                    "repair_id": current_data[0],
                    "maintenance_period_id": current_data[1],
                    "is_one_time": current_data[2],
                    "planned_date": current_data[3],
                    "materials": current_data[4],
                    "type": current_data[5],
                    "repair_number": current_data[6]
                }
                dialog = EditMaintenanceDialog(self, repairs, maintenance_periods, current_data, maintenance_id, self.parent().conn)
                if dialog.exec_():
                    data = dialog.get_data()
                    cursor.execute('''
                        SELECT COUNT(*) 
                        FROM (SELECT repair_number FROM vacuum_maintenance 
                              UNION SELECT repair_number FROM equipment_maintenance 
                              UNION SELECT repair_number FROM maintenance_history) 
                        WHERE repair_number = ? AND repair_number != ?
                    ''', (data["repair_number"], current_data["repair_number"]))
                    count = cursor.fetchone()[0]
                    if count > 0:
                        QMessageBox.critical(self, "Ошибка", f"Номер ремонта {data['repair_number']} уже существует!")
                        return
                    update_equipment_maintenance(
                        self.parent().conn,
                        maintenance_id,
                        data["repair_id"],
                        data["maintenance_period_id"],
                        data["is_one_time"],
                        data["planned_date"],
                        data["materials"],
                        data["type"],
                        data["repair_number"]
                    )
                    self.update_maintenance_table()
                    QMessageBox.information(self, "Успех", f"Запись ID {maintenance_id} обновлена")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {str(e)}")
        except sqlite3.IntegrityError as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка целостности базы данных: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {str(e)}")

    def delete_maintenance_record(self):
        selected_items = self.maintenance_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для удаления!")
            return
        row = selected_items[0].row()
        id_item = self.maintenance_table.item(row, 0)
        if id_item:
            maintenance_id = id_item.text()
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                "Вы уверены, что хотите удалить запись?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                try:
                    delete_equipment_maintenance(self.parent().conn, maintenance_id)
                    self.update_maintenance_table()
                    QMessageBox.information(self, "Успех", f"Запись ID {maintenance_id} удалена")
                except ValueError as e:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {str(e)}")
                except Exception as e:
                    QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def save_column_widths(self, table_name, logicalIndex, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            if settings is None and self.parent():
                settings = {}
            if table_name == "equipment_repair_table":
                headers = ["ID", "Оборудование", "Производитель", "Серийный номер", "Год выпуска", "Местоположение"]
                settings_key = "equipment_repair_table_columns"
            elif table_name == "maintenance_table":
                headers = ["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер ремонта"]
                settings_key = "maintenance_table_columns"
            else:
                return
            if logicalIndex < len(headers):
                header = headers[logicalIndex]
                settings[settings_key] = settings.get(settings_key, {})
                settings[settings_key][header] = newSize
                settings_path = self.parent().settings_path if self.parent() else os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
                if os.access(os.path.dirname(settings_path), os.W_OK):
                    with open(settings_path, 'w', encoding='utf-8') as f:
                        json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def filter_equipment_repair_table(self, column, text):
        self.update_equipment_repair_table()
        if not text:
            return
        col_index = self.equipment_repair_headers.index(column)
        for row in range(self.equipment_repair_table.rowCount()):
            item = self.equipment_repair_table.item(row, col_index + 1)
            if item and text.lower() not in item.text().lower():
                self.equipment_repair_table.setRowHidden(row, True)
            else:
                self.equipment_repair_table.setRowHidden(row, False)

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "equipment_repair_window", window_settings)
        event.accept()