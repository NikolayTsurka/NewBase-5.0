import json
import sqlite3
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFrame, QMessageBox, QApplication
from PyQt5.QtGui import QIcon
from datetime import datetime
import pandas as pd
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from settings import load_settings, save_settings

class ExportWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Экспорт")
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("export_window", {"width": 600, "height": 400, "x": None, "y": None})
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
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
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
        if not use_dejavu:
            arial_path = r'c:\Windows\Fonts\arial.ttf'
            if os.path.exists(arial_path):
                try:
                    pdfmetrics.registerFont(TTFont('Arial', arial_path))
                    default_font = 'Arial'
                except Exception:
                    pass
        self.default_font = default_font
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(2)
        left_section = QWidget()
        left_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        left_layout = QVBoxLayout(left_section)
        button_frame = QWidget()
        button_frame.setStyleSheet("background-color: white; padding: 10px;")
        button_layout = QVBoxLayout(button_frame)
        export_equipment_button = QPushButton("Экспорт оборудования", button_frame)
        export_equipment_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        export_equipment_button.setIcon(QIcon.fromTheme("document-save", QIcon(":/icons/export.png")))
        export_equipment_button.clicked.connect(self.export_equipment_table)
        export_warehouse_button = QPushButton("Экспорт склада", button_frame)
        export_warehouse_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        export_warehouse_button.setIcon(QIcon.fromTheme("document-save", QIcon(":/icons/export.png")))
        export_warehouse_button.clicked.connect(self.export_warehouse_table)
        export_vacuum_pumps_button = QPushButton("Экспорт вакуумных насосов", button_frame)
        export_vacuum_pumps_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        export_vacuum_pumps_button.setIcon(QIcon.fromTheme("document-save", QIcon(":/icons/export.png")))
        export_vacuum_pumps_button.clicked.connect(self.export_vacuum_pumps_table)
        button_layout.addWidget(export_equipment_button)
        button_layout.addWidget(export_warehouse_button)
        button_layout.addWidget(export_vacuum_pumps_button)
        button_layout.addStretch()
        left_layout.addWidget(button_frame)
        left_layout.addStretch()
        main_layout.addWidget(left_section)
        center_section = QWidget()
        center_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        center_layout = QVBoxLayout(center_section)
        center_button_frame = QWidget()
        center_button_frame.setStyleSheet("background-color: white; padding: 10px;")
        center_button_layout = QVBoxLayout(center_button_frame)
        export_scales_pdf_button = QPushButton("Экспорт Весового оборудования PDF", center_button_frame)
        export_scales_pdf_button.setStyleSheet("font: 10px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px; min-width: 150px;")
        export_scales_pdf_button.setIcon(QIcon.fromTheme("document-save", QIcon(":/icons/export.png")))
        export_scales_pdf_button.clicked.connect(self.export_scales_pdf)
        center_button_layout.addWidget(export_scales_pdf_button)
        center_button_layout.addStretch()
        center_layout.addWidget(center_button_frame)
        center_layout.addStretch()
        main_layout.addWidget(center_section)
        right_section = QWidget()
        right_section.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ddd;")
        right_layout = QVBoxLayout(right_section)
        right_layout.addStretch()
        main_layout.addWidget(right_section)
        layout.addWidget(main_widget)
        layout.addStretch()

    def export_equipment_table(self):
        try:
            cursor = self.parent().conn.cursor()
            cursor.execute('''
                SELECT repairs.equipment_name, repairs.serial_number, repairs.apex, repairs.manufacturer, repairs.model, 
                       repairs.release_year, locations.name
                FROM repairs
                LEFT JOIN locations ON repairs.location_id = locations.id
            ''')
            rows = cursor.fetchall()
            columns = ["Название оборудования", "Серийный номер", "APEX", "Производитель", "Модель", "Год выпуска", "Местоположение"]
            df = pd.DataFrame(rows, columns=columns)
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Repairs_{date_str}.xlsx"
            output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            filepath = os.path.join(output_dir, filename)
            df.to_excel(filepath, index=False)
            os.startfile(filepath)
            QMessageBox.information(self, "Успех", f"Таблица оборудования экспортирована в {filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать таблицу оборудования: {str(e)}")

    def export_warehouse_table(self):
        try:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT apex, part_number, name, description, quantity, unit, required_stock, supplier FROM warehouse')
            rows = cursor.fetchall()
            columns = ["APEX", "Партийный номер", "Название", "Описание", "Количество", "Единица измерения", "Необходимый остаток", "Поставщик"]
            df = pd.DataFrame(rows, columns=columns)
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Warehouse_{date_str}.xlsx"
            output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            filepath = os.path.join(output_dir, filename)
            df.to_excel(filepath, index=False)
            os.startfile(filepath)
            QMessageBox.information(self, "Успех", f"Таблица склада экспортирована в {filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать таблицу склада: {str(e)}")

    def export_vacuum_pumps_table(self):
        try:
            cursor = self.parent().conn.cursor()
            cursor.execute('SELECT manufacturer, model, serial_number, release_year, equipment FROM vacuum_pumps')
            rows = cursor.fetchall()
            columns = ["Производитель", "Модель", "Серийный номер", "Год выпуска", "Оборудование"]
            df = pd.DataFrame(rows, columns=columns)
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"VacuumPumps_{date_str}.xlsx"
            output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            filepath = os.path.join(output_dir, filename)
            df.to_excel(filepath, index=False)
            os.startfile(filepath)
            QMessageBox.information(self, "Успех", f"Таблица вакуумных насосов экспортирована в {filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать таблицу вакуумных насосов: {str(e)}")

    def export_scales_pdf(self):
        try:
            cursor = self.parent().conn.cursor()
            cursor.execute('''
                SELECT scales.id, scales.measuring_block, scales.measuring_manufacturer, scales.measuring_serial_number, 
                       scales.measuring_release_year, scales.measuring_apex, scales.platform, 
                       scales.platform_manufacturer, scales.platform_serial_number, scales.platform_release_year, 
                       scales.platform_apex, scales.computer, scales.computer_manufacturer, 
                       scales.computer_serial_number, scales.computer_release_year, scales.computer_apex, 
                       locations.name
                FROM scales
                LEFT JOIN locations ON scales.location_id = locations.id
            ''')
            rows = cursor.fetchall()
            if not rows:
                QMessageBox.warning(self, "Предупреждение", "Нет данных для экспорта!")
                return
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Scales_{date_str}.pdf"
            output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            filepath = os.path.join(output_dir, filename)
            doc = SimpleDocTemplate(filepath, pagesize=A4)
            elements = []
            styles = getSampleStyleSheet()
            cell_style = ParagraphStyle(
                name='CellStyle',
                fontName=self.default_font,
                fontSize=8,
                leading=10,
                wordWrap='CJK'
            )
            for row in rows:
                id, measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex, \
                platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex, \
                computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, \
                location_name = row
                data = [
                    [Paragraph("Измерительный блок", cell_style), Paragraph(measuring_block or "", cell_style), 
                     Paragraph(measuring_manufacturer or "", cell_style), Paragraph(measuring_serial_number or "", cell_style), 
                     Paragraph(measuring_release_year or "", cell_style), Paragraph(measuring_apex or "", cell_style)],
                    [Paragraph("Платформа", cell_style), Paragraph(platform or "", cell_style), 
                     Paragraph(platform_manufacturer or "", cell_style), Paragraph(platform_serial_number or "", cell_style), 
                     Paragraph(platform_release_year or "", cell_style), Paragraph(platform_apex or "", cell_style)],
                    [Paragraph("Компьютер", cell_style), Paragraph(computer or "", cell_style), 
                     Paragraph(computer_manufacturer or "", cell_style), Paragraph(computer_serial_number or "", cell_style), 
                     Paragraph(computer_release_year or "", cell_style), Paragraph(computer_apex or "", cell_style), 
                     Paragraph(location_name or "", cell_style)]
                ]
                table = Table(data, colWidths=[70, 90, 90, 90, 70, 70])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.white),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTNAME', (0, 0), (-1, -1), self.default_font),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
                    ('BOX', (0, 0), (-1, -1), 0.25, colors.black),
                    ('SPAN', (5, 2), (5, 2))
                ]))
                elements.append(table)
                elements.append(Spacer(1, 12))
            if elements:
                doc.build(elements)
                os.startfile(filepath)
                QMessageBox.information(self, "Успех", f"Таблица весового оборудования экспортирована в {filepath}")
            else:
                QMessageBox.warning(self, "Предупреждение", "Нет корректных данных для экспорта в PDF!")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать таблицу весового оборудования: {str(e)}")

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "export_window", window_settings)
        event.accept()