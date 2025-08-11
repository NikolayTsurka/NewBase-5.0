from PyQt5.QtWidgets import QFileDialog, QMessageBox
from datetime import datetime
import pandas as pd
import sqlite3
import os

# Налаштування логування
LOG_DIR = "LOG"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)
LOG_FILE = os.path.join(LOG_DIR, f"warehouse_import_log_{datetime.now().strftime('%Y%m%d')}.txt")

def log_warehouse_import(message):
    """Записує повідомлення з позначкою WARHOUSE IMPORT у лог-файл."""
    with open(LOG_FILE, 'a', encoding='utf-8') as log_file:
        log_file.write(f"{datetime.now().strftime('%H:%M:%S')} - WARHOUSE IMPORT: {message}\n")

def add_warehouse_item_action(window):
    """Додає нову позицію на склад через графічний інтерфейс."""
    apex = window.warehouse_entry_apex.text()
    part_number = window.warehouse_entry_part_number.text()
    name = window.warehouse_entry_name.text()
    description = window.warehouse_entry_description.text()
    quantity = window.warehouse_entry_quantity.text()
    unit = window.warehouse_entry_unit.currentText()
    required_stock = window.warehouse_entry_required_stock.text()
    supplier = window.warehouse_entry_supplier.text()
    manufacturer = window.warehouse_entry_manufacturer.text()
    equipment = window.warehouse_entry_equipment.text()

    if not apex or not name or not quantity or not unit or not required_stock:
        QMessageBox.critical(window, "Ошибка", "Заполните обязательные поля: APEX, Название, Количество, Единица измерения и Необходимый остаток!")
        return

    try:
        float(apex)
        quantity = float(quantity)
        required_stock = float(required_stock)
        if quantity < 0 or required_stock < 0:
            raise ValueError("Количество и Необходимый остаток не могут быть отрицательными!")
    except ValueError:
        QMessageBox.critical(window, "Ошибка", "APEX, Количество и Необходимый остаток должны быть числовыми и неотрицательными!")
        return

    try:
        cursor = window.parent().conn.cursor()
        cursor.execute('''
            INSERT INTO warehouse (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment))
        window.parent().conn.commit()
        QMessageBox.information(window, "Успех", f"Добавлена запись: {name}")
        window.warehouse_entry_apex.clear()
        window.warehouse_entry_part_number.clear()
        window.warehouse_entry_name.clear()
        window.warehouse_entry_description.clear()
        window.warehouse_entry_quantity.clear()
        window.warehouse_entry_unit.setCurrentIndex(0)
        window.warehouse_entry_required_stock.clear()
        window.warehouse_entry_supplier.clear()
        window.warehouse_entry_manufacturer.clear()
        window.warehouse_entry_equipment.clear()
        window.update_warehouse_table()
    except sqlite3.Error as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось добавить запись: {str(e)}")

def update_warehouse_record_action(window):
    """Оновлює існуючу позицію на складі."""
    selected_items = window.warehouse_table.selectedItems()
    if not selected_items:
        QMessageBox.critical(window, "Ошибка", "Выберите запись для обновления!")
        return
    item_id = window.warehouse_table.item(selected_items[0].row(), 0).text()
    apex = window.warehouse_entry_apex.text()
    part_number = window.warehouse_entry_part_number.text()
    name = window.warehouse_entry_name.text()
    description = window.warehouse_entry_description.text()
    quantity = window.warehouse_entry_quantity.text()
    unit = window.warehouse_entry_unit.currentText()
    required_stock = window.warehouse_entry_required_stock.text()
    supplier = window.warehouse_entry_supplier.text()
    manufacturer = window.warehouse_entry_manufacturer.text()
    equipment = window.warehouse_entry_equipment.text()

    if not apex or not name or not quantity or not required_stock:
        QMessageBox.critical(window, "Ошибка", "Заполните обязательные поля: APEX, Название, Количество, Необходимый остаток!")
        return

    try:
        float(apex)
        quantity = float(quantity)
        required_stock = float(required_stock)
        if quantity < 0 or required_stock < 0:
            raise ValueError("Количество и Необходимый остаток не могут быть отрицательными!")
    except ValueError:
        QMessageBox.critical(window, "Ошибка", "APEX, Количество и Необходимый остаток должны быть числовыми и неотрицательными!")
        return

    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("SELECT apex FROM warehouse WHERE id = ?", (item_id,))
        result = cursor.fetchone()
        if not result:
            QMessageBox.critical(window, "Ошибка", "Запись не найдена!")
            return
        old_apex = result[0]
        cursor.execute('''
            UPDATE warehouse
            SET apex = ?, part_number = ?, name = ?, description = ?, quantity = ?, unit = ?, required_stock = ?, supplier = ?, manufacturer = ?, equipment = ?
            WHERE id = ?
        ''', (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment, item_id))
        if cursor.rowcount == 0:
            QMessageBox.critical(window, "Ошибка", "Запись не найдена!")
            return
        if old_apex != apex:
            from utils import rename_photo
            rename_photo(window, item_id, old_apex, apex, os.path.join(window.parent().project_dir, "WarehouseLabels"))
        window.parent().conn.commit()
        QMessageBox.information(window, "Успех", f"Запись ID {item_id} обновлена")
        window.warehouse_entry_apex.clear()
        window.warehouse_entry_part_number.clear()
        window.warehouse_entry_name.clear()
        window.warehouse_entry_description.clear()
        window.warehouse_entry_quantity.clear()
        window.warehouse_entry_unit.setCurrentIndex(0)
        window.warehouse_entry_required_stock.clear()
        window.warehouse_entry_supplier.clear()
        window.warehouse_entry_manufacturer.clear()
        window.warehouse_entry_equipment.clear()
        window.update_warehouse_table()
    except sqlite3.Error as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось обновить запись: {str(e)}")

def delete_warehouse_item_action(window):
    """Видаляє позицію зі складу."""
    selected_items = window.warehouse_table.selectedItems()
    if not selected_items:
        QMessageBox.critical(window, "Ошибка", "Выберите запись для удаления!")
        return
    item_id = window.warehouse_table.item(selected_items[0].row(), 0).text()
    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("DELETE FROM warehouse WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            QMessageBox.critical(window, "Ошибка", "Запись не найдена!")
            return
        window.parent().conn.commit()
        QMessageBox.information(window, "Успех", f"Запись ID {item_id} удалена")
        window.update_warehouse_table()
    except sqlite3.Error as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось удалить запись: {str(e)}")

def on_warehouse_table_click(window, row, col):
    """Обробка кліку на таблиці складу для відображення деталей."""
    window.warehouse_table.clearSelection()
    window.warehouse_table.selectRow(row)
    item_id = window.warehouse_table.item(row, 0)
    if item_id:
        window.current_warehouse_item_id = item_id.text()
        from utils import update_warehouse_photo_display
        update_warehouse_photo_display(window, window.current_warehouse_item_id, window.warehouse_photo_label, window.add_warehouse_photo_button, window.change_warehouse_photo_button, os.path.join(window.parent().project_dir, "WarehouseLabels"))
        window.warehouse_entry_apex.setText(window.warehouse_table.item(row, 1).text() if window.warehouse_table.item(row, 1) else "")
        window.warehouse_entry_part_number.setText(window.warehouse_table.item(row, 2).text() if window.warehouse_table.item(row, 2) else "")
        window.warehouse_entry_name.setText(window.warehouse_table.item(row, 3).text() if window.warehouse_table.item(row, 3) else "")
        window.warehouse_entry_description.setText(window.warehouse_table.item(row, 4).text() if window.warehouse_table.item(row, 4) else "")
        window.warehouse_entry_quantity.setText(window.warehouse_table.item(row, 5).text() if window.warehouse_table.item(row, 5) else "")
        window.warehouse_entry_unit.setCurrentText(window.warehouse_table.item(row, 6).text() if window.warehouse_table.item(row, 6) else "")
        window.warehouse_entry_required_stock.setText(window.warehouse_table.item(row, 7).text() if window.warehouse_table.item(row, 7) else "")
        window.warehouse_entry_supplier.setText(window.warehouse_table.item(row, 8).text() if window.warehouse_table.item(row, 8) else "")
        window.warehouse_entry_manufacturer.setText(window.warehouse_table.item(row, 9).text() if window.warehouse_table.item(row, 9) else "")
        window.warehouse_entry_equipment.setText(window.warehouse_table.item(row, 10).text() if window.warehouse_table.item(row, 10) else "")
        window.warehouse_entry_apex.setEnabled(False)
        window.warehouse_entry_part_number.setEnabled(False)
        window.warehouse_entry_name.setEnabled(False)
        window.warehouse_entry_description.setEnabled(False)
        window.warehouse_entry_quantity.setEnabled(False)
        window.warehouse_entry_unit.setEnabled(False)
        window.warehouse_entry_required_stock.setEnabled(False)
        window.warehouse_entry_supplier.setEnabled(False)
        window.warehouse_entry_manufacturer.setEnabled(False)
        window.warehouse_entry_equipment.setEnabled(False)
    else:
        window.current_warehouse_item_id = None
        window.warehouse_photo_label.setText("Выберите запись для просмотра фото")
        window.add_warehouse_photo_button.show()
        window.change_warehouse_photo_button.hide()

def on_warehouse_table_double_click(window, row, col):
    """Обробка подвійного кліку для редагування деталей."""
    window.warehouse_table.clearSelection()
    window.warehouse_table.selectRow(row)
    item_id = window.warehouse_table.item(row, 0)
    if item_id:
        window.current_warehouse_item_id = item_id.text()
        from utils import update_warehouse_photo_display
        update_warehouse_photo_display(window, window.current_warehouse_item_id, window.warehouse_photo_label, window.add_warehouse_photo_button, window.change_warehouse_photo_button, os.path.join(window.parent().project_dir, "WarehouseLabels"))
        window.warehouse_entry_apex.setText(window.warehouse_table.item(row, 1).text() if window.warehouse_table.item(row, 1) else "")
        window.warehouse_entry_part_number.setText(window.warehouse_table.item(row, 2).text() if window.warehouse_table.item(row, 2) else "")
        window.warehouse_entry_name.setText(window.warehouse_table.item(row, 3).text() if window.warehouse_table.item(row, 3) else "")
        window.warehouse_entry_description.setText(window.warehouse_table.item(row, 4).text() if window.warehouse_table.item(row, 4) else "")
        window.warehouse_entry_quantity.setText(window.warehouse_table.item(row, 5).text() if window.warehouse_table.item(row, 5) else "")
        window.warehouse_entry_unit.setCurrentText(window.warehouse_table.item(row, 6).text() if window.warehouse_table.item(row, 6) else "")
        window.warehouse_entry_required_stock.setText(window.warehouse_table.item(row, 7).text() if window.warehouse_table.item(row, 7) else "")
        window.warehouse_entry_supplier.setText(window.warehouse_table.item(row, 8).text() if window.warehouse_table.item(row, 8) else "")
        window.warehouse_entry_manufacturer.setText(window.warehouse_table.item(row, 9).text() if window.warehouse_table.item(row, 9) else "")
        window.warehouse_entry_equipment.setText(window.warehouse_table.item(row, 10).text() if window.warehouse_table.item(row, 10) else "")
        window.warehouse_entry_apex.setEnabled(True)
        window.warehouse_entry_part_number.setEnabled(True)
        window.warehouse_entry_name.setEnabled(True)
        window.warehouse_entry_description.setEnabled(True)
        window.warehouse_entry_quantity.setEnabled(True)
        window.warehouse_entry_unit.setEnabled(True)
        window.warehouse_entry_required_stock.setEnabled(True)
        window.warehouse_entry_supplier.setEnabled(True)
        window.warehouse_entry_manufacturer.setEnabled(True)
        window.warehouse_entry_equipment.setEnabled(True)
    else:
        window.current_warehouse_item_id = None
        window.warehouse_photo_label.setText("Выберите запись для просмотра фото")
        window.add_warehouse_photo_button.show()
        window.change_warehouse_photo_button.hide()

def filter_warehouse_table(window, column, text):
    """Фільтрує таблицю складу за введеним текстом."""
    window.update_warehouse_table()
    if not text:
        return
    col_index = window.warehouse_headers.index(column)
    for row in range(window.warehouse_table.rowCount()):
        item = window.warehouse_table.item(row, col_index + 1)
        if item and text.lower() not in item.text().lower():
            window.warehouse_table.setRowHidden(row, True)
        else:
            window.warehouse_table.setRowHidden(row, False)

def import_warehouse(conn, file_path, progress_window=None):
    """Імпортує дані зі складу з Excel-файлу з логуванням."""
    cancelled = False
    def on_cancel():
        nonlocal cancelled
        cancelled = True
    
    if progress_window:
        progress_window.cancel_signal.connect(on_cancel)
    
    log_warehouse_import(f"Started import from file: {file_path}")
    try:
        # Завантажуємо файл із новими стовпцями
        df = pd.read_excel(file_path, usecols=[0, 2, 5, 6, 7, 9], dtype={'Количество': float})
        df.columns = ['APEX', 'Поставщик', 'Единица измерения', 'Название', 'Привязка к оборудованию', 'Количество']
        df['Количество'].fillna(0, inplace=True)  # Замінюємо NaN на 0
        df['APEX'] = df['APEX'].astype(str).str.strip()
        invalid_rows = []
        valid_rows = []
        total_rows = len(df)
        
        if progress_window:
            progress_window.update_progress(0, total_rows)
        
        for index, row in df.iterrows():
            if cancelled:
                log_warehouse_import(f"Import cancelled at row {index + 2}")
                conn.rollback()
                return 0, invalid_rows
            apex = row['APEX']
            name = str(row['Название']).strip() if pd.notna(row['Название']) else ''
            quantity = row['Количество']  # Тимчасово зберігаємо як є
            unit = str(row['Единица измерения']) if pd.notna(row['Единица измерения']) else 'шт'
            equipment = str(row['Привязка к оборудованию']) if pd.notna(row['Привязка к оборудованию']) else ''
            supplier = str(row['Поставщик']) if pd.notna(row['Поставщик']) else ''
            try:
                float(apex)  # Перевірка числового APEX
                # Перевірка числового Количество
                if pd.isna(quantity) or str(quantity).strip() == '':
                    quantity = 0.0
                elif not str(quantity).replace('.', '', 1).isdigit():
                    invalid_rows.append(index + 2)
                    log_warehouse_import(f"Invalid Количество at row {index + 2}: {quantity} is not numeric")
                    continue
                quantity = float(quantity)
                if not name or quantity < 0:
                    invalid_rows.append(index + 2)
                    log_warehouse_import(f"Invalid row {index + 2}: missing name or negative quantity")
                    continue
                valid_rows.append({
                    'APEX': apex,
                    'Название': name,
                    'Количество': quantity,
                    'Единица измерения': unit,
                    'Привязка к оборудованию': equipment,
                    'Поставщик': supplier
                })
            except ValueError:
                invalid_rows.append(index + 2)
                log_warehouse_import(f"Invalid APEX at row {index + 2}: {apex} is not numeric")
            if progress_window:
                progress_window.update_progress(index + 1, total_rows)
        
        if not valid_rows:
            log_warehouse_import("No valid rows found for import")
            raise ValueError("Нет строк с числовым APEX и корректными обязательными полями!")
        
        log_warehouse_import(f"Processing {len(valid_rows)} valid rows")
        cursor = conn.cursor()
        cursor.execute("BEGIN TRANSACTION")
        cursor.execute("SELECT apex, quantity FROM warehouse")
        existing_items = {row[0]: row[1] for row in cursor.fetchall()}
        existing_apexes = set(existing_items.keys())
        imported_apexes = set(row['APEX'] for row in valid_rows)
        success_count = 0
        
        for index, row in enumerate(valid_rows):
            if cancelled:
                log_warehouse_import(f"Import cancelled during processing at row {index}")
                conn.rollback()
                return success_count, invalid_rows
            apex = row['APEX']
            quantity = row['Количество']
            try:
                if apex in existing_items:
                    cursor.execute("UPDATE warehouse SET quantity = ? WHERE apex = ?", (quantity, apex))
                    if cursor.rowcount > 0:
                        success_count += 1
                        log_warehouse_import(f"Updated quantity for APEX {apex} to {quantity}")
                else:
                    cursor.execute('''
                        INSERT INTO warehouse (apex, name, quantity, unit, equipment, part_number, description, required_stock, supplier, manufacturer)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, '')
                    ''', (apex, row['Название'], quantity, row['Единица измерения'], row['Привязка к оборудованию'], '', '', row['Поставщик']))
                    success_count += 1
                    log_warehouse_import(f"Added new item with APEX {apex}, quantity {quantity}")
            except sqlite3.Error as e:
                invalid_rows.append(index + 2)
                log_warehouse_import(f"Error processing APEX {apex}: {str(e)}")
            if progress_window:
                progress_window.update_progress(index + 1, len(valid_rows))
        
        for apex in existing_apexes - imported_apexes:
            if cancelled:
                log_warehouse_import(f"Import cancelled during cleanup")
                conn.rollback()
                return success_count, invalid_rows
            try:
                cursor.execute("UPDATE warehouse SET quantity = 0 WHERE apex = ?", (apex,))
                log_warehouse_import(f"Set quantity to 0 for unused APEX {apex}")
            except sqlite3.Error as e:
                log_warehouse_import(f"Error setting quantity to 0 for APEX {apex}: {str(e)}")
        
        conn.commit()
        log_warehouse_import(f"Import completed: {success_count} records processed")
        return success_count, invalid_rows
    
    except pd.errors.EmptyDataError:
        log_warehouse_import("Import failed: Excel file is empty")
        raise ValueError("Файл Excel порожній!")
    except pd.errors.ParserError:
        log_warehouse_import("Import failed: Error parsing Excel file")
        raise ValueError("Помилка парсингу файлу Excel!")
    except sqlite3.Error as e:
        conn.rollback()
        log_warehouse_import(f"Import failed: Database error - {str(e)}")
        raise ValueError(f"Помилка бази даних: {str(e)}")
    except Exception as e:
        conn.rollback()
        log_warehouse_import(f"Import failed: Unexpected error - {str(e)}")
        raise ValueError(f"Не удалось импортировать файл: {str(e)}")