import json
import sqlite3
import os
import pandas as pd
import openpyxl
from datetime import datetime
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QComboBox, QScrollArea, QMessageBox, QApplication, QListView, QStyledItemDelegate, QStyle
from PyQt5.QtGui import QIcon, QPainter, QBrush, QPen, QColor, QFont
from PyQt5.QtCore import Qt, QSize, QRect, QEvent
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from settings import load_settings, save_settings
from warehouseLogic import add_warehouse_item_action, update_warehouse_record_action, delete_warehouse_item_action

class ApplyButtonDelegate(QStyledItemDelegate):
    def __init__(self, parent, filter_callback):
        super().__init__(parent)
        self.filter_callback = filter_callback

    def paint(self, painter, option, index):
        if index.data(Qt.UserRole) == "apply_button":
            painter.save()
            if option.state & QStyle.State_Selected:
                painter.fillRect(option.rect, QBrush(QColor("#D3D3D3")))
            else:
                painter.fillRect(option.rect, QBrush(QColor("#2196F3")))
            painter.setPen(QPen(QColor("white")))
            painter.setFont(QFont("Arial", 11))
            painter.drawText(option.rect, Qt.AlignCenter, "Применить")
            painter.restore()
        else:
            super().paint(painter, option, index)

    def sizeHint(self, option, index):
        if index.data(Qt.UserRole) == "apply_button":
            return QSize(100, 30)
        return super().sizeHint(option, index)

    def editorEvent(self, event, model, option, index):
        if index.data(Qt.UserRole) == "apply_button" and event.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
            self.filter_callback()
            return True
        return super().editorEvent(event, model, option, index)

class PartsOrderWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Заказ запчастей")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("parts_order_window", {"width": 1200, "height": 768, "x": None, "y": None})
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
        left_frame.setMinimumWidth(800)
        left_layout = QVBoxLayout(left_frame)
        left_layout.setSpacing(10)
        input_frame = QWidget()
        input_frame.setStyleSheet("background-color: white; padding: 10px;")
        input_layout = QGridLayout(input_frame)
        input_layout.setHorizontalSpacing(10)
        input_layout.setVerticalSpacing(10)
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
        self.warehouse_entry_equipment = QLineEdit(input_frame)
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
        for i, (label_text, widget) in enumerate(inputs[:5]):
            label = QLabel(label_text, input_frame)
            label.setStyleSheet("font: 11px Arial; padding: 5px;")
            input_layout.addWidget(label, i, 0)
            input_layout.addWidget(widget, i, 1)
        for i, (label_text, widget) in enumerate(inputs[5:]):
            label = QLabel(label_text, input_frame)
            label.setStyleSheet("font: 11px Arial; padding: 5px;")
            input_layout.addWidget(label, i, 2)
            input_layout.addWidget(widget, i, 3)
        left_layout.addWidget(input_frame)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 10px;")
        button_layout = QHBoxLayout(button_frame)
        export_button = QPushButton("Экспортировать в файл", button_frame)
        export_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 120px;")
        export_button.setIcon(QIcon.fromTheme("document-save", QIcon(":/icons/export.png")))
        export_button.clicked.connect(self.export_to_excel)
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
        button_layout.addWidget(export_button)
        button_layout.addWidget(add_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(update_button)
        left_layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 5px;")
        search_layout = QHBoxLayout(search_frame)
        self.search_fields_warehouse = []
        self.warehouse_headers = ["Производитель", "Партийный номер", "Название", "Описание", "APEX", "Количество на заказ", "Количество на складе", "Единица измерения", "Необходимый остаток", "Поставщик", "Привязка к оборудованию"]
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT DISTINCT manufacturer FROM warehouse')
                manufacturers = [row[0] if row[0] else '' for row in cursor.fetchall()]
        except sqlite3.OperationalError as e:
            manufacturers = ['']
        search_widget = QWidget()
        search_layout_inner = QHBoxLayout(search_widget)
        search_layout_inner.setContentsMargins(0, 0, 0, 0)
        search_layout_inner.setSpacing(5)
        self.manufacturer_combo = QComboBox(search_widget)
        self.manufacturer_combo.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
        model = QStandardItemModel()
        for manufacturer in sorted(set(manufacturers)):
            item = QStandardItem(manufacturer if manufacturer else "Пустое значение")
            item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            item.setData(Qt.Unchecked, Qt.CheckStateRole)
            model.appendRow(item)
        apply_item = QStandardItem("")
        apply_item.setFlags(Qt.NoItemFlags)
        apply_item.setData("apply_button", Qt.UserRole)
        model.appendRow(apply_item)
        self.manufacturer_combo.setModel(model)
        self.manufacturer_combo.setCurrentIndex(-1)
        self.manufacturer_combo.setCurrentText("Выберите производителя")
        list_view = QListView()
        list_view.setModel(model)
        delegate = ApplyButtonDelegate(self.manufacturer_combo, self.apply_all_filters)
        list_view.setItemDelegate(delegate)
        self.manufacturer_combo.setView(list_view)
        self.manufacturer_combo.activated.connect(self.apply_all_filters)
        self.search_fields_warehouse.append(self.manufacturer_combo)
        search_layout_inner.addWidget(self.manufacturer_combo)
        clear_button = QPushButton(search_widget)
        clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
        clear_button.setText("×")
        clear_button.clicked.connect(self.clear_manufacturer_filter)
        clear_button.hide()
        self.manufacturer_combo.activated.connect(lambda: clear_button.setVisible(True))
        search_layout_inner.addWidget(clear_button)
        search_layout.addWidget(search_widget)
        search_widget = QWidget()
        search_layout_inner = QHBoxLayout(search_widget)
        search_layout_inner.setContentsMargins(0, 0, 0, 0)
        search_layout_inner.setSpacing(5)
        self.order_quantity_combo = QComboBox(search_widget)
        self.order_quantity_combo.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
        model = QStandardItemModel()
        item = QStandardItem("Нехватка на складе")
        item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        item.setData(Qt.Unchecked, Qt.CheckStateRole)
        model.appendRow(item)
        apply_item = QStandardItem("")
        apply_item.setFlags(Qt.NoItemFlags)
        apply_item.setData("apply_button", Qt.UserRole)
        model.appendRow(apply_item)
        self.order_quantity_combo.setModel(model)
        self.order_quantity_combo.setCurrentIndex(-1)
        self.order_quantity_combo.setCurrentText("Количество на заказ")
        list_view = QListView()
        list_view.setModel(model)
        delegate = ApplyButtonDelegate(self.order_quantity_combo, self.apply_all_filters)
        list_view.setItemDelegate(delegate)
        self.order_quantity_combo.setView(list_view)
        self.order_quantity_combo.activated.connect(self.apply_all_filters)
        self.search_fields_warehouse.append(self.order_quantity_combo)
        search_layout_inner.addWidget(self.order_quantity_combo)
        clear_button = QPushButton(search_widget)
        clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
        clear_button.setText("×")
        clear_button.clicked.connect(self.clear_order_quantity_filter)
        clear_button.hide()
        self.order_quantity_combo.activated.connect(lambda: clear_button.setVisible(True))
        search_layout_inner.addWidget(clear_button)
        search_layout.addWidget(search_widget)
        self.text_search_fields = []
        for i, header in enumerate(self.warehouse_headers[2:], start=2):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 11px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 100px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(self.apply_all_filters)
            self.text_search_fields.append((search_edit, header))
            self.search_fields_warehouse.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 12px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, edit=search_edit: edit.clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        search_layout.addStretch()
        left_layout.addWidget(search_frame)
        self.warehouse_table = QTableWidget(10, 12, self)
        self.warehouse_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px; font: 12px Arial; color: #333;")
        self.warehouse_table.setMinimumHeight(400)
        self.warehouse_table.setHorizontalHeaderLabels(["ID", "Производитель", "Партийный номер", "Название", "Описание", "APEX", "Количество на заказ", "Количество на складе", "Единица измерения", "Необходимый остаток", "Поставщик", "Привязка к оборудованию"])
        self.warehouse_table.setColumnHidden(0, True)
        self.warehouse_table.setEditTriggers(QTableWidget.NoEditTriggers)
        settings = load_settings(self.parent().settings_path)
        if "tree_warehouse_columns" not in settings:
            settings["tree_warehouse_columns"] = {}
        for col, width in settings["tree_warehouse_columns"].items():
            try:
                col_index = self.warehouse_headers.index(col) + 1
                if col_index > 0 and col_index < 12:
                    self.warehouse_table.setColumnWidth(col_index, width)
            except ValueError:
                pass
        self.warehouse_table.resizeColumnsToContents()
        self.warehouse_table.cellClicked.connect(self.on_warehouse_table_click)
        self.warehouse_table.cellDoubleClicked.connect(self.on_warehouse_table_double_click)
        self.warehouse_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none; background-color: white;")
        scroll_area.setWidget(self.warehouse_table)
        scroll_area.setWidgetResizable(True)
        left_layout.addWidget(scroll_area, stretch=1)
        layout.addWidget(left_frame, stretch=1)
        self.update_warehouse_table()

    def clear_manufacturer_filter(self):
        model = self.manufacturer_combo.model()
        for row in range(model.rowCount()):
            item = model.item(row)
            if item.data(Qt.UserRole) != "apply_button":
                item.setCheckState(Qt.Unchecked)
        self.manufacturer_combo.setCurrentIndex(-1)
        self.manufacturer_combo.setCurrentText("Выберите производителя")
        self.apply_all_filters()
        self.sender().hide()

    def clear_order_quantity_filter(self):
        model = self.order_quantity_combo.model()
        for row in range(model.rowCount()):
            item = model.item(row)
            if item.data(Qt.UserRole) != "apply_button":
                item.setCheckState(Qt.Unchecked)
        self.order_quantity_combo.setCurrentIndex(-1)
        self.order_quantity_combo.setCurrentText("Количество на заказ")
        self.apply_all_filters()
        self.sender().hide()

    def update_warehouse_table(self):
        self.warehouse_table.setRowCount(0)
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute('SELECT id, manufacturer, part_number, name, description, apex, quantity, unit, required_stock, supplier, equipment FROM warehouse')
                rows = cursor.fetchall()
            self.warehouse_table.setRowCount(len(rows))
            for row, item in enumerate(rows):
                for col, value in enumerate(item):
                    if col >= 6:
                        table_item = QTableWidgetItem(str(value) if value else "")
                        table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                        self.warehouse_table.setItem(row, col + 1, table_item)
                    else:
                        table_item = QTableWidgetItem(str(value) if value else "")
                        table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                        self.warehouse_table.setItem(row, col, table_item)
                quantity = float(item[6]) if item[6] else 0
                required_stock = float(item[8]) if item[8] else 0
                order_quantity = max(0, required_stock - quantity)
                table_item = QTableWidgetItem(str(order_quantity))
                table_item.setFlags(table_item.flags() & ~Qt.ItemIsEditable)
                self.warehouse_table.setItem(row, 6, table_item)
                if order_quantity > 0:
                    for col in range(self.warehouse_table.columnCount()):
                        cell_item = self.warehouse_table.item(row, col)
                        if cell_item:
                            cell_item.setBackground(QBrush(QColor(255, 192, 203)))
                self.warehouse_table.setRowHidden(row, False)
            self.warehouse_table.resizeColumnsToContents()
            self.warehouse_table.viewport().update()
            self.apply_all_filters()
        except sqlite3.OperationalError as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")

    def add_warehouse_item(self):
        add_warehouse_item_action(self)
        self.update_warehouse_table()

    def update_warehouse_record(self):
        update_warehouse_record_action(self)
        self.update_warehouse_table()

    def delete_warehouse_item(self):
        delete_warehouse_item_action(self)
        self.update_warehouse_table()

    def on_warehouse_table_click(self, row, col):
        self.warehouse_table.clearSelection()
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.current_warehouse_item_id = item_id.text()
            self.warehouse_entry_manufacturer.setText(self.warehouse_table.item(row, 1).text() if self.warehouse_table.item(row, 1) else "")
            self.warehouse_entry_part_number.setText(self.warehouse_table.item(row, 2).text() if self.warehouse_table.item(row, 2) else "")
            self.warehouse_entry_name.setText(self.warehouse_table.item(row, 3).text() if self.warehouse_table.item(row, 3) else "")
            self.warehouse_entry_description.setText(self.warehouse_table.item(row, 4).text() if self.warehouse_table.item(row, 4) else "")
            self.warehouse_entry_apex.setText(self.warehouse_table.item(row, 5).text() if self.warehouse_table.item(row, 5) else "")
            self.warehouse_entry_quantity.setText(self.warehouse_table.item(row, 7).text() if self.warehouse_table.item(row, 7) else "")
            self.warehouse_entry_unit.setCurrentText(self.warehouse_table.item(row, 8).text() if self.warehouse_table.item(row, 8) else "")
            self.warehouse_entry_required_stock.setText(self.warehouse_table.item(row, 9).text() if self.warehouse_table.item(row, 9) else "")
            self.warehouse_entry_supplier.setText(self.warehouse_table.item(row, 10).text() if self.warehouse_table.item(row, 10) else "")
            self.warehouse_entry_equipment.setText(self.warehouse_table.item(row, 11).text() if self.warehouse_table.item(row, 11) else "")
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

    def on_warehouse_table_double_click(self, row, col):
        self.warehouse_table.clearSelection()
        self.warehouse_table.selectRow(row)
        item_id = self.warehouse_table.item(row, 0)
        if item_id:
            self.current_warehouse_item_id = item_id.text()
            self.warehouse_entry_manufacturer.setText(self.warehouse_table.item(row, 1).text() if self.warehouse_table.item(row, 1) else "")
            self.warehouse_entry_part_number.setText(self.warehouse_table.item(row, 2).text() if self.warehouse_table.item(row, 2) else "")
            self.warehouse_entry_name.setText(self.warehouse_table.item(row, 3).text() if self.warehouse_table.item(row, 3) else "")
            self.warehouse_entry_description.setText(self.warehouse_table.item(row, 4).text() if self.warehouse_table.item(row, 4) else "")
            self.warehouse_entry_apex.setText(self.warehouse_table.item(row, 5).text() if self.warehouse_table.item(row, 5) else "")
            self.warehouse_entry_quantity.setText(self.warehouse_table.item(row, 7).text() if self.warehouse_table.item(row, 7) else "")
            self.warehouse_entry_unit.setCurrentText(self.warehouse_table.item(row, 8).text() if self.warehouse_table.item(row, 8) else "")
            self.warehouse_entry_required_stock.setText(self.warehouse_table.item(row, 9).text() if self.warehouse_table.item(row, 9) else "")
            self.warehouse_entry_supplier.setText(self.warehouse_table.item(row, 10).text() if self.warehouse_table.item(row, 10) else "")
            self.warehouse_entry_equipment.setText(self.warehouse_table.item(row, 11).text() if self.warehouse_table.item(row, 11) else "")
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

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            if "tree_warehouse_columns" not in settings:
                settings["tree_warehouse_columns"] = {}
            headers = ["ID", "Производитель", "Партийный номер", "Название", "Описание", "APEX", "Количество на заказ", "Количество на складе", "Единица измерения", "Необходимый остаток", "Поставщик", "Привязка к оборудованию"]
            if logicalIndex < len(headers):
                settings["tree_warehouse_columns"][headers[logicalIndex]] = newSize
                with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception as e:
            pass

    def apply_all_filters(self):
        manufacturer_filter = []
        manufacturer_model = self.manufacturer_combo.model()
        for row in range(manufacturer_model.rowCount()):
            item = manufacturer_model.item(row)
            if item.data(Qt.UserRole) != "apply_button" and item.checkState() == Qt.Checked:
                manufacturer_filter.append(item.text() if item.text() != "Пустое значение" else "")
        shortage_checked = self.order_quantity_combo.model().item(0).checkState() == Qt.Checked if self.order_quantity_combo.model().rowCount() > 0 else False
        text_filters = {}
        for search_edit, header in self.text_search_fields:
            text = search_edit.text()
            if text:
                text_filters[header] = text.lower()
        for row in range(self.warehouse_table.rowCount()):
            hide_row = False
            # Filter by manufacturer
            if manufacturer_filter:
                item = self.warehouse_table.item(row, 1)
                value = item.text() if item else ""
                if value not in manufacturer_filter:
                    hide_row = True
            # Filter by shortage
            if shortage_checked:
                item = self.warehouse_table.item(row, 6)
                value = float(item.text()) if item and item.text() else 0
                if value <= 0:
                    hide_row = True
            # Filter by text searches
            for header, text in text_filters.items():
                col_index = self.warehouse_headers.index(header) + 1
                item = self.warehouse_table.item(row, col_index)
                if item and text not in item.text().lower():
                    hide_row = True
            self.warehouse_table.setRowHidden(row, hide_row)
        self.warehouse_table.viewport().update()

    def export_to_excel(self):
        reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Reports")
        os.makedirs(reports_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = os.path.join(reports_dir, f"Order_{timestamp}.xlsx")
        data = []
        col_order = [1, 2, 3, 6, 4, 5, 7, 8, 9, 10, 11]  # Производитель, Партийный номер, Название, Количество на заказ, Описание, APEX, Количество на складе, Единица измерения, Необходимый остаток, Поставщик, Привязка к оборудованию
        headers_new = [self.warehouse_headers[i-1] for i in col_order]
        data.append(headers_new)
        for row in range(self.warehouse_table.rowCount()):
            if self.warehouse_table.isRowHidden(row):
                continue
            row_data = []
            for col in col_order:
                item = self.warehouse_table.item(row, col)
                row_data.append(item.text() if item else "")
            data.append(row_data)
        df = pd.DataFrame(data[1:], columns=data[0])
        df.sort_values(by="Производитель", inplace=True)
        df.to_excel(file_path, index=False)
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active
        for col in range(1, ws.max_column + 1):
            max_length = 0
            for cell in ws[ws.cell(row=1, column=col).column_letter]:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            adjusted_width = max_length + 2
            ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = adjusted_width
        wb.save(file_path)
        os.startfile(file_path)
        QMessageBox.information(self, "Успех", f"Таблица экспортирована в {file_path}")

    def closeEvent(self, event):
        try:
            window_settings = {
                "width": self.width(),
                "height": self.height(),
                "x": self.x(),
                "y": self.y()
            }
            save_settings(self.parent(), self.parent().settings_path, "parts_order_window", window_settings)
        except Exception as e:
            pass
        event.accept()