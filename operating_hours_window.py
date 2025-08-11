from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QDialog, QComboBox, QMessageBox, QHBoxLayout, QLineEdit, QDateEdit, QFormLayout, QApplication
from PyQt5.QtCore import Qt, QDate, QTimer, QSettings, QByteArray
import sqlite3
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import os

class AddEquipmentDialog(QDialog):
    def __init__(self, parent=None, conn=None):
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Добавить оборудование для мониторинга")
        layout = QVBoxLayout(self)

        # Комбобокс для вибору обладнання
        self.equipment_combo = QComboBox()
        self.load_equipment_options()
        layout.addWidget(self.equipment_combo)

        # Кнопка додавання
        button_layout = QHBoxLayout()
        add_button = QPushButton("Добавить")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        add_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(add_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def load_equipment_options(self):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT equipment_name, serial_number FROM repairs
                ''')
                equipment = cursor.fetchall()
                print(f"Available equipment from repairs: {equipment}")  # Дебагування
                self.equipment_combo.addItem("Выберите оборудование", "")
                for name, serial in equipment:
                    self.equipment_combo.addItem(f"{name} ({serial})", (name, serial))
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить список оборудования: {str(e)}")

    def get_selected_equipment(self):
        item_data = self.equipment_combo.currentData()
        return item_data if item_data else (None, None)

class AddHourDialog(QDialog):
    def __init__(self, parent=None, conn=None, equipment_name=None, serial_number=None):
        super().__init__(parent)
        self.conn = conn
        self.equipment_name = equipment_name
        self.serial_number = serial_number
        self.setWindowTitle("Добавить показания")
        layout = QVBoxLayout(self)

        # Форма для введення
        form_layout = QFormLayout()
        self.hours_edit = QLineEdit()
        self.hours_edit.setPlaceholderText("Введите часы")
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.date_edit.setDate(QDate.currentDate())
        form_layout.addRow("Часы:", self.hours_edit)
        form_layout.addRow("Дата:", self.date_edit)
        layout.addLayout(form_layout)

        # Кнопки
        button_layout = QHBoxLayout()
        add_button = QPushButton("Добавить")
        add_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        add_button.clicked.connect(self.accept)
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #f44336; color: white; border-radius: 3px;")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(add_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def get_data(self):
        try:
            hours = float(self.hours_edit.text()) if self.hours_edit.text() else 0
            date = self.date_edit.date().toString("yyyy-MM-dd")
            return hours, date
        except ValueError:
            return None, None

class EditHoursDialog(QDialog):
    def __init__(self, parent=None, conn=None, equipment_name=None, serial_number=None):
        super().__init__(parent)
        self.conn = conn
        self.equipment_name = equipment_name
        self.serial_number = serial_number
        self.setWindowTitle("Редактировать значения")
        layout = QVBoxLayout(self)

        # Таблиця для відображення даних
        self.edit_table = QTableWidget(0, 2, self)
        self.edit_table.setHorizontalHeaderLabels(["Дата", "Часы"])
        self.edit_table.setEditTriggers(QTableWidget.DoubleClicked)  # Дозволяємо редагування лише за подвійним кліком
        layout.addWidget(self.edit_table)

        # Кнопка збереження
        save_button = QPushButton("Сохранить")
        save_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        save_button.clicked.connect(self.save_changes)
        layout.addWidget(save_button)

        self.load_data()

    def load_data(self):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT id, date_added, hours
                    FROM operating_hours
                    WHERE equipment_name = ? AND serial_number = ?
                    ORDER BY date_added ASC
                ''', (self.equipment_name, self.serial_number))
                rows = cursor.fetchall()

                self.edit_table.setRowCount(len(rows))
                for row_idx, (id, date_added, hours) in enumerate(rows):
                    # Зберігаємо ID як прихований атрибут для дати
                    date_item = QTableWidgetItem(date_added if date_added else "")
                    date_item.setData(Qt.UserRole, id)  # Зберігаємо ID у UserRole для дати
                    date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)  # Забороняємо редагування
                    self.edit_table.setItem(row_idx, 0, date_item)

                    # Часы — редагується, зберігаємо початкове значення
                    hours_item = QTableWidgetItem(str(hours) if hours is not None else "")
                    hours_item.setData(Qt.UserRole, hours if hours is not None else 0)  # Зберігаємо початкове значення
                    self.edit_table.setItem(row_idx, 1, hours_item)
                    print(f"Loaded row {row_idx}: id={id}, date={date_added}, hours={hours}")  # Дебагування
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")

    def save_changes(self):
        try:
            with self.conn:
                cursor = self.conn.cursor()
                updated = False
                for row in range(self.edit_table.rowCount()):
                    date_item = self.edit_table.item(row, 0)
                    if date_item:
                        record_id = date_item.data(Qt.UserRole)  # Отримуємо ID з UserRole
                        hours_item = self.edit_table.item(row, 1)
                        if hours_item and hours_item.text():
                            original_hours = hours_item.data(Qt.UserRole)
                            new_hours = float(hours_item.text())
                            if new_hours != original_hours:  # Перевіряємо, чи є зміни
                                print(f"Updating record {record_id} from {original_hours} to {new_hours}")  # Дебагування
                                cursor.execute('''
                                    UPDATE operating_hours
                                    SET hours = ?
                                    WHERE id = ?
                                ''', (new_hours, record_id))
                                updated = True
                self.conn.commit()
                if updated:
                    QMessageBox.information(self, "Успех", "Изменения сохранены")
                else:
                    QMessageBox.information(self, "Информация", "Нет изменений для сохранения")
                self.accept()
                self.parent().update_table()  # Оновлюємо таблицю в головному вікні
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить изменения: {str(e)}")
            print(f"SQL Error: {str(e)}")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Неверный формат числа: {str(e)}")
            print(f"Value Error: {str(e)}")

class OperatingHoursWindow(QMainWindow):
    def __init__(self, parent=None, conn=None, project_dir=None):
        super().__init__(parent)
        self.conn = conn
        self.project_dir = project_dir
        self.setWindowTitle("Часы наработки")
        self.setGeometry(100, 100, 800, 400)  # Збільшено ширину для нових колонок
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        layout = QVBoxLayout(self.main_widget)
        layout.setContentsMargins(10, 10, 10, 10)

        # Створюємо таблицю
        self.table = QTableWidget(0, 7, self)  # Додано 7 колонок (додали колонку "Редактировать")
        self.table.setHorizontalHeaderLabels(["Оборудование", "Дата", "Значение", "", "", "", ""])  # Порожні назви для нових колонок
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)  # Забороняємо редагування
        self.table.horizontalHeader().setStretchLastSection(False)  # Вимикаємо розтягування останньої колонки
        layout.addWidget(self.table)

        # Кнопка "Добавить оборудование для мониторинга"
        button_frame = QWidget()
        button_layout = QHBoxLayout(button_frame)
        add_equipment_btn = QPushButton("Добавить оборудование для мониторинга")
        add_equipment_btn.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
        add_equipment_btn.clicked.connect(self.open_add_equipment_dialog)
        button_layout.addWidget(add_equipment_btn)
        layout.addWidget(button_frame)

        # Налаштування для збереження
        self.settings = QSettings("MyApp", "OperatingHours")
        self.read_settings()
        self.update_table()
        self.show()

    def read_settings(self):
        # Відновлення геометрії вікна
        geometry = self.settings.value("window_geometry")
        if geometry:
            self.restoreGeometry(QByteArray.fromBase64(geometry))
        else:
            self.setGeometry(100, 100, 800, 400)

        # Відновлення стану таблиці (наприклад, видимі рядки чи сортування)
        table_state = self.settings.value("table_state")
        if table_state:
            self.table.horizontalHeader().restoreState(QByteArray.fromBase64(table_state))

    def write_settings(self):
        # Збереження геометрії вікна
        self.settings.setValue("window_geometry", self.saveGeometry().toBase64())
        
        # Збереження стану таблиці
        self.settings.setValue("table_state", self.table.horizontalHeader().saveState().toBase64())

    def closeEvent(self, event):
        self.write_settings()
        event.accept()

    def open_add_equipment_dialog(self):
        dialog = AddEquipmentDialog(self, self.conn)
        if dialog.exec_():
            equipment_name, serial_number = dialog.get_selected_equipment()
            if equipment_name and serial_number:
                try:
                    with self.conn:
                        cursor = self.conn.cursor()
                        cursor.execute('''
                            SELECT COUNT(*) FROM operating_hours
                            WHERE equipment_name = ? AND serial_number = ?
                        ''', (equipment_name, serial_number))
                        count = cursor.fetchone()[0]
                        if count > 0:
                            QMessageBox.warning(self, "Предупреждение", f"Оборудование {equipment_name} ({serial_number}) уже добавлено для мониторинга!")
                            return
                        cursor.execute('''
                            INSERT INTO operating_hours (equipment_name, serial_number)
                            VALUES (?, ?)
                        ''', (equipment_name, serial_number))
                        self.conn.commit()
                        print(f"Inserted equipment: ({equipment_name}, {serial_number})")  # Дебагування
                    self.update_table()  # Примусове оновлення
                    QMessageBox.information(self, "Успех", "Оборудование добавлено для мониторинга")
                except sqlite3.Error as e:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось добавить оборудование: {str(e)}")
                    print(f"SQL Error: {str(e)}")  # Дебагування помилки

    def open_add_hour_dialog(self, row):
        equipment_item = self.table.item(row, 0)
        if equipment_item:
            equipment_text = equipment_item.text()
            equipment_name = equipment_text.split(" (")[0]
            serial_number = equipment_text.split(" (")[1].rstrip(")")
            dialog = AddHourDialog(self, self.conn, equipment_name, serial_number)
            if dialog.exec_():
                hours, date = dialog.get_data()
                if hours is not None:
                    try:
                        with self.conn:
                            cursor = self.conn.cursor()
                            cursor.execute('''
                                SELECT COUNT(*) FROM operating_hours
                                WHERE equipment_name = ? AND serial_number = ? AND date_added = ?
                            ''', (equipment_name, serial_number, date))
                            date_count = cursor.fetchone()[0]
                            if date_count > 0:
                                QMessageBox.warning(self, "Предупреждение", f"Для даты {date} уже есть показания! Выберите другую дату.")
                                return

                            cursor.execute('''
                                SELECT MAX(hours) FROM operating_hours
                                WHERE equipment_name = ? AND serial_number = ?
                            ''', (equipment_name, serial_number))
                            max_hours = cursor.fetchone()[0]
                            if max_hours is not None and hours < max_hours:
                                QMessageBox.warning(self, "Предупреждение", f"Новое значение ({hours}) не может быть меньше максимального ({max_hours})!")
                                return

                            cursor.execute('''
                                UPDATE operating_hours
                                SET hours = ?, date_added = ?
                                WHERE equipment_name = ? AND serial_number = ? AND (hours IS NULL OR date_added IS NULL)
                            ''', (hours, date, equipment_name, serial_number))
                            if cursor.rowcount == 0:
                                cursor.execute('''
                                    INSERT INTO operating_hours (equipment_name, serial_number, hours, date_added)
                                    VALUES (?, ?, ?, ?)
                                ''', (equipment_name, serial_number, hours, date))
                            self.conn.commit()
                        self.update_table()  # Примусове оновлення
                        QMessageBox.information(self, "Успех", "Показания добавлены")
                    except sqlite3.Error as e:
                        QMessageBox.critical(self, "Ошибка", f"Не удалось добавить показания: {str(e)}")
                        print(f"SQL Error: {str(e)}")  # Дебагування помилки

    def export_to_excel(self, row):
        equipment_item = self.table.item(row, 0)
        if equipment_item:
            equipment_text = equipment_item.text()
            equipment_name = equipment_text.split(" (")[0]
            serial_number = equipment_text.split(" (")[1].rstrip(")")

            try:
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('''
                        SELECT equipment_name, serial_number, hours, date_added
                        FROM operating_hours
                        WHERE equipment_name = ? AND serial_number = ?
                        ORDER BY date_added ASC
                    ''', (equipment_name, serial_number))
                    rows = cursor.fetchall()

                    if not rows:
                        QMessageBox.warning(self, "Предупреждение", "Нет данных для экспорта!")
                        return

                    # Створюємо DataFrame для експорту в Excel
                    df = pd.DataFrame(rows, columns=["Оборудование", "Серийный номер", "Часы", "Дата"])
                    # Формуємо шлях до папки Reports
                    reports_dir = os.path.join(self.project_dir, "Reports")
                    os.makedirs(reports_dir, exist_ok=True)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(reports_dir, f"{equipment_name}_{serial_number}_hours_{timestamp}.xlsx")
                    df.to_excel(file_path, index=False)
                    QMessageBox.information(self, "Успех", f"Данные экспортированы в {file_path}")
                    # Відкриваємо файл
                    os.startfile(file_path)
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать данные: {str(e)}")
                print(f"SQL Error: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при экспорте: {str(e)}")
                print(f"Error: {str(e)}")

    def create_chart(self, row):
        equipment_item = self.table.item(row, 0)
        if equipment_item:
            equipment_text = equipment_item.text()
            equipment_name = equipment_text.split(" (")[0]
            serial_number = equipment_text.split(" (")[1].rstrip(")")

            try:
                with self.conn:
                    cursor = self.conn.cursor()
                    cursor.execute('''
                        SELECT hours, date_added
                        FROM operating_hours
                        WHERE equipment_name = ? AND serial_number = ?
                        ORDER BY date_added ASC
                    ''', (equipment_name, serial_number))
                    rows = cursor.fetchall()

                    if not rows or all(h is None for h, _ in rows):
                        QMessageBox.warning(self, "Предупреждение", "Нет данных для построения графика!")
                        return

                    # Сортуємо дані по датах і обчислюємо різницю між місяцями
                    monthly_max = {}
                    for hour, date_str in rows:
                        if hour is not None and date_str:
                            date = datetime.strptime(date_str, "%Y-%m-%d")
                            month_key = date.strftime("%Y-%m")  # Формат "Рік-Місяць" (наприклад, "2025-07")
                            monthly_max[month_key] = max(monthly_max.get(month_key, float('-inf')), hour)

                    if not monthly_max:
                        QMessageBox.warning(self, "Предупреждение", "Нет данных для построения графика!")
                        return

                    # Сортуємо місяці за хронологією
                    sorted_months = sorted(monthly_max.keys(), key=lambda x: datetime.strptime(x, "%Y-%m"))
                    differences = []
                    prev_max = None
                    for month in sorted_months:
                        current_max = monthly_max[month]
                        if prev_max is not None:
                            diff = current_max - prev_max
                            differences.append(diff)
                        prev_max = current_max

                    # Підготовка даних для стовпчикової діаграми
                    months_for_display = sorted_months[1:]  # Виключаємо перший місяць, оскільки різниці починаються з другого
                    if not differences:
                        QMessageBox.warning(self, "Предупреждение", "Недостатньо даних для обчислення різниці!")
                        return

                    # Створюємо стовпчикову діаграму
                    plt.figure(figsize=(12, 6))
                    plt.bar(months_for_display, differences, color='#2ecc71', edgecolor='black')
                    plt.title(f'Різниця наработки за місяцями: {equipment_name} ({serial_number})', fontsize=14, fontweight='bold')
                    plt.xlabel('Місяць', fontsize=12)
                    plt.ylabel('Різниця годин', fontsize=12)
                    plt.xticks(rotation=45)
                    plt.grid(True, linestyle='--', alpha=0.7)
                    plt.tight_layout()

                    # Зберігаємо графік у PDF
                    reports_dir = os.path.join(self.project_dir, "Reports")
                    os.makedirs(reports_dir, exist_ok=True)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(reports_dir, f"{equipment_name}_{serial_number}_chart_{timestamp}.pdf")
                    with PdfPages(file_path) as pdf:
                        pdf.savefig()
                        plt.close()
                    QMessageBox.information(self, "Успех", f"График сохранен в {file_path}")
                    # Відкриваємо файл
                    os.startfile(file_path)
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось построить график: {str(e)}")
                print(f"SQL Error: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при построении графика: {str(e)}")
                print(f"Error: {str(e)}")

    def edit_hours(self, row):
        equipment_item = self.table.item(row, 0)
        if equipment_item:
            equipment_text = equipment_item.text()
            equipment_name = equipment_text.split(" (")[0]
            serial_number = equipment_text.split(" (")[1].rstrip(")")
            dialog = EditHoursDialog(self, self.conn, equipment_name, serial_number)
            dialog.exec_()

    def update_table(self):
        # Зберігаємо поточний стан таблиці перед оновленням
        header_state = self.table.horizontalHeader().saveState()
        self.table.clearContents()  # Очищаємо вміст перед оновленням
        self.table.setRowCount(0)
        try:
            with self.conn:
                cursor = self.conn.cursor()
                # Отримуємо всі унікальні комбінації обладнання, включаючи початкові записи з NULL
                cursor.execute('''
                    SELECT o1.equipment_name, o1.serial_number, o1.hours, o1.date_added
                    FROM operating_hours o1
                    LEFT JOIN operating_hours o2
                    ON o1.equipment_name = o2.equipment_name AND o1.serial_number = o2.serial_number
                    AND (o2.date_added > o1.date_added OR (o2.date_added IS NOT NULL AND o1.date_added IS NULL))
                    WHERE o2.equipment_name IS NULL
                    ORDER BY COALESCE(o1.date_added, '1970-01-01') DESC
                ''')
                rows = cursor.fetchall()
                print(f"Loaded rows: {rows}")  # Дебагування

                # Додаткове дебагування: виводимо всі записи з бази
                cursor.execute('SELECT * FROM operating_hours ORDER BY date_added DESC')
                all_rows = cursor.fetchall()
                print(f"All rows in operating_hours: {all_rows}")

                self.table.setRowCount(len(rows))
                for row_idx, (equipment_name, serial_number, hours, date_added) in enumerate(rows):
                    # Колонки 0-2: Оборудование, Дата, Значение
                    items = [
                        QTableWidgetItem(f"{equipment_name} ({serial_number})"),
                        QTableWidgetItem(date_added) if date_added else QTableWidgetItem(""),
                        QTableWidgetItem(str(hours)) if hours is not None else QTableWidgetItem("")
                    ]
                    for col, item in enumerate(items):
                        item.setFlags(Qt.ItemIsEnabled)  # Використовуємо Qt.ItemIsEnabled
                        self.table.setItem(row_idx, col, item)

                    # Колонки 3-6: Кнопки +, Таблица, График, Редактировать
                    plus_button = QPushButton("+")
                    plus_button.setStyleSheet("font: 14px Arial; padding: 5px; background-color: #4CAF50; color: white; border-radius: 3px;")
                    plus_button.clicked.connect(lambda checked, r=row_idx: self.open_add_hour_dialog(r))

                    export_button = QPushButton("Таблица")
                    export_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #2196F3; color: white; border-radius: 3px;")
                    export_button.clicked.connect(lambda checked, r=row_idx: self.export_to_excel(r))

                    chart_button = QPushButton("График")
                    chart_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #9C27B0; color: white; border-radius: 3px;")
                    chart_button.clicked.connect(lambda checked, r=row_idx: self.create_chart(r))

                    edit_button = QPushButton("Редактировать")
                    edit_button.setStyleSheet("font: 11px Arial; padding: 5px; background-color: #e67e22; color: white; border-radius: 3px;")
                    edit_button.clicked.connect(lambda checked, r=row_idx: self.edit_hours(r))

                    self.table.setCellWidget(row_idx, 3, plus_button)
                    self.table.setCellWidget(row_idx, 4, export_button)
                    self.table.setCellWidget(row_idx, 5, chart_button)
                    self.table.setCellWidget(row_idx, 6, edit_button)

                # Відновлюємо стан таблиці після оновлення
                self.table.horizontalHeader().restoreState(header_state)
                self.table.resizeColumnsToContents()
                self.table.repaint()  # Примусове перерисовування
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")
            print(f"SQL Error: {str(e)}")

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    conn = sqlite3.connect("repair_database_v2.db")  # Підключення до твоєї бази
    window = OperatingHoursWindow(conn=conn, project_dir="d:\\Newbase\\")
    window.show()
    sys.exit(app.exec_())