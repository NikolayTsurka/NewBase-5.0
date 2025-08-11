import json
import os

def load_settings(settings_path):
    default_settings = {
        "last_warehouse_import_date": None,
        "last_vacuum_pumps_import_date": None,
        "tree_main_columns": {
            "ID": 0,
            "Оборудование": 150,
            "Производитель": 150,
            "Серийный номер": 120,
            "Год выпуска": 100,
            "APEX": 100,
            "Местоположение": 150
        },
        "tree_vacuum_pumps_columns": {
            "ID": 0,
            "Производитель": 150,
            "Модель": 150,
            "Серийный номер": 120,
            "Год выпуска": 100,
            "Оборудование": 150
        },
        "tree_vacuum_repair_columns": {
            "ID": 0,
            "Производитель": 150,
            "Модель": 150,
            "Серийный номер": 120,
            "Год выпуска": 100,
            "Оборудование": 150
        },
        "tree_warehouse_columns": {
            "ID": 0,
            "APEX": 100,
            "Партийный номер": 150,
            "Название": 150,
            "Описание": 150,
            "Количество": 100,
            "Единица измерения": 100,
            "Необходимый остаток": 100,
            "Поставщик": 150,
            "Производитель": 150,
            "Привязка к оборудованию": 150
        },
        "tree_location_columns": {
            "ID": 0,
            "Место положения": 200
        },
        "tree_employee_columns": {
            "ID": 0,
            "Имя сотрудника": 200
        },
        "tree_maintenance_period_columns": {
            "ID": 0,
            "Период обслуживания": 200
        },
        "tree_maintenance_history_columns": {
            "ID": 0,
            "Оборудование": 150,
            "Тип": 150,
            "Дата закрытия": 120,
            "Сотрудники": 150,
            "Материалы": 150,
            "Комментарии": 150
        },
        "equipment_window": {"width": 1200, "height": 768, "x": None, "y": None},
        "vacuum_pumps_window": {"width": 1200, "height": 768, "x": None, "y": None},
        "warehouse_window": {"width": 1200, "height": 768, "x": None, "y": None},
        "maintenance_window": {"width": 600, "height": 400, "x": None, "y": None},
        "settings_window": {"width": 600, "height": 600, "x": None, "y": None},
        "import_window": {"width": 600, "height": 400, "x": None, "y": None},
        "export_window": {"width": 600, "height": 400, "x": None, "y": None},
        "reports_window": {"width": 600, "height": 400, "x": None, "y": None},
        "vacuum_repair_window": {"width": 1200, "height": 768, "x": None, "y": None},
        "vacuum_pyschedule_window": {"width": 1200, "height": 768, "x": None, "y": None},
        "maintenance_history_window": {"width": 1200, "height": 768, "x": None, "y": None}
    }
    try:
        if os.path.exists(settings_path):
            with open(settings_path, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                for key, value in default_settings.items():
                    if key not in settings:
                        settings[key] = value
                return settings
        else:
            return default_settings
    except Exception:
        return default_settings

def save_settings(window, settings_path, window_name=None, window_settings=None):
    try:
        settings = load_settings(settings_path)
        if window_name and window_settings:
            settings[window_name] = window_settings
        else:
            settings.update({
                "last_warehouse_import_date": settings.get("last_warehouse_import_date", None),
                "last_vacuum_pumps_import_date": settings.get("last_vacuum_pumps_import_date", None),
                "tree_main_columns": {
                    "ID": 0,
                    "Оборудование": window.equipment_window.main_table.columnWidth(1) if hasattr(window, 'equipment_window') and window.equipment_window else 150,
                    "Производитель": window.equipment_window.main_table.columnWidth(2) if hasattr(window, 'equipment_window') and window.equipment_window else 150,
                    "Серийный номер": window.equipment_window.main_table.columnWidth(3) if hasattr(window, 'equipment_window') and window.equipment_window else 120,
                    "Год выпуска": window.equipment_window.main_table.columnWidth(4) if hasattr(window, 'equipment_window') and window.equipment_window else 100,
                    "APEX": window.equipment_window.main_table.columnWidth(5) if hasattr(window, 'equipment_window') and window.equipment_window else 100,
                    "Местоположение": window.equipment_window.main_table.columnWidth(6) if hasattr(window, 'equipment_window') and window.equipment_window else 150
                },
                "tree_vacuum_pumps_columns": {
                    "ID": 0,
                    "Производитель": window.vacuum_pumps_window.vacuum_pumps_table.columnWidth(1) if hasattr(window, 'vacuum_pumps_window') and window.vacuum_pumps_window else 150,
                    "Модель": window.vacuum_pumps_window.vacuum_pumps_table.columnWidth(2) if hasattr(window, 'vacuum_pumps_window') and window.vacuum_pumps_window else 150,
                    "Серийный номер": window.vacuum_pumps_window.vacuum_pumps_table.columnWidth(3) if hasattr(window, 'vacuum_pumps_window') and window.vacuum_pumps_window else 120,
                    "Год выпуска": window.vacuum_pumps_window.vacuum_pumps_table.columnWidth(4) if hasattr(window, 'vacuum_pumps_window') and window.vacuum_pumps_window else 100,
                    "Оборудование": window.vacuum_pumps_window.vacuum_pumps_table.columnWidth(5) if hasattr(window, 'vacuum_pumps_window') and window.vacuum_pumps_window else 150
                },
                "tree_warehouse_columns": {
                    "ID": 0,
                    "APEX": window.warehouse_window.warehouse_table.columnWidth(1) if hasattr(window, 'warehouse_window') and window.warehouse_window else 100,
                    "Партийный номер": window.warehouse_window.warehouse_table.columnWidth(2) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150,
                    "Название": window.warehouse_window.warehouse_table.columnWidth(3) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150,
                    "Описание": window.warehouse_window.warehouse_table.columnWidth(4) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150,
                    "Количество": window.warehouse_window.warehouse_table.columnWidth(5) if hasattr(window, 'warehouse_window') and window.warehouse_window else 100,
                    "Единица измерения": window.warehouse_window.warehouse_table.columnWidth(6) if hasattr(window, 'warehouse_window') and window.warehouse_window else 100,
                    "Необходимый остаток": window.warehouse_window.warehouse_table.columnWidth(7) if hasattr(window, 'warehouse_window') and window.warehouse_window else 100,
                    "Поставщик": window.warehouse_window.warehouse_table.columnWidth(8) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150,
                    "Производитель": window.warehouse_window.warehouse_table.columnWidth(9) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150,
                    "Привязка к оборудованию": window.warehouse_window.warehouse_table.columnWidth(10) if hasattr(window, 'warehouse_window') and window.warehouse_window else 150
                },
                "tree_location_columns": {
                    "ID": 0,
                    "Место положения": window.settings_window.location_table.columnWidth(1) if hasattr(window, 'settings_window') and window.settings_window else 200
                },
                "tree_employee_columns": {
                    "ID": 0,
                    "Имя сотрудника": window.settings_window.employee_table.columnWidth(1) if hasattr(window, 'settings_window') and window.settings_window else 200
                },
                "tree_maintenance_period_columns": {
                    "ID": 0,
                    "Период обслуживания": window.settings_window.maintenance_period_table.columnWidth(1) if hasattr(window, 'settings_window') and window.settings_window else 200
                }
            })
        if os.path.exists(settings_path) and not os.access(settings_path, os.W_OK):
            raise PermissionError(f"Нет прав на запись в файл {settings_path}")
        with open(settings_path, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)
    except Exception:
        raise