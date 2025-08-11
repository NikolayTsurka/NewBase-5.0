import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, QLabel, QApplication, QDialog, QComboBox, QPushButton, QMessageBox, QScrollArea, QDateEdit, QLineEdit, QFormLayout, QTableWidget, QTableWidgetItem, QFileDialog, QTextEdit
from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtCore import Qt, QDate, QTimer, QEvent
from settings import load_settings, save_settings
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from models import add_maintenance_history, update_equipment_maintenance, delete_equipment_maintenance, copy_equipment_maintenance_materials_to_history, update_maintenance_material, delete_maintenance_history_materials, delete_maintenance_history, check_maintenance_materials_availability, get_equipment_maintenance_materials, add_equipment_maintenance
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import subprocess
from shutil import copyfile
from vacuum_repair_window import VacuumRepairWindow
from equipment_repair_window import EquipmentRepairWindow

project_dir = os.path.dirname(os.path.abspath(__file__))
font_dir = os.path.join(project_dir, 'fonts')
use_dejavu = False
dejavu_fonts = ['DejaVuSans.ttf', 'DejaVuSans-Oblique.ttf', 'DejaVuSans-ExtraLight.ttf', 'DejaVuSansCondensed-Oblique.ttf', 'DejaVuSansCondensed-BoldOblique.ttf', 'DejaVuSansCondensed-Bold.ttf', 'DejaVuSansCondensed.ttf', 'DejaVuSans-BoldOblique.ttf', 'DejaVuSans-Bold.ttf']
for font_file in dejavu_fonts:
    font_path = os.path.join(font_dir, font_file)
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont(os.path.splitext(font_file)[0], font_path))
            use_dejavu = True
            break
        except Exception:
            pass

class YearSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выбор года")
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.setFixedSize(250, 150)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        label = QLabel("Выберите год для графика:", self)
        label.setStyleSheet("font: 12px Arial; color: #333;")
        layout.addWidget(label)
        self.year_combo = QComboBox(self)
        self.year_combo.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px;")
        years = [str(year) for year in range(2020, 2060)]
        self.year_combo.addItems(years)
        self.year_combo.setCurrentText("2025")
        layout.addWidget(self.year_combo)
        button_layout = QHBoxLayout()
        ok_button = QPushButton("ОК", self)
        ok_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 80px;")
        ok_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена", self)
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 80px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        layout.addStretch()

    def get_selected_year(self):
        return int(self.year_combo.currentText())

class EditMaterialDialog(QDialog):
    def __init__(self, parent=None, conn=None, material_id=None, material_name=None, part_number=None, current_quantity=None, unit=None, description=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать материал")
        self.conn = conn
        self.material_id = material_id
        self.setFixedSize(400, 250)
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.name_label = QLabel(material_name or "N/A", self)
        self.name_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        form_layout.addRow("Название:", self.name_label)
        self.part_number_label = QLabel(part_number or "N/A", self)
        self.part_number_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        form_layout.addRow("Артикул:", self.part_number_label)
        self.description_label = QLabel(description or "N/A", self)
        self.description_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        form_layout.addRow("Описание:", self.description_label)
        self.unit_label = QLabel(unit or "N/A", self)
        self.unit_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        form_layout.addRow("Ед. изм.:", self.unit_label)
        self.quantity_edit = QLineEdit(self)
        self.quantity_edit.setText(str(current_quantity) if current_quantity else "")
        self.quantity_edit.setPlaceholderText("Введите количество")
        self.quantity_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
        form_layout.addRow("Количество:", self.quantity_edit)
        layout.addLayout(form_layout)
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Сохранить")
        self.save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        self.quantity_edit.textChanged.connect(self.validate_input)

    def validate_input(self):
        quantity_text = self.quantity_edit.text().strip()
        try:
            quantity = float(quantity_text) if quantity_text else 0
            self.save_button.setEnabled(quantity > 0)
        except ValueError:
            self.save_button.setEnabled(False)

    def get_quantity(self):
        return self.quantity_edit.text()

class AddMaterialDialog(QDialog):
    def __init__(self, parent=None, conn=None, history_id=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить материал")
        self.conn = conn
        self.history_id = history_id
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
        self.warehouse_table = QTableWidget(5, 4, self)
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
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.warehouse_table)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        quantity_frame = QWidget()
        quantity_layout = QHBoxLayout(quantity_frame)
        quantity_label = QLabel("Количество:", quantity_frame)
        quantity_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.quantity_edit = QLineEdit(quantity_frame)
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
        except sqlite3.OperationalError:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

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
    def __init__(self, parent=None, history_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать материалы")
        self.history_id = history_id
        self.conn = conn
        layout = QVBoxLayout(self)
        self.materials_table = QTableWidget(0, 7, self)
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
        edit_button = QPushButton("Редактировать материал")
        edit_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        edit_button.clicked.connect(self.edit_material)
        delete_button = QPushButton("Удалить материал")
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.clicked.connect(self.delete_material)
        save_button = QPushButton("Сохранить")
        save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        save_button.clicked.connect(self.accept)
        button_layout.addWidget(add_button)
        button_layout.addWidget(edit_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(save_button)
        layout.addLayout(button_layout)
        self.update_materials_table()

    def update_materials_table(self):
        self.materials_table.setRowCount(0)
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT mhm.id, w.apex, w.name, w.part_number, mhm.quantity, w.unit, w.description
                    FROM maintenance_history_materials mhm
                    JOIN warehouse w ON mhm.warehouse_id = w.id
                    WHERE mhm.history_id = ?
                ''', (self.history_id,))
                rows = cursor.fetchall()
                self.materials_table.setRowCount(len(rows))
                for row, item in enumerate(rows):
                    for col, value in enumerate(item):
                        table_item = QTableWidgetItem(str(value) if value else "")
                        table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                        self.materials_table.setItem(row, col, table_item)
        except sqlite3.OperationalError:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def on_materials_table_click(self, row, col):
        self.materials_table.selectRow(row)

    def add_material(self):
        if not self.history_id:
            QMessageBox.critical(self, "Ошибка", "Не указан ID записи истории!")
            return
        dialog = AddMaterialDialog(self, self.conn, self.history_id)
        if dialog.exec_():
            data = dialog.get_selected_data()
            try:
                quantity_text = data["quantity"].strip()
                warehouse_id = data["warehouse_id"]
                if not quantity_text:
                    raise ValueError("Количество не может быть пустым!")
                if not warehouse_id:
                    raise ValueError("Материал не выбран!")
                quantity = float(quantity_text)
                if quantity <= 0:
                    raise ValueError("Количество должно быть положительным!")
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('''
                        INSERT INTO maintenance_history_materials (history_id, warehouse_id, quantity)
                        VALUES (?, ?, ?)
                    ''', (self.history_id, warehouse_id, quantity))
                    self.conn.commit()
                self.update_materials_table()
            except ValueError:
                QMessageBox.critical(self, "Ошибка", "Ошибка ввода данных!")
            except sqlite3.Error:
                QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def edit_material(self):
        selected_items = self.materials_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите материал для редактирования!")
            return
        row = selected_items[0].row()
        material_id = self.materials_table.item(row, 0).text()
        material_name = self.materials_table.item(row, 2).text()
        part_number = self.materials_table.item(row, 3).text()
        quantity_text = self.materials_table.item(row, 4).text()
        unit = self.materials_table.item(row, 5).text()
        description = self.materials_table.item(row, 6).text()
        try:
            current_quantity = float(quantity_text)
            dialog = EditMaterialDialog(self, self.conn, material_id, material_name, part_number, current_quantity, unit, description)
            if dialog.exec_():
                new_quantity_text = dialog.get_quantity().strip()
                if not new_quantity_text:
                    raise ValueError("Количество не может быть пустым!")
                new_quantity = float(new_quantity_text)
                if new_quantity <= 0:
                    raise ValueError("Количество должно быть положительным!")
                update_maintenance_material(self.conn, material_id, new_quantity)
                self.update_materials_table()
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "Ошибка ввода данных!")
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def delete_material(self):
        selected_items = self.materials_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите материал для удаления!")
            return
        row = selected_items[0].row()
        material_id = self.materials_table.item(row, 0).text()
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('DELETE FROM maintenance_history_materials WHERE id = ?', (material_id,))
                self.conn.commit()
            self.update_materials_table()
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

class CloseMaintenanceDialog(QDialog):
    def __init__(self, parent=None, record_id=None, equipment=None, day=None, manufacturer=None, serial_number=None, release_year=None, planned_date=None, type=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Действия с записью")
        self.record_id = record_id
        self.equipment = equipment
        self.manufacturer = manufacturer
        self.serial_number = serial_number
        self.conn = conn
        self.maintenance_type = type
        self.original_repair_number = None
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.setMinimumSize(500, 300)
        self.resize(500, 600)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        equipment_text = equipment
        label_text = f"Действия с текущей записью ремонта/обслуживания оборудования:\n{equipment_text} ({serial_number}), {manufacturer} {release_year}"
        label = QLabel(label_text, self)
        label.setStyleSheet("font: bold 14px Arial; color: #2196F3; padding: 10px; background-color: #ffffff; border: 1px solid #ccc; border-radius: 3px; text-align: center;")
        label.setAlignment(Qt.AlignCenter)
        label.setWordWrap(True)
        layout.addWidget(label)
        form_layout = QFormLayout()
        self.planned_date_label = QLabel(planned_date if planned_date else "Не указана", self)
        self.planned_date_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        form_layout.addRow("Запланированная дата:", self.planned_date_label)
        self.close_date_edit = QDateEdit()
        self.close_date_edit.setCalendarPopup(True)
        self.close_date_edit.setDisplayFormat("dd.MM.yyyy")
        self.close_date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Дата закрытия:", self.close_date_edit)
        self.employee_combo = QComboBox()
        self.employee_combo.addItem("")
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('SELECT id, name FROM employees')
                employees = cursor.fetchall()
            for emp_id, emp_name in employees:
                self.employee_combo.addItem(emp_name, emp_id)
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка загрузки сотрудников!")
        form_layout.addRow("Сотрудник:", self.employee_combo)
        self.materials_button = QPushButton("Редактировать материалы")
        self.materials_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        self.materials_button.clicked.connect(self.edit_materials)
        form_layout.addRow("Материалы:", self.materials_button)
        self.photo_button = QPushButton("Редактировать фото")
        self.photo_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #ff9800; color: white; border-radius: 3px; min-width: 150px;")
        self.photo_button.clicked.connect(self.edit_photos)
        form_layout.addRow("Фотографии:", self.photo_button)
        self.comments_button = QPushButton("Добавить комментарий")
        self.comments_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #ff9800; color: white; border-radius: 3px; min-width: 150px;")
        self.comments_button.clicked.connect(self.toggle_comments)
        form_layout.addRow("Комментарий:", self.comments_button)
        self.scroll_area = QScrollArea()
        self.scroll_area.setStyleSheet("border: none; background-color: #ffffff;")
        self.scroll_area.setWidgetResizable(True)
        self.comments_edit = QTextEdit()
        self.comments_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-height: 100px;")
        self.comments_edit.setMaximumWidth(450)
        self.comments_edit.setPlaceholderText("Введите комментарий")
        self.scroll_area.setWidget(self.comments_edit)
        self.comments_edit.hide()
        form_layout.addRow("", self.scroll_area)
        self.save_comment_button = QPushButton("Сохранить комментарий")
        self.save_comment_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        self.save_comment_button.hide()
        self.save_comment_button.clicked.connect(self.save_comment)
        form_layout.addRow("", self.save_comment_button)
        layout.addLayout(form_layout)
        button_layout = QVBoxLayout()
        close_repair_button = QPushButton("Закрыть ремонт")
        close_repair_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        close_repair_button.clicked.connect(self.close_repair)
        self.print_order_button = QPushButton("Распечатать заказ/наряд")
        self.print_order_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        self.print_order_button.clicked.connect(self.print_order)
        reschedule_button = QPushButton("Назначить другую дату ремонта/обслуживания")
        reschedule_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #ff9800; color: white; border-radius: 3px; min-width: 150px;")
        reschedule_button.clicked.connect(self.show_reschedule_calendar)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 150px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(close_repair_button)
        button_layout.addWidget(self.print_order_button)
        button_layout.addWidget(reschedule_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        layout.addStretch()
        self.repair_id = None
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('SELECT repair_id FROM equipment_maintenance WHERE id = ?', (self.record_id,))
                result = cursor.fetchone()
                if result:
                    self.repair_id = result[0]
                cursor.execute('SELECT repair_number FROM equipment_maintenance WHERE id = ?', (self.record_id,))
                repair_number_result = cursor.fetchone()
                if repair_number_result and repair_number_result[0] is not None:
                    self.original_repair_number = repair_number_result[0]
                cursor.execute('PRAGMA table_info(equipment_maintenance)')
                columns = [info[1] for info in cursor.fetchall()]
                if 'comments' in columns:
                    cursor.execute('SELECT comments FROM equipment_maintenance WHERE id = ?', (self.record_id,))
                    comment_result = cursor.fetchone()
                    if comment_result and comment_result[0]:
                        self.comments_edit.setText(comment_result[0])
                else:
                    QMessageBox.warning(self, "Предупреждение", "Колонка 'comments' не найдена в таблице equipment_maintenance. Выполните SQL: ALTER TABLE equipment_maintenance ADD COLUMN comments TEXT;")
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка загрузки данных!")

    def toggle_comments(self):
        is_visible = not self.comments_edit.isVisible()
        self.comments_edit.setVisible(is_visible)
        self.save_comment_button.setVisible(is_visible)
        if is_visible:
            max_height = self.parent().height() if self.parent() else 600
            max_width = self.parent().width() if self.parent() else 500
            self.resize(min(max_width, 500), min(max_height, 600))
            self.comments_edit.setFocus()

    def save_comment(self):
        if not self.record_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить запись для сохранения комментария!")
            return
        comment = self.comments_edit.toPlainText().strip()
        if not comment:
            QMessageBox.warning(self, "Предупреждение", "Комментарий не может быть пустым!")
            return
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('PRAGMA table_info(equipment_maintenance)')
                columns = [info[1] for info in cursor.fetchall()]
                if 'comments' not in columns:
                    cursor.execute('ALTER TABLE equipment_maintenance ADD COLUMN comments TEXT')
                cursor.execute('UPDATE equipment_maintenance SET comments = ? WHERE id = ?', (comment, self.record_id))
                self.conn.commit()
            QMessageBox.information(self, "Успех", "Комментарий сохранён!")
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def edit_materials(self):
        if not self.repair_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить оборудование для записи!")
            return
        try:
            with self.conn:
                cursor = self.conn.cursor()
                equipment_text = f"{self.equipment} ({self.serial_number}) {self.manufacturer}"
                cursor.execute('''
                    INSERT INTO maintenance_history (repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (self.repair_id, equipment_text, self.maintenance_type, QDate.currentDate().toString("yyyy-MM-dd"), None, "", "", self.record_id))
                self.history_id = cursor.lastrowid
                copy_equipment_maintenance_materials_to_history(self.conn, self.record_id, self.history_id)
                self.conn.commit()

            dialog = EditMaterialsDialog(self, self.history_id, self.conn)
            if dialog.exec_():
                cursor.execute('''
                    SELECT w.apex, w.name, mhm.quantity, w.unit, w.part_number, w.description
                    FROM maintenance_history_materials mhm
                    JOIN warehouse w ON mhm.warehouse_id = w.id
                    WHERE mhm.history_id = ?
                ''', (self.history_id,))
                materials = cursor.fetchall()
                cursor.execute('DELETE FROM equipment_maintenance_materials WHERE maintenance_id = ?', (self.record_id,))
                for apex, name, quantity, unit, part_number, description in materials:
                    cursor.execute('''
                        SELECT id FROM warehouse WHERE apex = ? AND name = ? AND part_number = ? AND description = ?
                    ''', (apex, name, part_number, description))
                    result = cursor.fetchone()
                    if result:
                        warehouse_id = result[0]
                        cursor.execute('''
                            INSERT INTO equipment_maintenance_materials (maintenance_id, warehouse_id, quantity)
                            VALUES (?, ?, ?)
                        ''', (self.record_id, warehouse_id, quantity))
                    else:
                        QMessageBox.warning(self, "Предупреждение", f"Материал '{name}' не найден в складе. Пропущен.")
                self.conn.commit()

            delete_maintenance_history_materials(self.conn, self.history_id)
            delete_maintenance_history(self.conn, self.history_id)

            self.parent().refresh_schedule()
            vacuum_window = self.parent().parent().findChild(VacuumRepairWindow)
            if vacuum_window:
                vacuum_window.update_maintenance_table()
                vacuum_window.update_vacuum_repair_table()
            equipment_window = self.parent().parent().findChild(EquipmentRepairWindow)
            if equipment_window:
                equipment_window.update_maintenance_table()

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
        except TypeError as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка данных: Возможно, материал не найден в складе. {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def edit_photos(self):
        if not self.repair_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить оборудование для записи!")
            return
        dialog = PhotoManagementDialog(self, self.conn, self.record_id, project_dir=self.parent().parent().project_dir)
        if dialog.exec_():
            self.parent().refresh_schedule()

    def show_reschedule_calendar(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Выбрать новую дату")
        dialog.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        dialog.setFixedSize(300, 150)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        self.reschedule_date_edit = QDateEdit(dialog)
        self.reschedule_date_edit.setCalendarPopup(True)
        self.reschedule_date_edit.setDisplayFormat("dd.MM.yyyy")
        self.reschedule_date_edit.setDate(QDate.currentDate())
        layout.addWidget(self.reschedule_date_edit)
        button_layout = QHBoxLayout()
        ok_button = QPushButton("ОК", dialog)
        ok_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 80px;")
        ok_button.clicked.connect(lambda: self.reschedule_repair(dialog))
        cancel_button = QPushButton("Отмена", dialog)
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 80px;")
        cancel_button.clicked.connect(dialog.reject)
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        dialog.exec_()

    def reschedule_repair(self, dialog):
        if not self.repair_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить оборудование для записи!")
            return
        new_planned_date = self.reschedule_date_edit.date().toString("yyyy-MM-dd")
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT repair_id, maintenance_period_id, is_one_time, materials, type, repair_number
                    FROM equipment_maintenance
                    WHERE id = ?
                ''', (self.record_id,))
                maintenance_data = cursor.fetchone()
                if not maintenance_data:
                    raise ValueError("Запись не найдена!")
                repair_id, maintenance_period_id, is_one_time, materials, maintenance_type, repair_number = maintenance_data
                update_equipment_maintenance(
                    self.conn,
                    self.record_id,
                    repair_id,
                    maintenance_period_id,
                    is_one_time,
                    new_planned_date,
                    materials,
                    maintenance_type,
                    repair_number
                )
            try:
                self.parent().refresh_schedule()
                self.parent().parent().refresh_maintenance_history()
                vacuum_window = self.parent().parent().findChild(VacuumRepairWindow)
                if vacuum_window:
                    vacuum_window.update_maintenance_table()
                    vacuum_window.update_vacuum_repair_table()
                equipment_window = self.parent().parent().findChild(EquipmentRepairWindow)
                if equipment_window:
                    equipment_window.update_maintenance_table()
                QMessageBox.information(self, "Успех", "Дата ремонта/обслуживания изменена и график обновлён!")
            except AttributeError:
                pass
            dialog.accept()
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "Ошибка данных!")
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def close_repair(self):
        if not self.repair_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить оборудование для записи!")
            return
        close_date = self.close_date_edit.date().toString("yyyy-MM-dd")
        employee_id = self.employee_combo.currentData()
        equipment_text = f"{self.equipment} ({self.serial_number}) {self.manufacturer}"
        materials_text = ", ".join([f"{name} (P/N {part_number or 'N/A'}, {description or 'N/A'}): {quantity} {unit}" for apex, name, quantity, unit, part_number, description in self.get_materials()]) if self.get_materials() else ""
        comments = self.comments_edit.toPlainText().strip()
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT maintenance_period_id, is_one_time, repair_number
                    FROM equipment_maintenance
                    WHERE id = ?
                ''', (self.record_id,))
                result = cursor.fetchone()
                if not result:
                    raise ValueError("Запись не найдена!")
                maintenance_period_id, is_one_time, current_repair_number = result
                repair_number = self.original_repair_number if self.original_repair_number is not None else current_repair_number
                add_maintenance_history(
                    self.conn,
                    None,
                    self.repair_id,
                    equipment_text,
                    self.maintenance_type,
                    close_date,
                    employee_id,
                    materials_text,
                    comments,
                    repair_number
                )
                cursor.execute('SELECT MAX(id) FROM maintenance_history')
                history_id = cursor.fetchone()[0]
                copy_equipment_maintenance_materials_to_history(self.conn, self.record_id, history_id)
                if maintenance_period_id is None or is_one_time:
                    delete_equipment_maintenance(self.conn, self.record_id)
                else:
                    new_planned_date = self.calculate_new_planned_date(close_date, maintenance_period_id)
                    cursor.execute('''
                        SELECT repair_id, materials, type
                        FROM equipment_maintenance
                        WHERE id = ?
                    ''', (self.record_id,))
                    repair_id, materials, maintenance_type = cursor.fetchone()
                    new_repair_number = self.generate_first_free_repair_number()
                    cursor.execute('''
                        INSERT INTO equipment_maintenance (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (repair_id, maintenance_period_id, is_one_time, new_planned_date, materials, maintenance_type, new_repair_number))
                    new_maintenance_id = cursor.lastrowid
                    cursor.execute('''
                        SELECT warehouse_id, quantity
                        FROM equipment_maintenance_materials
                        WHERE maintenance_id = ?
                    ''', (self.record_id,))
                    materials_data = cursor.fetchall()
                    for warehouse_id, quantity in materials_data:
                        cursor.execute('''
                            INSERT INTO equipment_maintenance_materials (maintenance_id, warehouse_id, quantity)
                            VALUES (?, ?, ?)
                        ''', (new_maintenance_id, warehouse_id, quantity))
                    delete_equipment_maintenance(self.conn, self.record_id)
                self.conn.commit()
            try:
                self.parent().refresh_schedule()
                self.parent().parent().refresh_maintenance_history()
                vacuum_window = self.parent().parent().findChild(VacuumRepairWindow)
                if vacuum_window:
                    vacuum_window.update_maintenance_table()
                    vacuum_window.update_vacuum_repair_table()
                equipment_window = self.parent().parent().findChild(EquipmentRepairWindow)
                if equipment_window:
                    equipment_window.update_maintenance_table()
                QMessageBox.information(self, "Успех", "Ремонт/обслуживание закрыто и график обновлён!")
            except AttributeError:
                pass
            self.accept()
        except ValueError:
            QMessageBox.critical(self, "Ошибка", "Ошибка данных!")
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка базы данных!")

    def get_materials(self):
        materials = []
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT w.apex, w.name, emm.quantity, w.unit, w.part_number, w.description
                    FROM equipment_maintenance_materials emm
                    JOIN warehouse w ON emm.warehouse_id = w.id
                    WHERE emm.maintenance_id = ?
                ''', (self.record_id,))
                materials = cursor.fetchall()
        except sqlite3.Error:
            pass
        return materials

    def calculate_new_planned_date(self, close_date, maintenance_period_id):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('SELECT period, unit FROM maintenance_periods WHERE id = ?', (maintenance_period_id,))
                result = cursor.fetchone()
                if not result:
                    return close_date
                period, unit = result
                close_date_dt = datetime.strptime(close_date, '%Y-%m-%d')
                if unit == "Час":
                    new_date = close_date_dt
                elif unit == "День":
                    new_date = close_date_dt + timedelta(days=period)
                elif unit == "Месяц":
                    new_date = close_date_dt + relativedelta(months=period)
                elif unit == "Год":
                    new_date = close_date_dt + relativedelta(years=period)
                else:
                    new_date = close_date_dt
                return new_date.strftime('%Y-%m-%d')
        except sqlite3.Error:
            return close_date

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

    def print_order(self):
        if not self.repair_id:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить оборудование для записи!")
            return
        materials = self.get_materials()
        output_dir = os.path.join(self.parent().parent().project_dir, "Reports")
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('SELECT repair_number FROM equipment_maintenance WHERE id = ?', (self.record_id,))
                repair_number_result = cursor.fetchone()
                repair_number = repair_number_result[0] if repair_number_result and repair_number_result[0] is not None else self.record_id
        except sqlite3.Error:
            repair_number = self.record_id
        filename = f"Order_Naryad_{repair_number}_{timestamp}.pdf"
        filepath = os.path.join(output_dir, filename)
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        font_name = 'DejaVuSans' if use_dejavu else 'Helvetica'
        normal_style = ParagraphStyle(name='Normal', fontName=font_name, fontSize=9, leading=12)
        material_style = ParagraphStyle(name='Material', fontName=font_name, fontSize=8, leading=10, wordWrap='CJK')
        title_style = ParagraphStyle(name='Title', fontName=font_name, fontSize=14, alignment=1, spaceAfter=20)
        date_style = ParagraphStyle(name='Date', fontName=font_name, fontSize=10, alignment=2)
        elements = []
        equipment_text = f"{self.equipment} ({self.serial_number}) {self.manufacturer}"
        title_with_number = f"Заказ/Наряд на обслуживание/ремонт №{repair_number}"
        current_date = datetime.now().strftime("%Y.%m.%d")
        elements.append(Paragraph(f"Дата печати: {current_date}", date_style))
        elements.append(Paragraph(title_with_number, title_style))
        data = [
            ["", ""],
            ["Оборудование", Paragraph(equipment_text, normal_style)],
            ["Тип обслуживания", Paragraph(self.maintenance_type, normal_style)],
            ["Запланированная дата", Paragraph(self.planned_date_label.text(), normal_style)],
            ["Сотрудник", Paragraph(self.employee_combo.currentText() or "Не указан", normal_style)],
            ["Комментарий", Paragraph(self.comments_edit.toPlainText().strip() or "Отсутствует", normal_style)]
        ]
        table = Table(data, colWidths=[130, 370])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.beige),
            ('FONTNAME', (0, 0), (-1, -1), font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        table._argH = [None] * len(data)
        elements.append(table)
        elements.append(Spacer(1, 15))
        materials_data = [["APEX", "Название", "Артикул", "Количество", "Ед. изм.", "Описание"]]
        if materials:
            for apex, name, quantity, unit, part_number, description in materials:
                materials_data.append([
                    Paragraph(apex or "N/A", material_style),
                    Paragraph(name or "", material_style),
                    Paragraph(part_number or "N/A", material_style),
                    Paragraph(str(quantity), material_style),
                    Paragraph(unit or "", material_style),
                    Paragraph(description or "N/A", material_style)
                ])
        else:
            materials_data.append([
                Paragraph("Нет данных", material_style),
                Paragraph("", material_style),
                Paragraph("", material_style),
                Paragraph("", material_style),
                Paragraph("", material_style),
                Paragraph("", material_style)
            ])
        elements.append(Paragraph("Материалы", normal_style))
        materials_table = Table(materials_data, colWidths=[60, 100, 75, 50, 50, 150])
        materials_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        materials_table._argH = [None] * len(materials_data)
        table_width, table_height = materials_table.wrap(doc.width, doc.height)
        if table_height > doc.height - 72:
            from reportlab.platypus import KeepTogether
            elements.append(KeepTogether(materials_table))
        else:
            elements.append(materials_table)
        doc.build(elements)
        try:
            if os.name == 'nt':
                os.startfile(filepath)
            elif os.name == 'posix':
                subprocess.call(('xdg-open', filepath))
        except Exception:
            QMessageBox.information(self, "Успех", f"Заказ/наряд сохранён в {filepath}, но не удалось открыть файл автоматически!")

class PhotoManagementDialog(QDialog):
    def __init__(self, parent=None, conn=None, maintenance_id=None, project_dir=None):
        super().__init__(parent)
        self.conn = conn
        self.maintenance_id = maintenance_id
        self.setWindowTitle("Управление фотографиями ремонта")
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.setFixedSize(800, 500)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        self.photo_dir = os.path.join(project_dir, "RepairFoto", f"repair_{self.maintenance_id}")
        if not os.path.exists(self.photo_dir):
            os.makedirs(self.photo_dir)
        self.row1_container = QWidget()
        self.row1_layout = QHBoxLayout(self.row1_container)
        self.row1_layout.setSpacing(10)
        self.row1_layout.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.row1_container)
        self.row2_container = QWidget()
        self.row2_layout = QHBoxLayout(self.row2_container)
        self.row2_layout.setSpacing(10)
        self.row2_layout.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.row2_container)
        button_frame = QWidget()
        button_layout = QHBoxLayout(button_frame)
        add_button = QPushButton("Добавить фото")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        add_button.clicked.connect(self.add_photo)
        remove_button = QPushButton("Удалить фото")
        remove_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px;")
        remove_button.clicked.connect(self.remove_photo)
        save_button = QPushButton("Сохранить")
        save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px;")
        save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #666; color: white; border-radius: 3px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(add_button)
        button_layout.addWidget(remove_button)
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addWidget(button_frame)
        self.selected_photo = None
        self.load_photos()
        self.update_icons()

    def load_photos(self):
        self.photos = []
        for filename in os.listdir(self.photo_dir):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                self.photos.append(os.path.join(self.photo_dir, filename))

    def update_icons(self):
        for i in reversed(range(self.row1_layout.count())):
            widget = self.row1_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        for i in reversed(range(self.row2_layout.count())):
            widget = self.row2_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        for label in self.row1_container.findChildren(ClickableLabel) + self.row2_container.findChildren(ClickableLabel):
            label.setStyleSheet("border: 1px solid #ccc; border-radius: 5px;")
        max_icons_per_row = 5
        for i in range(min(len(self.photos), 10)):
            pixmap = QPixmap(self.photos[i])
            if not pixmap.isNull():
                pixmap = pixmap.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                label = ClickableLabel(self, self)
                label.setPixmap(pixmap)
                label.setFixedSize(100, 100)
                label.setStyleSheet("border: 1px solid #ccc; border-radius: 5px;")
                label.setProperty("photo_path", self.photos[i])
                label.installEventFilter(self)
                if i < max_icons_per_row:
                    self.row1_layout.addWidget(label)
                else:
                    self.row2_layout.addWidget(label)
        for i in range(len(self.photos), max_icons_per_row):
            placeholder = QLabel(self)
            placeholder.setFixedSize(100, 100)
            placeholder.setStyleSheet("border: 1px dashed #ccc; border-radius: 5px; background-color: #f0f0f0;")
            self.row1_layout.addWidget(placeholder)
        for i in range(max(0, len(self.photos) - max_icons_per_row), max_icons_per_row):
            placeholder = QLabel(self)
            placeholder.setFixedSize(100, 100)
            placeholder.setStyleSheet("border: 1px dashed #ccc; border-radius: 5px; background-color: #f0f0f0;")
            self.row2_layout.addWidget(placeholder)

    def eventFilter(self, obj, event):
        if isinstance(obj, ClickableLabel) and event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            for label in self.row1_container.findChildren(ClickableLabel) + self.row2_container.findChildren(ClickableLabel):
                label.setStyleSheet("border: 1px solid #ccc; border-radius: 5px;")
            if obj.property("photo_path") in self.photos:
                obj.setStyleSheet("border: 2px solid #f44336; border-radius: 5px;")
                self.selected_photo = obj.property("photo_path")
            return True
        return super().eventFilter(obj, event)

    def add_photo(self):
        if len(self.photos) >= 10:
            QMessageBox.warning(self, "Предупреждение", "Максимум 10 фотографий!")
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите фото", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            filename = f"photo_{len(self.photos) + 1}{os.path.splitext(file_path)[1]}"
            dest_path = os.path.join(self.photo_dir, filename)
            try:
                copyfile(file_path, dest_path)
                self.photos.append(dest_path)
                self.update_icons()
            except Exception:
                QMessageBox.critical(self, "Ошибка", "Не удалось добавить фото!")

    def remove_photo(self):
        if self.selected_photo and self.selected_photo in self.photos:
            self.photos.remove(self.selected_photo)
            try:
                os.remove(self.selected_photo)
                self.selected_photo = None
                self.update_icons()
            except Exception:
                QMessageBox.critical(self, "Ошибка", "Не удалось удалить фото!")
        else:
            QMessageBox.warning(self, "Предупреждение", "Выберите фото для удаления! Нажмите на фото для выделения.")

    def open_fullscreen_photo(self, event, photo_path):
        if event.type() == QEvent.MouseButtonDblClick:
            self.fullscreen_window = FullScreenPhotoWindow(photo_path, self)
            self.fullscreen_window.exec_()

    def accept(self):
        super().accept()

class ClickableLabel(QLabel):
    def __init__(self, parent=None, dialog=None):
        super().__init__(parent)
        self.dialog = dialog
        self.setProperty("photo_path", None)

    def mouseDoubleClickEvent(self, event):
        if event.type() == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton:
            photo_path = self.property("photo_path")
            if photo_path and self.dialog:
                self.dialog.open_fullscreen_photo(event, photo_path)
        super().mouseDoubleClickEvent(event)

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
        if photo_path and os.path.exists(self.photo_path):
            pixmap = QPixmap(self.photo_path)
            if not pixmap.isNull():
                screen_size = QApplication.primaryScreen().availableGeometry().size()
                pixmap = pixmap.scaled(screen_size.width() - 20, screen_size.height() - 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.photo_label.setPixmap(pixmap)
                self.photo_label.setProperty("photo_path", self.photo_path)
        else:
            self.photo_label.setText("Фото отсутствует")
        self.photo_label.setMouseTracking(True)
        layout.addWidget(self.photo_label)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()

class EquipmentPyScheduleWindow(QMainWindow):
    def __init__(self, parent=None, year=2025):
        super().__init__(parent)
        self.year = year
        self.setWindowTitle(f"Графики обслуживания оборудования ({self.year})")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("equipment_pyschedule_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        self.layout = QHBoxLayout(self.central_widget)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(10)
        self.months = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
        self.month_data = {i + 1: [] for i in range(12)}
        self.scroll_areas = []
        self.update_schedule()
        QTimer.singleShot(0, self.showMaximized)

    def update_schedule(self):
        for i in reversed(range(self.layout.count())):
            widget = self.layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        self.month_data = {i + 1: [] for i in range(12)}
        self.scroll_areas = []
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('''
                    SELECT em.id, em.planned_date, r.equipment_name, r.manufacturer, r.serial_number, r.release_year, em.type, em.repair_number
                    FROM equipment_maintenance em
                    JOIN repairs r ON em.repair_id = r.id
                    WHERE strftime('%Y', em.planned_date) = ?
                ''', (str(self.year),))
                maintenance_data = cursor.fetchall()
        except sqlite3.Error:
            QMessageBox.critical(self, "Ошибка", "Ошибка загрузки данных!")
            return
        if not maintenance_data:
            QMessageBox.warning(self, "Предупреждение", f"Нет запланированных обслуживаний для {self.year} года")
        for record_id, planned_date, equipment_name, manufacturer, serial_number, release_year, maintenance_type, repair_number in maintenance_data:
            try:
                date = datetime.strptime(planned_date, '%Y-%m-%d')
                if date.year == self.year:
                    month = date.month
                    day = date.day
                    equipment_display = equipment_name
                    materials_text = self.get_materials_text(record_id)
                    has_materials = check_maintenance_materials_availability(self.parent().conn, record_id)
                    self.month_data[month].append((record_id, equipment_display, day, manufacturer, serial_number, release_year, planned_date, maintenance_type, materials_text, has_materials, repair_number))
            except ValueError:
                continue
        for i in range(12):
            section = QWidget()
            section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd; border-radius: 5px;")
            section.setMinimumWidth(100)
            section_layout = QVBoxLayout(section)
            label = QLabel(f"{self.months[i]} {self.year}", section)
            label.setStyleSheet("font: bold 12px Arial; padding: 10px; color: #333;")
            label.setAlignment(Qt.AlignCenter)
            section_layout.addWidget(label)
            scroll_content = QWidget()
            scroll_layout = QVBoxLayout(scroll_content)
            scroll_layout.setSpacing(2)
            for record_id, equipment, day, manufacturer, serial_number, release_year, planned_date, maintenance_type, materials_text, has_materials, repair_number in self.month_data[i + 1]:
                event_widget = QWidget()
                event_layout = QHBoxLayout(event_widget)
                event_layout.setContentsMargins(0, 0, 0, 0)
                event_layout.setSpacing(2)
                event_label = QLabel(f"{equipment} {day}", event_widget)
                if maintenance_type == "Обслуживание по счетчику":
                    bg_color = "#ffeb3b"
                else:
                    bg_color = "#4CAF50" if has_materials else "#f44336"
                event_label.setStyleSheet(f"font: 11px Arial; padding: 8px; background-color: {bg_color}; border: 1px solid #ccc; border-radius: 3px; margin: 2px; min-height: 30px; min-width: 80px; color: #ffffff;")
                event_label.setAlignment(Qt.AlignCenter)
                event_label.setWordWrap(True)
                event_label.setProperty("record_id", record_id)
                event_label.setProperty("equipment", equipment)
                event_label.setProperty("day", day)
                event_label.setProperty("manufacturer", manufacturer)
                event_label.setProperty("serial_number", serial_number)
                event_label.setProperty("release_year", release_year)
                event_label.setProperty("planned_date", planned_date)
                event_label.setProperty("maintenance_type", maintenance_type)
                event_label.setProperty("repair_number", repair_number)
                event_label.mousePressEvent = lambda event, label=event_label: self.on_event_label_click(event, label)
                event_label.setMouseTracking(True)
                event_layout.addWidget(event_label)
                scroll_layout.addWidget(event_widget)
            scroll_layout.addStretch()
            scroll_area = QScrollArea()
            scroll_area.setStyleSheet("border: none;")
            scroll_area.setWidget(scroll_content)
            scroll_area.setWidgetResizable(True)
            scroll_area.setMinimumHeight(200)
            section_layout.addWidget(scroll_area)
            self.scroll_areas.append(scroll_area)
            self.layout.addWidget(section, stretch=1)
            if i < 11:
                line = QFrame()
                line.setFrameShape(QFrame.VLine)
                line.setStyleSheet("border: 1px solid #ccc;")
                line.setFixedWidth(2)
                self.layout.addWidget(line)
        self.layout.activate()
        self.central_widget.updateGeometry()

    def get_materials_text(self, maintenance_id):
        materials = get_equipment_maintenance_materials(self.parent().conn, maintenance_id)
        return ", ".join([f"{m[1]} (P/N {m[2] or 'N/A'}): {m[3]} {m[4]}" for m in materials]) if materials else ""

    def refresh_schedule(self):
        self.update_schedule()

    def on_event_label_click(self, event, label):
        if event.button() == Qt.LeftButton:
            record_id = label.property("record_id")
            equipment = label.property("equipment")
            day = label.property("day")
            manufacturer = label.property("manufacturer")
            serial_number = label.property("serial_number")
            release_year = label.property("release_year")
            planned_date = label.property("planned_date")
            maintenance_type = label.property("maintenance_type")
            repair_number = label.property("repair_number")
            dialog = CloseMaintenanceDialog(self, record_id, equipment, day, manufacturer, serial_number, release_year, planned_date, maintenance_type, self.parent().conn)
            dialog.exec_()

    def open_photo_management(self, record_id):
        dialog = PhotoManagementDialog(self, self.parent().conn, record_id, project_dir=self.parent().parent().project_dir)
        if dialog.exec_():
            self.refresh_schedule()

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "equipment_pyschedule_window", window_settings)
        event.accept()