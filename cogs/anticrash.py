import re
import disnake
from disnake.ext import commands
from database import Database
from settings import data_s
import asyncio

class AntiNuke(commands.Cog):
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
        self.quarantine_cog = None
        self.lock = asyncio.Lock()
    
    async def cog_load(self):
        self.quarantine_cog = self.bot.get_cog("Quarantine")
    
    async def assign_quarantine(self, member, reason):
        if self.quarantine_cog:
            await self.quarantine_cog.assign_quarantine(member, reason)
    
    def get_perm_whitelist(self, member, perm_type):
        return self.db.get_perm_whitelist(member, perm_type)
    
    def has_admin_permissions(self, role):
        return role.permissions.administrator
    
    async def get_inviter(self, member):
        try:
            async for entry in member.guild.audit_logs(action=disnake.AuditLogAction.bot_add, limit=1):
                if entry.target.id == member.id:
                    return entry.user
        except:
            pass
        return None
    
    async def process_audit_log(self, guild, action, callback):
        async with self.lock:
            try:
                async for entry in guild.audit_logs(limit=5, action=action):
                    if entry.user.id == self.bot.user.id:
                        continue
                    await callback(entry)
                    break
            except Exception as e:
                print(f"Ошибка обработки аудит-лога: {e}")
    
    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
            
        user = message.author
        content = message.content
        
        if "@everyone" in content or "@here" in content:
            result_ping = self.get_perm_whitelist(user, 'ping')
            if result_ping == 'False':
                await message.delete()
                await self.assign_quarantine(user, "Упоминание everyone/here")
        
        discord_link_pattern = r'discord\.gg\/\w+'
        if re.search(discord_link_pattern, content, re.IGNORECASE):
            result_link = self.get_perm_whitelist(user, 'ping')
            if result_link == 'False':
                await message.delete()
                await self.assign_quarantine(user, "Посторонняя Discord ссылка")
    
    @commands.Cog.listener()
    async def on_webhooks_update(self, channel):
        guild = channel.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.webhook_create,
            lambda entry: self.handle_webhook_update(entry)
        )
    
    async def handle_webhook_update(self, entry):
        creator = entry.user
        result = self.get_perm_whitelist(creator, 'web_upd')
        if result == 'False':
            await entry.target.delete()
            await self.assign_quarantine(creator, "Создание вебхука")
    
    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        guild = channel.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.channel_create,
            lambda entry: self.handle_channel_create(entry, channel)
        )
    
    async def handle_channel_create(self, entry, channel):
        creator = entry.user
        result = self.get_perm_whitelist(creator, 'chan_cr')
        if result == 'False':
            await channel.delete()
            await self.assign_quarantine(creator, "Создание канала")
    
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        guild = channel.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.channel_delete,
            lambda entry: self.handle_channel_delete(entry, channel)
        )
    
    async def handle_channel_delete(self, entry, channel):
        user = entry.user
        result = self.get_perm_whitelist(user, 'chan_del')
        if result == 'False':
            new_channel = await channel.clone()
            await new_channel.edit(position=channel.position)
            await self.assign_quarantine(user, "Удаление канала")
    
    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        guild = before.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.channel_update,
            lambda entry: self.handle_channel_update(entry, before, after)
        )
    
    async def handle_channel_update(self, entry, before, after):
        creator = entry.user
        result = self.get_perm_whitelist(creator, 'chan_upd')
        if result == 'False':
            await self.assign_quarantine(creator, "Изменение канала")
            await after.edit(
                name=before.name,
                position=before.position,
                nsfw=before.nsfw,
                slowmode_delay=before.slowmode_delay,
                category=before.category
            )
    
    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.ban,
            lambda entry: self.handle_ban(entry, guild, user)
        )
    
    async def handle_ban(self, entry, guild, user):
        if entry.target.id == user.id:
            result = self.get_perm_whitelist(entry.user, 'memb_ban')
            if result == 'False':
                await self.assign_quarantine(entry.user, "Бан участника")
                await guild.unban(user)
    
    @commands.Cog.listener()
    async def on_member_remove(self, member):
        guild = member.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.kick,
            lambda entry: self.handle_kick(entry, member)
        )
    
    async def handle_kick(self, entry, member):
        if entry.target.id == member.id:
            result = self.get_perm_whitelist(entry.user, 'memb_kk')
            if result == 'False':
                await self.assign_quarantine(entry.user, "Кик участника")
    
    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            inviter = await self.get_inviter(member)
            if inviter:
                result = self.get_perm_whitelist(inviter, 'add_bot')
                if result == 'False':
                    await self.assign_quarantine(inviter, "Добавление бота")
                    await member.guild.ban(member, reason="AntiNuke System")
    
    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if len(after.roles) > len(before.roles):
            new_role = next(role for role in after.roles if role not in before.roles)
            if self.has_admin_permissions(new_role):
                await self.process_audit_log(
                    before.guild,
                    disnake.AuditLogAction.member_role_update,
                    lambda entry: self.handle_role_update(entry, after, new_role)
                )
    
    async def handle_role_update(self, entry, member, new_role):
        if new_role in entry.after.roles:
            result = self.get_perm_whitelist(entry.user, 'add_adm_role')
            if result == 'False':
                await member.remove_roles(new_role)
                await self.assign_quarantine(entry.user, "Выдача админ-роли")
    
    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        guild = role.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.role_create,
            lambda entry: self.handle_role_create(entry, role)
        )
    
    async def handle_role_create(self, entry, role):
        creator = entry.user
        result = self.get_perm_whitelist(creator, 'role_cr')
        if result == 'False':
            await self.assign_quarantine(creator, "Создание роли")
            await role.delete()
    
    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        guild = role.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.role_delete,
            lambda entry: self.handle_role_delete(entry, role)
        )
    
    async def handle_role_delete(self, entry, role):
        user = entry.user
        result = self.get_perm_whitelist(user, 'role_del')
        if result == 'False':
            await self.assign_quarantine(user, "Удаление роли")
            new_role = await role.guild.create_role(
                name=role.name,
                permissions=role.permissions,
                color=role.color,
                hoist=role.hoist,
                mentionable=role.mentionable
            )
            await new_role.edit(position=role.position)
    
    @commands.Cog.listener()
    async def on_guild_role_update(self, before, after):
        guild = before.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.role_update,
            lambda entry: self.handle_role_update_event(entry, before, after)
        )
    
    async def handle_role_update_event(self, entry, before, after):
        user = entry.user
        result = self.get_perm_whitelist(user, 'role_upd')
        if result == 'False':
            await self.assign_quarantine(user, "Изменение роли")
            await after.edit(
                name=before.name,
                permissions=before.permissions,
                color=before.color,
                hoist=before.hoist,
                mentionable=before.mentionable
            )
    
    @commands.Cog.listener()
    async def on_guild_update(self, before, after):
        guild = after.guild
        await self.process_audit_log(
            guild,
            disnake.AuditLogAction.guild_update,
            lambda entry: self.handle_guild_update(entry, before, after)
        )
    
    async def handle_guild_update(self, entry, before, after):
        user = entry.user
        result = self.get_perm_whitelist(user, 'guild_upd')
        if result == 'False':
            await self.assign_quarantine(user, "Изменение сервера")
            try:
                await after.edit(
                    name=before.name,
                    description=before.description,
                    icon=before.icon,
                    banner=before.banner,
                    splash=before.splash,
                    discovery_splash=before.discovery_splash,
                    afk_channel=before.afk_channel,
                    afk_timeout=before.afk_timeout,
                    verification_level=before.verification_level,
                    default_notifications=before.default_notifications,
                    explicit_content_filter=before.explicit_content_filter,
                    system_channel=before.system_channel,
                    rules_channel=before.rules_channel,
                    public_updates_channel=before.public_updates_channel,
                    premium_progress_bar_enabled=before.premium_progress_bar_enabled
                )
            except Exception as e:
                print(f"Ошибка восстановления настроек сервера: {e}")

def setup(bot):
    db = Database()
    bot.add_cog(AntiNuke(bot, db))