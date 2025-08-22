import sqlite3
import asyncio
from contextlib import closing

class Database:
    def __init__(self):
        self.db_lock = asyncio.Lock()
        self.init_main_db()
        self.init_quarantine_db()
    
    def init_main_db(self):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS whitelist (
                        user_id INTEGER PRIMARY KEY,
                        ping TEXT, web_upd TEXT, web_del TEXT,
                        guild_upd TEXT, chan_cr TEXT, chan_del TEXT,
                        chan_upd TEXT, memb_ban TEXT, memb_kk TEXT,
                        add_bot TEXT, add_adm_role TEXT, role_cr TEXT,
                        role_del TEXT, role_upd TEXT
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            print(f"Main DB initialization error: {e}")
    
    def init_quarantine_db(self):
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS quarantine_roles (
                        member_id INTEGER NOT NULL,
                        role_id INTEGER NOT NULL,
                        PRIMARY KEY (member_id, role_id)
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            print(f"Quarantine DB initialization error: {e}")
    
    def get_perm_whitelist(self, member, perm_type):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT {perm_type} FROM whitelist WHERE user_id = ?", (member.id,))
                row = cursor.fetchone()
                if row:
                    return row[0]
                else:
                    cursor.execute('''
                        INSERT INTO whitelist 
                        (user_id, ping, web_upd, web_del, guild_upd, chan_cr, chan_del, 
                         chan_upd, memb_ban, memb_kk, add_bot, add_adm_role, role_cr, role_del, role_upd)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (member.id,) + ('False',)*14)
                    conn.commit()
                    return 'False'
        except sqlite3.Error as e:
            print(f"Database error in get_perm_whitelist: {e}")
            return 'False'
    
    def update_whitelist_permission(self, user_id, perm_type, value):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute(f"UPDATE whitelist SET {perm_type} = ? WHERE user_id = ?", (value, user_id))
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database error in update_whitelist_permission: {e}")
    
    def is_all_permissions_true(self, user_id):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM whitelist WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    return all(value == 'True' for value in row[1:])
                return False
        except sqlite3.Error as e:
            print(f"Database error in is_all_permissions_true: {e}")
            return False
    
    def is_all_permissions_false(self, user_id):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM whitelist WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    return all(value == 'False' for value in row[1:])
                return True
        except sqlite3.Error as e:
            print(f"Database error in is_all_permissions_false: {e}")
            return True
    
    def get_all_permissions(self, user_id):
        try:
            with closing(sqlite3.connect('database/main.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM whitelist WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    return {
                        'ping': ('Упоминание everyone и here, ссылки на сервера', row[1]),
                        'web_upd': ('Обновление/Создание вебхуков', row[2]),
                        'web_del': ('Удаление вебхуков', row[3]),
                        'guild_upd': ('Обновление сервера', row[4]),
                        'chan_cr': ('Создание канала', row[5]),
                        'chan_del': ('Удаление канала', row[6]),
                        'chan_upd': ('Обновление канала', row[7]),
                        'memb_ban': ('Бан участника', row[8]),
                        'memb_kk': ('Кик участника с сервера', row[9]),
                        'add_bot': ('Добавление ботов на сервер', row[10]),
                        'add_adm_role': ('Выдача роли с админ правами', row[11]),
                        'role_cr': ('Создание роли', row[12]),
                        'role_del': ('Удаление роли', row[13]),
                        'role_upd': ('Обновление роли', row[14]),
                    }
                return {}
        except sqlite3.Error as e:
            print(f"Database error in get_all_permissions: {e}")
            return {}