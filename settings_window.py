import json
import sqlite3
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QFrame, QMessageBox, QScrollArea, QApplication, QComboBox, QItemDelegate, QHeaderView
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from settings import load_settings, save_settings
from models import add_location, edit_location, delete_location, add_employee, edit_employee, delete_employee, add_maintenance_period, edit_maintenance_period, delete_maintenance_period

class NoElideDelegate(QItemDelegate):
    def paint(self, painter, option, index):
        option.textElideMode = Qt.ElideNone
        super().paint(painter, option, index)

class SettingsWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("settings_window", {"width": 600, "height": 600, "x": None, "y": None})
        width = window_settings.get("width", 600)
        height = window_settings.get("height", 600)
        x = window_settings.get("x")
        y = window_settings.get("y")
        screen = QApplication.primaryScreen().geometry()
        if x is None:
            x = max(0, (screen.width() - width) // 2)
        else:
            x = max(0, min(x, screen.width() - width))
        if y is None:
            y = max(0, (screen.height() - height) // 2 + 50)  # Смещение вниз на 50 пикселей
        else:
            y = max(0, min(y, screen.height() - height))
        self.setGeometry(x, y, width, height)
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Location Section
        location_border_frame = QWidget()
        location_border_frame.setStyleSheet("background-color: #f5f5f5; border: 2px solid #ddd; border-radius: 5px; padding: 10px;")
        location_layout = QVBoxLayout(location_border_frame)
        location_frame = QWidget()
        loc_layout = QHBoxLayout(location_frame)
        loc_label = QLabel("Место положения:", location_frame)
        loc_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.entry_location_loc = QLineEdit(location_frame)
        self.entry_location_loc.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; width: 40ch;")
        self.entry_location_loc.setEnabled(True)
        loc_layout.addWidget(loc_label)
        loc_layout.addWidget(self.entry_location_loc)
        location_buttons_frame = QWidget()
        location_buttons_layout = QHBoxLayout(location_buttons_frame)
        add_location_button = QPushButton("Добавить местоположение", location_buttons_frame)
        add_location_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        add_location_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_location_button.clicked.connect(self.add_location)
        edit_location_button = QPushButton("Редактировать местоположение", location_buttons_frame)
        edit_location_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        edit_location_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        edit_location_button.clicked.connect(self.edit_location)
        delete_location_button = QPushButton("Удалить местоположение", location_buttons_frame)
        delete_location_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 150px;")
        delete_location_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_location_button.clicked.connect(self.delete_location)
        location_buttons_layout.addWidget(add_location_button)
        location_buttons_layout.addWidget(edit_location_button)
        location_buttons_layout.addWidget(delete_location_button)
        location_buttons_layout.addStretch()
        self.location_table = QTableWidget(10, 2, location_border_frame)
        self.location_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.location_table.setHorizontalHeaderLabels(["ID", "Место положения"])
        self.location_table.setColumnHidden(0, True)
        self.location_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.location_table.setItemDelegate(NoElideDelegate())
        self.location_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.location_table.horizontalHeader().setMinimumSectionSize(100)
        self.location_table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for col in settings.get("tree_location_columns", {}):
            if col in ["ID", "Место положения"]:
                col_index = ["ID", "Место положения"].index(col)
                self.location_table.setColumnWidth(col_index, settings["tree_location_columns"][col])
        self.location_table.cellClicked.connect(self.on_location_table_click)
        self.location_table.cellDoubleClicked.connect(self.on_location_table_double_click)
        self.location_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        location_layout.addWidget(location_frame)
        location_layout.addWidget(location_buttons_frame)
        location_layout.addWidget(self.location_table)
        layout.addWidget(location_border_frame)

        # Employee Section
        employee_border_frame = QWidget()
        employee_border_frame.setStyleSheet("background-color: #f5f5f5; border: 2px solid #ddd; border-radius: 5px; padding: 10px;")
        employee_layout = QVBoxLayout(employee_border_frame)
        employee_frame = QWidget()
        emp_layout = QHBoxLayout(employee_frame)
        emp_label = QLabel("Имя сотрудника:", employee_frame)
        emp_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.entry_employee_name = QLineEdit(employee_frame)
        self.entry_employee_name.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; width: 40ch;")
        self.entry_employee_name.setEnabled(True)
        emp_layout.addWidget(emp_label)
        emp_layout.addWidget(self.entry_employee_name)
        employee_buttons_frame = QWidget()
        employee_buttons_layout = QHBoxLayout(employee_buttons_frame)
        add_employee_button = QPushButton("Добавить сотрудника", employee_buttons_frame)
        add_employee_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        add_employee_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_employee_button.clicked.connect(self.add_employee)
        edit_employee_button = QPushButton("Редактировать сотрудника", employee_buttons_frame)
        edit_employee_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        edit_employee_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        edit_employee_button.clicked.connect(self.edit_employee)
        delete_employee_button = QPushButton("Удалить сотрудника", employee_buttons_frame)
        delete_employee_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 150px;")
        delete_employee_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_employee_button.clicked.connect(self.delete_employee)
        employee_buttons_layout.addWidget(add_employee_button)
        employee_buttons_layout.addWidget(edit_employee_button)
        employee_buttons_layout.addWidget(delete_employee_button)
        employee_buttons_layout.addStretch()
        self.employee_table = QTableWidget(10, 2, employee_border_frame)
        self.employee_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.employee_table.setHorizontalHeaderLabels(["ID", "Имя сотрудника"])
        self.employee_table.setColumnHidden(0, True)
        self.employee_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.employee_table.setItemDelegate(NoElideDelegate())
        self.employee_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.employee_table.horizontalHeader().setMinimumSectionSize(100)
        self.employee_table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for col in settings.get("tree_employee_columns", {}):
            if col in ["ID", "Имя сотрудника"]:
                col_index = ["ID", "Имя сотрудника"].index(col)
                self.employee_table.setColumnWidth(col_index, settings["tree_employee_columns"][col])
        self.employee_table.cellClicked.connect(self.on_employee_table_click)
        self.employee_table.cellDoubleClicked.connect(self.on_employee_table_double_click)
        self.employee_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        employee_layout.addWidget(employee_frame)
        employee_layout.addWidget(employee_buttons_frame)
        employee_layout.addWidget(self.employee_table)
        layout.addWidget(employee_border_frame)

        # Maintenance Period Section
        maintenance_border_frame = QWidget()
        maintenance_border_frame.setStyleSheet("background-color: #f5f5f5; border: 2px solid #ddd; border-radius: 5px; padding: 10px;")
        maintenance_layout = QVBoxLayout(maintenance_border_frame)
        maintenance_frame = QWidget()
        maint_layout = QHBoxLayout(maintenance_frame)
        maint_label = QLabel("Период обслуживания:", maintenance_frame)
        maint_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.entry_maintenance_period = QLineEdit(maintenance_frame)
        self.entry_maintenance_period.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; width: 20ch;")
        self.entry_maintenance_period.setEnabled(True)
        self.combo_maintenance_unit = QComboBox(maintenance_frame)
        self.combo_maintenance_unit.addItems(["дней", "месяцев", "лет"])
        self.combo_maintenance_unit.setStyleSheet("font: 11px Arial; padding: 5px; border: 1px solid #ccc; border-radius: 3px; width: 10ch;")
        maint_layout.addWidget(maint_label)
        maint_layout.addWidget(self.entry_maintenance_period)
        maint_layout.addWidget(self.combo_maintenance_unit)
        maintenance_buttons_frame = QWidget()
        maintenance_buttons_layout = QHBoxLayout(maintenance_buttons_frame)
        add_maintenance_button = QPushButton("Добавить период", maintenance_buttons_frame)
        add_maintenance_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        add_maintenance_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_maintenance_button.clicked.connect(self.add_maintenance_period)
        edit_maintenance_button = QPushButton("Редактировать период", maintenance_buttons_frame)
        edit_maintenance_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        edit_maintenance_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        edit_maintenance_button.clicked.connect(self.edit_maintenance_period)
        delete_maintenance_button = QPushButton("Удалить период", maintenance_buttons_frame)
        delete_maintenance_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 150px;")
        delete_maintenance_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_maintenance_button.clicked.connect(self.delete_maintenance_period)
        maintenance_buttons_layout.addWidget(add_maintenance_button)
        maintenance_buttons_layout.addWidget(edit_maintenance_button)
        maintenance_buttons_layout.addWidget(delete_maintenance_button)
        maintenance_buttons_layout.addStretch()
        self.maintenance_period_table = QTableWidget(10, 2, maintenance_border_frame)
        self.maintenance_period_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.maintenance_period_table.setHorizontalHeaderLabels(["ID", "Период обслуживания"])
        self.maintenance_period_table.setColumnHidden(0, True)
        self.maintenance_period_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.maintenance_period_table.setItemDelegate(NoElideDelegate())
        self.maintenance_period_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.maintenance_period_table.horizontalHeader().setMinimumSectionSize(100)
        self.maintenance_period_table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for col in settings.get("tree_maintenance_period_columns", {}):
            if col in ["ID", "Период обслуживания"]:
                col_index = ["ID", "Период обслуживания"].index(col)
                self.maintenance_period_table.setColumnWidth(col_index, settings["tree_maintenance_period_columns"][col])
        self.maintenance_period_table.cellClicked.connect(self.on_maintenance_period_table_click)
        self.maintenance_period_table.cellDoubleClicked.connect(self.on_maintenance_period_table_double_click)
        self.maintenance_period_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        maintenance_layout.addWidget(maintenance_frame)
        maintenance_layout.addWidget(maintenance_buttons_frame)
        maintenance_layout.addWidget(self.maintenance_period_table)
        layout.addWidget(maintenance_border_frame)

        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(central_widget)
        scroll_area.setWidgetResizable(True)
        self.setCentralWidget(scroll_area)

        self.update_location_table()
        self.update_employee_table()
        self.update_maintenance_period_table()

    def update_location_table(self):
        self.location_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("SELECT id, name FROM locations")
            rows = cursor.fetchall()
        self.location_table.setRowCount(len(rows))
        for row, (id_, name) in enumerate(rows):
            id_item = QTableWidgetItem(str(id_))
            id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)
            id_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.location_table.setItem(row, 0, id_item)
            name_item = QTableWidgetItem(name if name else "")
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            name_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.location_table.setItem(row, 1, name_item)
        self.location_table.setColumnHidden(0, True)
        for col in range(1, self.location_table.columnCount()):
            self.location_table.setColumnWidth(col, 150)
        self.location_table.resizeColumnsToContents()

    def update_employee_table(self):
        self.employee_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("SELECT id, name FROM employees")
            rows = cursor.fetchall()
        self.employee_table.setRowCount(len(rows))
        for row, (id_, name) in enumerate(rows):
            id_item = QTableWidgetItem(str(id_))
            id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)
            id_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.employee_table.setItem(row, 0, id_item)
            name_item = QTableWidgetItem(name if name else "")
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            name_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.employee_table.setItem(row, 1, name_item)
        self.employee_table.setColumnHidden(0, True)
        for col in range(1, self.employee_table.columnCount()):
            self.employee_table.setColumnWidth(col, 150)
        self.employee_table.resizeColumnsToContents()

    def update_maintenance_period_table(self):
        self.maintenance_period_table.setRowCount(0)
        with self.parent().conn:
            cursor = self.parent().conn.cursor()
            cursor.execute("SELECT id, period, unit FROM maintenance_periods")
            rows = cursor.fetchall()
        self.maintenance_period_table.setRowCount(len(rows))
        for row, (id_, period, unit) in enumerate(rows):
            id_item = QTableWidgetItem(str(id_))
            id_item.setFlags(id_item.flags() & ~Qt.ItemIsEditable)
            id_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.maintenance_period_table.setItem(row, 0, id_item)
            period_item = QTableWidgetItem(f"{period} {unit}" if period and unit else "")
            period_item.setFlags(period_item.flags() & ~Qt.ItemIsEditable)
            period_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.maintenance_period_table.setItem(row, 1, period_item)
        self.maintenance_period_table.setColumnHidden(0, True)
        for col in range(1, self.maintenance_period_table.columnCount()):
            self.maintenance_period_table.setColumnWidth(col, 150)
        self.maintenance_period_table.resizeColumnsToContents()

    def on_location_table_click(self, row, col):
        self.location_table.clearSelection()
        self.location_table.selectRow(row)
        item_id = self.location_table.item(row, 0)
        if item_id:
            self.entry_location_loc.setText(self.location_table.item(row, 1).text())
            self.entry_location_loc.setEnabled(False)

    def on_location_table_double_click(self, row, col):
        self.location_table.clearSelection()
        self.location_table.selectRow(row)
        item_id = self.location_table.item(row, 0)
        if item_id:
            self.entry_location_loc.setText(self.location_table.item(row, 1).text())
            self.entry_location_loc.setEnabled(True)

    def on_employee_table_click(self, row, col):
        self.employee_table.clearSelection()
        self.employee_table.selectRow(row)
        item_id = self.employee_table.item(row, 0)
        if item_id:
            self.entry_employee_name.setText(self.employee_table.item(row, 1).text())
            self.entry_employee_name.setEnabled(False)

    def on_employee_table_double_click(self, row, col):
        self.employee_table.clearSelection()
        self.employee_table.selectRow(row)
        item_id = self.employee_table.item(row, 0)
        if item_id:
            self.entry_employee_name.setText(self.employee_table.item(row, 1).text())
            self.entry_employee_name.setEnabled(True)

    def on_maintenance_period_table_click(self, row, col):
        self.maintenance_period_table.clearSelection()
        self.maintenance_period_table.selectRow(row)
        item_id = self.maintenance_period_table.item(row, 0)
        if item_id:
            period_text = self.maintenance_period_table.item(row, 1).text()
            period_parts = period_text.split()
            if len(period_parts) == 2:
                period, unit = period_parts
                self.entry_maintenance_period.setText(period)
                self.combo_maintenance_unit.setCurrentText(unit)
            self.entry_maintenance_period.setEnabled(False)
            self.combo_maintenance_unit.setEnabled(False)

    def on_maintenance_period_table_double_click(self, row, col):
        self.maintenance_period_table.clearSelection()
        self.maintenance_period_table.selectRow(row)
        item_id = self.maintenance_period_table.item(row, 0)
        if item_id:
            period_text = self.maintenance_period_table.item(row, 1).text()
            period_parts = period_text.split()
            if len(period_parts) == 2:
                period, unit = period_parts
                self.entry_maintenance_period.setText(period)
                self.combo_maintenance_unit.setCurrentText(unit)
            self.entry_maintenance_period.setEnabled(True)
            self.combo_maintenance_unit.setEnabled(True)

    def add_location(self):
        location = self.entry_location_loc.text()
        try:
            add_location(self.parent().conn, location)
            QMessageBox.information(self, "Успех", f"Добавлено местоположение: {location}")
            self.entry_location_loc.clear()
            self.update_location_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def edit_location(self):
        selected_items = self.location_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите местоположение для редактирования!")
            return
        location_id = self.location_table.item(selected_items[0].row(), 0).text()
        new_location = self.entry_location_loc.text()
        try:
            edit_location(self.parent().conn, location_id, new_location)
            QMessageBox.information(self, "Успех", f"Местоположение ID {location_id} обновлено")
            self.entry_location_loc.clear()
            self.update_location_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def delete_location(self):
        selected_items = self.location_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите местоположение для удаления!")
            return
        location_id = self.location_table.item(selected_items[0].row(), 0).text()
        try:
            delete_location(self.parent().conn, location_id)
            QMessageBox.information(self, "Успех", f"Местоположение ID {location_id} удалено")
            self.entry_location_loc.clear()
            self.update_location_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def add_employee(self):
        employee_name = self.entry_employee_name.text()
        try:
            add_employee(self.parent().conn, employee_name)
            QMessageBox.information(self, "Успех", f"Добавлен сотрудник: {employee_name}")
            self.entry_employee_name.clear()
            self.update_employee_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def edit_employee(self):
        selected_items = self.employee_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите сотрудника для редактирования!")
            return
        employee_id = self.employee_table.item(selected_items[0].row(), 0).text()
        new_employee_name = self.entry_employee_name.text()
        try:
            edit_employee(self.parent().conn, employee_id, new_employee_name)
            QMessageBox.information(self, "Успех", f"Сотрудник ID {employee_id} обновлён")
            self.entry_employee_name.clear()
            self.update_employee_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def delete_employee(self):
        selected_items = self.employee_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите сотрудника для удаления!")
            return
        employee_id = self.employee_table.item(selected_items[0].row(), 0).text()
        try:
            delete_employee(self.parent().conn, employee_id)
            QMessageBox.information(self, "Успех", f"Сотрудник ID {employee_id} удалён")
            self.entry_employee_name.clear()
            self.update_employee_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def add_maintenance_period(self):
        period = self.entry_maintenance_period.text()
        unit = self.combo_maintenance_unit.currentText()
        try:
            add_maintenance_period(self.parent().conn, period, unit)
            QMessageBox.information(self, "Успех", f"Добавлен период обслуживания: {period} {unit}")
            self.entry_maintenance_period.clear()
            self.combo_maintenance_unit.setCurrentIndex(0)
            self.update_maintenance_period_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def edit_maintenance_period(self):
        selected_items = self.maintenance_period_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите период для редактирования!")
            return
        period_id = self.maintenance_period_table.item(selected_items[0].row(), 0).text()
        new_period = self.entry_maintenance_period.text()
        new_unit = self.combo_maintenance_unit.currentText()
        try:
            edit_maintenance_period(self.parent().conn, period_id, new_period, new_unit)
            QMessageBox.information(self, "Успех", f"Период обслуживания ID {period_id} обновлён")
            self.entry_maintenance_period.clear()
            self.combo_maintenance_unit.setCurrentIndex(0)
            self.update_maintenance_period_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def delete_maintenance_period(self):
        selected_items = self.maintenance_period_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите период для удаления!")
            return
        period_id = self.maintenance_period_table.item(selected_items[0].row(), 0).text()
        try:
            delete_maintenance_period(self.parent().conn, period_id)
            QMessageBox.information(self, "Успех", f"Период обслуживания ID {period_id} удалён")
            self.entry_maintenance_period.clear()
            self.combo_maintenance_unit.setCurrentIndex(0)
            self.update_maintenance_period_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            if self.sender() == self.location_table.horizontalHeader():
                headers = ["ID", "Место положения"]
                if logicalIndex < len(headers):
                    settings.setdefault("tree_location_columns", {})[headers[logicalIndex]] = newSize
            elif self.sender() == self.employee_table.horizontalHeader():
                headers = ["ID", "Имя сотрудника"]
                if logicalIndex < len(headers):
                    settings.setdefault("tree_employee_columns", {})[headers[logicalIndex]] = newSize
            elif self.sender() == self.maintenance_period_table.horizontalHeader():
                headers = ["ID", "Период обслуживания"]
                if logicalIndex < len(headers):
                    settings.setdefault("tree_maintenance_period_columns", {})[headers[logicalIndex]] = newSize
            with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Error in save_column_widths: {str(e)}")

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "settings_window", window_settings)
        event.accept()