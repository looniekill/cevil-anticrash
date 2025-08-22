import disnake
from disnake.ext import commands
import aiosqlite
from disnake import Embed  # Используем Embed вместо TextDisplay

WHITELIST_PERMISSIONS = [
    'ping', 'web_upd', 'web_del', 'guild_upd', 
    'chan_cr', 'chan_del', 'chan_upd', 
    'memb_ban', 'memb_kk', 
    'add_bot', 'add_adm_role', 
    'role_cr', 'role_del', 'role_upd'
]

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.slash_command(description="Показывает людей в вайт-листе")
    async def infowhitelist(self, inter: disnake.ApplicationCommandInteraction):
        role_id = 1392488637693694032
        
        if not any(role.id == role_id for role in inter.author.roles):
            return await inter.response.send_message("У вас нет доступа к этой команде.", ephemeral=True)

        async with aiosqlite.connect('database/main.db') as db:
            conditions = " OR ".join([f"{perm} = 'True'" for perm in WHITELIST_PERMISSIONS])
            query = f"SELECT DISTINCT user_id FROM whitelist WHERE {conditions}"
            
            try:
                async with db.execute(query) as cursor:
                    rows = await cursor.fetchall()
            except aiosqlite.OperationalError as e:
                embed = Embed(
                    title="Ошибка базы данных",
                    description=f"Произошла ошибка при получении данных: {str(e)}",
                    color=disnake.Color.red()
                )
                return await inter.response.send_message(embed=embed)
            
            if rows:
                user_list = [f"<@{row[0]}>" for row in rows]
                content = "\n".join(user_list)
                
                embed = Embed(
                    title="Пользователи с активными правами",
                    description=content,
                    color=disnake.Color.green()
                )
            else:
                embed = Embed(
                    title="Активные пользователи вайт-листа",
                    description="Нет пользователей с активными правами.",
                    color=disnake.Color.orange()
                )
            
            await inter.response.send_message(embed=embed)

def setup(bot):
    bot.add_cog(Info(bot))