import os
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt
from shutil import copyfile

def clean_filename_part(part):
    if part:
        return part.replace("/", "").replace("\\", "").replace("–", "-").strip()
    return "None"

def add_photo(window, item_id, table_name, *dirs, base_name=None, cleaned_data=None, component=None):
    file_path, _ = QFileDialog.getOpenFileName(window, "Выберите фото", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
    if file_path:
        try:
            cursor = window.parent().conn.cursor()
            if table_name == "repairs":
                cursor.execute("SELECT apex, equipment_name, serial_number FROM repairs WHERE id = ?", (item_id,))
                result = cursor.fetchone()
                if result:
                    apex, equipment_name, serial_number = result
                    cleaned_data = {
                        "apex": clean_filename_part(apex) if apex else "None",
                        "equipment_name": clean_filename_part(equipment_name) if equipment_name else "None",
                        "serial_number": clean_filename_part(serial_number) if serial_number else "None"
                    }
                    dest_dir = window.parent().labels_dir
                else:
                    raise ValueError("Запись не найдена!")
            elif table_name == "vacuum_pumps":
                cursor.execute("SELECT manufacturer, model, serial_number FROM vacuum_pumps WHERE id = ?", (item_id,))
                result = cursor.fetchone()
                if result:
                    manufacturer, model, serial_number = result
                    cleaned_data = {
                        "manufacturer": clean_filename_part(manufacturer) if manufacturer else "None",
                        "model": clean_filename_part(model) if model else "None",
                        "serial_number": clean_filename_part(serial_number) if serial_number else "None"
                    }
                    dest_dir = window.parent().vac_labels_dir
                else:
                    raise ValueError("Запись не найдена!")
            elif table_name == "warehouse":
                cursor.execute("SELECT apex FROM warehouse WHERE id = ?", (item_id,))
                result = cursor.fetchone()
                if result:
                    apex = clean_filename_part(result[0]) if result[0] else "None"
                    cleaned_data = {"apex": apex}
                    dest_dir = os.path.join(window.parent().project_dir, "WarehouseLabels")
                else:
                    raise ValueError("Запись не найдена!")
            elif table_name == "vacuum_maintenance":
                dest_dir = os.path.join(window.parent().project_dir, "RepairFoto", f"repair_{item_id}")
                if not os.path.exists(dest_dir):
                    os.makedirs(dest_dir)
                cleaned_data = {"maintenance_id": str(item_id)}
            elif table_name == "scales":
                dest_dir = window.parent().scales_labels_dir
                if not cleaned_data:
                    cursor.execute("""
                        SELECT measuring_manufacturer, measuring_block, measuring_serial_number,
                               platform_manufacturer, platform, platform_serial_number,
                               computer_manufacturer, computer, computer_serial_number
                        FROM scales WHERE id = ?
                    """, (item_id,))
                    result = cursor.fetchone()
                    cleaned_data = {
                        "measuring_manufacturer": clean_filename_part(result[0]) if result and result[0] else "None",
                        "measuring_block": clean_filename_part(result[1]) if result and result[1] else "None",
                        "measuring_serial_number": clean_filename_part(result[2]) if result and result[2] else "None",
                        "platform_manufacturer": clean_filename_part(result[3]) if result and result[3] else "None",
                        "platform": clean_filename_part(result[4]) if result and result[4] else "None",
                        "platform_serial_number": clean_filename_part(result[5]) if result and result[5] else "None",
                        "computer_manufacturer": clean_filename_part(result[6]) if result and result[6] else "None",
                        "computer": clean_filename_part(result[7]) if result and result[7] else "None",
                        "computer_serial_number": clean_filename_part(result[8]) if result and result[8] else "None"
                    }
            else:
                raise ValueError("Непідтримуваний тип таблиці!")

            if base_name:
                base_name = clean_filename_part(base_name)
            else:
                if cleaned_data:
                    if table_name == "repairs":
                        base_name = f"{cleaned_data['equipment_name']}_{cleaned_data['apex']}_{cleaned_data['serial_number']}"
                    elif table_name == "vacuum_pumps":
                        base_name = f"{cleaned_data['manufacturer']}_{cleaned_data['model']}_{cleaned_data['serial_number']}"
                    elif table_name == "warehouse":
                        base_name = f"{cleaned_data['apex']}"
                    elif table_name == "vacuum_maintenance":
                        base_name = f"repair_{cleaned_data['maintenance_id']}"
                    elif table_name == "scales":
                        if component == 'measuring':
                            base_name = f"{cleaned_data['measuring_manufacturer']}_{cleaned_data['measuring_block']}_{cleaned_data['measuring_serial_number']}"
                            if all(cleaned_data[k] == "None" for k in ['measuring_manufacturer', 'measuring_block', 'measuring_serial_number']):
                                base_name = f"measuring_ID_{item_id}"
                        elif component == 'platform':
                            base_name = f"{cleaned_data['platform_manufacturer']}_{cleaned_data['platform']}_{cleaned_data['platform_serial_number']}"
                            if all(cleaned_data[k] == "None" for k in ['platform_manufacturer', 'platform', 'platform_serial_number']):
                                base_name = f"platform_ID_{item_id}"
                        elif component == 'computer':
                            base_name = f"{cleaned_data['computer_manufacturer']}_{cleaned_data['computer']}_{cleaned_data['computer_serial_number']}"
                            if all(cleaned_data[k] == "None" for k in ['computer_manufacturer', 'computer', 'computer_serial_number']):
                                base_name = f"computer_ID_{item_id}"

            ext = os.path.splitext(file_path)[1]
            filename = f"{base_name}{ext}"
            dest_path = os.path.join(dest_dir, filename)
            if os.path.exists(dest_path):
                os.remove(dest_path)
            copyfile(file_path, dest_path)
            print(f"Photo saved to: {dest_path}")

            if table_name == "repairs":
                update_photo_display(window, item_id, window.photo_label, window.add_photo_button, window.change_photo_button, dest_dir, cleaned_data=cleaned_data)
            elif table_name == "vacuum_pumps":
                update_vacuum_pump_photo_display(window, item_id, window.vacuum_photo_label, window.add_vacuum_photo_button, window.change_vacuum_photo_button, dest_dir, cleaned_data=cleaned_data)
            elif table_name == "warehouse":
                update_warehouse_photo_display(window, item_id, window.warehouse_photo_label, window.add_warehouse_photo_button, window.change_warehouse_photo_button, dest_dir)
            elif table_name == "vacuum_maintenance":
                if hasattr(window, 'vacuum_repair_photo_label'):
                    update_vacuum_pump_photo_display(window, item_id, window.vacuum_repair_photo_label, None, None, dest_dir)
                elif hasattr(window, 'photo_label'):
                    update_photo_display(window, item_id, window.photo_label, None, None, dest_dir)
            elif table_name == "scales":
                if component == 'measuring':
                    update_scales_photo_display(window, item_id, window.measuring_photo_label, window.measuring_add_photo_button, window.measuring_change_photo_button, dest_dir, cleaned_data=cleaned_data)
                elif component == 'platform':
                    update_scales_photo_display(window, item_id, window.platform_photo_label, window.platform_add_photo_button, window.platform_change_photo_button, dest_dir, cleaned_data=cleaned_data)
                elif component == 'computer':
                    update_scales_photo_display(window, item_id, window.computer_photo_label, window.computer_add_photo_button, window.computer_change_photo_button, dest_dir, cleaned_data=cleaned_data)

            QMessageBox.information(window, "Успех", f"Фото добавлено: {filename}")
            return dest_path
        except Exception as e:
            QMessageBox.critical(window, "Ошибка", f"Не удалось добавить фото: {str(e)}")
    return None

def update_photo_display(window, item_id, photo_label, add_photo_button, change_photo_button, *dirs, cleaned_data=None):
    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("SELECT apex, equipment_name, serial_number FROM repairs WHERE id = ?", (item_id,))
        result = cursor.fetchone()
        found_path = None
        if result:
            apex, equipment_name, serial_number = result
            if cleaned_data:
                base_name = f"{cleaned_data['equipment_name']}_{cleaned_data['apex']}_{cleaned_data['serial_number']}"
            else:
                cleaned_data = {
                    "apex": clean_filename_part(apex) if apex else "None",
                    "equipment_name": clean_filename_part(equipment_name) if equipment_name else "None",
                    "serial_number": clean_filename_part(serial_number) if serial_number else "None"
                }
                base_name = f"{cleaned_data['equipment_name']}_{cleaned_data['apex']}_{cleaned_data['serial_number']}"
            print(f"Search base_name: {base_name}")
            for dir_path in [window.parent().labels_dir] + list(dirs):
                for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                    filename = f"{base_name}{ext}"
                    file_path = os.path.join(dir_path, filename)
                    print(f"Checking file: {file_path}, exists: {os.path.exists(file_path)}")
                    if os.path.exists(file_path):
                        pixmap = QPixmap(file_path)
                        if not pixmap.isNull():
                            pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                            photo_label.setPixmap(pixmap)
                            if add_photo_button:
                                add_photo_button.hide()
                            if change_photo_button:
                                change_photo_button.show()
                            found_path = file_path
                            return found_path
        photo_label.setText("Фото отсутствует")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        return None
    except Exception as e:
        photo_label.setText("Ошибка загрузки фото")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        print(f"Error in update_photo_display: {str(e)}")
        return None

def update_vacuum_pump_photo_display(window, item_id, photo_label, add_photo_button, change_photo_button, *dirs, cleaned_data=None):
    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("SELECT manufacturer, model, serial_number FROM vacuum_pumps WHERE id = ?", (item_id,))
        result = cursor.fetchone()
        found_path = None
        if result:
            manufacturer, model, serial_number = result
            if cleaned_data:
                base_name = f"{cleaned_data['manufacturer']}_{cleaned_data['model']}_{cleaned_data['serial_number']}"
            else:
                cleaned_data = {
                    "manufacturer": clean_filename_part(manufacturer) if manufacturer else "None",
                    "model": clean_filename_part(model) if model else "None",
                    "serial_number": clean_filename_part(serial_number) if serial_number else "None"
                }
                base_name = f"{cleaned_data['manufacturer']}_{cleaned_data['model']}_{cleaned_data['serial_number']}"
            print(f"Search base_name: {base_name}")
            for dir_path in [window.parent().vac_labels_dir] + list(dirs):
                for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                    filename = f"{base_name}{ext}"
                    file_path = os.path.join(dir_path, filename)
                    print(f"Checking file: {file_path}, exists: {os.path.exists(file_path)}")
                    if os.path.exists(file_path):
                        pixmap = QPixmap(file_path)
                        if not pixmap.isNull():
                            pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                            photo_label.setPixmap(pixmap)
                            if add_photo_button:
                                add_photo_button.hide()
                            if change_photo_button:
                                change_photo_button.show()
                            found_path = file_path
                            return found_path
        photo_label.setText("Фото отсутствует")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        return None
    except Exception as e:
        photo_label.setText("Ошибка загрузки фото")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        print(f"Error in update_vacuum_pump_photo_display: {str(e)}")
        return None

def update_warehouse_photo_display(window, item_id, photo_label, add_photo_button, change_photo_button, *dirs):
    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("SELECT apex FROM warehouse WHERE id = ?", (item_id,))
        result = cursor.fetchone()
        found_path = None
        if result:
            apex = clean_filename_part(result[0]) if result[0] else "None"
            base_name = f"{apex}"
            for dir_path in [os.path.join(window.parent().project_dir, "WarehouseLabels")] + list(dirs):
                for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                    filename = f"{base_name}{ext}"
                    file_path = os.path.join(dir_path, filename)
                    print(f"Checking file: {file_path}, exists: {os.path.exists(file_path)}")
                    if os.path.exists(file_path):
                        pixmap = QPixmap(file_path)
                        if not pixmap.isNull():
                            pixmap = pixmap.scaled(200, 200, Qt.KeepAspectRatio)
                            photo_label.setPixmap(pixmap)
                            if add_photo_button:
                                add_photo_button.hide()
                            if change_photo_button:
                                change_photo_button.show()
                            found_path = file_path
                            return found_path
        photo_label.setText("Фото отсутствует")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        return None
    except Exception as e:
        photo_label.setText("Ошибка загрузки фото")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        print(f"Error in update_warehouse_photo_display: {str(e)}")
        return None

def update_scales_photo_display(window, item_id, photo_label, add_photo_button, change_photo_button, *dirs, cleaned_data=None):
    try:
        cursor = window.parent().conn.cursor()
        cursor.execute("""
            SELECT measuring_manufacturer, measuring_block, measuring_serial_number,
                   platform_manufacturer, platform, platform_serial_number,
                   computer_manufacturer, computer, computer_serial_number
            FROM scales WHERE id = ?
        """, (item_id,))
        result = cursor.fetchone()
        found_path = None
        if result:
            if cleaned_data:
                base_name = ""
                if 'measuring' in photo_label.objectName():
                    base_name = f"{cleaned_data['measuring_manufacturer']}_{cleaned_data['measuring_block']}_{cleaned_data['measuring_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['measuring_manufacturer', 'measuring_block', 'measuring_serial_number']):
                        base_name = f"measuring_ID_{item_id}"
                elif 'platform' in photo_label.objectName():
                    base_name = f"{cleaned_data['platform_manufacturer']}_{cleaned_data['platform']}_{cleaned_data['platform_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['platform_manufacturer', 'platform', 'platform_serial_number']):
                        base_name = f"platform_ID_{item_id}"
                elif 'computer' in photo_label.objectName():
                    base_name = f"{cleaned_data['computer_manufacturer']}_{cleaned_data['computer']}_{cleaned_data['computer_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['computer_manufacturer', 'computer', 'computer_serial_number']):
                        base_name = f"computer_ID_{item_id}"
            else:
                cleaned_data = {
                    "measuring_manufacturer": clean_filename_part(result[0]) if result and result[0] else "None",
                    "measuring_block": clean_filename_part(result[1]) if result and result[1] else "None",
                    "measuring_serial_number": clean_filename_part(result[2]) if result and result[2] else "None",
                    "platform_manufacturer": clean_filename_part(result[3]) if result and result[3] else "None",
                    "platform": clean_filename_part(result[4]) if result and result[4] else "None",
                    "platform_serial_number": clean_filename_part(result[5]) if result and result[5] else "None",
                    "computer_manufacturer": clean_filename_part(result[6]) if result and result[6] else "None",
                    "computer": clean_filename_part(result[7]) if result and result[7] else "None",
                    "computer_serial_number": clean_filename_part(result[8]) if result and result[8] else "None"
                }
                base_name = ""
                if 'measuring' in photo_label.objectName():
                    base_name = f"{cleaned_data['measuring_manufacturer']}_{cleaned_data['measuring_block']}_{cleaned_data['measuring_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['measuring_manufacturer', 'measuring_block', 'measuring_serial_number']):
                        base_name = f"measuring_ID_{item_id}"
                elif 'platform' in photo_label.objectName():
                    base_name = f"{cleaned_data['platform_manufacturer']}_{cleaned_data['platform']}_{cleaned_data['platform_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['platform_manufacturer', 'platform', 'platform_serial_number']):
                        base_name = f"platform_ID_{item_id}"
                elif 'computer' in photo_label.objectName():
                    base_name = f"{cleaned_data['computer_manufacturer']}_{cleaned_data['computer']}_{cleaned_data['computer_serial_number']}"
                    if all(cleaned_data[k] == "None" for k in ['computer_manufacturer', 'computer', 'computer_serial_number']):
                        base_name = f"computer_ID_{item_id}"
            print(f"Search base_name: {base_name}")
            for dir_path in [window.parent().scales_labels_dir] + list(dirs):
                for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                    filename = f"{base_name}{ext}"
                    file_path = os.path.join(dir_path, filename)
                    print(f"Checking file: {file_path}, exists: {os.path.exists(file_path)}")
                    if os.path.exists(file_path):
                        pixmap = QPixmap(file_path)
                        if not pixmap.isNull():
                            pixmap = pixmap.scaled(466, 150, Qt.KeepAspectRatio)
                            photo_label.setPixmap(pixmap)
                            if add_photo_button:
                                add_photo_button.hide()
                            if change_photo_button:
                                change_photo_button.show()
                            found_path = file_path
                            return found_path
        photo_label.setText("Фото отсутствует")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        return None
    except Exception as e:
        photo_label.setText("Ошибка загрузки фото")
        if add_photo_button:
            add_photo_button.show()
        if change_photo_button:
            change_photo_button.hide()
        print(f"Error in update_scales_photo_display: {str(e)}")
        return None

def rename_photo(window, item_id, old_apex, new_apex, *dirs):
    try:
        for dir_path in [os.path.join(window.parent().project_dir, "WarehouseLabels")] + list(dirs):
            for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                old_filename = f"{clean_filename_part(old_apex)}{ext}"
                old_file_path = os.path.join(dir_path, old_filename)
                if os.path.exists(old_file_path):
                    new_filename = f"{clean_filename_part(new_apex)}{ext}"
                    new_file_path = os.path.join(dir_path, new_filename)
                    os.rename(old_file_path, new_file_path)
                    update_warehouse_photo_display(window, item_id, window.warehouse_photo_label, window.add_warehouse_photo_button, window.change_warehouse_photo_button, dir_path)
                    return
    except Exception as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось переименовать фото: {str(e)}")

def rename_photo_vacuum_pump(window, item_id, old_manufacturer, old_model, old_serial_number, new_manufacturer, new_model, new_serial_number, *dirs):
    try:
        for dir_path in [window.parent().vac_labels_dir] + list(dirs):
            for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                old_filename = f"{clean_filename_part(old_manufacturer)}_{clean_filename_part(old_model)}_{clean_filename_part(old_serial_number)}{ext}"
                old_file_path = os.path.join(dir_path, old_filename)
                if os.path.exists(old_file_path):
                    new_filename = f"{clean_filename_part(new_manufacturer)}_{clean_filename_part(new_model)}_{clean_filename_part(new_serial_number)}{ext}"
                    new_file_path = os.path.join(dir_path, new_filename)
                    os.rename(old_file_path, new_file_path)
                    update_vacuum_pump_photo_display(window, item_id, window.vacuum_photo_label, window.add_vacuum_photo_button, window.change_vacuum_photo_button, dir_path)
                    return
    except Exception as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось переименовать фото: {str(e)}")

def rename_photo_scales(window, item_id, old_measuring_block, old_measuring_manufacturer, old_measuring_serial_number, old_measuring_apex,
                        new_measuring_block, new_measuring_manufacturer, new_measuring_serial_number, new_measuring_apex,
                        old_platform, old_platform_manufacturer, old_platform_serial_number,
                        new_platform, new_platform_manufacturer, new_platform_serial_number,
                        old_computer, old_computer_manufacturer, old_computer_serial_number,
                        new_computer, new_computer_manufacturer, new_computer_serial_number, *dirs):
    try:
        cleaned_data = {
            "measuring_manufacturer": clean_filename_part(new_measuring_manufacturer) if new_measuring_manufacturer else "None",
            "measuring_block": clean_filename_part(new_measuring_block) if new_measuring_block else "None",
            "measuring_serial_number": clean_filename_part(new_measuring_serial_number) if new_measuring_serial_number else "None",
            "platform_manufacturer": clean_filename_part(new_platform_manufacturer) if new_platform_manufacturer else "None",
            "platform": clean_filename_part(new_platform) if new_platform else "None",
            "platform_serial_number": clean_filename_part(new_platform_serial_number) if new_platform_serial_number else "None",
            "computer_manufacturer": clean_filename_part(new_computer_manufacturer) if new_computer_manufacturer else "None",
            "computer": clean_filename_part(new_computer) if new_computer else "None",
            "computer_serial_number": clean_filename_part(new_computer_serial_number) if new_computer_serial_number else "None"
        }
        for dir_path in [window.parent().scales_labels_dir] + list(dirs):
            for component in ['measuring', 'platform', 'computer']:
                for ext in ['.png', '.jpg', '.jpeg', '.bmp']:
                    old_filename = ""
                    new_filename = ""
                    if component == 'measuring':
                        old_filename = f"{clean_filename_part(old_measuring_manufacturer)}_{clean_filename_part(old_measuring_block)}_{clean_filename_part(old_measuring_serial_number)}{ext}"
                        new_filename = f"{cleaned_data['measuring_manufacturer']}_{cleaned_data['measuring_block']}_{cleaned_data['measuring_serial_number']}{ext}"
                        if all(clean_filename_part(x) == "None" for x in [old_measuring_manufacturer, old_measuring_block, old_measuring_serial_number]):
                            old_filename = f"measuring_ID_{item_id}{ext}"
                        if all(cleaned_data[k] == "None" for k in ['measuring_manufacturer', 'measuring_block', 'measuring_serial_number']):
                            new_filename = f"measuring_ID_{item_id}{ext}"
                    elif component == 'platform':
                        old_filename = f"{clean_filename_part(old_platform_manufacturer)}_{clean_filename_part(old_platform)}_{clean_filename_part(old_platform_serial_number)}{ext}"
                        new_filename = f"{cleaned_data['platform_manufacturer']}_{cleaned_data['platform']}_{cleaned_data['platform_serial_number']}{ext}"
                        if all(clean_filename_part(x) == "None" for x in [old_platform_manufacturer, old_platform, old_platform_serial_number]):
                            old_filename = f"platform_ID_{item_id}{ext}"
                        if all(cleaned_data[k] == "None" for k in ['platform_manufacturer', 'platform', 'platform_serial_number']):
                            new_filename = f"platform_ID_{item_id}{ext}"
                    elif component == 'computer':
                        old_filename = f"{clean_filename_part(old_computer_manufacturer)}_{clean_filename_part(old_computer)}_{clean_filename_part(old_computer_serial_number)}{ext}"
                        new_filename = f"{cleaned_data['computer_manufacturer']}_{cleaned_data['computer']}_{cleaned_data['computer_serial_number']}{ext}"
                        if all(clean_filename_part(x) == "None" for x in [old_computer_manufacturer, old_computer, old_computer_serial_number]):
                            old_filename = f"computer_ID_{item_id}{ext}"
                        if all(cleaned_data[k] == "None" for k in ['computer_manufacturer', 'computer', 'computer_serial_number']):
                            new_filename = f"computer_ID_{item_id}{ext}"
                    old_file_path = os.path.join(dir_path, old_filename)
                    if os.path.exists(old_file_path):
                        new_file_path = os.path.join(dir_path, new_filename)
                        os.rename(old_file_path, new_file_path)
                        if component == 'measuring':
                            update_scales_photo_display(window, item_id, window.measuring_photo_label, window.measuring_add_photo_button, window.measuring_change_photo_button, dir_path, cleaned_data)
                        elif component == 'platform':
                            update_scales_photo_display(window, item_id, window.platform_photo_label, window.platform_add_photo_button, window.platform_change_photo_button, dir_path, cleaned_data)
                        elif component == 'computer':
                            update_scales_photo_display(window, item_id, window.computer_photo_label, window.computer_add_photo_button, window.computer_change_photo_button, dir_path, cleaned_data)
    except Exception as e:
        QMessageBox.critical(window, "Ошибка", f"Не удалось переименовать фото: {str(e)}")