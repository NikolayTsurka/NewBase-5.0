import sqlite3
from datetime import datetime

def initialize_database(conn):
    with conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS repairs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_name TEXT NOT NULL,
                manufacturer TEXT,
                serial_number TEXT,
                release_year TEXT NOT NULL,
                apex TEXT,
                location_id INTEGER,
                FOREIGN KEY (location_id) REFERENCES locations(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vacuum_pumps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manufacturer TEXT NOT NULL,
                model TEXT,
                serial_number TEXT,
                release_year TEXT NOT NULL,
                equipment TEXT,
                apex TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                measuring_block TEXT NOT NULL,
                measuring_manufacturer TEXT,
                measuring_serial_number TEXT,
                measuring_release_year TEXT NOT NULL,
                measuring_apex TEXT,
                platform TEXT NOT NULL,
                platform_manufacturer TEXT,
                platform_serial_number TEXT,
                platform_release_year TEXT NOT NULL,
                platform_apex TEXT,
                computer TEXT NOT NULL,
                computer_manufacturer TEXT,
                computer_serial_number TEXT,
                computer_release_year TEXT NOT NULL,
                computer_apex TEXT,
                location_id INTEGER,
                FOREIGN KEY (location_id) REFERENCES locations(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS warehouse (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                apex TEXT NOT NULL,
                part_number TEXT,
                name TEXT NOT NULL,
                description TEXT,
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                required_stock REAL NOT NULL,
                supplier TEXT,
                manufacturer TEXT,
                equipment TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS maintenance_periods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                period INTEGER NOT NULL CHECK (period > 0),
                unit TEXT NOT NULL CHECK (unit IN ('Час', 'День', 'Месяц', 'Год'))
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vacuum_maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vacuum_pump_id INTEGER NOT NULL,
                maintenance_period_id INTEGER,
                is_one_time BOOLEAN NOT NULL DEFAULT 0,
                planned_date TEXT NOT NULL,
                materials TEXT,
                type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                comments TEXT,
                repair_number INTEGER,
                FOREIGN KEY (vacuum_pump_id) REFERENCES vacuum_pumps(id),
                FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vacuum_maintenance_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                maintenance_id INTEGER NOT NULL,
                warehouse_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (maintenance_id) REFERENCES vacuum_maintenance(id),
                FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS equipment_maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repair_id INTEGER NOT NULL,
                maintenance_period_id INTEGER,
                is_one_time BOOLEAN NOT NULL DEFAULT 0,
                planned_date TEXT NOT NULL,
                materials TEXT,
                type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                comments TEXT,
                repair_number INTEGER,
                FOREIGN KEY (repair_id) REFERENCES repairs(id),
                FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS equipment_maintenance_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                maintenance_id INTEGER NOT NULL,
                warehouse_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (maintenance_id) REFERENCES equipment_maintenance(id),
                FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS maintenance_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vacuum_pump_id INTEGER,
                repair_id INTEGER,
                equipment TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                close_date TEXT NOT NULL,
                employee_id INTEGER,
                materials TEXT,
                comments TEXT,
                repair_number INTEGER,
                number INTEGER,
                FOREIGN KEY (vacuum_pump_id) REFERENCES vacuum_pumps(id),
                FOREIGN KEY (repair_id) REFERENCES repairs(id),
                FOREIGN KEY (employee_id) REFERENCES employees(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS maintenance_history_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                history_id INTEGER NOT NULL,
                warehouse_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                price REAL,
                FOREIGN KEY (history_id) REFERENCES maintenance_history(id),
                FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scales_maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scale_id INTEGER NOT NULL,
                maintenance_period_id INTEGER,
                is_one_time BOOLEAN NOT NULL DEFAULT 0,
                planned_date TEXT NOT NULL,
                materials TEXT,
                type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                repair_number INTEGER,
                component_type TEXT NOT NULL CHECK (component_type IN ('measuring_block', 'platform', 'computer')),
                FOREIGN KEY (scale_id) REFERENCES scales(id),
                FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scales_maintenance_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                maintenance_id INTEGER NOT NULL,
                warehouse_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                FOREIGN KEY (maintenance_id) REFERENCES scales_maintenance(id),
                FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
            )
        ''')
        cursor.execute("PRAGMA table_info(operating_hours)")
        if not cursor.fetchall():
            cursor.execute('''
                CREATE TABLE operating_hours (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    equipment_name TEXT NOT NULL,
                    serial_number TEXT NOT NULL,
                    hours REAL,
                    date_added TEXT,
                    FOREIGN KEY (equipment_name, serial_number) REFERENCES repairs(equipment_name, serial_number)
                )
            ''')
        conn.commit()

def migrate_database(conn):
    with conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='maintenance_history'")
        table_exists = cursor.fetchone()

        if table_exists:
            cursor.execute("PRAGMA table_info(maintenance_history)")
            columns = [info[1] for info in cursor.fetchall()]

            if 'scale_id' not in columns:
                cursor.execute('ALTER TABLE maintenance_history ADD COLUMN scale_id INTEGER')
                cursor.execute('UPDATE maintenance_history SET scale_id = NULL')
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_maintenance_history_scale_id ON maintenance_history(scale_id)
                ''')
                print("Added scale_id column to maintenance_history")

            if 'equipment' not in columns:
                cursor.execute('ALTER TABLE maintenance_history ADD COLUMN equipment TEXT NOT NULL DEFAULT ""')
                cursor.execute('''UPDATE maintenance_history SET equipment = (
                    SELECT COALESCE(vp.equipment, vp.model, '') || ' (' || COALESCE(vp.serial_number, '') || ') ' || 
                           COALESCE(vp.manufacturer, '') || ' ' || COALESCE(vp.model, '') || ' (' || COALESCE(vp.serial_number, '') || ')'
                    FROM vacuum_pumps vp
                    WHERE vp.id = maintenance_history.vacuum_pump_id
                ) WHERE vacuum_pump_id IN (SELECT id FROM vacuum_pumps)''')
                cursor.execute('UPDATE maintenance_history SET equipment = "Unknown" WHERE equipment = "" OR equipment IS NULL')

            if 'repair_id' not in columns:
                cursor.execute('ALTER TABLE maintenance_history ADD COLUMN repair_id INTEGER')
                cursor.execute('UPDATE maintenance_history SET repair_id = NULL')

            if 'repair_number' not in columns:
                cursor.execute('ALTER TABLE maintenance_history ADD COLUMN repair_number INTEGER')
                cursor.execute('UPDATE maintenance_history SET repair_number = NULL')

            if 'number' not in columns:
                cursor.execute('ALTER TABLE maintenance_history ADD COLUMN number INTEGER')
                cursor.execute('UPDATE maintenance_history SET number = NULL')

            cursor.execute("SELECT DISTINCT type FROM maintenance_history")
            existing_types = [row[0] for row in cursor.fetchall()]
            if any(t not in ['Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования'] for t in existing_types):
                cursor.execute('''UPDATE maintenance_history SET type = CASE
                    WHEN type IN ('Ремонт (Вакуумный насос)', 'Ремонт (Оборудование)') THEN 'Ремонт'
                    WHEN type IN ('Запланированный Ремонт (Вакуумный насос)', 'Запланированный Ремонт (Оборудование)') THEN 'Запланированный Ремонт'
                    WHEN type IN ('Обслуживание (Вакуумный насос)', 'Обслуживание (Оборудование)') THEN 'Обслуживание'
                    WHEN type IN ('Периодичность по счетчику оборудования (Оборудование)', 'Обслуживание по счетчику') THEN 'Периодичность по счетчику оборудования'
                    ELSE type END''')

        else:
            cursor.execute('''CREATE TABLE maintenance_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vacuum_pump_id INTEGER,
                repair_id INTEGER,
                equipment TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                close_date TEXT NOT NULL,
                employee_id INTEGER,
                materials TEXT,
                comments TEXT,
                repair_number INTEGER,
                number INTEGER,
                FOREIGN KEY (vacuum_pump_id) REFERENCES vacuum_pumps(id),
                FOREIGN KEY (repair_id) REFERENCES repairs(id),
                FOREIGN KEY (employee_id) REFERENCES employees(id)
            )''')

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='maintenance_history_materials'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(maintenance_history_materials)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'price' not in columns:
                cursor.execute('ALTER TABLE maintenance_history_materials ADD COLUMN price REAL')
                print("Added price column to maintenance_history_materials")
        else:
            cursor.execute('''CREATE TABLE maintenance_history_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                history_id INTEGER NOT NULL,
                warehouse_id INTEGER NOT NULL,
                quantity REAL NOT NULL,
                price REAL,
                FOREIGN KEY (history_id) REFERENCES maintenance_history(id),
                FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
            )''')

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='vacuum_maintenance'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(vacuum_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'repair_number' not in columns:
                cursor.execute('ALTER TABLE vacuum_maintenance ADD COLUMN repair_number INTEGER')
                cursor.execute('UPDATE vacuum_maintenance SET repair_number = id WHERE repair_number IS NULL')
            cursor.execute('SELECT COUNT(*) FROM vacuum_maintenance WHERE repair_number IS NULL')
            if cursor.fetchone()[0] > 0:
                cursor.execute('UPDATE vacuum_maintenance SET repair_number = 0 WHERE repair_number IS NULL')
            cursor.execute("SELECT DISTINCT type FROM vacuum_maintenance")
            existing_types = [row[0] for row in cursor.fetchall()]
            if 'Обслуживание по счетчику' in existing_types:
                cursor.execute("UPDATE vacuum_maintenance SET type = 'Периодичность по счетчику оборудования' WHERE type = 'Обслуживание по счетчику'")
        else:
            cursor.execute('''CREATE TABLE vacuum_maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vacuum_pump_id INTEGER NOT NULL,
                maintenance_period_id INTEGER,
                is_one_time BOOLEAN NOT NULL DEFAULT 0,
                planned_date TEXT NOT NULL,
                materials TEXT,
                type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                comments TEXT,
                repair_number INTEGER,
                FOREIGN KEY (vacuum_pump_id) REFERENCES vacuum_pumps(id),
                FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
            )''')

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='equipment_maintenance'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(equipment_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'comments' not in columns:
                cursor.execute('ALTER TABLE equipment_maintenance ADD COLUMN comments TEXT')
            if 'repair_number' not in columns:
                cursor.execute('ALTER TABLE equipment_maintenance ADD COLUMN repair_number INTEGER')
                cursor.execute('UPDATE equipment_maintenance SET repair_number = NULL')
            cursor.execute("SELECT DISTINCT type FROM equipment_maintenance")
            existing_types = [row[0] for row in cursor.fetchall()]
            if 'Обслуживание по счетчику' in existing_types:
                cursor.execute("UPDATE equipment_maintenance SET type = 'Периодичность по счетчику оборудования' WHERE type = 'Обслуживание по счетчику'")
        else:
            cursor.execute('''CREATE TABLE equipment_maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repair_id INTEGER NOT NULL,
                maintenance_period_id INTEGER,
                is_one_time BOOLEAN NOT NULL DEFAULT 0,
                planned_date TEXT NOT NULL,
                materials TEXT,
                type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                comments TEXT,
                repair_number INTEGER,
                FOREIGN KEY (repair_id) REFERENCES repairs(id),
                FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
            )''')

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='scales'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(scales)")
            columns = [info[1] for info in cursor.fetchall()]
            required_columns = [
                'measuring_block', 'measuring_manufacturer', 'measuring_serial_number', 'measuring_release_year', 'measuring_apex',
                'platform', 'platform_manufacturer', 'platform_serial_number', 'platform_release_year', 'platform_apex',
                'computer', 'computer_manufacturer', 'computer_serial_number', 'computer_release_year', 'computer_apex', 'location_id'
            ]
            if set(columns) != set(['id'] + required_columns):
                cursor.execute('DROP TABLE scales')
                cursor.execute('''
                    CREATE TABLE scales (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        measuring_block TEXT NOT NULL,
                        measuring_manufacturer TEXT,
                        measuring_serial_number TEXT,
                        measuring_release_year TEXT NOT NULL,
                        measuring_apex TEXT,
                        platform TEXT NOT NULL,
                        platform_manufacturer TEXT,
                        platform_serial_number TEXT,
                        platform_release_year TEXT NOT NULL,
                        platform_apex TEXT,
                        computer TEXT NOT NULL,
                        computer_manufacturer TEXT,
                        computer_serial_number TEXT,
                        computer_release_year TEXT NOT NULL,
                        computer_apex TEXT,
                        location_id INTEGER,
                        FOREIGN KEY (location_id) REFERENCES locations(id)
                    )
                ''')
                print("Recreated scales table with new structure including computer_release_year")
        else:
            cursor.execute('''
                CREATE TABLE scales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    measuring_block TEXT NOT NULL,
                    measuring_manufacturer TEXT,
                    measuring_serial_number TEXT,
                    measuring_release_year TEXT NOT NULL,
                    measuring_apex TEXT,
                    platform TEXT NOT NULL,
                    platform_manufacturer TEXT,
                    platform_serial_number TEXT,
                    platform_release_year TEXT NOT NULL,
                    platform_apex TEXT,
                    computer TEXT NOT NULL,
                    computer_manufacturer TEXT,
                    computer_serial_number TEXT,
                    computer_release_year TEXT NOT NULL,
                    computer_apex TEXT,
                    location_id INTEGER,
                    FOREIGN KEY (location_id) REFERENCES locations(id)
                )
            ''')
            print("Created scales table")

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='scales_maintenance'")
        if cursor.fetchone():
            cursor.execute("PRAGMA table_info(scales_maintenance)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'component_type' not in columns:
                cursor.execute('ALTER TABLE scales_maintenance ADD COLUMN component_type TEXT NOT NULL DEFAULT "measuring_block"')
                cursor.execute('UPDATE scales_maintenance SET component_type = "measuring_block" WHERE component_type IS NULL')
                print("Added component_type column to scales_maintenance")
        else:
            cursor.execute('''
                CREATE TABLE scales_maintenance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scale_id INTEGER NOT NULL,
                    maintenance_period_id INTEGER,
                    is_one_time BOOLEAN NOT NULL DEFAULT 0,
                    planned_date TEXT NOT NULL,
                    materials TEXT,
                    type TEXT NOT NULL DEFAULT 'Обслуживание' CHECK (type IN ('Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования')),
                    repair_number INTEGER,
                    component_type TEXT NOT NULL CHECK (component_type IN ('measuring_block', 'platform', 'computer')),
                    FOREIGN KEY (scale_id) REFERENCES scales(id),
                    FOREIGN KEY (maintenance_period_id) REFERENCES maintenance_periods(id)
                )
            ''')
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='scales_maintenance_materials'")
        if not cursor.fetchone():
            cursor.execute('''
                CREATE TABLE scales_maintenance_materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    maintenance_id INTEGER NOT NULL,
                    warehouse_id INTEGER NOT NULL,
                    quantity REAL NOT NULL,
                    FOREIGN KEY (maintenance_id) REFERENCES scales_maintenance(id),
                    FOREIGN KEY (warehouse_id) REFERENCES warehouse(id)
                )
            ''')
        conn.commit()

def copy_maintenance_materials_to_history(conn, maintenance_id, history_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT warehouse_id, quantity
                FROM vacuum_maintenance_materials
                WHERE maintenance_id = ?
            ''', (maintenance_id,))
            materials = cursor.fetchall()
            for warehouse_id, quantity in materials:
                cursor.execute('''
                    INSERT INTO maintenance_history_materials (history_id, warehouse_id, quantity)
                    VALUES (?, ?, ?)
                ''', (history_id, warehouse_id, quantity))
            conn.commit()
    except sqlite3.Error:
        raise ValueError("Ошибка копирования материалов")

def copy_equipment_maintenance_materials_to_history(conn, maintenance_id, history_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT warehouse_id, quantity
                FROM equipment_maintenance_materials
                WHERE maintenance_id = ?
            ''', (maintenance_id,))
            materials = cursor.fetchall()
            for warehouse_id, quantity in materials:
                cursor.execute('''
                    INSERT INTO maintenance_history_materials (history_id, warehouse_id, quantity)
                    VALUES (?, ?, ?)
                ''', (history_id, warehouse_id, quantity))
            conn.commit()
    except sqlite3.Error:
        raise ValueError("Ошибка копирования материалов")

def update_maintenance_material(conn, material_id, quantity):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE maintenance_history_materials
                SET quantity = ?
                WHERE id = ?
            ''', (quantity, material_id))
            if cursor.rowcount == 0:
                raise ValueError("Материал не найден!")
            conn.commit()
    except sqlite3.Error:
        raise ValueError("Ошибка обновления материала")

def delete_maintenance_history_materials(conn, history_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM maintenance_history_materials WHERE history_id = ?', (history_id,))
            conn.commit()
    except sqlite3.Error:
        raise ValueError("Ошибка удаления материалов")

def add_repair(conn, equipment_name, manufacturer, serial_number, release_year, apex, location_id):
    try:
        with conn:
            cursor = conn.cursor()
            if apex:
                cursor.execute("SELECT id FROM repairs WHERE apex = ?", (apex,))
                if cursor.fetchone():
                    raise ValueError(f"APEX {apex} уже существует!")
            cursor.execute('''
                INSERT INTO repairs (equipment_name, manufacturer, serial_number, release_year, apex, location_id)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (equipment_name, manufacturer, serial_number, release_year, apex, location_id))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в repairs")

def update_repair(conn, item_id, equipment_name, manufacturer, serial_number, release_year, apex, location_id):
    try:
        with conn:
            cursor = conn.cursor()
            if apex:
                cursor.execute("SELECT id FROM repairs WHERE apex = ? AND id != ?", (apex, item_id))
                if cursor.fetchone():
                    raise ValueError(f"APEX {apex} уже существует в другой записи!")
            cursor.execute('''
                UPDATE repairs
                SET equipment_name = ?, manufacturer = ?, serial_number = ?, release_year = ?, apex = ?, location_id = ?
                WHERE id = ?
            ''', (equipment_name, manufacturer, serial_number, release_year, apex, location_id, item_id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в repairs")

def delete_repair(conn, item_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM repairs WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def add_scale(conn, measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
              platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
              computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id):
    try:
        with conn:
            cursor = conn.cursor()
            if measuring_apex:
                cursor.execute("SELECT id FROM scales WHERE measuring_apex = ?", (measuring_apex,))
                if cursor.fetchone():
                    raise ValueError(f"Measuring APEX {measuring_apex} уже существует!")
            if platform_apex:
                cursor.execute("SELECT id FROM scales WHERE platform_apex = ?", (platform_apex,))
                if cursor.fetchone():
                    raise ValueError(f"Platform APEX {platform_apex} уже существует!")
            if computer_apex:
                cursor.execute("SELECT id FROM scales WHERE computer_apex = ?", (computer_apex,))
                if cursor.fetchone():
                    raise ValueError(f"Computer APEX {computer_apex} уже существует!")
            cursor.execute('''
                INSERT INTO scales (measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                                   platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                                   computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                  platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                  computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в scales")

def update_scale(conn, item_id, measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id):
    try:
        with conn:
            cursor = conn.cursor()
            if measuring_apex:
                cursor.execute("SELECT id FROM scales WHERE measuring_apex = ? AND id != ?", (measuring_apex, item_id))
                if cursor.fetchone():
                    raise ValueError(f"Measuring APEX {measuring_apex} уже существует в другой записи!")
            if platform_apex:
                cursor.execute("SELECT id FROM scales WHERE platform_apex = ? AND id != ?", (platform_apex, item_id))
                if cursor.fetchone():
                    raise ValueError(f"Platform APEX {platform_apex} уже существует в другой записи!")
            if computer_apex:
                cursor.execute("SELECT id FROM scales WHERE computer_apex = ? AND id != ?", (computer_apex, item_id))
                if cursor.fetchone():
                    raise ValueError(f"Computer APEX {computer_apex} уже существует в другой записи!")
            cursor.execute('''
                UPDATE scales
                SET measuring_block = ?, measuring_manufacturer = ?, measuring_serial_number = ?, measuring_release_year = ?, measuring_apex = ?,
                    platform = ?, platform_manufacturer = ?, platform_serial_number = ?, platform_release_year = ?, platform_apex = ?,
                    computer = ?, computer_manufacturer = ?, computer_serial_number = ?, computer_release_year = ?, computer_apex = ?, location_id = ?
                WHERE id = ?
            ''', (measuring_block, measuring_manufacturer, measuring_serial_number, measuring_release_year, measuring_apex,
                  platform, platform_manufacturer, platform_serial_number, platform_release_year, platform_apex,
                  computer, computer_manufacturer, computer_serial_number, computer_release_year, computer_apex, location_id, item_id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в scales")

def delete_scale(conn, item_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM scales WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def add_vacuum_pump(conn, manufacturer, model, serial_number, release_year, equipment, apex=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO vacuum_pumps (manufacturer, model, serial_number, release_year, equipment, apex)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (manufacturer, model, serial_number, release_year, equipment, apex))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в vacuum_pumps")

def update_vacuum_pump(conn, item_id, manufacturer, model, serial_number, release_year, equipment, apex=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE vacuum_pumps
                SET manufacturer = ?, model = ?, serial_number = ?, release_year = ?, equipment = ?, apex = ?
                WHERE id = ?
            ''', (manufacturer, model, serial_number, release_year, equipment, apex, item_id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в vacuum_pumps")

def delete_vacuum_pump(conn, item_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM vacuum_pumps WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def add_location(conn, name):
    if not name:
        raise ValueError("Название местоположения не может быть пустым!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO locations (name) VALUES (?)", (name,))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Местоположение уже существует")

def edit_location(conn, location_id, name):
    if not name:
        raise ValueError("Название местоположения не может быть пустым!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE locations SET name = ? WHERE id = ?", (name, location_id))
            if cursor.rowcount == 0:
                raise ValueError("Местоположение не найдено!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Местоположение уже существует")

def delete_location(conn, location_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM repairs WHERE location_id = ?", (location_id,))
        if cursor.fetchone():
            raise ValueError("Нельзя удалить местоположение, так как оно используется в записях оборудования!")
        cursor.execute("SELECT id FROM scales WHERE location_id = ?", (location_id,))
        if cursor.fetchone():
            raise ValueError("Нельзя удалить местоположение, так как оно используется в записях весов!")
        cursor.execute("DELETE FROM locations WHERE id = ?", (location_id,))
        if cursor.rowcount == 0:
            raise ValueError("Местоположение не найдено!")
        conn.commit()

def add_employee(conn, name):
    if not name:
        raise ValueError("Имя сотрудника не может быть пустым!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO employees (name) VALUES (?)", (name,))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Сотрудник уже существует")

def edit_employee(conn, employee_id, name):
    if not name:
        raise ValueError("Имя сотрудника не может быть пустым!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE employees SET name = ? WHERE id = ?", (name, employee_id))
            if cursor.rowcount == 0:
                raise ValueError("Сотрудник не найден!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Сотрудник уже существует")

def delete_employee(conn, employee_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
        if cursor.rowcount == 0:
            raise ValueError("Сотрудник не найден!")
        conn.commit()

def add_maintenance_period(conn, period, unit):
    if not period or period <= 0:
        raise ValueError("Период обслуживания должен быть положительным числом!")
    if unit not in ["Час", "День", "Месяц", "Год"]:
        raise ValueError("Единица времени должна быть: Час, День, Месяц или Год!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO maintenance_periods (period, unit) VALUES (?, ?)", (period, unit))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления периода обслуживания")

def edit_maintenance_period(conn, period_id, period, unit):
    if not period or period <= 0:
        raise ValueError("Период обслуживания должен быть положительным числом!")
    if unit not in ["Час", "День", "Месяц", "Год"]:
        raise ValueError("Единица времени должна быть: Час, День, Месяц или Год!")
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE maintenance_periods SET period = ?, unit = ? WHERE id = ?", (period, unit, period_id))
            if cursor.rowcount == 0:
                raise ValueError("Период обслуживания не найден!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления периода обслуживания")

def delete_maintenance_period(conn, period_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM maintenance_periods WHERE id = ?", (period_id,))
        if cursor.rowcount == 0:
            raise ValueError("Период обслуживания не найден!")
        conn.commit()

def add_vacuum_maintenance(conn, vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type='Обслуживание', repair_number=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO vacuum_maintenance (vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number))
            conn.commit()
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в vacuum_maintenance")

def update_vacuum_maintenance(conn, id, vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, comments, repair_number=None):
    try:
        with conn:
            cursor = conn.cursor()
            valid_types = ['Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования']
            if type not in valid_types:
                raise ValueError(f"Недопустимое значение type: {type}. Должно быть одно из {valid_types}")
            cursor.execute('''
                UPDATE vacuum_maintenance
                SET vacuum_pump_id = ?, maintenance_period_id = ?, is_one_time = ?, planned_date = ?, materials = ?, type = ?, comments = ?, repair_number = ?
                WHERE id = ?
            ''', (vacuum_pump_id, maintenance_period_id, is_one_time, planned_date, materials, type, comments, repair_number, id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в vacuum_maintenance")

def delete_vacuum_maintenance(conn, id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM vacuum_maintenance WHERE id = ?", (id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def get_vacuum_maintenance(conn):
    with conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT vm.id, vp.manufacturer, vp.model, vp.serial_number, vp.equipment, mp.period, mp.unit, vm.is_one_time, vm.planned_date, vm.materials, vm.type, vm.repair_number
            FROM vacuum_maintenance vm
            JOIN vacuum_pumps vp ON vm.vacuum_pump_id = vp.id
            LEFT JOIN maintenance_periods mp ON vm.maintenance_period_id = mp.id
        ''')
        return cursor.fetchall()

def add_equipment_maintenance(conn, repair_id, maintenance_period_id, is_one_time, planned_date, materials, type='Обслуживание', repair_number=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO equipment_maintenance (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в equipment_maintenance")

def update_equipment_maintenance(conn, id, repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number):
    try:
        with conn:
            cursor = conn.cursor()
            valid_types = ['Ремонт', 'Запланированный Ремонт', 'Обслуживание', 'Периодичность по счетчику оборудования']
            if type not in valid_types:
                raise ValueError(f"Недопустимое значение type: {type}. Должно быть одно из {valid_types}")
            cursor.execute('''
                UPDATE equipment_maintenance
                SET repair_id = ?, maintenance_period_id = ?, is_one_time = ?, planned_date = ?, materials = ?, type = ?, repair_number = ?
                WHERE id = ?
            ''', (repair_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, id))
            if cursor.rowcount == 0:
                raise ValueError(f"Запись с id={id} не найдена или не обновлена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка целостности при обновлении записи в equipment_maintenance")
    except sqlite3.Error:
        raise

def delete_equipment_maintenance(conn, id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM equipment_maintenance WHERE id = ?", (id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def get_equipment_maintenance(conn):
    with conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT em.id, r.equipment_name, mp.period, mp.unit, em.is_one_time, em.planned_date, em.materials, em.type, em.repair_number
            FROM equipment_maintenance em
            JOIN repairs r ON em.repair_id = r.id
            LEFT JOIN maintenance_periods mp ON em.maintenance_period_id = mp.id
        ''')
        return cursor.fetchall()

def add_vacuum_maintenance_material(conn, maintenance_id, warehouse_id, quantity):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO vacuum_maintenance_materials (maintenance_id, warehouse_id, quantity)
                VALUES (?, ?, ?)
            ''', (maintenance_id, warehouse_id, quantity))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления материала")

def get_vacuum_maintenance_materials(conn, maintenance_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT vmm.id, w.apex, w.name, w.part_number, w.quantity, w.unit, vmm.quantity, w.description
            FROM vacuum_maintenance_materials vmm
            JOIN warehouse w ON vmm.warehouse_id = w.id
            WHERE vmm.maintenance_id = ?
        ''', (maintenance_id,))
        return cursor.fetchall()

def delete_vacuum_maintenance_material(conn, material_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM vacuum_maintenance_materials WHERE id = ?", (material_id,))
        if cursor.rowcount == 0:
            raise ValueError("Материал не найден!")
        conn.commit()

def add_equipment_maintenance_material(conn, maintenance_id, warehouse_id, quantity):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO equipment_maintenance_materials (maintenance_id, warehouse_id, quantity)
                VALUES (?, ?, ?)
            ''', (maintenance_id, warehouse_id, quantity))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления материала")

def get_equipment_maintenance_materials(conn, maintenance_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT emm.id, w.apex, w.name, w.part_number, w.quantity, w.unit, emm.quantity, w.description
            FROM equipment_maintenance_materials emm
            JOIN warehouse w ON emm.warehouse_id = w.id
            WHERE emm.maintenance_id = ?
        ''', (maintenance_id,))
        return cursor.fetchall()

def delete_equipment_maintenance_material(conn, material_id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM equipment_maintenance_materials WHERE id = ?", (material_id,))
        if cursor.rowcount == 0:
            raise ValueError("Материал не найден!")
        conn.commit()

def add_maintenance_history(conn, vacuum_pump_id, repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO maintenance_history (vacuum_pump_id, repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (vacuum_pump_id, repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number))
            conn.commit()
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в maintenance_history")

def update_maintenance_history(conn, id, vacuum_pump_id, repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number=None, number=None):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE maintenance_history
                SET vacuum_pump_id = ?, repair_id = ?, equipment = ?, type = ?, close_date = ?, employee_id = ?, materials = ?, comments = ?, repair_number = ?, number = ?
                WHERE id = ?
            ''', (vacuum_pump_id, repair_id, equipment, type, close_date, employee_id, materials, comments, repair_number, number, id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в maintenance_history")

def delete_maintenance_history(conn, id):
    with conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM maintenance_history WHERE id = ?", (id,))
        if cursor.rowcount == 0:
            raise ValueError("Запись не найдена!")
        conn.commit()

def get_maintenance_history(conn):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT mh.id, mh.equipment, mh.type, mh.close_date, e.name, mh.materials, mh.comments, mh.repair_number, mh.number
                FROM maintenance_history mh
                LEFT JOIN employees e ON mh.employee_id = e.id
            ''')
            rows = cursor.fetchall()
            print(f"get_maintenance_history returned {len(rows)} rows")
            return rows
    except sqlite3.Error as e:
        print(f"Error in get_maintenance_history: {str(e)}")
        return []

def get_material_prices(conn, history_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(maintenance_history_materials)")
            columns = [info[1] for info in cursor.fetchall()]
            price_column_exists = 'price' in columns
            query = '''
                SELECT w.apex, w.name, mhm.quantity, w.unit, w.part_number, w.description, mhm.price
                FROM maintenance_history_materials mhm
                JOIN warehouse w ON mhm.warehouse_id = w.id
                WHERE mhm.history_id = ?
            ''' if price_column_exists else '''
                SELECT w.apex, w.name, mhm.quantity, w.unit, w.part_number, w.description, NULL
                FROM maintenance_history_materials mhm
                JOIN warehouse w ON mhm.warehouse_id = w.id
                WHERE mhm.history_id = ?
            '''
            cursor.execute(query, (history_id,))
            materials = cursor.fetchall()
            print(f"get_material_prices returned {len(materials)} rows for history_id {history_id}")
            return materials
    except sqlite3.Error as e:
        print(f"Error in get_material_prices: {str(e)}")
        return []

def update_material_prices(conn, history_id, prices):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(maintenance_history_materials)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'price' not in columns:
                cursor.execute('ALTER TABLE maintenance_history_materials ADD COLUMN price REAL')
                print("Added price column to maintenance_history_materials in update_material_prices")
            for name, price in prices:
                cursor.execute('''
                    UPDATE maintenance_history_materials
                    SET price = ?
                    WHERE history_id = ? AND warehouse_id = (SELECT id FROM warehouse WHERE name = ?)
                ''', (price, history_id, name))
            conn.commit()
            print(f"Updated prices for history_id {history_id}")
    except sqlite3.Error as e:
        print(f"Error in update_material_prices: {str(e)}")
        raise

def get_equipment_options(conn):
    with conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT equipment_name FROM repairs")
        equipment = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT DISTINCT measuring_block FROM scales")
        scales = [row[0] for row in cursor.fetchall()]
        return list(set(equipment + scales))

def get_or_create_location(conn, name):
    if not name:
        return None
    with conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM locations WHERE name = ?", (name,))
        result = cursor.fetchone()
        if result:
            return result[0]
        else:
            cursor.execute("INSERT INTO locations (name) VALUES (?)", (name,))
            conn.commit()
            cursor.execute("SELECT id FROM locations WHERE name = ?", (name,))
            return cursor.fetchone()[0]

def add_warehouse_item(conn, apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM warehouse WHERE apex = ?", (apex,))
            if cursor.fetchone():
                raise ValueError(f"APEX {apex} уже существует!")
            cursor.execute('''
                INSERT INTO warehouse (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment))
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка добавления записи в warehouse")

def update_warehouse_item(conn, item_id, apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM warehouse WHERE apex = ? AND id != ?", (apex, item_id))
            if cursor.fetchone():
                raise ValueError(f"APEX {apex} уже существует в другой записи!")
            cursor.execute('''
                UPDATE warehouse
                SET apex = ?, part_number = ?, name = ?, description = ?, quantity = ?, unit = ?, required_stock = ?, supplier = ?, manufacturer = ?, equipment = ?
                WHERE id = ?
            ''', (apex, part_number, name, description, quantity, unit, required_stock, supplier, manufacturer, equipment, item_id))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка обновления записи в warehouse")

def delete_warehouse_item(conn, item_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM vacuum_maintenance_materials WHERE warehouse_id = ?", (item_id,))
            if cursor.fetchone():
                raise ValueError("Нельзя удалить запись, так как она используется в записях обслуживания!")
            cursor.execute("DELETE FROM warehouse WHERE id = ?", (item_id,))
            if cursor.rowcount == 0:
                raise ValueError("Запись не найдена!")
            conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ошибка удаления записи в warehouse")

def check_maintenance_materials_availability(conn, maintenance_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT vmm.warehouse_id, vmm.quantity AS required_quantity, w.quantity AS available_quantity
                FROM vacuum_maintenance_materials vmm
                JOIN warehouse w ON vmm.warehouse_id = w.id
                WHERE vmm.maintenance_id = ?
            ''', (maintenance_id,))
            materials = cursor.fetchall()
            if materials:
                for warehouse_id, required_quantity, available_quantity in materials:
                    if available_quantity is None or required_quantity > available_quantity:
                        return False
            cursor.execute('''
                SELECT emm.warehouse_id, emm.quantity AS required_quantity, w.quantity AS available_quantity
                FROM equipment_maintenance_materials emm
                JOIN warehouse w ON emm.warehouse_id = w.id
                WHERE emm.maintenance_id = ?
            ''', (maintenance_id,))
            materials = cursor.fetchall()
            if materials:
                for warehouse_id, required_quantity, available_quantity in materials:
                    if available_quantity is None or required_quantity > available_quantity:
                        return False
            return True
    except sqlite3.Error:
        return False

def get_scales_maintenance(conn):
    cursor = conn.cursor()
    cursor.execute('''
        SELECT sm.id, s.measuring_block, s.measuring_serial_number, s.platform, s.platform_serial_number,
               s.computer, s.computer_serial_number, l.name, mp.period, mp.unit, sm.is_one_time,
               sm.planned_date, sm.materials, sm.type, sm.repair_number, sm.component_type
        FROM scales_maintenance sm
        LEFT JOIN scales s ON sm.scale_id = s.id
        LEFT JOIN locations l ON s.location_id = l.id
        LEFT JOIN maintenance_periods mp ON sm.maintenance_period_id = mp.id
        ORDER BY sm.id
    ''')
    return cursor.fetchall()

def add_scales_maintenance(conn, scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type):
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO scales_maintenance (scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type))
    conn.commit()
    return cursor.lastrowid

def update_scales_maintenance(conn, maintenance_id, scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, notes, repair_number, component_type):
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE scales_maintenance
        SET scale_id = ?, maintenance_period_id = ?, is_one_time = ?, planned_date = ?, materials = ?, type = ?, repair_number = ?, component_type = ?
        WHERE id = ?
    ''', (scale_id, maintenance_period_id, is_one_time, planned_date, materials, type, repair_number, component_type, maintenance_id))
    conn.commit()

def delete_scales_maintenance(conn, maintenance_id):
    cursor = conn.cursor()
    cursor.execute('DELETE FROM scales_maintenance_materials WHERE maintenance_id = ?', (maintenance_id,))
    cursor.execute('DELETE FROM scales_maintenance WHERE id = ?', (maintenance_id,))
    conn.commit()

def add_scales_maintenance_material(conn, maintenance_id, warehouse_id, quantity):
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO scales_maintenance_materials (maintenance_id, warehouse_id, quantity)
        VALUES (?, ?, ?)
    ''', (maintenance_id, warehouse_id, quantity))
    conn.commit()

def get_scales_maintenance_materials(conn, maintenance_id):
    cursor = conn.cursor()
    cursor.execute('''
        SELECT smm.id, w.apex, w.name, w.part_number, w.unit, smm.quantity, w.description
        FROM scales_maintenance_materials smm
        JOIN warehouse w ON smm.warehouse_id = w.id
        WHERE smm.maintenance_id = ?
    ''', (maintenance_id,))
    return cursor.fetchall()

def delete_scales_maintenance_material(conn, material_id):
    cursor = conn.cursor()
    cursor.execute('DELETE FROM scales_maintenance_materials WHERE id = ?', (material_id,))
    conn.commit()

def copy_scales_maintenance_materials_to_history(conn, maintenance_id, history_id):
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT warehouse_id, quantity
                FROM scales_maintenance_materials
                WHERE maintenance_id = ?
            ''', (maintenance_id,))
            materials = cursor.fetchall()
            for warehouse_id, quantity in materials:
                cursor.execute('''
                    INSERT INTO maintenance_history_materials (history_id, warehouse_id, quantity)
                    VALUES (?, ?, ?)
                ''', (history_id, warehouse_id, quantity))
            conn.commit()
    except sqlite3.Error:
        raise ValueError("Ошибка копирования материалов для весов")