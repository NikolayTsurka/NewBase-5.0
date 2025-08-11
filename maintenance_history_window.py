import json
import sqlite3
import os
from datetime import datetime
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QTableWidget, QTableWidgetItem, QLineEdit, QPushButton, QDialog, QComboBox, QDateEdit, QMessageBox, QFormLayout, QApplication, QHeaderView, QTextEdit, QLabel
from PyQt5.QtCore import Qt, QDate, QSize
from PyQt5.QtGui import QIcon, QPixmap, QDoubleValidator, QBrush, QColor
from settings import load_settings, save_settings
from models import get_maintenance_history, update_maintenance_history, delete_maintenance_history, add_maintenance_history, get_material_prices, update_material_prices
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from vacuum_pyschedule_window import PhotoManagementDialog, ClickableLabel, FullScreenPhotoWindow
import subprocess
import shutil
from utils import add_photo
from io import BytesIO
from PIL import Image as PILImage

# Реєстрація шрифтів
project_dir = os.path.dirname(os.path.abspath(__file__))
font_dir = os.path.join(project_dir, 'fonts')
use_dejavu = False
default_font = 'Helvetica'

dejavu_fonts = [
    'DejaVuSans.ttf',
    'DejaVuSans-Oblique.ttf',
    'DejaVuSans-ExtraLight.ttf',
    'DejaVuSansCondensed-Oblique.ttf',
    'DejaVuSansCondensed-BoldOblique.ttf',
    'DejaVuSansCondensed-Bold.ttf',
    'DejaVuSansCondensed.ttf',
    'DejaVuSans-BoldOblique.ttf',
    'DejaVuSans-Bold.ttf'
]

for font_file in dejavu_fonts:
    font_path = os.path.join(font_dir, font_file)
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont(os.path.splitext(font_file)[0], font_path))
            use_dejavu = True
            default_font = 'DejaVuSans'
            break
        except Exception:
            continue
    else:
        continue

if not use_dejavu:
    arial_path = r'c:\Windows\Fonts\arial.ttf'
    if os.path.exists(arial_path):
        try:
            pdfmetrics.registerFont(TTFont('Arial', arial_path))
            default_font = 'Arial'
        except Exception:
            pass
    else:
        pass

class CommentEditDialog(QDialog):
    def __init__(self, parent=None, history_id=None, comment=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать комментарий")
        self.history_id = history_id
        self.conn = conn
        self.setMinimumSize(400, 300)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        self.comment_edit = QTextEdit(self)
        self.comment_edit.setStyleSheet("font: 12px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; min-height: 150px; color: #333;")
        self.comment_edit.setPlaceholderText("Введите комментарий (максимум 1500 символов)")
        self.comment_edit.setText(comment or "")
        self.comment_edit.textChanged.connect(self.validate_input)
        layout.addWidget(self.comment_edit)
        
        self.char_count_label = QLabel("Осталось символов: 1500", self)
        self.char_count_label.setStyleSheet("font: 10px Arial; color: #666; alignment: right;")
        self.char_count_label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.char_count_label)
        
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Сохранить")
        self.save_button.setStyleSheet("font: 12px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 12px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        
        self.validate_input()

    def validate_input(self):
        comment = self.comment_edit.toPlainText().strip()
        remaining_chars = 1500 - len(comment)
        self.char_count_label.setText(f"Осталось символов: {remaining_chars}")
        self.save_button.setEnabled(remaining_chars >= 0)

    def get_comment(self):
        return self.comment_edit.toPlainText().strip()

class MaterialPricesDialog(QDialog):
    def __init__(self, parent=None, history_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Цены на материалы")
        self.history_id = history_id
        self.conn = conn
        self.project_dir = parent.project_dir if parent else os.path.dirname(os.path.abspath(__file__))
        self.settings_path = parent.settings_path if parent and hasattr(parent, 'settings_path') else os.path.join(self.project_dir, "settings.json")
        self.setMinimumSize(600, 400)
        settings = load_settings(self.settings_path)
        if settings is None:
            settings = {}
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
        window_settings = settings.get("material_prices_dialog", {"width": 600, "height": 400, "x": None, "y": None})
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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.materials_table = QTableWidget(0, 7, self)
        self.materials_table.setStyleSheet("font: 12px Arial; border: 1px solid #ccc; border-radius: 3px; color: #333;")
        self.materials_headers = ["APEX", "Название", "Количество", "Ед. изм.", "Артикул", "Описание", "Цена (лари)"]
        self.materials_table.setHorizontalHeaderLabels(self.materials_headers)
        self.materials_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        saved_columns = settings.get("material_prices_table_columns", {})
        for i, header in enumerate(self.materials_headers):
            if header in saved_columns:
                self.materials_table.setColumnWidth(i, saved_columns[header])
        self.materials_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        layout.addWidget(self.materials_table)

        self.total_label = QLabel("Итого: 0.00 лари", self)
        self.total_label.setStyleSheet("font: 12px Arial; color: #333; alignment: right;")
        self.total_label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.total_label)

        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Сохранить")
        self.save_button.setStyleSheet("font: 12px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        self.save_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 12px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        self.load_materials()

    def load_materials(self):
        try:
            materials = get_material_prices(self.conn, self.history_id)
            if not materials:
                print(f"No materials found for history_id: {self.history_id}")
            self.materials_table.setRowCount(len(materials))
            total_cost = 0.0
            for row, (apex, name, quantity, unit, part_number, description, price) in enumerate(materials):
                print(f"Material for history_id {self.history_id}: apex={apex}, name={name}, quantity={quantity}, price={price}")
                items = [
                    QTableWidgetItem(apex or "N/A"),
                    QTableWidgetItem(name or "N/A"),
                    QTableWidgetItem(str(quantity)),
                    QTableWidgetItem(unit or "N/A"),
                    QTableWidgetItem(part_number or "N/A"),
                    QTableWidgetItem(description or "N/A")
                ]
                for col, item in enumerate(items):
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    item.setForeground(QBrush(QColor("#333")))
                    self.materials_table.setItem(row, col, item)
                
                price_edit = QLineEdit()
                price_edit.setStyleSheet("font: 12px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; color: #333;")
                validator = QDoubleValidator(0.0, 999999.99, 2)
                validator.setNotation(QDoubleValidator.StandardNotation)
                price_edit.setValidator(validator)
                price_edit.setText(f"{price:.2f}" if price is not None else "0.00")
                price_edit.textChanged.connect(self.update_total)
                self.materials_table.setCellWidget(row, 6, price_edit)
                total_cost += (price or 0.0) * quantity
            self.total_label.setText(f"Итого: {total_cost:.2f} лари")
            self.materials_table.viewport().update()
        except sqlite3.Error as e:
            print(f"Error loading materials: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка загрузки материалов: {str(e)}")

    def update_total(self):
        total_cost = 0.0
        for row in range(self.materials_table.rowCount()):
            quantity_item = self.materials_table.item(row, 2)
            price_edit = self.materials_table.cellWidget(row, 6)
            if quantity_item and price_edit:
                quantity = float(quantity_item.text()) if quantity_item.text() else 0.0
                price_text = price_edit.text().strip()
                price = float(price_text) if price_text else 0.0
                total_cost += quantity * price
        self.total_label.setText(f"Итого: {total_cost:.2f} лари")
        self.materials_table.viewport().update()

    def get_prices(self):
        prices = []
        for row in range(self.materials_table.rowCount()):
            name_item = self.materials_table.item(row, 1)
            price_edit = self.materials_table.cellWidget(row, 6)
            if name_item and price_edit:
                name = name_item.text()
                price_text = price_edit.text().strip()
                price = float(price_text) if price_text else 0.0
                prices.append((name, price))
        return prices

    def save_prices(self):
        try:
            prices = self.get_prices()
            print(f"Saving prices for history_id {self.history_id}: {prices}")
            update_material_prices(self.conn, self.history_id, prices)
            print(f"Updated prices for history_id {self.history_id}")
        except sqlite3.Error as e:
            print(f"Error saving prices: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка сохранения цен: {str(e)}")

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.settings_path)
            if settings is None:
                settings = {}
            header = self.materials_headers[logicalIndex]
            settings["material_prices_table_columns"] = settings.get("material_prices_table_columns", {})
            settings["material_prices_table_columns"][header] = newSize
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
            else:
                print(f"No write access to {self.settings_path}")
        except Exception as e:
            print(f"Error saving column widths: {str(e)}")

    def closeEvent(self, event):
        try:
            settings = load_settings(self.settings_path)
            if settings is None:
                settings = {}
            settings["material_prices_dialog"] = {
                "width": self.width(),
                "height": self.height(),
                "x": self.x(),
                "y": self.y()
            }
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
            else:
                print(f"No write access to {self.settings_path}")
        except Exception as e:
            print(f"Error saving MaterialPricesDialog settings: {str(e)}")
        event.accept()

class EditMaintenanceHistoryDialog(QDialog):
    def __init__(self, parent=None, equipment_list=None, employees=None, current_data=None, history_id=None, conn=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать запись истории" if history_id else "Добавить запись истории")
        self.equipment_list = equipment_list or []
        self.employees = employees or []
        self.current_data = current_data or {}
        self.history_id = history_id
        self.conn = conn
        self.setMinimumSize(400, 250)
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        if history_id:
            self.equipment_edit = QLineEdit()
            self.equipment_edit.setText(current_data.get("equipment", ""))
            self.equipment_edit.setReadOnly(True)
            self.equipment_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; background-color: #f0f0f0; color: #333;")
            form_layout.addRow("Оборудование:", self.equipment_edit)
        else:
            self.equipment_combo = QComboBox()
            self.equipment_combo.addItem("")
            for item in self.equipment_list:
                try:
                    if len(item) >= 5:
                        eq_id, manufacturer, model, equipment_name, serial_number = item[:5]
                        display_parts = []
                        if equipment_name:
                            display_parts.append(equipment_name)
                        else:
                            display_parts.append("Неизвестное оборудование")
                        if serial_number:
                            display_parts.append(f"({serial_number})")
                        if manufacturer and equipment_name and not equipment_name.startswith(manufacturer) and not equipment_name.startswith(manufacturer + " "):
                            display_parts.insert(0, manufacturer)
                        equipment_text = " ".join(filter(None, display_parts))
                        self.equipment_combo.addItem(equipment_text, eq_id)
                except ValueError:
                    continue
            if current_data and (current_data.get("vacuum_pump_id") or current_data.get("repair_id")):
                equipment_id = current_data.get("vacuum_pump_id") or current_data.get("repair_id")
                if equipment_id is not None and self.equipment_combo.count() > 1:
                    found = False
                    for index in range(self.equipment_combo.count()):
                        if self.equipment_combo.itemData(index) == equipment_id:
                            self.equipment_combo.setCurrentIndex(index)
                            found = True
                            break
                    if not found:
                        pass
            form_layout.addRow("Оборудование:", self.equipment_combo)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["Ремонт", "Запланированный Ремонт", "Обслуживание"])
        type_text = self.current_data.get("type", "Обслуживание")
        self.type_combo.setCurrentText(type_text)
        form_layout.addRow("Тип:", self.type_combo)
        self.close_date_edit = QDateEdit()
        self.close_date_edit.setCalendarPopup(True)
        self.close_date_edit.setDisplayFormat("dd.MM.yyyy")
        try:
            date = QDate.fromString(self.current_data.get("close_date", ""), "yyyy-MM-dd")
            self.close_date_edit.setDate(date if date.isValid() else QDate.currentDate())
        except:
            self.close_date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Дата закрытия:", self.close_date_edit)
        self.employee_combo = QComboBox()
        self.employee_combo.addItem("")
        for emp_id, emp_name in self.employees:
            self.employee_combo.addItem(emp_name, emp_id)
        if self.current_data and self.current_data.get("employee_id"):
            for index in range(self.employee_combo.count()):
                if self.employee_combo.itemData(index) == self.current_data["employee_id"]:
                    self.employee_combo.setCurrentIndex(index)
                    break
        form_layout.addRow("Сотрудник:", self.employee_combo)
        self.materials_edit = QLineEdit()
        self.materials_edit.setText(self.current_data.get("materials", ""))
        form_layout.addRow("Материалы:", self.materials_edit)
        self.comments_edit = QLineEdit()
        self.comments_edit.setText(self.current_data.get("comments", ""))
        form_layout.addRow("Комментарии:", self.comments_edit)
        self.repair_number_edit = QLineEdit()
        self.repair_number_edit.setText(str(self.current_data.get("repair_number", "")) if self.current_data.get("repair_number") is not None else "")
        self.repair_number_edit.setPlaceholderText("Номер ремонта")
        self.repair_number_edit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; color: #333;")
        form_layout.addRow("Номер ремонта:", self.repair_number_edit)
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

    def get_data(self):
        if self.history_id:
            equipment_text = self.equipment_edit.text() if hasattr(self, 'equipment_edit') else ""
        else:
            equipment_text = self.equipment_combo.currentText() if hasattr(self, 'equipment_combo') else ""
        current_type = self.type_combo.currentText()
        repair_number_text = self.repair_number_edit.text().strip()
        repair_number = int(repair_number_text) if repair_number_text and repair_number_text.isdigit() else None
        return {
            "vacuum_pump_id": self.equipment_combo.currentData() if hasattr(self, 'equipment_combo') and current_type in ["Ремонт", "Запланированный Ремонт", "Обслуживание"] and "Вакуумный насос" in self.equipment_combo.currentText() else None,
            "repair_id": self.equipment_combo.currentData() if hasattr(self, 'equipment_combo') and current_type in ["Ремонт", "Запланированный Ремонт", "Обслуживание"] and "Оборудование" in self.equipment_combo.currentText() else None,
            "equipment": equipment_text if equipment_text else "",
            "type": current_type,
            "close_date": self.close_date_edit.date().toString("yyyy-MM-dd"),
            "employee_id": self.employee_combo.currentData(),
            "materials": self.materials_edit.text(),
            "comments": self.comments_edit.text(),
            "repair_number": repair_number
        }

    def accept(self):
        if not self.history_id and not self.equipment_combo.currentData():
            QMessageBox.critical(self, "Ошибка", "Выберите оборудование!")
            return
        super().accept()

class MaintenanceHistoryWindow(QMainWindow):
    def __init__(self, parent=None, conn=None, project_dir=None):
        super().__init__(parent)
        self.conn = conn
        self.project_dir = project_dir if project_dir else os.path.dirname(os.path.abspath(__file__))
        self.settings_path = os.path.join(self.project_dir, "settings.json")
        if not self.conn or not self.project_dir:
            raise ValueError("Connection or project directory is not provided!")
        if not os.path.exists(self.project_dir):
            os.makedirs(self.project_dir)
        elif not os.access(self.project_dir, os.R_OK | os.W_OK):
            raise ValueError(f"No read/write access to project directory: {self.project_dir}")
        self.setWindowTitle("Таблица история ремонтов/обслуживания")
        settings = load_settings(self.settings_path)
        if settings is None:
            settings = {}
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
            else:
                print(f"No write access to {self.settings_path}")
        window_settings = settings.get("maintenance_history_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        self.setMinimumSize(QSize(1200, 400))
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 10px;")
        button_layout = QHBoxLayout(button_frame)
        add_button = QPushButton("Добавить запись")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        add_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_button.clicked.connect(self.add_history_record)
        edit_button = QPushButton("Редактировать запись")
        edit_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 120px;")
        edit_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        edit_button.clicked.connect(self.edit_history_record)
        delete_button = QPushButton("Удалить запись")
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 120px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_history_record)
        button_layout.addWidget(add_button)
        button_layout.addWidget(edit_button)
        button_layout.addWidget(delete_button)
        layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields = []
        self.history_headers = ["ID", "Оборудование", "Тип", "Дата закрытия", "Сотрудники", "Материалы", "Комментарии", "Отчет", "Фото", "Номер ремонта", "Number", "Цены на материалы", "Затраты материалов"]
        search_headers = [header for header in self.history_headers if header not in ["ID", "Отчет", "Фото", "Number", "Цены на материалы", "Затраты материалов"]]
        for i, header in enumerate(search_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px; color: #333;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_history_table(col, text))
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
        self.history_table = QTableWidget(0, len(self.history_headers), self)
        self.history_table.setStyleSheet("font: 12px Arial; border: 1px solid #ccc; border-radius: 3px; color: #333; background-color: white;")
        self.history_table.setHorizontalHeaderLabels(self.history_headers)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.history_table.setColumnHidden(0, True)
        self.history_table.setColumnHidden(len(self.history_headers) - 3, True)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.setMinimumWidth(1200)
        self.history_table.setMinimumHeight(200)
        self.history_table.repaint()

        settings = load_settings(self.settings_path)
        if settings is None:
            settings = {}
        self.saved_columns = settings.get("tree_maintenance_history_columns", {})
        for i, header in enumerate(self.history_headers):
            if header in self.saved_columns:
                self.history_table.setColumnWidth(i, self.saved_columns[header])

        self.history_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        self.history_table.cellClicked.connect(self.on_history_table_click)
        self.history_table.cellDoubleClicked.connect(self.on_history_table_double_click)

        layout.addWidget(self.history_table)
        try:
            self.update_history_table()
        except Exception as e:
            print(f"Error initializing history table: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить историю: {str(e)}")

    def update_history_table(self):
        self.history_table.setRowCount(0)
        try:
            with self.conn:
                cursor = self.conn.cursor()
                print("Executing get_maintenance_history...")
                rows = get_maintenance_history(self.conn)
                print(f"Retrieved {len(rows)} rows from maintenance_history with columns: {rows[0] if rows else 'No rows'}")
                if not rows:
                    print("No data returned from get_maintenance_history")
                    return
                self.history_table.setRowCount(len(rows))
                cost_column_index = self.history_headers.index("Затраты материалов")
                photo_column_index = self.history_headers.index("Фото")
                prices_column_index = self.history_headers.index("Цены на материалы")
                print(f"Cost column index: {cost_column_index}, Photo column index: {photo_column_index}, Prices column index: {prices_column_index}")
                for row, history in enumerate(rows):
                    try:
                        if len(history) < 9:
                            print(f"Invalid history row {row}: {history}")
                            continue
                        id, equipment, type, close_date, employee_name, materials, comments, repair_number, number = history
                        materials_data = get_material_prices(self.conn, id)
                        print(f"Materials for history_id {id}: {materials_data}")
                        materials_text = ", ".join([f"{name} (P/N {part_number or 'N/A'}): {quantity} {unit}" for _, name, quantity, unit, part_number, _, _ in materials_data]) if materials_data else materials or ""
                        total_cost = sum((quantity * (price or 0.0)) for _, _, quantity, _, _, _, price in materials_data) if materials_data else 0.0
                        print(f"Total cost for history_id {id}: {total_cost:.2f} лари")
                        items = [
                            QTableWidgetItem(str(id)),
                            QTableWidgetItem(equipment or ""),
                            QTableWidgetItem(type or ""),
                            QTableWidgetItem(close_date or ""),
                            QTableWidgetItem(employee_name or ""),
                            QTableWidgetItem(materials_text[:100] or ""),
                            QTableWidgetItem(comments or ""),
                            QTableWidgetItem(str(repair_number) if repair_number else ""),
                            QTableWidgetItem(str(number) if number else "")
                        ]
                        for col, item in enumerate(items):
                            if col == self.history_headers.index("Комментарии"):
                                item.setFlags(item.flags() | Qt.ItemIsEditable)
                            else:
                                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                            item.setForeground(QBrush(QColor("#333")))
                            self.history_table.setItem(row, col, item)
                            print(f"Setting item for history_id {id} at row {row}, col {col}: {item.text()}")
                        cost_item = QTableWidgetItem(f"{total_cost:.2f} лари")
                        cost_item.setForeground(QBrush(QColor("#333")))
                        self.history_table.setItem(row, cost_column_index, cost_item)
                        print(f"Setting cost for history_id {id} at row {row}, col {cost_column_index}: {cost_item.text()}")
                        report_button = QPushButton("Отчет")
                        report_button.setStyleSheet("""
                            font: 10px Arial; 
                            padding: 2px; 
                            background-color: #2196F3; 
                            color: white; 
                            border-radius: 3px; 
                            min-width: 60px; 
                            min-height: 20px;
                        """)
                        report_button.clicked.connect(lambda checked, r=row: self.generate_report(self.history_table.item(r, 0).text()))
                        self.history_table.setCellWidget(row, self.history_headers.index("Отчет"), report_button)
                        # Проверка наличия фотографий и установка цвета кнопки "Фото"
                        repair_number_str = str(repair_number) if repair_number else ""
                        maintenance_id = self.get_maintenance_id_from_history(id)
                        photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{repair_number_str if repair_number_str.strip() else (maintenance_id if maintenance_id else id)}")
                        photos = []
                        if os.path.exists(photo_dir):
                            photos = [f for f in os.listdir(photo_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]
                        print(f"Photos checked for history_id {id}: {photos}")
                        photo_button = QPushButton("Фото")
                        photo_button_style = """
                            font: 10px Arial; 
                            padding: 2px; 
                            background-color: {};
                            color: white; 
                            border-radius: 3px; 
                            min-width: 40px; 
                            min-height: 20px;
                        """
                        photo_button.setStyleSheet(photo_button_style.format("#ff69b4" if not photos else "#ff9800"))
                        photo_button.clicked.connect(lambda checked, r=row: self.open_photo_management(self.history_table.item(r, 0).text(), self.history_table.item(r, self.history_headers.index("Номер ремонта")).text()))
                        self.history_table.setCellWidget(row, photo_column_index, photo_button)
                        print(f"Photo button set for history_id {id} at row {row}, col {photo_column_index}, color: {'pink' if not photos else 'orange'}, photo_dir: {photo_dir}")
                        repair_number_item = QTableWidgetItem(str(repair_number) if repair_number else "")
                        repair_number_item.setFlags(repair_number_item.flags() & ~Qt.ItemIsEditable)
                        repair_number_item.setForeground(QBrush(QColor("#333")))
                        self.history_table.setItem(row, self.history_headers.index("Номер ремонта"), repair_number_item)
                        prices_button = QPushButton("Цены")
                        prices_button.setStyleSheet("""
                            font: 10px Arial; 
                            padding: 2px; 
                            background-color: #4CAF50; 
                            color: white; 
                            border-radius: 3px; 
                            min-width: 60px; 
                            min-height: 20px;
                        """)
                        prices_button.clicked.connect(lambda checked, r=row: self.open_material_prices(self.history_table.item(r, 0).text()))
                        self.history_table.setCellWidget(row, prices_column_index, prices_button)
                        print(f"Prices button set for history_id {id} at row {row}, col {prices_column_index}")
                        if not os.path.exists(photo_dir):
                            try:
                                os.makedirs(photo_dir)
                                print(f"Created photo directory: {photo_dir}")
                            except Exception as e:
                                print(f"Error creating photo directory {photo_dir}: {str(e)}")
                        else:
                            print(f"Photo directory exists: {photo_dir}")
                    except Exception as e:
                        print(f"Error processing history row {row}: {str(e)}")
                        continue
                if self.saved_columns:
                    pass
                else:
                    self.history_table.resizeColumnsToContents()
                self.history_table.viewport().update()
                self.history_table.repaint()
                print("Table updated, forcing viewport repaint")
        except sqlite3.OperationalError as e:
            print(f"Database error in update_history_table: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
        except Exception as e:
            print(f"Unexpected error in update_history_table: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить историю: {str(e)}")

    def open_photo_management(self, history_id, repair_number=None):
        try:
            with self.conn:
                repair_number_str = str(repair_number) if repair_number else ""
                if repair_number_str.strip():
                    photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{repair_number_str}")
                    if not os.path.exists(photo_dir):
                        try:
                            os.makedirs(photo_dir)
                            print(f"Created photo directory: {photo_dir}")
                        except Exception as e:
                            print(f"Error creating photo directory {photo_dir}: {str(e)}")
                            raise
                    dialog = PhotoManagementDialog(self, self.conn, None, project_dir=self.project_dir, photo_dir=photo_dir)
                else:
                    maintenance_id = self.get_maintenance_id_from_history(history_id)
                    if not maintenance_id:
                        maintenance_id = history_id
                    photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{maintenance_id}")
                    if not os.path.exists(photo_dir):
                        try:
                            os.makedirs(photo_dir)
                            print(f"Created photo directory: {photo_dir}")
                        except Exception as e:
                            print(f"Error creating photo directory {photo_dir}: {str(e)}")
                            raise
                    dialog = PhotoManagementDialog(self, self.conn, maintenance_id, project_dir=self.project_dir)
                print(f"Opening PhotoManagementDialog for history_id {history_id}, photo_dir: {photo_dir}")
                if dialog.exec_():
                    photos = [f for f in os.listdir(photo_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))] if os.path.exists(photo_dir) else []
                    print(f"Photos in {photo_dir} after dialog: {photos}")
                    self.update_history_table()
        except Exception as e:
            print(f"Error opening photo management: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть управление фото: {str(e)}")

    def on_history_table_click(self, row, col):
        self.history_table.clearSelection()
        self.history_table.selectRow(row)
        if col == self.history_headers.index("Отчет"):
            button = self.history_table.cellWidget(row, col)
            if button and isinstance(button, QPushButton):
                history_id = self.history_table.item(row, 0).text()
                self.generate_report(history_id)
        elif col == self.history_headers.index("Фото"):
            button = self.history_table.cellWidget(row, col)
            if button and isinstance(button, QPushButton):
                history_id = self.history_table.item(row, 0).text()
                repair_number = self.history_table.item(row, self.history_headers.index("Номер ремонта")).text()
                if repair_number:
                    self.open_photo_management(history_id, repair_number)
                else:
                    self.open_photo_management(history_id)
        elif col == self.history_headers.index("Цены на материалы"):
            button = self.history_table.cellWidget(row, col)
            if button and isinstance(button, QPushButton):
                history_id = self.history_table.item(row, 0).text()
                self.open_material_prices(history_id)

    def on_history_table_double_click(self, row, col):
        if col == self.history_headers.index("Комментарии"):
            history_id = self.history_table.item(row, 0).text()
            comment = self.history_table.item(row, col).text()
            dialog = CommentEditDialog(self, history_id, comment, self.conn)
            if dialog.exec_():
                new_comment = dialog.get_comment()
                try:
                    with self.conn:
                        cursor = self.conn.cursor()
                        cursor.execute("UPDATE maintenance_history SET comments = ? WHERE id = ?", (new_comment, history_id))
                        self.conn.commit()
                    self.update_history_table()
                    QMessageBox.information(self, "Успех", "Комментарий сохранён!")
                except sqlite3.Error as e:
                    print(f"Error saving comment: {str(e)}")
                    QMessageBox.critical(self, "Ошибка", f"Ошибка сохранения комментария: {str(e)}")

    def add_history_record(self):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('SELECT id, manufacturer, model, equipment, serial_number FROM vacuum_pumps')
                vacuum_pumps = cursor.fetchall()
                cursor.execute('SELECT id, equipment_name as model, manufacturer, equipment_name, serial_number FROM repairs')
                repairs = cursor.fetchall()
                cursor.execute('SELECT id, name FROM employees')
                employees = cursor.fetchall()
                equipment_list = vacuum_pumps + repairs
                if not equipment_list:
                    QMessageBox.critical(self, "Ошибка", "Нет доступного оборудования для добавления записи!")
                    return
                dialog = EditMaintenanceHistoryDialog(self, equipment_list, employees, {}, None, self.conn)
                if dialog.exec_():
                    data = dialog.get_data()
                    print(f"Adding record with data: {data}")
                    add_maintenance_history(
                        self.conn,
                        data["vacuum_pump_id"],
                        data["repair_id"],
                        data["equipment"],
                        data["type"],
                        data["close_date"],
                        data["employee_id"],
                        data["materials"],
                        data["comments"],
                        data["repair_number"]
                    )
                    self.update_history_table()
                    QMessageBox.information(self, "Успех", "Запись добавлена")
        except ValueError as e:
            print(f"Error adding history record: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить запись: {str(e)}")
        except Exception as e:
            print(f"Unexpected error adding history record: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Неожиданная ошибка: {str(e)}")

    def edit_history_record(self):
        selected_items = self.history_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для редактирования!")
            return
        row = selected_items[0].row()
        id_item = self.history_table.item(row, 0)
        if id_item:
            history_id = id_item.text()
            try:
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('PRAGMA table_info(maintenance_history)')
                    columns = [info[1] for info in cursor.fetchall()]
                    cursor.execute('SELECT * FROM maintenance_history WHERE id = ?', (history_id,))
                    equipment_id_data = cursor.fetchone()
                    if not equipment_id_data:
                        raise ValueError("Запись не найдена!")
                    vacuum_pump_id = equipment_id_data[1] if len(equipment_id_data) > 1 else None
                    repair_id = equipment_id_data[2] if len(equipment_id_data) > 2 else None
                    equipment = equipment_id_data[3] if len(equipment_id_data) > 3 else None
                    type_val = equipment_id_data[4] if len(equipment_id_data) > 4 else None
                    close_date = equipment_id_data[5] if len(equipment_id_data) > 5 else None
                    employee_id = equipment_id_data[6] if len(equipment_id_data) > 6 else None
                    materials = equipment_id_data[7] if len(equipment_id_data) > 7 else None
                    comments = equipment_id_data[8] if len(equipment_id_data) > 8 else None
                    repair_number = equipment_id_data[9] if len(equipment_id_data) > 9 else None
                    number = equipment_id_data[10] if len(equipment_id_data) > 10 else None
                    cursor.execute('SELECT id, name FROM employees')
                    employees = cursor.fetchall()
                    if "Вакуумный насос" in equipment or vacuum_pump_id:
                        cursor.execute('SELECT id, manufacturer, model, equipment, serial_number FROM vacuum_pumps')
                        equipment_list = cursor.fetchall()
                    else:
                        cursor.execute('SELECT id, manufacturer, equipment_name as model, equipment_name, serial_number FROM repairs')
                        equipment_list = cursor.fetchall()
                    current_data = {
                        "vacuum_pump_id": vacuum_pump_id,
                        "repair_id": repair_id,
                        "equipment": equipment,
                        "type": type_val,
                        "close_date": close_date,
                        "employee_id": employee_id,
                        "materials": materials,
                        "comments": comments,
                        "repair_number": repair_number,
                        "number": number
                    }
                    dialog = EditMaintenanceHistoryDialog(self, equipment_list, employees, current_data, history_id, self.conn)
                    if dialog.exec_():
                        data = dialog.get_data()
                        print(f"Editing record {history_id} with data: {data}")
                        update_maintenance_history(
                            self.conn,
                            history_id,
                            data["vacuum_pump_id"],
                            data["repair_id"],
                            data["equipment"],
                            data["type"],
                            data["close_date"],
                            data["employee_id"],
                            data["materials"],
                            data["comments"],
                            repair_number=data.get("repair_number", None),
                            number=None
                        )
                        self.update_history_table()
                        QMessageBox.information(self, "Успех", f"Запись ID {history_id} обновлена")
            except Exception as e:
                print(f"Error editing history record: {str(e)}")
                QMessageBox.critical(self, "Ошибка", f"Ошибка при редактировании: {str(e)}")
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить ID записи!")

    def delete_history_record(self):
        selected_items = self.history_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для удаления!")
            return
        row = selected_items[0].row()
        id_item = self.history_table.item(row, 0)
        if id_item:
            history_id = id_item.text()
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                "Вы уверены, что хотите удалить запись?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                try:
                    maintenance_id = self.get_maintenance_id_from_history(history_id)
                    delete_maintenance_history(self.conn, history_id)
                    if maintenance_id:
                        photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{maintenance_id}")
                    else:
                        photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{id}")
                    if os.path.exists(photo_dir):
                        shutil.rmtree(photo_dir)
                    self.update_history_table()
                    QMessageBox.information(self, "Успех", f"Запись ID {history_id} удалена")
                except ValueError as e:
                    print(f"Error deleting history record: {str(e)}")
                    QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {str(e)}")
            else:
                pass
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось определить ID записи!")

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.settings_path)
            if settings is None:
                settings = {}
            header = self.history_headers[logicalIndex]
            settings["tree_maintenance_history_columns"] = settings.get("tree_maintenance_history_columns", {})
            settings["tree_maintenance_history_columns"][header] = newSize
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
            else:
                print(f"No write access to {self.settings_path}")
        except Exception as e:
            print(f"Error saving column widths: {str(e)}")

    def generate_report(self, history_id):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT mh.equipment, mh.type, mh.close_date, e.name, mh.materials, mh.comments, mh.repair_number, mh.number
                    FROM maintenance_history mh
                    LEFT JOIN employees e ON mh.employee_id = e.id
                    WHERE mh.id = ?
                ''', (history_id,))
                history_data = cursor.fetchone()
                if not history_data:
                    QMessageBox.critical(self, "Ошибка", "Запись истории не найдена!")
                    return

                equipment, type, close_date, employee_name, materials, comments, repair_number, number = history_data
                materials_data = get_material_prices(self.conn, history_id)

                maintenance_id = self.get_maintenance_id_from_history(history_id)
                if not maintenance_id:
                    maintenance_id = history_id
                photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{maintenance_id}")
                photos = []
                if os.path.exists(photo_dir):
                    photos = [os.path.join(photo_dir, f) for f in os.listdir(photo_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]

                output_dir = os.path.join(self.project_dir, "Reports")
                if not os.path.exists(output_dir):
                    os.makedirs(output_dir)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"Отчет_{history_id}_{timestamp}.pdf"
                filepath = os.path.join(output_dir, filename)

                doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
                styles = getSampleStyleSheet()
                font_name = default_font
                normal_style = ParagraphStyle(name='Normal', fontName=font_name, fontSize=9, leading=12)
                material_style = ParagraphStyle(name='Material', fontName=font_name, fontSize=8, leading=10, wordWrap='CJK')
                title_style = ParagraphStyle(name='Title', fontName=font_name, fontSize=14, alignment=1, spaceAfter=20)
                caption_style = ParagraphStyle(name='Caption', fontName=font_name, fontSize=11, leading=14, alignment=2)

                elements = []
                report_title = f"Отчет о ремонте/обслуживании №{repair_number if repair_number else history_id}"
                elements.append(Paragraph(report_title, title_style))
                elements.append(Spacer(1, 20))

                data = [
                    ["Оборудование", Paragraph(equipment or "Не указано", normal_style)],
                    ["Тип", Paragraph(type or "Не указано", normal_style)],
                    ["Дата закрытия", Paragraph(close_date or "Не указана", normal_style)],
                    ["Сотрудник", Paragraph(employee_name or "Не указан", normal_style)],
                    ["Комментарии", Paragraph(comments or "Отсутствуют", normal_style)]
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

                materials_data_table = [["APEX", "Название", "Количество", "Ед. изм.", "Артикул", "Описание", "Цена (лари)"]]
                total_cost = 0.0
                if materials_data:
                    for apex, name, quantity, unit, part_number, description, price in materials_data:
                        materials_data_table.append([
                            Paragraph(apex or "N/A", material_style),
                            Paragraph(name or "N/A", material_style),
                            Paragraph(str(quantity), material_style),
                            Paragraph(unit or "N/A", material_style),
                            Paragraph(part_number or "N/A", material_style),
                            Paragraph(description or "N/A", material_style),
                            Paragraph(f"{price:.2f}" if price is not None else "0.00", material_style)
                        ])
                        total_cost += (price or 0.0) * quantity
                else:
                    materials_data_table.append([
                        Paragraph("Нет данных", material_style),
                        Paragraph("", material_style),
                        Paragraph("", material_style),
                        Paragraph("", material_style),
                        Paragraph("", material_style),
                        Paragraph("", material_style),
                        Paragraph("", material_style)
                    ])
                materials_data_table.append([
                    Paragraph("Итого", material_style),
                    Paragraph("", material_style),
                    Paragraph("", material_style),
                    Paragraph("", material_style),
                    Paragraph("", material_style),
                    Paragraph("", material_style),
                    Paragraph(f"{total_cost:.2f} лари", material_style)
                ])
                elements.append(Paragraph("Использованные материалы", normal_style))
                materials_table = Table(materials_data_table, colWidths=[100, 100, 50, 50, 75, 125, 70])
                materials_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), font_name),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
                    ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ]))
                materials_table._argH = [None] * len(materials_data_table)
                elements.append(KeepTogether(materials_table))

                if photos:
                    elements.append(Spacer(1, 20))
                    elements.append(Paragraph("Фотографии", normal_style))
                    for photo_index, img_path in enumerate(photos):
                        try:
                            if not os.path.isfile(img_path):
                                raise ValueError(f"File not found: {img_path}")
                            with PILImage.open(img_path) as img:
                                img = img.convert('RGB')
                                width, height = img.size
                                max_width = 400
                                max_height = 500
                                if width > max_width or height > max_height:
                                    ratio = min(max_width / width, max_height / height)
                                    width = int(width * ratio)
                                    height = int(height * ratio)
                                img_resized = img.resize((width, height), PILImage.Resampling.LANCZOS)
                                img_buffer = BytesIO()
                                img_resized.save(img_buffer, format='JPEG')
                                img_buffer.seek(0)
                            img_obj = Image(img_buffer, width=width, height=height)
                            elements.append(img_obj)
                            elements.append(Paragraph(f"Фото {photo_index + 1}", caption_style))
                            elements.append(Spacer(1, 10))
                        except Exception:
                            continue
                    if len(photos) > 0 and elements[-1] != Spacer(1, 20):
                        elements.append(Spacer(1, 20))

                doc.build(elements)

                try:
                    if os.name == 'nt':
                        os.startfile(filepath)
                    elif os.name == 'posix':
                        subprocess.call(('xdg-open', filepath))
                except Exception:
                    QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
        except sqlite3.Error as e:
            print(f"Database error in generate_report: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
        except Exception as e:
            print(f"Unexpected error in generate_report: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def get_maintenance_id_from_history(self, history_id):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT vacuum_pump_id, repair_id, close_date FROM maintenance_history WHERE id = ?
                ''', (history_id,))
                history_data = cursor.fetchone()
                if not history_data:
                    return None
                vacuum_pump_id, repair_id, close_date = history_data

                if vacuum_pump_id:
                    cursor.execute('''
                        SELECT id FROM vacuum_maintenance WHERE vacuum_pump_id = ? 
                        AND EXISTS (
                            SELECT 1 FROM maintenance_history mh 
                            WHERE mh.vacuum_pump_id = ? AND mh.close_date >= (SELECT MIN(planned_date) FROM vacuum_maintenance WHERE vacuum_pump_id = ?)
                        ) ORDER BY planned_date DESC LIMIT 1
                    ''', (vacuum_pump_id, vacuum_pump_id, vacuum_pump_id))
                    maintenance_data = cursor.fetchone()
                    if maintenance_data:
                        return maintenance_data[0]
                elif repair_id:
                    cursor.execute('''
                        SELECT id FROM equipment_maintenance WHERE repair_id = ? 
                        AND EXISTS (
                            SELECT 1 FROM maintenance_history mh 
                            WHERE mh.repair_id = ? AND mh.close_date >= (SELECT MIN(planned_date) FROM equipment_maintenance WHERE repair_id = ?)
                        ) ORDER BY planned_date DESC LIMIT 1
                    ''', (repair_id, repair_id, repair_id))
                    maintenance_data = cursor.fetchone()
                    if maintenance_data:
                        return maintenance_data[0]
                return None
        except sqlite3.Error:
            return None

    def update_materials_for_history(self, history_id):
        try:
            with self.conn:
                maintenance_id = self.get_maintenance_id_from_history(history_id)
                if maintenance_id:
                    photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{maintenance_id}")
                else:
                    photo_dir = os.path.join(self.project_dir, "RepairFoto", f"repair_{history_id}")
                if os.path.exists(photo_dir):
                    photos = [f for f in os.listdir(photo_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp'))]
        except sqlite3.Error as e:
            print(f"Error updating materials: {str(e)}")
            QMessageBox.critical(self, "Ошибка", "Не удалось обновить материалы")
        except Exception as e:
            print(f"Unexpected error updating materials: {str(e)}")
            QMessageBox.critical(self, "Ошибка", "Ошибка при обновлении материалов")

    def closeEvent(self, event):
        try:
            settings = load_settings(self.settings_path)
            if settings is None:
                settings = {}
            window_settings = {
                "width": self.width(),
                "height": self.height(),
                "x": self.x(),
                "y": self.y()
            }
            settings["maintenance_history_window"] = window_settings
            if os.access(os.path.dirname(self.settings_path), os.W_OK):
                with open(self.settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
            else:
                print(f"No write access to {self.settings_path}")
        except Exception as e:
            print(f"Error saving MaintenanceHistoryWindow settings: {str(e)}")
        event.accept()