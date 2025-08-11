import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QDialog, QCheckBox, QDialogButtonBox, QHeaderView, QItemDelegate, QApplication, QLineEdit, QComboBox, QDateEdit, QMessageBox, QFormLayout, QScrollArea, QLabel
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QIcon, QPixmap
from settings import load_settings, save_settings
from models import get_scales_maintenance, add_scales_maintenance, update_scales_maintenance, delete_scales_maintenance, add_scales_maintenance_material, get_scales_maintenance_materials, delete_scales_maintenance_material

class NoElideDelegate(QItemDelegate):
    def paint(self, painter, option, index):
        option.textElideMode = Qt.ElideNone
        super().paint(painter, option, index)

class TableSettingsDialog(QDialog):
    def __init__(self, parent=None, headers=None, visible_columns=None):
        super().__init__(parent)
        self.setWindowTitle("Настройка таблицы")
        self.setFixedSize(300, 400)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        self.checkboxes = []
        for header in headers:
            checkbox = QCheckBox(header, self)
            checkbox.setChecked(header in visible_columns)
            self.checkboxes.append(checkbox)
            layout.addWidget(checkbox)
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_selected_columns(self):
        return [checkbox.text() for checkbox in self.checkboxes if checkbox.isChecked()]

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
            search_edit = QLineEdit()
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_warehouse_table(col, text))
            self.search_fields.append(search_edit)
            clear_button = QPushButton()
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
        try:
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
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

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
                SELECT smm.id, w.apex, w.name, w.part_number, smm.quantity, w.unit, w.description
                FROM scales_maintenance_materials smm
                JOIN warehouse w ON smm.warehouse_id = w.id
                WHERE smm.maintenance_id = ?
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
                add_scales_maintenance_material(self.conn, self.maintenance_id, data["warehouse_id"], quantity)
                self.update_materials_table()
            except ValueError as e:
                QMessageBox.critical(self, "Ошибка", f"Неверное количество: {str(e)}")
            except sqlite3.OperationalError as e:
                QMessageBox.critical(self, "Ошибка", f"База данных заблокирована: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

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
                delete_scales_maintenance_material(self.conn, material_id)
                self.update_materials_table()
            except ValueError as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить материал: {str(e)}")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

    def get_materials_text(self):
        maintenance_id = self.maintenance_id
        if not maintenance_id:
            return ""
        materials = get_scales_maintenance_materials(self.conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[6] or 'N/A'}): {m[5]} {m[4]}" for m in materials])

class EditMaintenanceDialog(QDialog):
    def __init__(self, parent=None, scales=None, maintenance_periods=None, current_data=None, maintenance_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать запись" if maintenance_id else "Добавить запись")
        self.scales = scales or []
        self.maintenance_periods = maintenance_periods or []
        self.current_data = current_data or {}
        self.maintenance_id = maintenance_id
        self.conn = conn
        self.temp_maintenance_id = None
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.serial_search = QLineEdit()
        self.serial_search.setPlaceholderText("Введите серийный номер для поиска")
        self.serial_search.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; background-color: #ffffff;")
        self.serial_search.textChanged.connect(self.filter_equipment)
        form_layout.addRow("Поиск по серийному номеру:", self.serial_search)
        self.scale_combo = QComboBox()
        self.full_component_list = []  # Store all components for filtering
        self.component_map = {}  # Maps combo box items to (scale_id, component_type)
        for s_id, mb, mm, msn, mry, ma, p, pm, psn, pry, pa, c, cm, csn, cry, ca, loc in self.scales:
            if mb and msn:
                display_text = f"ИБ: {mb} (S/N: {msn})"
                self.scale_combo.addItem(display_text, (s_id, "measuring_block"))
                self.component_map[display_text] = (s_id, "measuring_block")
                self.full_component_list.append((display_text, (s_id, "measuring_block"), msn))
            elif mb:
                display_text = f"ИБ: {mb}"
                self.scale_combo.addItem(display_text, (s_id, "measuring_block"))
                self.component_map[display_text] = (s_id, "measuring_block")
                self.full_component_list.append((display_text, (s_id, "measuring_block"), None))
            if p and psn:
                display_text = f"Платформа: {p} (S/N: {psn})"
                self.scale_combo.addItem(display_text, (s_id, "platform"))
                self.component_map[display_text] = (s_id, "platform")
                self.full_component_list.append((display_text, (s_id, "platform"), psn))
            elif p:
                display_text = f"Платформа: {p}"
                self.scale_combo.addItem(display_text, (s_id, "platform"))
                self.component_map[display_text] = (s_id, "platform")
                self.full_component_list.append((display_text, (s_id, "platform"), None))
            if c and csn:
                display_text = f"Компьютер: {c} (S/N: {csn})"
                self.scale_combo.addItem(display_text, (s_id, "computer"))
                self.component_map[display_text] = (s_id, "computer")
                self.full_component_list.append((display_text, (s_id, "computer"), csn))
            elif c:
                display_text = f"Компьютер: {c}"
                self.scale_combo.addItem(display_text, (s_id, "computer"))
                self.component_map[display_text] = (s_id, "computer")
                self.full_component_list.append((display_text, (s_id, "computer"), None))
        if current_data.get("scale_id") and current_data.get("component_type"):
            for index in range(self.scale_combo.count()):
                item_data = self.scale_combo.itemData(index)
                if item_data and item_data[0] == current_data["scale_id"] and item_data[1] == current_data["component_type"]:
                    self.scale_combo.setCurrentIndex(index)
                    break
        form_layout.addRow("Оборудование:", self.scale_combo)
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
        self.type_combo.addItems(["Ремонт", "Запланированный Ремонт", "Обслуживание"])
        self.type_combo.setCurrentText(current_data.get("type", "Обслуживание"))
        form_layout.addRow("Тип:", self.type_combo)
        self.repair_number_edit = QLineEdit()
        self.repair_number_edit.setText(str(current_data.get("repair_number", "")) if current_data.get("repair_number") is not None else "")
        self.repair_number_edit.setPlaceholderText("Номер обслуживания")
        self.repair_number_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px;")
        form_layout.addRow("Номер обслуживания:", self.repair_number_edit)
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

    def filter_equipment(self, text):
        self.serial_search.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; background-color: #ffffff;")
        self.scale_combo.clear()
        self.scale_combo.addItem("")
        matches = []
        for display_text, data, serial in self.full_component_list:
            if not text or (serial and text.lower() in serial.lower()):
                self.scale_combo.addItem(display_text, data)
                matches.append(display_text)
        if matches:
            self.scale_combo.setCurrentText(matches[0])  # Select the first match
        else:
            self.scale_combo.setCurrentIndex(0)  # Select empty item if no matches

    def edit_materials(self):
        if not self.scale_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Сначала выберите оборудование!")
            return
        if not self.maintenance_id and not self.temp_maintenance_id:
            with self.conn:
                cursor = self.conn.cursor()
                scale_id, component_type = self.scale_combo.currentData() if self.scale_combo.currentData() else (None, None)
                cursor.execute('''
                    INSERT INTO scales_maintenance (scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (scale_id, None, 0, QDate.currentDate().toString("yyyy-MM-dd"), "", "Обслуживание", self.generate_first_free_repair_number(), component_type))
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
        materials = get_scales_maintenance_materials(self.conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[6] or 'N/A'}): {m[5]} {m[4]}" for m in materials])

    def get_data(self):
        repair_number_text = self.repair_number_edit.text().strip()
        try:
            repair_number = int(repair_number_text) if repair_number_text.isdigit() else None
        except ValueError:
            repair_number = None
        if not repair_number:
            repair_number = self.generate_first_free_repair_number()
        scale_data = self.scale_combo.currentData()
        scale_id = scale_data[0] if scale_data else None
        component_type = scale_data[1] if scale_data else None
        return {
            "scale_id": scale_id,
            "maintenance_period_id": self.periodicity_combo.currentData() if self.periodicity_combo.currentData() != -1 else None,
            "is_one_time": self.periodicity_combo.currentData() == -1,
            "planned_date": self.date_edit.date().toString("yyyy-MM-dd"),
            "materials": self.materials_edit.text(),
            "type": self.type_combo.currentText(),
            "repair_number": repair_number,
            "component_type": component_type
        }

    def accept(self):
        if not self.scale_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Выберите оборудование!")
            return
        try:
            with self.conn:
                cursor = self.conn.cursor()
                data = self.get_data()
                cursor.execute('''
                    SELECT COUNT(*) 
                    FROM (SELECT repair_number FROM scales_maintenance 
                          UNION SELECT repair_number FROM vacuum_maintenance 
                          UNION SELECT repair_number FROM equipment_maintenance 
                          UNION SELECT repair_number FROM maintenance_history) 
                    WHERE repair_number = ? AND repair_number IS NOT NULL
                ''', (data["repair_number"],))
                count = cursor.fetchone()[0]
                if count > 0 and (not self.maintenance_id or data["repair_number"] != self.current_data.get("repair_number")):
                    QMessageBox.critical(self, "Ошибка", f"Номер обслуживания {data['repair_number']} уже существует!")
                    return
                if not self.maintenance_id and not self.temp_maintenance_id:
                    cursor.execute('''
                        INSERT INTO scales_maintenance (scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (data["scale_id"], data["maintenance_period_id"], data["is_one_time"], data["planned_date"], data["materials"], data["type"], data["repair_number"], data["component_type"]))
                    self.temp_maintenance_id = cursor.lastrowid
                    self.conn.commit()
                else:
                    update_scales_maintenance(
                        self.conn,
                        self.maintenance_id if self.maintenance_id else self.temp_maintenance_id,
                        data["scale_id"],
                        data["maintenance_period_id"],
                        data["is_one_time"],
                        data["planned_date"],
                        data["materials"],
                        data["type"],
                        "",
                        data["repair_number"],
                        data["component_type"]
                    )
            super().accept()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

    def reject(self):
        if self.temp_maintenance_id:
            try:
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('DELETE FROM scales_maintenance_materials WHERE maintenance_id = ?', (self.temp_maintenance_id,))
                    cursor.execute('DELETE FROM scales_maintenance WHERE id = ?', (self.temp_maintenance_id,))
                    self.conn.commit()
            except sqlite3.Error as e:
                pass
        super().reject()

    def generate_first_free_repair_number(self):
        with self.conn:
            cursor = self.conn.cursor()
            number = 1
            while True:
                cursor.execute("SELECT COUNT(*) FROM scales_maintenance WHERE repair_number = ?", (number,))
                scales_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM vacuum_maintenance WHERE repair_number = ?", (number,))
                vacuum_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM equipment_maintenance WHERE repair_number = ?", (number,))
                equipment_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM maintenance_history WHERE repair_number = ?", (number,))
                history_count = cursor.fetchone()[0]
                if scales_count == 0 and vacuum_count == 0 and equipment_count == 0 and history_count == 0:
                    return number
                number += 1

class ScalesRepairWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_item_id = None
        self.setWindowTitle("Ремонт весов")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("scales_repair_window", {"width": 1400, "height": 768, "x": None, "y": None})
        width = window_settings.get("width", 1400)
        height = window_settings.get("height", 768)
        x = window_settings.get("x")
        y = window_settings.get("y")
        screen = QApplication.primaryScreen().geometry()
        if x is None:
            x = max(0, (screen.width() - width) // 2)
        else:
            x = max(0, min(x, screen.width() - width))
        if y is None:
            y = max(0, (screen.height() - height) // 2)
        else:
            y = max(0, min(y, screen.height() - height))
        self.setGeometry(x, y, width, height)
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(2)
        self.main_table_headers_full = [
            "Измерительный блок", "Производитель (ИБ)", "Серийный номер (ИБ)", "Год выпуска (ИБ)", "APEX (ИБ)",
            "Платформа", "Производитель (Пл)", "Серийный номер (Пл)", "Год выпуска (Пл)", "APEX (Пл)",
            "Компьютер", "Производитель (К)", "Серийный номер (К)", "Год выпуска (К)", "APEX (К)", "Местоположение"
        ]
        visible_columns = settings.get("scales_repair_table_visible_columns", self.main_table_headers_full)
        self.main_table_headers = [h for h in visible_columns if h in self.main_table_headers_full]
        self.main_table = QTableWidget()
        self.main_table.setColumnCount(len(self.main_table_headers))
        self.main_table.setHorizontalHeaderLabels(self.main_table_headers)
        self.main_table.setStyleSheet("font: 9px Arial; background-color: white; border: 1px solid #ddd;")
        self.main_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.main_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.main_table.setSelectionMode(QTableWidget.SingleSelection)
        self.main_table.setItemDelegate(NoElideDelegate())
        self.main_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        self.main_table.doubleClicked.connect(self.on_main_table_double_click)
        for col in range(self.main_table.columnCount()):
            header = self.main_table_headers[col]
            if header in settings.get("scales_repair_table_columns", {}):
                self.main_table.setColumnWidth(col, settings["scales_repair_table_columns"][header])
        self.main_table.horizontalHeader().setStretchLastSection(True)
        self.main_table.verticalHeader().setVisible(False)
        layout.addWidget(self.main_table)
        maintenance_frame = QWidget()
        maintenance_layout = QVBoxLayout(maintenance_frame)
        maintenance_layout.setContentsMargins(0, 0, 0, 0)
        maintenance_layout.setSpacing(10)
        maintenance_button_frame = QWidget()
        maintenance_button_frame.setStyleSheet("background-color: white; padding: 10px;")
        maintenance_button_layout = QHBoxLayout(maintenance_button_frame)
        add_button = QPushButton("Добавить запись")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        add_button.clicked.connect(self.add_maintenance_record)
        edit_button = QPushButton("Редактировать запись")
        edit_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        edit_button.clicked.connect(self.edit_maintenance_record)
        delete_button = QPushButton("Удалить запись")
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.clicked.connect(self.delete_maintenance_record)
        table_settings_button = QPushButton("Настройка таблицы")
        table_settings_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        table_settings_button.clicked.connect(self.open_table_settings)
        maintenance_button_layout.addWidget(add_button)
        maintenance_button_layout.addWidget(edit_button)
        maintenance_button_layout.addWidget(delete_button)
        maintenance_button_layout.addWidget(table_settings_button)
        maintenance_layout.addWidget(maintenance_button_frame)
        self.maintenance_table = QTableWidget(0, 7)
        self.maintenance_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"])
        self.maintenance_table.setColumnHidden(0, True)
        self.maintenance_table.setEditTriggers(QTableWidget.NoEditTriggers)
        header = self.maintenance_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(False)
        for col, width in settings.get("scales_maintenance_table_columns", {
            "ID": 0, "Оборудование": 150, "Периодичность": 150, "Запланированная дата": 150, "Материалы": 150, "Тип": 150, "Номер обслуживания": 150
        }).items():
            try:
                col_index = ["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"].index(col)
                if col_index > 0:
                    self.maintenance_table.setColumnWidth(col_index, width)
            except ValueError:
                print(f"Column '{col}' not found in maintenance table headers. Skipping.")
                continue
        self.maintenance_table.horizontalHeader().sectionResized.connect(lambda logicalIndex, oldSize, newSize: self.save_column_widths("maintenance_table", logicalIndex, newSize))
        self.maintenance_table.cellClicked.connect(self.on_maintenance_table_click)
        scroll_area_maintenance = QScrollArea()
        scroll_area_maintenance.setStyleSheet("border: none;")
        scroll_area_maintenance.setWidget(self.maintenance_table)
        scroll_area_maintenance.setWidgetResizable(True)
        scroll_area_maintenance.setMinimumHeight(300)
        maintenance_layout.addWidget(scroll_area_maintenance)
        layout.addWidget(maintenance_frame, stretch=1)
        self.update_main_table()
        self.update_maintenance_table()

    def update_main_table(self):
        self.main_table.setRowCount(0)
        cursor = self.parent().conn.cursor()
        cursor.execute("""
            SELECT s.id, s.measuring_block, s.measuring_manufacturer, s.measuring_serial_number, s.measuring_release_year, s.measuring_apex,
                   s.platform, s.platform_manufacturer, s.platform_serial_number, s.platform_release_year, s.platform_apex,
                   s.computer, s.computer_manufacturer, s.computer_serial_number, s.computer_release_year, s.computer_apex,
                   l.name
            FROM scales s
            LEFT JOIN locations l ON s.location_id = l.id
            ORDER BY s.id
        """)
        rows = cursor.fetchall()
        self.main_table.setRowCount(len(rows))
        col_map = {
            "Измерительный блок": 1, "Производитель (ИБ)": 2, "Серийный номер (ИБ)": 3, "Год выпуска (ИБ)": 4, "APEX (ИБ)": 5,
            "Платформа": 6, "Производитель (Пл)": 7, "Серийный номер (Пл)": 8, "Год выпуска (Пл)": 9, "APEX (Пл)": 10,
            "Компьютер": 11, "Производитель (К)": 12, "Серийный номер (К)": 13, "Год выпуска (К)": 14, "APEX (К)": 15, "Местоположение": 16
        }
        for row_idx, row_data in enumerate(rows):
            for col_idx, header in enumerate(self.main_table_headers):
                if header in col_map and col_map[header] < len(row_data):
                    value = row_data[col_map[header]]
                    item = QTableWidgetItem(str(value) if value is not None else "")
                    item.setTextAlignment(Qt.AlignCenter)
                    self.main_table.setItem(row_idx, col_idx, item)
        for col in range(self.main_table.columnCount()):
            self.main_table.resizeColumnToContents(col)

    def update_maintenance_table(self):
        self.maintenance_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("PRAGMA table_info(scales_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            rows = get_scales_maintenance(self.parent().conn)
            cursor.execute('SELECT id, period, unit FROM maintenance_periods')
            maintenance_periods = cursor.fetchall()
        self.maintenance_table.setRowCount(len(rows))
        for row, maintenance in enumerate(rows):
            id, mb, msn, p, psn, c, csn, loc, period, unit, is_one_time, planned_date, materials, type, repair_number, component_type = maintenance
            if component_type == "measuring_block":
                scale_display = f"ИБ: {mb} (S/N: {msn})" if mb and msn else f"ИБ: {mb}" if mb else "Неизвестное оборудование"
            elif component_type == "platform":
                scale_display = f"Платформа: {p} (S/N: {psn})" if p and psn else f"Платформа: {p}" if p else "Неизвестное оборудование"
            elif component_type == "computer":
                scale_display = f"Компьютер: {c} (S/N: {csn})" if c and csn else f"Компьютер: {c}" if c else "Неизвестное оборудование"
            else:
                scale_display = "Неизвестное оборудование"
            if loc:
                scale_display += f" | Местоположение: {loc}"
            scale_item = QTableWidgetItem(scale_display)
            scale_item.setFlags(scale_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 1, scale_item)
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
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"])
        self.maintenance_table.setColumnHidden(0, True)

    def on_main_table_double_click(self):
        selected_items = self.main_table.selectedItems()
        if selected_items:
            row = selected_items[0].row()
            cursor = self.parent().conn.cursor()
            cursor.execute("""
                SELECT s.id
                FROM scales s
                LEFT JOIN locations l ON s.location_id = l.id
                ORDER BY s.id
                LIMIT 1 OFFSET ?
            """, (row,))
            result = cursor.fetchone()
            self.current_item_id = result[0] if result else None
        else:
            self.current_item_id = None

    def on_maintenance_table_click(self, row, col):
        self.maintenance_table.clearSelection()
        self.maintenance_table.selectRow(row)

    def add_maintenance_record(self):
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("""
                    SELECT s.id, s.measuring_block, s.measuring_manufacturer, s.measuring_serial_number, s.measuring_release_year, s.measuring_apex,
                           s.platform, s.platform_manufacturer, s.platform_serial_number, s.platform_release_year, s.platform_apex,
                           s.computer, s.computer_manufacturer, s.computer_serial_number, s.computer_release_year, s.computer_apex,
                           l.name
                    FROM scales s
                    LEFT JOIN locations l ON s.location_id = l.id
                """)
                scales = cursor.fetchall()
                cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                maintenance_periods = cursor.fetchall()
                if not scales:
                    QMessageBox.critical(self, "Ошибка", "Нет доступного оборудования для добавления записи!")
                    return
                dialog = EditMaintenanceDialog(self, scales, maintenance_periods, {}, None, self.parent().conn)
                if dialog.exec_():
                    data = dialog.get_data()
                    if dialog.temp_maintenance_id:
                        update_scales_maintenance(
                            self.parent().conn,
                            dialog.temp_maintenance_id,
                            data["scale_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            "",
                            data["repair_number"],
                            data["component_type"]
                        )
                    else:
                        add_scales_maintenance(
                            self.parent().conn,
                            data["scale_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            data["repair_number"],
                            data["component_type"]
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
        if id_item:
            maintenance_id = id_item.text()
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute("""
                        SELECT s.id, s.measuring_block, s.measuring_manufacturer, s.measuring_serial_number, s.measuring_release_year, s.measuring_apex,
                               s.platform, s.platform_manufacturer, s.platform_serial_number, s.platform_release_year, s.platform_apex,
                               s.computer, s.computer_manufacturer, s.computer_serial_number, s.computer_release_year, s.computer_apex,
                               l.name
                        FROM scales s
                        LEFT JOIN locations l ON s.location_id = l.id
                    """)
                    scales = cursor.fetchall()
                    cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                    maintenance_periods = cursor.fetchall()
                    cursor.execute('''
                        SELECT scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type
                        FROM scales_maintenance WHERE id = ?
                    ''', (maintenance_id,))
                    current_data = cursor.fetchone()
                    if current_data:
                        current_data = {
                            "scale_id": current_data[0],
                            "maintenance_period_id": current_data[1],
                            "is_one_time": current_data[2],
                            "planned_date": current_data[3],
                            "materials": current_data[4],
                            "type": current_data[5],
                            "repair_number": current_data[6],
                            "component_type": current_data[7]
                        }
                        dialog = EditMaintenanceDialog(self, scales, maintenance_periods, current_data, maintenance_id, self.parent().conn)
                        if dialog.exec_():
                            data = dialog.get_data()
                            cursor.execute('''
                                SELECT COUNT(*) 
                                FROM (SELECT repair_number FROM scales_maintenance 
                                      UNION SELECT repair_number FROM vacuum_maintenance 
                                      UNION SELECT repair_number FROM equipment_maintenance 
                                      UNION SELECT repair_number FROM maintenance_history) 
                                WHERE repair_number = ? AND repair_number != ?
                            ''', (data["repair_number"], current_data["repair_number"]))
                            count = cursor.fetchone()[0]
                            if count > 0:
                                QMessageBox.critical(self, "Ошибка", f"Номер обслуживания {data['repair_number']} уже существует!")
                                return
                            update_scales_maintenance(
                                self.parent().conn,
                                maintenance_id,
                                data["scale_id"],
                                data["maintenance_period_id"],
                                data["is_one_time"],
                                data["planned_date"],
                                data["materials"],
                                data["type"],
                                "",
                                data["repair_number"],
                                data["component_type"]
                            )
                            self.update_maintenance_table()
                            QMessageBox.information(self, "Успех", f"Запись ID {maintenance_id} обновлена")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при редактировании: {str(e)}")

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
                    delete_scales_maintenance(self.parent().conn, maintenance_id)
                    self.update_maintenance_table()
                    QMessageBox.information(self, "Успех", f"Запись ID {maintenance_id} удалена")
                except ValueError as e:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {str(e)}")
                except Exception as e:
                    QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def save_column_widths(self, table_name, logicalIndex=None, newSize=None):
        settings = load_settings(self.parent().settings_path)
        if table_name == "main_table":
            if logicalIndex < len(self.main_table_headers_full):
                header = self.main_table_headers_full[logicalIndex]
                if isinstance(header, str) and header in self.main_table_headers_full:
                    settings.setdefault("scales_repair_table_columns", {})[header] = newSize
        elif table_name == "maintenance_table":
            headers = ["ID", "Оборудование", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"]
            if logicalIndex < len(headers):
                header = headers[logicalIndex]
                settings.setdefault("scales_maintenance_table_columns", {})[header] = newSize
        with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)

    def open_table_settings(self):
        dialog = TableSettingsDialog(self, self.main_table_headers_full, self.main_table_headers)
        if dialog.exec_():
            self.main_table_headers = [h for h in dialog.get_selected_columns() if h in self.main_table_headers_full]
            self.main_table.setColumnCount(len(self.main_table_headers))
            self.main_table.setHorizontalHeaderLabels(self.main_table_headers)
            settings = load_settings(self.parent().settings_path)
            settings["scales_repair_table_visible_columns"] = self.main_table_headers
            with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=4)
            self.update_main_table()
            for col in range(self.main_table.columnCount()):
                header = self.main_table_headers[col]
                if header in settings.get("scales_repair_table_columns", {}):
                    self.main_table.setColumnWidth(col, settings["scales_repair_table_columns"][header])

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "scales_repair_window", window_settings)
        event.accept()