import json
import sqlite3
import os
import subprocess
import pandas as pd
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QLabel, QApplication, QPushButton, QDialog, QFormLayout, QHBoxLayout, QDateEdit, QMessageBox, QGridLayout
from PyQt5.QtCore import Qt, QDate
from datetime import datetime
from settings import load_settings, save_settings
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

class PeriodSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выбор периода")
        self.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.setFixedSize(300, 200)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        form_layout = QFormLayout()
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("dd.MM.yyyy")
        self.from_date.setDate(QDate.currentDate().addMonths(-1))
        form_layout.addRow("От:", self.from_date)

        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("dd.MM.yyyy")
        self.to_date.setDate(QDate.currentDate())
        form_layout.addRow("До:", self.to_date)

        layout.addLayout(form_layout)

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

    def get_period(self):
        return {
            "from": self.from_date.date().toString("yyyy-MM-dd"),
            "to": self.to_date.date().toString("yyyy-MM-dd")
        }

class ReportsWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Отчеты")
        self.use_dejavu = False
        self.default_font = 'Helvetica'
        self._register_fonts()
        settings = load_settings(self.parent().settings_path)
        window_settings = settings.get("reports_window", {"width": 600, "height": 400, "x": None, "y": None})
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
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QGridLayout(central_widget)

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        report_button = QPushButton("Расходы по складу (PDF)")
        report_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        report_button.clicked.connect(self.generate_warehouse_expenses_report_pdf)
        left_layout.addWidget(report_button)
        maintenance_history_pdf_button = QPushButton("История ремонтов (PDF)")
        maintenance_history_pdf_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        maintenance_history_pdf_button.clicked.connect(self.generate_maintenance_history_report_pdf)
        left_layout.addWidget(maintenance_history_pdf_button)
        missing_parts_pdf_button = QPushButton("Недостающие запчасти (PDF)")
        missing_parts_pdf_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        missing_parts_pdf_button.clicked.connect(self.generate_missing_parts_report_pdf)
        left_layout.addWidget(missing_parts_pdf_button)
        left_layout.addStretch()
        layout.addWidget(left_widget, 0, 0)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        excel_button = QPushButton("Расходы по складу (Excel)")
        excel_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        excel_button.clicked.connect(self.generate_warehouse_expenses_report_excel)
        right_layout.addWidget(excel_button)
        maintenance_history_excel_button = QPushButton("История ремонтов (Excel)")
        maintenance_history_excel_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        maintenance_history_excel_button.clicked.connect(self.generate_maintenance_history_report_excel)
        right_layout.addWidget(maintenance_history_excel_button)
        missing_parts_excel_button = QPushButton("Недостающие запчасти (Excel)")
        missing_parts_excel_button.setStyleSheet("font: bold 12px Arial; padding: 10px; background-color: #2196F3; color: white; border-radius: 5px;")
        missing_parts_excel_button.clicked.connect(self.generate_missing_parts_report_excel)
        right_layout.addWidget(missing_parts_excel_button)
        right_layout.addStretch()
        layout.addWidget(right_widget, 0, 1)

        label = QLabel("Отчеты", central_widget)
        label.setStyleSheet("font: bold 14px Arial; padding: 10px; color: #333;")
        layout.addWidget(label, 1, 0, 1, 2)

        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 0)

    def _register_fonts(self):
        font_dir = os.path.join(self.parent().project_dir, "fonts")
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
                    self.use_dejavu = True
                    self.default_font = 'DejaVuSans'
                    print(f"Font {font_file} registered successfully from {font_path}")
                    break
                except Exception as e:
                    print(f"Failed to register {font_file} from {font_path}: {str(e)}")
        if not self.use_dejavu:
            arial_path = os.path.join(font_dir, 'arial.ttf')
            if os.path.exists(arial_path):
                try:
                    pdfmetrics.registerFont(TTFont('Arial', arial_path))
                    self.default_font = 'Arial'
                    self.use_dejavu = True
                    print(f"Registered fallback font Arial at {arial_path}")
                except Exception as e:
                    print(f"Error registering Arial font: {str(e)}")
            else:
                print("Warning: No DejaVu or Arial fonts found. Using built-in Helvetica.")

    def generate_warehouse_expenses_report_pdf(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT mh.id, mh.equipment, mh.type, mh.close_date, e.name, mh.materials
                        FROM maintenance_history mh
                        LEFT JOIN employees e ON mh.employee_id = e.id
                        WHERE mh.close_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    history_records = cursor.fetchall()
                    if not history_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет данных о ремонтах/обслуживании.")
                        return
                    material_usage = {}
                    for record_id, equipment, type, close_date, employee_name, materials in history_records:
                        cursor.execute('''
                            SELECT w.name, mhm.quantity, w.unit, w.part_number, w.description
                            FROM maintenance_history_materials mhm
                            JOIN warehouse w ON mhm.warehouse_id = w.id
                            WHERE mhm.history_id = ?
                        ''', (record_id,))
                        used_materials = cursor.fetchall()
                        for name, quantity, unit, part_number, description in used_materials:
                            key = (name, part_number, description, unit)
                            material_usage[key] = material_usage.get(key, 0) + quantity
                    if not material_usage:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период не было использовано материалов.")
                        return
                    output_dir = os.path.join(self.parent().project_dir, "Reports")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Warehouse_Expenses_Report_{timestamp}.pdf"
                    filepath = os.path.join(output_dir, filename)
                    doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
                    styles = getSampleStyleSheet()
                    font_name = self.default_font
                    normal_style = ParagraphStyle(name='Normal', fontName=font_name, fontSize=10, leading=12, wordWrap='CJK')
                    title_style = ParagraphStyle(name='Title', fontName=font_name, fontSize=14, alignment=1, spaceAfter=20)
                    elements = []
                    elements.append(Paragraph(f"Отчет о расходах по складу (период: {from_date} - {to_date})", title_style))
                    elements.append(Spacer(1, 20))
                    materials_data = [["Название", "Общее количество", "Ед. изм.", "Артикул", "Описание"]]
                    total_quantity = 0
                    for (name, part_number, description, unit), quantity in material_usage.items():
                        materials_data.append([
                            Paragraph(name or "N/A", normal_style),
                            Paragraph(str(quantity), normal_style),
                            Paragraph(unit or "N/A", normal_style),
                            Paragraph(part_number or "N/A", normal_style),
                            Paragraph(description or "N/A", normal_style)
                        ])
                        total_quantity += quantity
                    materials_data.append([
                        Paragraph("Итого", normal_style),
                        Paragraph(str(total_quantity), normal_style),
                        Paragraph("", normal_style),
                        Paragraph("", normal_style),
                        Paragraph("", normal_style)
                    ])
                    materials_table = Table(materials_data, colWidths=[140, 70, 70, 90, 130])
                    materials_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, -1), font_name),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
                        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(KeepTogether(materials_table))
                    doc.build(elements)
                    print(f"generate_warehouse_expenses_report_pdf: Generated report PDF at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_warehouse_expenses_report_pdf: Error opening PDF - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def generate_warehouse_expenses_report_excel(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT mh.id, mh.equipment, mh.type, mh.close_date, e.name, mh.materials
                        FROM maintenance_history mh
                        LEFT JOIN employees e ON mh.employee_id = e.id
                        WHERE mh.close_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    history_records = cursor.fetchall()
                    if not history_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет данных о ремонтах/обслуживании.")
                        return
                    material_usage = {}
                    for record_id, equipment, type, close_date, employee_name, materials in history_records:
                        cursor.execute('''
                            SELECT w.name, mhm.quantity, w.unit, w.part_number, w.description
                            FROM maintenance_history_materials mhm
                            JOIN warehouse w ON mhm.warehouse_id = w.id
                            WHERE mhm.history_id = ?
                        ''', (record_id,))
                        used_materials = cursor.fetchall()
                        for name, quantity, unit, part_number, description in used_materials:
                            key = (name, part_number, description, unit)
                            material_usage[key] = material_usage.get(key, 0) + quantity
                    if not material_usage:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период не было использовано материалов.")
                        return
                    materials_data = {
                        "Название": [],
                        "Общее количество": [],
                        "Ед. изм.": [],
                        "Артикул": [],
                        "Описание": []
                    }
                    total_quantity = 0
                    for (name, part_number, description, unit), quantity in material_usage.items():
                        materials_data["Название"].append(name or "N/A")
                        materials_data["Общее количество"].append(quantity)
                        materials_data["Ед. изм."].append(unit or "N/A")
                        materials_data["Артикул"].append(part_number or "N/A")
                        materials_data["Описание"].append(description or "N/A")
                        total_quantity += quantity
                    df = pd.DataFrame(materials_data)
                    output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Warehouse_Expenses_Report_{timestamp}.xlsx"
                    filepath = os.path.join(output_dir, filename)
                    df.to_excel(filepath, index=False)
                    print(f"generate_warehouse_expenses_report_excel: Generated report Excel at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_warehouse_expenses_report_excel: Error opening Excel - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def generate_maintenance_history_report_pdf(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT mh.id, mh.equipment, mh.type, mh.close_date, e.name, mh.materials, mh.comments
                        FROM maintenance_history mh
                        LEFT JOIN employees e ON mh.employee_id = e.id
                        WHERE mh.close_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    history_records = cursor.fetchall()
                    if not history_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет данных о ремонтах/обслуживании.")
                        return
                    output_dir = os.path.join(self.parent().project_dir, "Reports")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Maintenance_History_Report_{timestamp}.pdf"
                    filepath = os.path.join(output_dir, filename)
                    doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
                    styles = getSampleStyleSheet()
                    font_name = self.default_font
                    normal_style = ParagraphStyle(name='Normal', fontName=font_name, fontSize=10, leading=12, wordWrap='CJK')
                    title_style = ParagraphStyle(name='Title', fontName=font_name, fontSize=14, alignment=1, spaceAfter=20)
                    elements = []
                    elements.append(Paragraph(f"Отчет по истории ремонтов/обслуживания (период: {from_date} - {to_date})", title_style))
                    elements.append(Spacer(1, 20))
                    history_data = [["ID", "Оборудование", "Тип", "Дата закрытия", "Сотрудник", "Материалы", "Комментарии"]]
                    for record in history_records:
                        id, equipment, type, close_date, employee_name, materials, comments = record
                        cursor.execute('''
                            SELECT w.name, mhm.quantity, w.unit, w.part_number, w.description
                            FROM maintenance_history_materials mhm
                            JOIN warehouse w ON mhm.warehouse_id = w.id
                            WHERE mhm.history_id = ?
                        ''', (id,))
                        used_materials = cursor.fetchall()
                        materials_text = ", ".join([f"{name} (P/N {part_number or 'N/A'}): {quantity} {unit}" for name, quantity, unit, part_number, _ in used_materials]) if used_materials else materials or ""
                        history_data.append([
                            Paragraph(str(id), normal_style),
                            Paragraph(equipment or "N/A", normal_style),
                            Paragraph(type or "N/A", normal_style),
                            Paragraph(close_date or "N/A", normal_style),
                            Paragraph(employee_name or "N/A", normal_style),
                            Paragraph(materials_text[:100] or "N/A", normal_style),
                            Paragraph(comments[:100] or "N/A", normal_style)
                        ])
                    history_table = Table(history_data, colWidths=[40, 90, 70, 70, 90, 90, 90])
                    history_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, -1), font_name),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(Paragraph("История ремонтов/обслуживания:", normal_style))
                    elements.append(KeepTogether(history_table))
                    doc.build(elements)
                    print(f"generate_maintenance_history_report_pdf: Generated report PDF at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_maintenance_history_report_pdf: Error opening PDF - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def generate_maintenance_history_report_excel(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT mh.id, mh.equipment, mh.type, mh.close_date, e.name, mh.materials, mh.comments
                        FROM maintenance_history mh
                        LEFT JOIN employees e ON mh.employee_id = e.id
                        WHERE mh.close_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    history_records = cursor.fetchall()
                    if not history_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет данных о ремонтах/обслуживании.")
                        return
                    data = {
                        "ID": [],
                        "Оборудование": [],
                        "Тип": [],
                        "Дата закрытия": [],
                        "Сотрудник": [],
                        "Материалы": [],
                        "Комментарии": []
                    }
                    for record in history_records:
                        id, equipment, type, close_date, employee_name, materials, comments = record
                        cursor.execute('''
                            SELECT w.name, mhm.quantity, w.unit, w.part_number, w.description
                            FROM maintenance_history_materials mhm
                            JOIN warehouse w ON mhm.warehouse_id = w.id
                            WHERE mhm.history_id = ?
                        ''', (id,))
                        used_materials = cursor.fetchall()
                        materials_text = ", ".join([f"{name} (P/N {part_number or 'N/A'}): {quantity} {unit}" for name, quantity, unit, part_number, _ in used_materials]) if used_materials else materials or ""
                        data["ID"].append(str(id))
                        data["Оборудование"].append(equipment or "N/A")
                        data["Тип"].append(type or "N/A")
                        data["Дата закрытия"].append(close_date or "N/A")
                        data["Сотрудник"].append(employee_name or "N/A")
                        data["Материалы"].append(materials_text or "N/A")
                        data["Комментарии"].append(comments or "N/A")
                    df = pd.DataFrame(data)
                    output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Maintenance_History_Report_{timestamp}.xlsx"
                    filepath = os.path.join(output_dir, filename)
                    df.to_excel(filepath, index=False)
                    print(f"generate_maintenance_history_report_excel: Generated report Excel at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_maintenance_history_report_excel: Error opening Excel - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def generate_missing_parts_report_pdf(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT vm.id, vp.equipment, vm.type, vm.planned_date, NULL as repair_number
                        FROM vacuum_maintenance vm
                        JOIN vacuum_pumps vp ON vm.vacuum_pump_id = vp.id
                        WHERE vm.planned_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    vacuum_maintenance = cursor.fetchall()
                    cursor.execute('''
                        SELECT em.id, r.equipment_name, em.type, em.planned_date, em.repair_number
                        FROM equipment_maintenance em
                        JOIN repairs r ON em.repair_id = r.id
                        WHERE em.planned_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    equipment_maintenance = cursor.fetchall()
                    maintenance_records = vacuum_maintenance + equipment_maintenance
                    if not maintenance_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет запланированных ремонтов.")
                        return
                    missing_parts = []
                    for maintenance_id, equipment, maintenance_type, planned_date, repair_number in maintenance_records:
                        is_vacuum = maintenance_id in [rec[0] for rec in vacuum_maintenance]
                        table_name = 'vacuum_maintenance_materials' if is_vacuum else 'equipment_maintenance_materials'
                        cursor.execute(f'''
                            SELECT w.name, w.part_number, w.description, w.unit, m.quantity, COALESCE(w.quantity, 0) as available_quantity
                            FROM {table_name} m
                            JOIN warehouse w ON m.warehouse_id = w.id
                            WHERE m.maintenance_id = ? AND m.quantity > COALESCE(w.quantity, 0)
                        ''', (maintenance_id,))
                        materials = cursor.fetchall()
                        for name, part_number, description, unit, required_quantity, available_quantity in materials:
                            missing_parts.append({
                                'maintenance_id': maintenance_id,
                                'equipment': equipment,
                                'type': maintenance_type,
                                'planned_date': planned_date,
                                'repair_number': repair_number or "N/A",
                                'material_name': name,
                                'part_number': part_number,
                                'description': description,
                                'unit': unit,
                                'required_quantity': required_quantity,
                                'available_quantity': available_quantity
                            })
                    if not missing_parts:
                        QMessageBox.warning(self, "Предупреждение", "Все необходимые запчасти для запланированных ремонтов имеются на складе.")
                        return
                    output_dir = os.path.join(self.parent().project_dir, "Reports")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Missing_Parts_Report_{timestamp}.pdf"
                    filepath = os.path.join(output_dir, filename)
                    doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
                    styles = getSampleStyleSheet()
                    font_name = self.default_font
                    normal_style = ParagraphStyle(name='Normal', fontName=font_name, fontSize=10, leading=12, wordWrap='CJK')
                    title_style = ParagraphStyle(name='Title', fontName=font_name, fontSize=14, alignment=1, spaceAfter=20)
                    elements = []
                    elements.append(Paragraph(f"Отчет о недостающих запчастях (период: {from_date} - {to_date})", title_style))
                    elements.append(Spacer(1, 20))
                    parts_data = [["ID", "Оборудование", "Тип", "Дата", "Номер ремонта", "Название", "Артикул", "Описание", "Ед. изм.", "Требуется", "Доступно"]]
                    for part in missing_parts:
                        parts_data.append([
                            Paragraph(str(part['maintenance_id']), normal_style),
                            Paragraph(part['equipment'][:50] or "N/A", normal_style),
                            Paragraph(part['type'] or "N/A", normal_style),
                            Paragraph(part['planned_date'] or "N/A", normal_style),
                            Paragraph(str(part['repair_number']), normal_style),
                            Paragraph(part['material_name'][:50] or "N/A", normal_style),
                            Paragraph(part['part_number'] or "N/A", normal_style),
                            Paragraph(part['description'][:50] or "N/A", normal_style),
                            Paragraph(part['unit'] or "N/A", normal_style),
                            Paragraph(str(part['required_quantity']), normal_style),
                            Paragraph(str(part['available_quantity']), normal_style)
                        ])
                    parts_table = Table(parts_data, colWidths=[40, 70, 60, 60, 60, 80, 60, 80, 40, 40, 40])
                    parts_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, -1), font_name),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('WORDWRAP', (0, 0), (-1, -1), True)
                    ]))
                    elements.append(Paragraph("Недостающие запчасти для запланированных ремонтов:", normal_style))
                    elements.append(KeepTogether(parts_table))
                    doc.build(elements)
                    print(f"generate_missing_parts_report_pdf: Generated report PDF at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_missing_parts_report_pdf: Error opening PDF - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def generate_missing_parts_report_excel(self):
        dialog = PeriodSelectionDialog(self)
        if dialog.exec_():
            period = dialog.get_period()
            from_date = period["from"]
            to_date = period["to"]
            try:
                with self.parent().conn:
                    cursor = self.parent().conn.cursor()
                    cursor.execute('''
                        SELECT vm.id, vp.equipment, vm.type, vm.planned_date, NULL as repair_number
                        FROM vacuum_maintenance vm
                        JOIN vacuum_pumps vp ON vm.vacuum_pump_id = vp.id
                        WHERE vm.planned_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    vacuum_maintenance = cursor.fetchall()
                    cursor.execute('''
                        SELECT em.id, r.equipment_name, em.type, em.planned_date, em.repair_number
                        FROM equipment_maintenance em
                        JOIN repairs r ON em.repair_id = r.id
                        WHERE em.planned_date BETWEEN ? AND ?
                    ''', (from_date, to_date))
                    equipment_maintenance = cursor.fetchall()
                    maintenance_records = vacuum_maintenance + equipment_maintenance
                    if not maintenance_records:
                        QMessageBox.warning(self, "Предупреждение", "За указанный период нет запланированных ремонтов.")
                        return
                    data = {
                        "ID": [],
                        "Оборудование": [],
                        "Тип": [],
                        "Дата": [],
                        "Номер ремонта": [],
                        "Название": [],
                        "Артикул": [],
                        "Описание": [],
                        "Ед. изм.": [],
                        "Требуется": [],
                        "Доступно": []
                    }
                    for maintenance_id, equipment, maintenance_type, planned_date, repair_number in maintenance_records:
                        is_vacuum = maintenance_id in [rec[0] for rec in vacuum_maintenance]
                        table_name = 'vacuum_maintenance_materials' if is_vacuum else 'equipment_maintenance_materials'
                        cursor.execute(f'''
                            SELECT w.name, w.part_number, w.description, w.unit, m.quantity, COALESCE(w.quantity, 0) as available_quantity
                            FROM {table_name} m
                            JOIN warehouse w ON m.warehouse_id = w.id
                            WHERE m.maintenance_id = ? AND m.quantity > COALESCE(w.quantity, 0)
                        ''', (maintenance_id,))
                        materials = cursor.fetchall()
                        for name, part_number, description, unit, required_quantity, available_quantity in materials:
                            data["ID"].append(str(maintenance_id))
                            data["Оборудование"].append(equipment or "N/A")
                            data["Тип"].append(maintenance_type or "N/A")
                            data["Дата"].append(planned_date or "N/A")
                            data["Номер ремонта"].append(str(repair_number) if repair_number else "N/A")
                            data["Название"].append(name or "N/A")
                            data["Артикул"].append(part_number or "N/A")
                            data["Описание"].append(description or "N/A")
                            data["Ед. изм."].append(unit or "N/A")
                            data["Требуется"].append(required_quantity)
                            data["Доступно"].append(available_quantity)
                    if not data["ID"]:
                        QMessageBox.warning(self, "Предупреждение", "Все необходимые запчасти для запланированных ремонтов имеются на складе.")
                        return
                    df = pd.DataFrame(data)
                    output_dir = os.path.join(self.parent().project_dir, "TestExels", "Out")
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"Missing_Parts_Report_{timestamp}.xlsx"
                    filepath = os.path.join(output_dir, filename)
                    df.to_excel(filepath, index=False)
                    print(f"generate_missing_parts_report_excel: Generated report Excel at {filepath}")
                    try:
                        if os.name == 'nt':
                            os.startfile(filepath)
                        elif os.name == 'posix':
                            subprocess.call(('xdg-open', filepath))
                    except Exception as e:
                        print(f"generate_missing_parts_report_excel: Error opening Excel - {str(e)}")
                        QMessageBox.information(self, "Успех", f"Отчет сохранён в {filepath}, но не удалось открыть файл автоматически.")
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")

    def closeEvent(self, event):
        window_settings = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y()
        }
        save_settings(self.parent(), self.parent().settings_path, "reports_window", window_settings)
        event.accept()