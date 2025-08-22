import disnake
from disnake.ui import Button, View
from disnake.ext import commands
import sqlite3
from contextlib import closing
from settings import data_s
import re

class QuarantineView(View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog
        self.add_item(Button(
            style=disnake.ButtonStyle.danger, 
            custom_id="remove_quarantine", 
            label="Снять карантин"
        ))
    
    async def interaction_check(self, interaction: disnake.Interaction) -> bool:
        if interaction.data["custom_id"] == "remove_quarantine":
            await self.handle_removal(interaction)
            return False
        return True
    
    async def handle_removal(self, interaction: disnake.Interaction):
        ADMIN_ROLE_ID = 1392488637693694032
        admin_role = interaction.guild.get_role(ADMIN_ROLE_ID)
        if not admin_role:
            return await interaction.response.send_message("Административная роль не найдена!", ephemeral=True)
        if admin_role not in interaction.user.roles:
            return await interaction.response.send_message("У вас нет прав для снятия карантина!", ephemeral=True)
        
        embed = interaction.message.embeds[0]
        user_id = None
        
        for field in embed.fields:
            if field.name == "Нарушитель":
                match = re.search(r'ID:\s*`(\d+)`', field.value)
                if match:
                    user_id = int(match.group(1))
                    break
        
        if not user_id:
            return await interaction.response.send_message("Не удалось определить ID участника!", ephemeral=True)
        
        target = interaction.guild.get_member(user_id)
        if not target:
            return await interaction.response.send_message("Участник не найден на сервере!", ephemeral=True)
        
        quarantine_role = interaction.guild.get_role(data_s.get('role_ban_id'))
        if not quarantine_role:
            return await interaction.response.send_message("Роль карантина не найдена!", ephemeral=True)

        restore_failed = False
        try:
            await self.cog.restore_roles(target)
        except Exception as e:
            print(f"Ошибка при восстановлении ролей: {e}")
            restore_failed = True

        try:
            await target.remove_roles(quarantine_role)
        except Exception as e:
            print(f"Ошибка при снятии карантина: {e}")
            await interaction.response.send_message("Ошибка при снятии роли карантина!", ephemeral=True)
            return

        embed.color = disnake.Color.green()
        for i, field in enumerate(embed.fields):
            if field.name == "> Статус":
                embed.set_field_at(i, name="> Статус", value="Карантин снят", inline=False)
                break
        else:
            embed.add_field(name="> Статус", value="Карантин снят", inline=False)
        
        embed.set_footer(text=f"Снял: {interaction.user.display_name}")
        
        new_button = Button(
            style=disnake.ButtonStyle.success,
            label="Карантин снят",
            disabled=True
        )
        new_view = View(timeout=None)
        new_view.add_item(new_button)
        
        try:
            await interaction.message.edit(embed=embed, view=new_view)
        except Exception as e:
            print(f"Ошибка при обновлении сообщения: {e}")

        if restore_failed:
            await interaction.response.send_message(
                f"Карантин снят с {target.mention}, но не удалось восстановить все роли. Проверьте вручную!",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"Карантин снят с {target.mention}. Роли восстановлены!",
                ephemeral=True
            )

class Quarantine(commands.Cog):
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
    
    async def restore_roles(self, member: disnake.Member):
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT role_id FROM quarantine_roles WHERE member_id = ?", (member.id,))
                role_ids = [row[0] for row in cursor.fetchall()]

                cursor.execute("DELETE FROM quarantine_roles WHERE member_id = ?", (member.id,))
                conn.commit()
                
                valid_roles = []
                for role_id in role_ids:
                    role = member.guild.get_role(role_id)
                    if role and role.is_assignable() and role.id != data_s.get('role_ban_id'):
                        valid_roles.append(role)
                
                if valid_roles:
                    try:
                        await member.add_roles(*valid_roles, reason="Восстановление ролей после карантина")
                    except disnake.HTTPException as e:
                        print(f"Ошибка при восстановлении ролей для {member}: {e}")
                        raise Exception("Частичное восстановление ролей") from e
        except sqlite3.Error as e:
            print(f"Ошибка базы данных при восстановлении ролей: {e}")
            raise Exception("Ошибка доступа к базе данных") from e
    
    async def assign_quarantine(self, member, reason):
        quarantine_role = member.guild.get_role(data_s.get('role_ban_id'))
        logs_channel = member.guild.get_channel(data_s.get('channel_id_logs'))
        if not quarantine_role or not logs_channel:
            print("Не найдена роль карантина или канал логов!")
            return
        original_roles = [role for role in member.roles if not role.is_default() and role != quarantine_role]
        try:
            await member.edit(roles=[quarantine_role])
        except disnake.HTTPException as e:
            print(f"Ошибка при установке карантина: {e}")
            return
        try:
            with closing(sqlite3.connect('database/rolelist.db')) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM quarantine_roles WHERE member_id = ?", (member.id,))
                if original_roles:
                    cursor.executemany(
                        "INSERT OR IGNORE INTO quarantine_roles (member_id, role_id) VALUES (?, ?)",
                        [(member.id, role.id) for role in original_roles]
                    )
                conn.commit()
        except sqlite3.Error as e:
            print(f"Ошибка базы данных при сохранении ролей: {e}")
        embed = disnake.Embed(
            title="AntiNuke - Карантин",
            description=f"Пользователь помещен в карантин",
            color=0xff0000,
            timestamp=disnake.utils.utcnow()
        )
        embed.add_field(
            name="Нарушитель", 
            value=(
                f"• Пользователь: {member.mention}\n"
                f"• Тег: {member.display_name}\n"
                f"• ID: `{member.id}`"
            ),
            inline=False
        )
        embed.add_field(name="Причина", value=f"```{reason}```", inline=False)
        embed.add_field(name="> Статус", value="Активен", inline=False)
        if member.avatar:
            embed.set_thumbnail(url=member.avatar.url)
        else:
            embed.set_thumbnail(url=member.default_avatar.url)
        embed.set_footer(text=f"UserID: {member.id}")
        view = QuarantineView(self)
        try:
            await logs_channel.send(embed=embed, view=view)
        except disnake.HTTPException as e:
            print(f"Ошибка при отправке лога: {e}")
    
    async def cog_load(self):
        self.bot.add_view(QuarantineView(self))

def setup(bot):
    from database import Database
    db = Database()
    bot.add_cog(Quarantine(bot, db))