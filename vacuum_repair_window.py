import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QTableWidget, QTableWidgetItem, QLineEdit, QLabel, QScrollArea, QApplication, QPushButton, QDialog, QComboBox, QDateEdit, QMessageBox, QFormLayout, QHeaderView
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QPixmap, QIcon
from settings import load_settings, save_settings
from models import get_vacuum_maintenance, add_vacuum_maintenance, update_vacuum_maintenance, delete_vacuum_maintenance, add_vacuum_maintenance_material, get_vacuum_maintenance_materials, delete_vacuum_maintenance_material, copy_maintenance_materials_to_history
from utils import update_vacuum_pump_photo_display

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
                SELECT vmm.id, w.apex, w.name, w.part_number, vmm.quantity, w.unit, w.description
                FROM vacuum_maintenance_materials vmm
                JOIN warehouse w ON vmm.warehouse_id = w.id
                WHERE vmm.maintenance_id = ?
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
                add_vacuum_maintenance_material(self.conn, self.maintenance_id, data["warehouse_id"], quantity)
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
                delete_vacuum_maintenance_material(self.conn, material_id)
                self.update_materials_table()
            except ValueError as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить материал: {str(e)}")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")

    def get_materials_text(self):
        maintenance_id = self.maintenance_id if self.maintenance_id else self.temp_maintenance_id
        if not maintenance_id:
            return ""
        materials = get_vacuum_maintenance_materials(self.conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[6] or 'N/A'}): {m[5]} {m[4]}" for m in materials])

class EditMaintenanceDialog(QDialog):
    def __init__(self, parent=None, vacuum_pumps=None, maintenance_periods=None, current_data=None, maintenance_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать запись" if maintenance_id else "Добавить запись")
        self.vacuum_pumps = vacuum_pumps or []
        self.maintenance_periods = maintenance_periods or []
        self.current_data = current_data or {}
        self.maintenance_id = maintenance_id
        self.conn = conn
        self.temp_maintenance_id = None
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.vacuum_pump_combo = QComboBox()
        self.vacuum_pump_combo.addItem("")
        for vp_id, vp_manufacturer, vp_model, vp_serial_number, vp_equipment in self.vacuum_pumps:
            display_text = f"{vp_manufacturer} {vp_model} (S/N: {vp_serial_number}) ({vp_equipment})" if vp_equipment and vp_serial_number else f"{vp_manufacturer} {vp_model} (S/N: {vp_serial_number})" if vp_serial_number else f"{vp_manufacturer} {vp_model} ({vp_equipment})" if vp_equipment else f"{vp_manufacturer} {vp_model}" if vp_model else "Неизвестный насос"
            self.vacuum_pump_combo.addItem(display_text, vp_id)
        if current_data.get("vacuum_pump_id"):
            for index in range(self.vacuum_pump_combo.count()):
                if self.vacuum_pump_combo.itemData(index) == current_data["vacuum_pump_id"]:
                    self.vacuum_pump_combo.setCurrentIndex(index)
                    break
        form_layout.addRow("Вакуумный насос:", self.vacuum_pump_combo)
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

    def edit_materials(self):
        if not self.vacuum_pump_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Сначала выберите вакуумный насос!")
            return
        if not self.maintenance_id and not self.temp_maintenance_id:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    INSERT INTO vacuum_maintenance (vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (self.vacuum_pump_combo.currentData(), None, 0, QDate.currentDate().toString("yyyy-MM-dd"), "", "Обслуживание", self.generate_first_free_repair_number()))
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
        materials = get_vacuum_maintenance_materials(self.conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}, {m[6] or 'N/A'}): {m[5]} {m[4]}" for m in materials])

    def get_data(self):
        repair_number_text = self.repair_number_edit.text().strip()
        try:
            repair_number = int(repair_number_text) if repair_number_text.isdigit() else None
        except ValueError:
            repair_number = None
        if not repair_number:
            repair_number = self.generate_first_free_repair_number()
        return {
            "vacuum_pump_id": self.vacuum_pump_combo.currentData(),
            "maintenance_period_id": self.periodicity_combo.currentData() if self.periodicity_combo.currentData() != -1 else None,
            "is_one_time": self.periodicity_combo.currentData() == -1,
            "planned_date": self.date_edit.date().toString("yyyy-MM-dd"),
            "materials": self.materials_edit.text(),
            "type": self.type_combo.currentText(),
            "repair_number": repair_number
        }

    def accept(self):
        if not self.vacuum_pump_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Выберите вакуумный насос!")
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
                    QMessageBox.critical(self, "Ошибка", f"Номер обслуживания {data['repair_number']} уже существует!")
                    return
                if not self.maintenance_id and not self.temp_maintenance_id:
                    cursor.execute('''
                        INSERT INTO vacuum_maintenance (vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (data["vacuum_pump_id"], data["maintenance_period_id"], data["is_one_time"], data["planned_date"], data["materials"], data["type"], data["repair_number"]))
                    self.temp_maintenance_id = cursor.lastrowid
                    self.conn.commit()
                else:
                    update_vacuum_maintenance(
                        self.conn,
                        self.maintenance_id if self.maintenance_id else self.temp_maintenance_id,
                        data["vacuum_pump_id"],
                        data["maintenance_period_id"],
                        data["is_one_time"],
                        data["planned_date"],
                        data["materials"],
                        data["type"],
                        "",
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
                    cursor.execute('DELETE FROM vacuum_maintenance_materials WHERE maintenance_id = ?', (self.temp_maintenance_id,))
                    cursor.execute('DELETE FROM vacuum_maintenance WHERE id = ?', (self.temp_maintenance_id,))
                    self.conn.commit()
            except sqlite3.Error as e:
                pass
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
                    return number
                number += 1

class VacuumRepairWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Обслуживание вакуумных насосов")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("vacuum_repair_window", {"width": 1200, "height": 768, "x": None, "y": None})
        width = window_settings.get("width", 1200)
        height = window_settings.get("height", 768)
        x = window_settings.get("x")
        y = window_settings.get("y")
        screen = QApplication.primaryScreen().availableGeometry()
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
        self.vacuum_repair_table = QTableWidget(0, 6)
        self.vacuum_repair_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.vacuum_repair_table.setHorizontalHeaderLabels(["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"])
        self.vacuum_repair_table.setColumnHidden(0, True)
        self.vacuum_repair_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.vacuum_repair_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.vacuum_repair_table.horizontalHeader().setStretchLastSection(False)
        settings = load_settings(self.parent().settings_path)
        valid_headers = ["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
        for col, width in settings.get("tree_vacuum_repair_columns", {
            "ID": 0, "Производитель": 150, "Модель": 150, "Серийный номер": 120, "Год выпуска": 100, "Оборудование": 150
        }).items():
            try:
                col_index = valid_headers.index(col)
                if col_index > 0:
                    self.vacuum_repair_table.setColumnWidth(col_index, width)
            except ValueError:
                print(f"Column '{col}' not found in valid headers. Skipping.")
                continue
        self.vacuum_repair_table.horizontalHeader().sectionResized.connect(lambda logicalIndex, oldSize, newSize: self.save_column_widths("vacuum_repair_table", logicalIndex, newSize))
        self.vacuum_repair_table.cellClicked.connect(self.on_vacuum_repair_table_click)
        scroll_area = QScrollArea()
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.vacuum_repair_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_vacuum_repair = []
        self.vacuum_repair_headers = ["Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
        for i, header in enumerate(self.vacuum_repair_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit()
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_vacuum_repair_table(col, text))
            self.search_fields_vacuum_repair.append(search_edit)
            clear_button = QPushButton()
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_vacuum_repair[idx].clear())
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
        self.vacuum_repair_photo_label = QLabel("Выберите запись для просмотра фото")
        self.vacuum_repair_photo_label.setAlignment(Qt.AlignCenter)
        self.vacuum_repair_photo_label.setStyleSheet("font: 11px Arial; color: #2196F3;")
        self.vacuum_repair_photo_label.setMouseTracking(True)
        self.current_photo_path = None
        photo_layout.addWidget(self.vacuum_repair_photo_label)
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
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Вакуумный насос", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"])
        self.maintenance_table.setColumnHidden(0, True)
        self.maintenance_table.setEditTriggers(QTableWidget.NoEditTriggers)
        header = self.maintenance_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(False)
        for col, width in settings.get("maintenance_table_columns", {
            "ID": 0, "Вакуумный насос": 150, "Периодичность": 150, "Запланированная дата": 150, "Материалы": 150, "Тип": 150, "Номер обслуживания": 150
        }).items():
            try:
                col_index = ["ID", "Вакуумный насос", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"].index(col)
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
        self.update_vacuum_repair_table()
        self.update_maintenance_table()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self.vacuum_repair_photo_label.underMouse():
            if self.current_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_photo_path, self)
                full_screen_window.exec_()
        super().mouseDoubleClickEvent(event)

    def on_maintenance_table_click(self, row, col):
        self.maintenance_table.clearSelection()
        self.maintenance_table.selectRow(row)

    def update_vacuum_repair_table(self):
        self.vacuum_repair_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT id, manufacturer, model, serial_number, release_year, equipment FROM vacuum_pumps')
            rows = cursor.fetchall()
        self.vacuum_repair_table.setRowCount(len(rows))
        for row, pump in enumerate(rows):
            for col, value in enumerate(pump):
                item = QTableWidgetItem(str(value) if value else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.vacuum_repair_table.setItem(row, col, item)
        self.vacuum_repair_table.setHorizontalHeaderLabels(["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"])
        self.vacuum_repair_table.setColumnHidden(0, True)

    def update_maintenance_table(self):
        self.maintenance_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("PRAGMA table_info(vacuum_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            rows = get_vacuum_maintenance(self.parent().conn)
            cursor.execute('SELECT id, period, unit FROM maintenance_periods')
            maintenance_periods = cursor.fetchall()
        self.maintenance_table.setRowCount(len(rows))
        for row, maintenance in enumerate(rows):
            id, manufacturer, model, serial_number, equipment, period, unit, is_one_time, planned_date, materials, type, repair_number = maintenance
            vacuum_pump_display = f"{manufacturer} {model} (S/N: {serial_number}) ({equipment})" if equipment and serial_number else f"{manufacturer} {model} (S/N: {serial_number})" if serial_number else f"{manufacturer} {model} ({equipment})" if equipment else f"{manufacturer} {model}" if model else "Неизвестный насос"
            vacuum_pump_item = QTableWidgetItem(vacuum_pump_display)
            vacuum_pump_item.setFlags(vacuum_pump_item.flags() & ~Qt.ItemIsEditable)
            self.maintenance_table.setItem(row, 1, vacuum_pump_item)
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
        self.maintenance_table.setHorizontalHeaderLabels(["ID", "Вакуумный насос", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"])
        self.maintenance_table.setColumnHidden(0, True)

    def on_vacuum_repair_table_click(self, row, col):
        self.vacuum_repair_table.clearSelection()
        self.vacuum_repair_table.selectRow(row)
        item_id = self.vacuum_repair_table.item(row, 0)
        if item_id:
            self.current_vacuum_repair_item_id = item_id.text()
            self.current_photo_path = None
            self.vacuum_repair_photo_label.setText("Выберите запись для просмотра фото")
            self.vacuum_repair_photo_label.setPixmap(QPixmap())
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute("SELECT manufacturer, model, serial_number FROM vacuum_pumps WHERE id = ?", (self.current_vacuum_repair_item_id,))
                    result = cursor.fetchone()
                    if result:
                        manufacturer, model, serial_number = result
                        manufacturer = manufacturer if manufacturer else "None"
                        model = model if model else ""
                        base_name = f"{manufacturer}_{model}_{serial_number}".replace("/", "_").replace("\\", "_")
                        for dir_path in [self.parent().vac_labels_dir, os.path.join(self.parent().project_dir, "RepairFoto")]:
                            for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                                filename = f"{base_name}{ext}"
                                file_path = os.path.join(dir_path, filename)
                                if os.path.exists(file_path):
                                    self.current_photo_path = file_path
                                    pixmap = QPixmap(file_path)
                                    if not pixmap.isNull():
                                        pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                                        self.vacuum_repair_photo_label.setPixmap(pixmap)
                                        return
                        self.vacuum_repair_photo_label.setText("Фото отсутствует")
            except Exception:
                self.vacuum_repair_photo_label.setText("Ошибка загрузки фото")

    def add_maintenance_record(self):
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT id, manufacturer, model, serial_number, equipment FROM vacuum_pumps')
                vacuum_pumps = cursor.fetchall()
                cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                maintenance_periods = cursor.fetchall()
                if not vacuum_pumps:
                    QMessageBox.critical(self, "Ошибка", "Нет доступных вакуумных насосов для добавления записи!")
                    return
                dialog = EditMaintenanceDialog(self, vacuum_pumps, maintenance_periods, {}, None, self.parent().conn)
                if dialog.exec_():
                    data = dialog.get_data()
                    if dialog.temp_maintenance_id:
                        update_vacuum_maintenance(
                            self.parent().conn,
                            dialog.temp_maintenance_id,
                            data["vacuum_pump_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            "",
                            data["repair_number"]
                        )
                    else:
                        add_vacuum_maintenance(
                            self.parent().conn,
                            data["vacuum_pump_id"],
                            data["maintenance_period_id"],
                            data["is_one_time"],
                            data["planned_date"],
                            data["materials"],
                            data["type"],
                            data["repair_number"]
                        )
                    self.update_maintenance_table()
                    self.update_vacuum_repair_table()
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
                    cursor.execute('SELECT id, manufacturer, model, serial_number, equipment FROM vacuum_pumps')
                    vacuum_pumps = cursor.fetchall()
                    cursor.execute('SELECT id, period, unit FROM maintenance_periods')
                    maintenance_periods = cursor.fetchall()
                    cursor.execute('''
                        SELECT vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number
                        FROM vacuum_maintenance WHERE id = ?
                    ''', (maintenance_id,))
                    current_data = cursor.fetchone()
                    if current_data:
                        current_data = {
                            "vacuum_pump_id": current_data[0],
                            "maintenance_period_id": current_data[1],
                            "is_one_time": current_data[2],
                            "planned_date": current_data[3],
                            "materials": current_data[4],
                            "type": current_data[5],
                            "repair_number": current_data[6]
                        }
                        dialog = EditMaintenanceDialog(self, vacuum_pumps, maintenance_periods, current_data, maintenance_id, self.parent().conn)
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
                                QMessageBox.critical(self, "Ошибка", f"Номер обслуживания {data['repair_number']} уже существует!")
                                return
                            update_vacuum_maintenance(
                                self.parent().conn,
                                maintenance_id,
                                data["vacuum_pump_id"],
                                data["maintenance_period_id"],
                                data["is_one_time"],
                                data["planned_date"],
                                data["materials"],
                                data["type"],
                                "",
                                data["repair_number"]
                            )
                            self.update_maintenance_table()
                            self.update_vacuum_repair_table()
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
                    delete_vacuum_maintenance(self.parent().conn, maintenance_id)
                    self.update_maintenance_table()
                    self.update_vacuum_repair_table()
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
            if table_name == "vacuum_repair_table":
                headers = ["ID", "Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
                if logicalIndex < len(headers):
                    header = headers[logicalIndex]
                    settings["tree_vacuum_repair_columns"] = settings.get("tree_vacuum_repair_columns", {})
                    settings["tree_vacuum_repair_columns"][header] = newSize
            elif table_name == "maintenance_table":
                headers = ["ID", "Вакуумный насос", "Периодичность", "Запланированная дата", "Материалы", "Тип", "Номер обслуживания"]
                if logicalIndex < len(headers):
                    header = headers[logicalIndex]
                    settings["maintenance_table_columns"] = settings.get("maintenance_table_columns", {})
                    settings["maintenance_table_columns"][header] = newSize
            if os.access(self.parent().settings_path, os.W_OK):
                with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def filter_vacuum_repair_table(self, column, text):
        self.update_vacuum_repair_table()
        if not text:
            return
        col_index = self.vacuum_repair_headers.index(column)
        for row in range(self.vacuum_repair_table.rowCount()):
            item = self.vacuum_repair_table.item(row, col_index + 1)
            if item and text.lower() not in item.text().lower():
                self.vacuum_repair_table.setRowHidden(row, True)
            else:
                self.vacuum_repair_table.setRowHidden(row, False)

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "vacuum_repair_window", window_settings)
        event.accept()

    def refresh_maintenance_table(self):
        self.update_maintenance_table()
        self.maintenance_table.repaint()
        QApplication.processEvents()