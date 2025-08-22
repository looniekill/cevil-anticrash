import disnake
from disnake.ext import commands
import sqlite3
import asyncio
from contextlib import closing
from settings import data_s
from database import Database

class Role(commands.Cog):
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
        self._task = None
        self.quarantine_cog = None
    
    async def cog_load(self):
        await self.initialize_database()
        self._task = self.bot.loop.create_task(self.update_all_roles_members())
        self.quarantine_cog = self.bot.get_cog("Quarantine")
    
    async def initialize_database(self):
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [table[0] for table in cursor.fetchall() if table[0].startswith("role_")]
                for table in tables:
                    cursor.execute(f"DROP TABLE IF EXISTS {table}")
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database initialization error: {e}")
    
    async def cog_unload(self):
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
    
    async def update_all_roles_members(self):
        await self.bot.wait_until_ready()
        while not self.bot.is_closed:
            try:
                guild = self.bot.get_guild(int(data_s.get('guild_id')))
                if not guild:
                    await asyncio.sleep(60)
                    continue
                roles = [role for role in guild.roles if not role.is_default()]
                for role in roles:
                    members = role.members
                    table_name = f"role_{role.id}"
                    await self.create_table(table_name)
                    await self.save_role_members(table_name, role.id, [member.id for member in members])
                await asyncio.sleep(60)
            except Exception as e:
                print(f"Error in update task: {e}")
                await asyncio.sleep(30)
    
    async def create_table(self, table_name):
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute(f'''
                    CREATE TABLE IF NOT EXISTS {table_name} (
                        role_id INTEGER NOT NULL,
                        member_id INTEGER NOT NULL,
                        PRIMARY KEY (role_id, member_id)
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database error in create_table: {e}")
    
    async def save_role_members(self, table_name, role_id, member_ids):
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute(f"DELETE FROM {table_name} WHERE role_id = ?", (role_id,))
                if member_ids:
                    cursor.executemany(
                        f"INSERT OR IGNORE INTO {table_name} (role_id, member_id) VALUES (?, ?)", 
                        [(role_id, member_id) for member_id in member_ids]
                    )
                conn.commit()
        except sqlite3.Error as e:
            print(f"Database error in save_role_members: {e}")
    
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if before.roles == after.roles:
            return
        guild = self.bot.get_guild(int(data_s.get('guild_id')))
        if not guild or not self.quarantine_cog:
            return
        added_roles = set(after.roles) - set(before.roles)
        if not added_roles:
            return
        async for entry in guild.audit_logs(limit=1, action=disnake.AuditLogAction.member_role_update):
            member = entry.user
            if member.id == data_s.get('bot_id'):
                return
            result = self.db.get_perm_whitelist(member, 'memb_ban')
            if result == 'False':
                for role in added_roles:
                    try:
                        await after.remove_roles(role)
                    except disnake.HTTPException:
                        continue
                await self.quarantine_cog.assign_quarantine(member, "Выдача ролей без прав")
    
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        if role.id == data_s.get('role_ban_id'):
            return
        guild = self.bot.get_guild(int(data_s.get('guild_id')))
        if not guild or not self.quarantine_cog:
            return
        async for entry in guild.audit_logs(limit=1, action=disnake.AuditLogAction.role_delete):
            down = entry.user
            if down.id == data_s.get('bot_id'):
                continue
            result = self.db.get_perm_whitelist(down, 'role_del')
            if result == 'False':
                table_name = f"role_{role.id}"
                await self.create_table(table_name)
                try:
                    with closing(sqlite3.connect('database/rolelist.db')) as conn:
                        cursor = conn.cursor()
                        cursor.execute(f"SELECT member_id FROM {table_name} WHERE role_id = ?", (role.id,))
                        member_ids = [row[0] for row in cursor.fetchall()]
                except sqlite3.Error as e:
                    print(f"Database error in on_guild_role_delete: {e}")
                    member_ids = []
                if member_ids:
                    permissions = role.permissions
                    permissions.administrator = False
                    try:
                        new_role = await role.guild.create_role(
                            name=role.name,
                            color=role.color,
                            permissions=permissions,
                            mentionable=role.mentionable,
                            hoist=role.hoist
                        )
                        await new_role.edit(position=role.position)
                        for member_id in member_ids:
                            member = role.guild.get_member(member_id)
                            if member:
                                try:
                                    await member.add_roles(new_role)
                                except disnake.HTTPException:
                                    continue
                        await self.quarantine_cog.assign_quarantine(down, "Удаление роли")
                    except disnake.HTTPException as e:
                        print(f"Ошибка при создании/редактировании роли: {e}")
    
    @commands.Cog.listener()
    async def on_guild_role_update(self, before, after):
        changes = []
        if before.name != after.name:
            changes.append("Имя роли")
        if before.color != after.color:
            changes.append("Цвет роли")
        if before.permissions != after.permissions:
            changes.append("Разрешения роли")
        if before.mentionable != after.mentionable:
            changes.append("Возможность упоминания роли")
        if before.hoist != after.hoist:
            changes.append("Отображение роли отдельно")
        if before.icon != after.icon:
            changes.append("Иконка роли")
        if changes:
            guild = self.bot.get_guild(int(data_s.get('guild_id')))
            if not guild or not self.quarantine_cog:
                return
            async for entry in guild.audit_logs(limit=1, action=disnake.AuditLogAction.role_update):
                member = entry.user
                if member.id == data_s.get('bot_id'):
                    continue
                result = self.db.get_perm_whitelist(member, 'role_upd')
                if result == 'False':
                    role_data = {}
                    if "Имя роли" in changes:
                        role_data["name"] = before.name
                    if "Цвет роли" in changes:
                        role_data["color"] = before.color
                    if "Разрешения роли" in changes:
                        perms = before.permissions
                        perms.administrator = False
                        role_data["permissions"] = perms
                    if "Возможность упоминания роли" in changes:
                        role_data["mentionable"] = before.mentionable
                    if "Отображение роли отдельно" in changes:
                        role_data["hoist"] = before.hoist
                    if "Иконка роли" in changes:
                        role_data["icon"] = before.icon
                    if role_data:
                        try:
                            await after.edit(**role_data)
                            await self.quarantine_cog.assign_quarantine(member, "Изменение роли")
                        except disnake.HTTPException as e:
                            print(f"Ошибка при редактировании роли: {e}")
    
    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        guild = self.bot.get_guild(int(data_s.get('guild_id')))
        if not guild or not self.quarantine_cog:
            return
        async for entry in guild.audit_logs(limit=1, action=disnake.AuditLogAction.role_create):
            member = entry.user
            if member.id == data_s.get('bot_id'):
                continue
            result = self.db.get_perm_whitelist(member, 'role_cr')
            if result == 'False':
                await self.quarantine_cog.assign_quarantine(member, "Создание роли")
                try:
                    await role.delete()
                except disnake.HTTPException as e:
                    print(f"Ошибка при удалении роли: {e}")
            else:
                if role.permissions.administrator:
                    perms = role.permissions
                    perms.administrator = False
                    try:
                        await role.edit(permissions=perms)
                    except disnake.HTTPException as e:
                        print(f"Ошибка при редактировании прав роли: {e}")

def setup(bot):
    db = Database()
    bot.add_cog(Role(bot, db))