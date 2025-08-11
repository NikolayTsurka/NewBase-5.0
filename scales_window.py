import json
import sqlite3
import os
from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QComboBox, QScrollArea, QMessageBox, QApplication, QDialog, QCheckBox, QDialogButtonBox, QSizePolicy, QSplitter, QHeaderView, QItemDelegate
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtCore import Qt
from datetime import datetime
from settings import load_settings, save_settings
from models import add_scale, update_scale, delete_scale, get_or_create_location
from utils import update_scales_photo_display, rename_photo_scales, add_photo, clean_filename_part

class NoElideDelegate(QItemDelegate):
    def paint(self, painter, option, index):
        option.textElideMode = Qt.ElideNone
        super().paint(painter, option, index)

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
        layout.setContentsMargins(1, 1, 1, 1)
        self.photo_label = ClickableLabel(self)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("background-color: black;")
        self.photo_path = photo_path
        if photo_path and os.path.exists(photo_path):
            pixmap = QPixmap(photo_path)
            if not pixmap.isNull():
                screen_size = QApplication.primaryScreen().availableGeometry().size()
                pixmap = pixmap.scaled(screen_size.width() - 10, screen_size.height() - 50, Qt.KeepAspectRatio, Qt.SmoothTransformation)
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

class ScalesWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_item_id = None
        self.current_measuring_photo_path = None
        self.current_platform_photo_path = None
        self.current_computer_photo_path = None
        self.setWindowTitle("Весы")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("scales_window", {"width": 1400, "height": 768, "x": None, "y": None})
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
        photo_frames = QSplitter(Qt.Horizontal)
        photo_frames.setChildrenCollapsible(False)
        photo_frames_settings = settings.get("scales_photo_frames", {"measuring": [width//3, 150], "platform": [width//3, 150], "computer": [width//3, 150]})
        photo_frames.setSizes([photo_frames_settings["measuring"][0], photo_frames_settings["platform"][0], photo_frames_settings["computer"][0]])
        self.measuring_photo_frame = QWidget()
        self.measuring_photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 3px; padding: 2px;")
        self.measuring_photo_frame.setMaximumHeight(150)
        measuring_photo_layout = QVBoxLayout(self.measuring_photo_frame)
        measuring_photo_layout.setContentsMargins(0, 0, 0, 0)
        measuring_photo_layout.setSpacing(0)
        self.measuring_photo_label = QLabel("Фото ИБ отсутствует", self.measuring_photo_frame)
        self.measuring_photo_label.setObjectName("measuring")
        self.measuring_photo_label.setAlignment(Qt.AlignCenter)
        self.measuring_photo_label.setStyleSheet("font: 7px Arial; color: #2196F3; background-color: white; border: 1px solid #ddd; padding: 0px;")
        self.measuring_photo_label.setMinimumSize(width//3 - 10, 150)
        self.measuring_photo_label.setMaximumSize(width//3 - 10, 150)
        self.measuring_photo_label.setMouseTracking(True)
        self.measuring_add_photo_button = QPushButton("Добавить фото ИБ", self.measuring_photo_frame)
        self.measuring_add_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 50px;")
        self.measuring_add_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.measuring_add_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='measuring'))
        self.measuring_change_photo_button = QPushButton("Изменить фото ИБ", self.measuring_photo_frame)
        self.measuring_change_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 50px;")
        self.measuring_change_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.measuring_change_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='measuring'))
        self.measuring_change_photo_button.hide()
        measuring_photo_layout.addWidget(self.measuring_photo_label)
        measuring_photo_layout.addWidget(self.measuring_add_photo_button)
        measuring_photo_layout.addWidget(self.measuring_change_photo_button)
        photo_frames.addWidget(self.measuring_photo_frame)
        self.platform_photo_frame = QWidget()
        self.platform_photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 3px; padding: 2px;")
        self.platform_photo_frame.setMaximumHeight(150)
        platform_photo_layout = QVBoxLayout(self.platform_photo_frame)
        platform_photo_layout.setContentsMargins(0, 0, 0, 0)
        platform_photo_layout.setSpacing(0)
        self.platform_photo_label = QLabel("Фото Платформы отсутствует", self.platform_photo_frame)
        self.platform_photo_label.setObjectName("platform")
        self.platform_photo_label.setAlignment(Qt.AlignCenter)
        self.platform_photo_label.setStyleSheet("font: 7px Arial; color: #2196F3; background-color: white; border: 1px solid #ddd; padding: 0px;")
        self.platform_photo_label.setMinimumSize(width//3 - 10, 150)
        self.platform_photo_label.setMaximumSize(width//3 - 10, 150)
        self.platform_photo_label.setMouseTracking(True)
        self.platform_add_photo_button = QPushButton("Добавить фото Пл", self.platform_photo_frame)
        self.platform_add_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 50px;")
        self.platform_add_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.platform_add_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='platform'))
        self.platform_change_photo_button = QPushButton("Изменить фото Пл", self.platform_photo_frame)
        self.platform_change_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 50px;")
        self.platform_change_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.platform_change_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='platform'))
        self.platform_change_photo_button.hide()
        platform_photo_layout.addWidget(self.platform_photo_label)
        platform_photo_layout.addWidget(self.platform_add_photo_button)
        platform_photo_layout.addWidget(self.platform_change_photo_button)
        photo_frames.addWidget(self.platform_photo_frame)
        self.computer_photo_frame = QWidget()
        self.computer_photo_frame.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 3px; padding: 2px;")
        self.computer_photo_frame.setMaximumHeight(150)
        computer_photo_layout = QVBoxLayout(self.computer_photo_frame)
        computer_photo_layout.setContentsMargins(0, 0, 0, 0)
        computer_photo_layout.setSpacing(0)
        self.computer_photo_label = QLabel("Фото Компьютера отсутствует", self.computer_photo_frame)
        self.computer_photo_label.setObjectName("computer")
        self.computer_photo_label.setAlignment(Qt.AlignCenter)
        self.computer_photo_label.setStyleSheet("font: 7px Arial; color: #2196F3; background-color: white; border: 1px solid #ddd; padding: 0px;")
        self.computer_photo_label.setMinimumSize(width//3 - 10, 150)
        self.computer_photo_label.setMaximumSize(width//3 - 10, 150)
        self.computer_photo_label.setMouseTracking(True)
        self.computer_add_photo_button = QPushButton("Добавить фото К", self.computer_photo_frame)
        self.computer_add_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 50px;")
        self.computer_add_photo_button.setIcon(QIcon.fromTheme("document-open", QIcon(":/icons/add_photo.png")))
        self.computer_add_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='computer'))
        self.computer_change_photo_button = QPushButton("Изменить фото К", self.computer_photo_frame)
        self.computer_change_photo_button.setStyleSheet("font: 7px Arial; padding: 2px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 50px;")
        self.computer_change_photo_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        self.computer_change_photo_button.clicked.connect(lambda: self.add_photo(self.current_item_id, component='computer'))
        self.computer_change_photo_button.hide()
        computer_photo_layout.addWidget(self.computer_photo_label)
        computer_photo_layout.addWidget(self.computer_add_photo_button)
        computer_photo_layout.addWidget(self.computer_change_photo_button)
        photo_frames.addWidget(self.computer_photo_frame)
        layout.addWidget(photo_frames)
        input_frame = QWidget()
        input_frame.setStyleSheet("background-color: white; padding: 3px;")
        input_layout = QHBoxLayout(input_frame)
        input_layout.setSpacing(3)
        measuring_block_frame = QWidget()
        measuring_block_layout = QVBoxLayout(measuring_block_frame)
        measuring_block_layout.setSpacing(2)
        measuring_block_label = QLabel("Измерительный блок", measuring_block_frame)
        measuring_block_label.setStyleSheet("font: bold 10px Arial; padding: 2px;")
        measuring_block_layout.addWidget(measuring_block_label)
        measuring_input_grid = QGridLayout()
        measuring_input_grid.setSpacing(2)
        self.entry_measuring_block = QLineEdit(measuring_block_frame)
        self.entry_measuring_block.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_measuring_manufacturer = QLineEdit(measuring_block_frame)
        self.entry_measuring_manufacturer.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_measuring_serial_number = QLineEdit(measuring_block_frame)
        self.entry_measuring_serial_number.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_measuring_release_year = QLineEdit(measuring_block_frame)
        self.entry_measuring_release_year.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_measuring_apex = QLineEdit(measuring_block_frame)
        self.entry_measuring_apex.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        measuring_inputs = [
            ("ИБ:", self.entry_measuring_block),
            ("Произв.:", self.entry_measuring_manufacturer),
            ("С/Н:", self.entry_measuring_serial_number),
            ("Год:", self.entry_measuring_release_year),
            ("APEX:", self.entry_measuring_apex)
        ]
        for i, (label_text, widget) in enumerate(measuring_inputs):
            label = QLabel(label_text, measuring_block_frame)
            label.setStyleSheet("font: 9px Arial; padding: 2px;")
            measuring_input_grid.addWidget(label, i, 0)
            measuring_input_grid.addWidget(widget, i, 1)
        measuring_block_layout.addLayout(measuring_input_grid)
        input_layout.addWidget(measuring_block_frame)
        platform_frame = QWidget()
        platform_layout = QVBoxLayout(platform_frame)
        platform_layout.setSpacing(2)
        platform_label = QLabel("Платформа", platform_frame)
        platform_label.setStyleSheet("font: bold 10px Arial; padding: 2px;")
        platform_layout.addWidget(platform_label)
        platform_input_grid = QGridLayout()
        platform_input_grid.setSpacing(2)
        self.entry_platform = QLineEdit(platform_frame)
        self.entry_platform.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_platform_manufacturer = QLineEdit(platform_frame)
        self.entry_platform_manufacturer.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_platform_serial_number = QLineEdit(platform_frame)
        self.entry_platform_serial_number.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_platform_release_year = QLineEdit(platform_frame)
        self.entry_platform_release_year.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_platform_apex = QLineEdit(platform_frame)
        self.entry_platform_apex.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        platform_inputs = [
            ("Пл:", self.entry_platform),
            ("Произв.:", self.entry_platform_manufacturer),
            ("С/Н:", self.entry_platform_serial_number),
            ("Год:", self.entry_platform_release_year),
            ("APEX:", self.entry_platform_apex)
        ]
        for i, (label_text, widget) in enumerate(platform_inputs):
            label = QLabel(label_text, platform_frame)
            label.setStyleSheet("font: 9px Arial; padding: 2px;")
            platform_input_grid.addWidget(label, i, 0)
            platform_input_grid.addWidget(widget, i, 1)
        platform_layout.addLayout(platform_input_grid)
        input_layout.addWidget(platform_frame)
        computer_frame = QWidget()
        computer_layout = QVBoxLayout(computer_frame)
        computer_layout.setSpacing(2)
        computer_label = QLabel("Компьютер", computer_frame)
        computer_label.setStyleSheet("font: bold 10px Arial; padding: 2px;")
        computer_layout.addWidget(computer_label)
        computer_input_grid = QGridLayout()
        computer_input_grid.setSpacing(2)
        self.entry_computer = QLineEdit(computer_frame)
        self.entry_computer.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_computer_manufacturer = QLineEdit(computer_frame)
        self.entry_computer_manufacturer.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_computer_serial_number = QLineEdit(computer_frame)
        self.entry_computer_serial_number.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_computer_release_year = QLineEdit(computer_frame)
        self.entry_computer_release_year.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        self.entry_computer_apex = QLineEdit(computer_frame)
        self.entry_computer_apex.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 150px;")
        computer_inputs = [
            ("К:", self.entry_computer),
            ("Произв.:", self.entry_computer_manufacturer),
            ("С/Н:", self.entry_computer_serial_number),
            ("Год:", self.entry_computer_release_year),
            ("APEX:", self.entry_computer_apex)
        ]
        for i, (label_text, widget) in enumerate(computer_inputs):
            label = QLabel(label_text, computer_frame)
            label.setStyleSheet("font: 9px Arial; padding: 2px;")
            computer_input_grid.addWidget(label, i, 0)
            computer_input_grid.addWidget(widget, i, 1)
        computer_layout.addLayout(computer_input_grid)
        input_layout.addWidget(computer_frame)
        layout.addWidget(input_frame)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 3px;")
        button_layout = QHBoxLayout(button_frame)
        button_layout.setSpacing(3)
        add_button = QPushButton("Добавить запись", button_frame)
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px; min-width: 150px;")
        add_button.setIcon(QIcon.fromTheme("list-add", QIcon(":/icons/add.png")))
        add_button.clicked.connect(self.add_repair)
        delete_button = QPushButton("Удалить запись", button_frame)
        delete_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px; min-width: 150px;")
        delete_button.setIcon(QIcon.fromTheme("list-remove", QIcon(":/icons/remove.png")))
        delete_button.clicked.connect(self.delete_repair)
        update_button = QPushButton("Обновить запись", button_frame)
        update_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        update_button.setIcon(QIcon.fromTheme("document-edit", QIcon(":/icons/edit.png")))
        update_button.clicked.connect(self.update_repair)
        location_label = QLabel("Местоположение:", button_frame)
        location_label.setStyleSheet("font: 11px Arial; padding: 5px;")
        self.combo_location = QComboBox(button_frame)
        self.combo_location.setStyleSheet("""
            QComboBox {
                font: 11px Arial; 
                padding: 5px; 
                border: 1px solid #ccc; 
                border-radius: 3px; 
                min-width: 300px;
            }
            QComboBox::drop-down {
                width: 20px;
            }
            QComboBox QAbstractItemView {
                min-width: 350px;
            }
        """)
        self.combo_location.setMinimumContentsLength(40)
        self.update_location_combo()
        table_settings_button = QPushButton("Настройка таблицы", button_frame)
        table_settings_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #FFC107; color: white; border-radius: 3px; min-width: 150px;")
        table_settings_button.setIcon(QIcon.fromTheme("configure", QIcon(":/icons/settings.png")))
        table_settings_button.clicked.connect(self.open_table_settings)
        button_layout.addWidget(add_button)
        button_layout.addWidget(delete_button)
        button_layout.addWidget(update_button)
        button_layout.addWidget(location_label)
        button_layout.addWidget(self.combo_location)
        button_layout.addWidget(table_settings_button)
        button_layout.addStretch()
        layout.addWidget(button_frame)
        search_frame = QWidget()
        search_frame.setStyleSheet("background-color: white; padding: 3px;")
        search_layout = QHBoxLayout(search_frame)
        search_layout.setSpacing(3)
        self.search_fields_main = []
        self.main_table_headers = [
            "Измерительный блок", "Производитель (ИБ)", "Серийный номер (ИБ)", "APEX (ИБ)",
            "Платформа", "Производитель (Пл)", "Серийный номер (Пл)", "APEX (Пл)",
            "Компьютер", "Производитель (К)", "Серийный номер (К)", "APEX (К)", "Местоположение"
        ]
        for i, header in enumerate(self.main_table_headers):
            search_widget = QWidget()
            search_layout_inner = QHBoxLayout(search_widget)
            search_layout_inner.setContentsMargins(0, 0, 0, 0)
            search_layout_inner.setSpacing(0)
            search_edit = QLineEdit(search_widget)
            search_edit.setStyleSheet("font: 9px Arial; padding: 2px; border: 1px solid #ccc; border-radius: 3px; min-width: 60px;")
            search_edit.setPlaceholderText(header)
            search_edit.textChanged.connect(lambda text, col=header: self.filter_main_table(col, text))
            self.search_fields_main.append(search_edit)
            clear_button = QPushButton(search_widget)
            clear_button.setStyleSheet("background-color: transparent; border: none; padding: 0px; color: #ff0000; font-size: 9px;")
            clear_button.setText("×")
            clear_button.clicked.connect(lambda _, idx=i: self.search_fields_main[idx].clear())
            clear_button.hide()
            search_edit.textChanged.connect(lambda text, btn=clear_button: btn.setVisible(bool(text)))
            search_layout_inner.addWidget(search_edit)
            search_layout_inner.addWidget(clear_button)
            search_layout.addWidget(search_widget)
        layout.addWidget(search_frame)
        self.main_table = QTableWidget(10, 17, self)
        self.main_table.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 3px;")
        self.main_table_headers_full = [
            "ID", "Измерительный блок", "Производитель (ИБ)", "Серийный номер (ИБ)", "Год выпуска (ИБ)", "APEX (ИБ)",
            "Платформа", "Производитель (Пл)", "Серийный номер (Пл)", "Год выпуска (Пл)", "APEX (Пл)",
            "Компьютер", "Производитель (К)", "Серийный номер (К)", "Год выпуска (К)", "APEX (К)", "Местоположение"
        ]
        self.main_table.setHorizontalHeaderLabels(self.main_table_headers_full)
        self.main_table.setColumnHidden(0, True)
        self.main_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.main_table.setItemDelegate(NoElideDelegate())
        self.main_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.main_table.horizontalHeader().setMinimumSectionSize(100)
        self.main_table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        settings = load_settings(self.parent().settings_path)
        for col in settings.get("scales_table_columns", {}):
            if col in self.main_table_headers_full:
                col_index = self.main_table_headers_full.index(col)
                if col_index > 0:
                    self.main_table.setColumnWidth(col_index, settings["scales_table_columns"][col])
        self.main_table.cellClicked.connect(self.on_main_table_click)
        self.main_table.cellDoubleClicked.connect(self.on_main_table_double_click)
        self.main_table.horizontalHeader().sectionResized.connect(self.save_column_widths)
        scroll_area = QScrollArea(self)
        scroll_area.setStyleSheet("border: none;")
        scroll_area.setWidget(self.main_table)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        self.update_main_table()

    def open_table_settings(self):
        settings = load_settings(self.parent().settings_path)
        visible_columns = settings.get("scales_visible_columns", self.main_table_headers_full[1:])
        dialog = TableSettingsDialog(self, self.main_table_headers_full[1:], visible_columns)
        if dialog.exec_():
            selected_columns = dialog.get_selected_columns()
            settings["scales_visible_columns"] = selected_columns
            save_settings(self.parent(), self.parent().settings_path, "scales_visible_columns", selected_columns)
            self.update_main_table()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.measuring_photo_label.underMouse() and self.current_measuring_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_measuring_photo_path, self)
                full_screen_window.exec_()
            elif self.platform_photo_label.underMouse() and self.current_platform_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_platform_photo_path, self)
                full_screen_window.exec_()
            elif self.computer_photo_label.underMouse() and self.current_computer_photo_path:
                full_screen_window = FullScreenPhotoWindow(self.current_computer_photo_path, self)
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
                SELECT scales.id, scales.measuring_block, scales.measuring_manufacturer, scales.measuring_serial_number, 
                       scales.measuring_release_year, scales.measuring_apex, scales.platform, scales.platform_manufacturer, 
                       scales.platform_serial_number, scales.platform_release_year, scales.platform_apex, 
                       scales.computer, scales.computer_manufacturer, scales.computer_serial_number, scales.computer_release_year, 
                       scales.computer_apex, locations.name
                FROM scales
                LEFT JOIN locations ON scales.location_id = locations.id
            ''')
            rows = cursor.fetchall()
        self.main_table.setColumnCount(17)
        self.main_table.setRowCount(len(rows))
        for row, scale in enumerate(rows):
            for col, value in enumerate(scale):
                item = QTableWidgetItem(str(value) if value else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.main_table.setItem(row, col, item)
        self.main_table.setHorizontalHeaderLabels(self.main_table_headers_full)
        settings = load_settings(self.parent().settings_path)
        visible_columns = settings.get("scales_visible_columns", self.main_table_headers_full[1:])
        for col in range(1, 17):
            self.main_table.setColumnHidden(col, self.main_table_headers_full[col] not in visible_columns)
        self.main_table.setColumnHidden(0, True)
        for col in range(1, 17):
            self.main_table.setColumnWidth(col, 150)
        self.main_table.resizeColumnsToContents()
        for i in range(self.main_table.rowCount()):
            self.main_table.setRowHidden(i, False)
        for i, text in enumerate(search_texts):
            if text and i < len(self.main_table_headers):
                self.search_fields_main[i].setText(text)
                self.filter_main_table(self.main_table_headers[i], text)

    def on_main_table_click(self, row, col):
        self.main_table.clearSelection()
        self.main_table.selectRow(row)
        item_id = self.main_table.item(row, 0)
        if item_id:
            self.current_item_id = item_id.text()
            self.current_measing_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            try:
                measuring_block = self.main_table.item(row, 1).text() if self.main_table.item(row, 1) else ""
                measuring_manufacturer = self.main_table.item(row, 2).text() if self.main_table.item(row, 2) else ""
                measuring_serial_number = self.main_table.item(row, 3).text() if self.main_table.item(row, 3) else ""
                measuring_apex = self.main_table.item(row, 5).text() if self.main_table.item(row, 5) else ""
                platform = self.main_table.item(row, 6).text() if self.main_table.item(row, 6) else ""
                platform_manufacturer = self.main_table.item(row, 7).text() if self.main_table.item(row, 7) else ""
                platform_serial_number = self.main_table.item(row, 8).text() if self.main_table.item(row, 8) else ""
                platform_apex = self.main_table.item(row, 10).text() if self.main_table.item(row, 10) else ""
                computer = self.main_table.item(row, 11).text() if self.main_table.item(row, 11) else ""
                computer_manufacturer = self.main_table.item(row, 12).text() if self.main_table.item(row, 12) else ""
                computer_serial_number = self.main_table.item(row, 13).text() if self.main_table.item(row, 13) else ""
                computer_apex = self.main_table.item(row, 15).text() if self.main_table.item(row, 15) else ""
                cleaned_data = {
                    'measuring_manufacturer': clean_filename_part(measuring_manufacturer),
                    'measuring_block': clean_filename_part(measuring_block),
                    'measuring_serial_number': clean_filename_part(measuring_serial_number),
                    'platform_manufacturer': clean_filename_part(platform_manufacturer),
                    'platform': clean_filename_part(platform),
                    'platform_serial_number': clean_filename_part(platform_serial_number),
                    'computer_manufacturer': clean_filename_part(computer_manufacturer),
                    'computer': clean_filename_part(computer),
                    'computer_serial_number': clean_filename_part(computer_serial_number)
                }
                self.current_measuring_photo_path = update_scales_photo_display(self, self.current_item_id, self.measuring_photo_label, 
                                                                              self.measuring_add_photo_button, self.measuring_change_photo_button,
                                                                              self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.current_platform_photo_path = update_scales_photo_display(self, self.current_item_id, self.platform_photo_label, 
                                                                             self.platform_add_photo_button, self.platform_change_photo_button,
                                                                             self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.current_computer_photo_path = update_scales_photo_display(self, self.current_item_id, self.computer_photo_label, 
                                                                             self.computer_add_photo_button, self.computer_change_photo_button,
                                                                             self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.entry_measuring_block.setText(measuring_block)
                self.entry_measuring_manufacturer.setText(measuring_manufacturer)
                self.entry_measuring_serial_number.setText(measuring_serial_number)
                self.entry_measuring_release_year.setText(self.main_table.item(row, 4).text() if self.main_table.item(row, 4) else "")
                self.entry_measuring_apex.setText(measuring_apex)
                self.entry_platform.setText(platform)
                self.entry_platform_manufacturer.setText(platform_manufacturer)
                self.entry_platform_serial_number.setText(platform_serial_number)
                self.entry_platform_release_year.setText(self.main_table.item(row, 9).text() if self.main_table.item(row, 9) else "")
                self.entry_platform_apex.setText(platform_apex)
                self.entry_computer.setText(computer)
                self.entry_computer_manufacturer.setText(computer_manufacturer)
                self.entry_computer_serial_number.setText(computer_serial_number)
                self.entry_computer_release_year.setText(self.main_table.item(row, 14).text() if self.main_table.item(row, 14) else "")
                self.entry_computer_apex.setText(computer_apex)
                self.combo_location.setCurrentText(self.main_table.item(row, 16).text() if self.main_table.item(row, 16) else "")
                self.entry_measuring_block.setEnabled(False)
                self.entry_measuring_manufacturer.setEnabled(False)
                self.entry_measuring_serial_number.setEnabled(False)
                self.entry_measuring_release_year.setEnabled(False)
                self.entry_measuring_apex.setEnabled(False)
                self.entry_platform.setEnabled(False)
                self.entry_platform_manufacturer.setEnabled(False)
                self.entry_platform_serial_number.setEnabled(False)
                self.entry_platform_release_year.setEnabled(False)
                self.entry_platform_apex.setEnabled(False)
                self.entry_computer.setEnabled(False)
                self.entry_computer_manufacturer.setEnabled(False)
                self.entry_computer_serial_number.setEnabled(False)
                self.entry_computer_release_year.setEnabled(False)
                self.entry_computer_apex.setEnabled(False)
                self.combo_location.setEnabled(False)
            except Exception as e:
                self.measuring_photo_label.setText("Ошибка загрузки фото ИБ")
                self.platform_photo_label.setText("Ошибка загрузки фото Платформы")
                self.computer_photo_label.setText("Ошибка загрузки фото Компьютера")
                self.current_measuring_photo_path = None
                self.current_platform_photo_path = None
                self.current_computer_photo_path = None
                print(f"on_main_table_click: error - {str(e)}")
        else:
            self.current_item_id = None
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            self.measuring_photo_label.setText("Фото ИБ отсутствует")
            self.platform_photo_label.setText("Фото Платформы отсутствует")
            self.computer_photo_label.setText("Фото Компьютера отсутствует")
            self.measuring_add_photo_button.show()
            self.measuring_change_photo_button.hide()
            self.platform_add_photo_button.show()
            self.platform_change_photo_button.hide()
            self.computer_add_photo_button.show()
            self.computer_change_photo_button.hide()

    def on_main_table_double_click(self, row, col):
        self.main_table.clearSelection()
        self.main_table.selectRow(row)
        item_id = self.main_table.item(row, 0)
        if item_id:
            self.current_item_id = item_id.text()
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            try:
                measuring_block = self.main_table.item(row, 1).text() if self.main_table.item(row, 1) else ""
                measuring_manufacturer = self.main_table.item(row, 2).text() if self.main_table.item(row, 2) else ""
                measuring_serial_number = self.main_table.item(row, 3).text() if self.main_table.item(row, 3) else ""
                measuring_apex = self.main_table.item(row, 5).text() if self.main_table.item(row, 5) else ""
                platform = self.main_table.item(row, 6).text() if self.main_table.item(row, 6) else ""
                platform_manufacturer = self.main_table.item(row, 7).text() if self.main_table.item(row, 7) else ""
                platform_serial_number = self.main_table.item(row, 8).text() if self.main_table.item(row, 8) else ""
                platform_apex = self.main_table.item(row, 10).text() if self.main_table.item(row, 10) else ""
                computer = self.main_table.item(row, 11).text() if self.main_table.item(row, 11) else ""
                computer_manufacturer = self.main_table.item(row, 12).text() if self.main_table.item(row, 12) else ""
                computer_serial_number = self.main_table.item(row, 13).text() if self.main_table.item(row, 13) else ""
                computer_apex = self.main_table.item(row, 15).text() if self.main_table.item(row, 15) else ""
                cleaned_data = {
                    'measuring_manufacturer': clean_filename_part(measuring_manufacturer),
                    'measuring_block': clean_filename_part(measuring_block),
                    'measuring_serial_number': clean_filename_part(measuring_serial_number),
                    'platform_manufacturer': clean_filename_part(platform_manufacturer),
                    'platform': clean_filename_part(platform),
                    'platform_serial_number': clean_filename_part(platform_serial_number),
                    'computer_manufacturer': clean_filename_part(computer_manufacturer),
                    'computer': clean_filename_part(computer),
                    'computer_serial_number': clean_filename_part(computer_serial_number)
                }
                self.current_measuring_photo_path = update_scales_photo_display(self, self.current_item_id, self.measuring_photo_label, 
                                                                              self.measuring_add_photo_button, self.measuring_change_photo_button,
                                                                              self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.current_platform_photo_path = update_scales_photo_display(self, self.current_item_id, self.platform_photo_label, 
                                                                             self.platform_add_photo_button, self.platform_change_photo_button,
                                                                             self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.current_computer_photo_path = update_scales_photo_display(self, self.current_item_id, self.computer_photo_label, 
                                                                             self.computer_add_photo_button, self.computer_change_photo_button,
                                                                             self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                self.entry_measuring_block.setText(measuring_block)
                self.entry_measuring_manufacturer.setText(measuring_manufacturer)
                self.entry_measuring_serial_number.setText(measuring_serial_number)
                self.entry_measuring_release_year.setText(self.main_table.item(row, 4).text() if self.main_table.item(row, 4) else "")
                self.entry_measuring_apex.setText(measuring_apex)
                self.entry_platform.setText(platform)
                self.entry_platform_manufacturer.setText(platform_manufacturer)
                self.entry_platform_serial_number.setText(platform_serial_number)
                self.entry_platform_release_year.setText(self.main_table.item(row, 9).text() if self.main_table.item(row, 9) else "")
                self.entry_platform_apex.setText(platform_apex)
                self.entry_computer.setText(computer)
                self.entry_computer_manufacturer.setText(computer_manufacturer)
                self.entry_computer_serial_number.setText(computer_serial_number)
                self.entry_computer_release_year.setText(self.main_table.item(row, 14).text() if self.main_table.item(row, 14) else "")
                self.entry_computer_apex.setText(computer_apex)
                self.combo_location.setCurrentText(self.main_table.item(row, 16).text() if self.main_table.item(row, 16) else "")
                self.entry_measuring_block.setEnabled(True)
                self.entry_measuring_manufacturer.setEnabled(True)
                self.entry_measuring_serial_number.setEnabled(True)
                self.entry_measuring_release_year.setEnabled(True)
                self.entry_measuring_apex.setEnabled(True)
                self.entry_platform.setEnabled(True)
                self.entry_platform_manufacturer.setEnabled(True)
                self.entry_platform_serial_number.setEnabled(True)
                self.entry_platform_release_year.setEnabled(True)
                self.entry_platform_apex.setEnabled(True)
                self.entry_computer.setEnabled(True)
                self.entry_computer_manufacturer.setEnabled(True)
                self.entry_computer_serial_number.setEnabled(True)
                self.entry_computer_release_year.setEnabled(True)
                self.entry_computer_apex.setEnabled(True)
                self.combo_location.setEnabled(True)
            except Exception as e:
                self.measuring_photo_label.setText("Ошибка загрузки фото ИБ")
                self.platform_photo_label.setText("Ошибка загрузки фото Платформы")
                self.computer_photo_label.setText("Ошибка загрузки фото Компьютера")
                self.current_measuring_photo_path = None
                self.current_platform_photo_path = None
                self.current_computer_photo_path = None
                print(f"on_main_table_double_click: error - {str(e)}")
        else:
            self.current_item_id = None
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            self.measuring_photo_label.setText("Фото ИБ отсутствует")
            self.platform_photo_label.setText("Фото Платформы отсутствует")
            self.computer_photo_label.setText("Фото Компьютера отсутствует")
            self.measuring_add_photo_button.show()
            self.measuring_change_photo_button.hide()
            self.platform_add_photo_button.show()
            self.platform_change_photo_button.hide()
            self.computer_add_photo_button.show()
            self.computer_change_photo_button.hide()

    def save_column_widths(self, logicalIndex, oldSize, newSize):
        try:
            settings = load_settings(self.parent().settings_path)
            if logicalIndex < len(self.main_table_headers_full):
                header = self.main_table_headers_full[logicalIndex]
                if isinstance(header, str) and header in self.main_table_headers_full:
                    settings.setdefault("scales_table_columns", {})[header] = newSize
                    with open(self.parent().settings_path, 'w', encoding='utf-8') as f:
                        json.dump(settings, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Error in save_column_widths: {str(e)}")

    def add_repair(self):
        measuring_block = self.entry_measuring_block.text()
        measuring_manufacturer = self.entry_measuring_manufacturer.text()
        measuring_serial_number = self.entry_measuring_serial_number.text()
        measuring_release_year = self.entry_measuring_release_year.text()
        measuring_apex = self.entry_measuring_apex.text()
        platform = self.entry_platform.text()
        platform_manufacturer = self.entry_platform_manufacturer.text()
        platform_serial_number = self.entry_platform_serial_number.text()
        platform_release_year = self.entry_platform_release_year.text()
        platform_apex = self.entry_platform_apex.text()
        computer = self.entry_computer.text()
        computer_manufacturer = self.entry_computer_manufacturer.text()
        computer_serial_number = self.entry_computer_serial_number.text()
        computer_release_year = self.entry_computer_release_year.text()
        computer_apex = self.entry_computer_apex.text()
        location_name = self.combo_location.currentText()
        try:
            location_id = get_or_create_location(self.parent().conn, location_name) if location_name else None
            new_id = add_scale(self.parent().conn, measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                               platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                               computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id)
            QMessageBox.information(self, "Успех", f"Добавлена запись: {measuring_block or 'ID ' + str(new_id)}")
            self.entry_measuring_block.clear()
            self.entry_measuring_manufacturer.clear()
            self.entry_measuring_serial_number.clear()
            self.entry_measuring_release_year.clear()
            self.entry_measuring_apex.clear()
            self.entry_platform.clear()
            self.entry_platform_manufacturer.clear()
            self.entry_platform_serial_number.clear()
            self.entry_platform_release_year.clear()
            self.entry_platform_apex.clear()
            self.entry_computer.clear()
            self.entry_computer_manufacturer.clear()
            self.entry_computer_serial_number.clear()
            self.entry_computer_release_year.clear()
            self.entry_computer_apex.clear()
            self.combo_location.setCurrentIndex(0)
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            self.measuring_photo_label.setText("Фото ИБ отсутствует")
            self.platform_photo_label.setText("Фото Платформы отсутствует")
            self.computer_photo_label.setText("Фото Компьютера отсутствует")
            self.measuring_add_photo_button.show()
            self.measuring_change_photo_button.hide()
            self.platform_add_photo_button.show()
            self.platform_change_photo_button.hide()
            self.computer_add_photo_button.show()
            self.computer_change_photo_button.hide()
            self.update_main_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def update_repair(self):
        selected_items = self.main_table.selectedItems()
        if not selected_items:
            QMessageBox.critical(self, "Ошибка", "Выберите запись для обновления!")
            return
        item_id = self.main_table.item(selected_items[0].row(), 0).text()
        measuring_block = self.entry_measuring_block.text()
        measuring_manufacturer = self.entry_measuring_manufacturer.text()
        measuring_serial_number = self.entry_measuring_serial_number.text()
        measuring_release_year = self.entry_measuring_release_year.text()
        measuring_apex = self.entry_measuring_apex.text()
        platform = self.entry_platform.text()
        platform_manufacturer = self.entry_platform_manufacturer.text()
        platform_serial_number = self.entry_platform_serial_number.text()
        platform_release_year = self.entry_platform_release_year.text()
        platform_apex = self.entry_platform_apex.text()
        computer = self.entry_computer.text()
        computer_manufacturer = self.entry_computer_manufacturer.text()
        computer_serial_number = self.entry_computer_serial_number.text()
        computer_release_year = self.entry_computer_release_year.text()
        computer_apex = self.entry_computer_apex.text()
        location_name = self.combo_location.currentText()
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("""
                    SELECT measuring_block, measuring_manufacturer, measuring_serial_number, measuring_apex,
                           platform, platform_manufacturer, platform_serial_number, platform_apex,
                           computer, computer_manufacturer, computer_serial_number, computer_apex
                    FROM scales WHERE id = ?
                """, (item_id,))
                result = cursor.fetchone()
                if not result:
                    QMessageBox.critical(self, "Ошибка", "Запись не найдена!")
                    return
                old_measuring_block, old_measuring_manufacturer, old_measuring_serial_number, old_measuring_apex, \
                old_platform, old_platform_manufacturer, old_platform_serial_number, old_platform_apex, \
                old_computer, old_computer_manufacturer, old_computer_serial_number, old_computer_apex = result
                location_id = get_or_create_location(self.parent().conn, location_name) if location_name else None
                update_scale(self.parent().conn, item_id, measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                             platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                             computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id)
                if (old_measuring_block != measuring_block or old_measuring_manufacturer != measuring_manufacturer or 
                    old_measuring_serial_number != measuring_serial_number or old_platform != platform or 
                    old_platform_manufacturer != platform_manufacturer or old_platform_serial_number != platform_serial_number or 
                    old_computer != computer or old_computer_manufacturer != computer_manufacturer or 
                    old_computer_serial_number != computer_serial_number):
                    rename_photo_scales(self, item_id, 
                                        old_measuring_block, old_measuring_manufacturer, old_measuring_serial_number, old_measuring_apex,
                                        measuring_block, measuring_manufacturer, measuring_serial_number, measuring_apex,
                                        old_platform, old_platform_manufacturer, old_platform_serial_number,
                                        platform, platform_manufacturer, platform_serial_number,
                                        old_computer, old_computer_manufacturer, old_computer_serial_number,
                                        computer, computer_manufacturer, computer_serial_number,
                                        self.parent().scales_labels_dir)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} обновлена")
            self.entry_measuring_block.clear()
            self.entry_measuring_manufacturer.clear()
            self.entry_measuring_serial_number.clear()
            self.entry_measuring_release_year.clear()
            self.entry_measuring_apex.clear()
            self.entry_platform.clear()
            self.entry_platform_manufacturer.clear()
            self.entry_platform_serial_number.clear()
            self.entry_platform_release_year.clear()
            self.entry_platform_apex.clear()
            self.entry_computer.clear()
            self.entry_computer_manufacturer.clear()
            self.entry_computer_serial_number.clear()
            self.entry_computer_release_year.clear()
            self.entry_computer_apex.clear()
            self.combo_location.setCurrentIndex(0)
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            self.measuring_photo_label.setText("Фото ИБ отсутствует")
            self.platform_photo_label.setText("Фото Платформы отсутствует")
            self.computer_photo_label.setText("Фото Компьютера отсутствует")
            self.measuring_add_photo_button.show()
            self.measuring_change_photo_button.hide()
            self.platform_add_photo_button.show()
            self.platform_change_photo_button.hide()
            self.computer_add_photo_button.show()
            self.computer_change_photo_button.hide()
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
            delete_scale(self.parent().conn, item_id)
            QMessageBox.information(self, "Успех", f"Запись ID {item_id} удалена")
            self.current_measuring_photo_path = None
            self.current_platform_photo_path = None
            self.current_computer_photo_path = None
            self.measuring_photo_label.setText("Фото ИБ отсутствует")
            self.platform_photo_label.setText("Фото Платформы отсутствует")
            self.computer_photo_label.setText("Фото Компьютера отсутствует")
            self.measuring_add_photo_button.show()
            self.measuring_change_photo_button.hide()
            self.platform_add_photo_button.show()
            self.platform_change_photo_button.hide()
            self.computer_add_photo_button.show()
            self.computer_change_photo_button.hide()
            self.update_main_table()
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def filter_main_table(self, column, text):
        if not text:
            for row in range(self.main_table.rowCount()):
                self.main_table.setRowHidden(row, False)
            return
        col_index = self.main_table_headers.index(column)
        col_map = {
            "Измерительный блок": 1, "Производитель (ИБ)": 2, "Серийный номер (ИБ)": 3, "APEX (ИБ)": 5,
            "Платформа": 6, "Производитель (Пл)": 7, "Серийный номер (Пл)": 8, "APEX (Пл)": 10,
            "Компьютер": 11, "Производитель (К)": 12, "Серийный номер (К)": 13, "APEX (К)": 15, "Местоположение": 16
        }
        table_col = col_map[column]
        for row in range(self.main_table.rowCount()):
            item = self.main_table.item(row, table_col)
            if item and text.lower() not in item.text().lower():
                self.main_table.setRowHidden(row, True)
            else:
                self.main_table.setRowHidden(row, False)

    def add_photo(self, item_id, component='measuring'):
        if not item_id:
            QMessageBox.critical(self, "Ошибка", "Выберите запись в таблице для добавления фото!")
            return
        labels_dir = self.parent().scales_labels_dir
        print(f"Attempting to save {component} photo to: {labels_dir}")
        if not os.path.exists(labels_dir):
            os.makedirs(labels_dir)
            print(f"Created directory: {labels_dir}")
        try:
            with self.parent().conn:
                cursor = self.parent().conn.cursor()
                cursor.execute("""
                    SELECT measuring_manufacturer, measuring_block, measuring_serial_number,
                           platform_manufacturer, platform, platform_serial_number,
                           computer_manufacturer, computer, computer_serial_number
                    FROM scales WHERE id = ?
                """, (item_id,))
                result = cursor.fetchone()
                cleaned_data = {
                    'measuring_manufacturer': clean_filename_part(result[0]) if result and result[0] else "None",
                    'measuring_block': clean_filename_part(result[1]) if result and result[1] else "None",
                    'measuring_serial_number': clean_filename_part(result[2]) if result and result[2] else "None",
                    'platform_manufacturer': clean_filename_part(result[3]) if result and result[3] else "None",
                    'platform': clean_filename_part(result[4]) if result and result[4] else "None",
                    'platform_serial_number': clean_filename_part(result[5]) if result and result[5] else "None",
                    'computer_manufacturer': clean_filename_part(result[6]) if result and result[6] else "None",
                    'computer': clean_filename_part(result[7]) if result and result[7] else "None",
                    'computer_serial_number': clean_filename_part(result[8]) if result and result[8] else "None"
                }
            new_photo_path = add_photo(self, item_id, "scales", self.parent().scales_labels_dir, component=component, cleaned_data=cleaned_data)
            if new_photo_path:
                if component == 'measuring':
                    self.current_measuring_photo_path = new_photo_path
                    update_scales_photo_display(self, self.current_item_id, self.measuring_photo_label, self.measuring_add_photo_button, self.measuring_change_photo_button,
                                               self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                elif component == 'platform':
                    self.current_platform_photo_path = new_photo_path
                    update_scales_photo_display(self, self.current_item_id, self.platform_photo_label, self.platform_add_photo_button, self.platform_change_photo_button,
                                               self.parent().scales_labels_dir, cleaned_data=cleaned_data)
                elif component == 'computer':
                    self.current_computer_photo_path = new_photo_path
                    update_scales_photo_display(self, self.current_item_id, self.computer_photo_label, self.computer_add_photo_button, self.computer_change_photo_button,
                                               self.parent().scales_labels_dir, cleaned_data=cleaned_data)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить фото: {str(e)}")

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        photo_frames_settings = {
            "measuring": [self.measuring_photo_frame.width(), 150],
            "platform": [self.platform_photo_frame.width(), 150],
            "computer": [self.computer_photo_frame.width(), 150]
        }
        save_settings(self.parent(), self.parent().settings_path, "scales_window", window_settings)
        save_settings(self.parent(), self.parent().settings_path, "scales_photo_frames", photo_frames_settings)
        event.accept()