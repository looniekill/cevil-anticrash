import disnake
from disnake.ext import commands
from datetime import datetime, timedelta

class ModerationCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.protected_users = [1387015946761142463, 1325807667389923373, 1370393657961615425]

    # ======================= БАН =======================
    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def бан(self, ctx, member: disnake.Member, *, reason="Не указана"):
        if member.id in self.protected_users:
            embed = disnake.Embed(
                title="❌ Ошибка",
                description="Этого пользователя нельзя забанить!",
                color=disnake.Color.red()
            )
            return await ctx.send(embed=embed, delete_after=10)
        
        try:
            msg = await ctx.send(f"🛑 Баню **{member}**...")
            await member.ban(reason=reason)
            
            embed = disnake.Embed(title="🔨 Участник забанен", color=disnake.Color.red())
            embed.add_field(name="Участник", value=member.mention)
            embed.add_field(name="Модератор", value=ctx.author.mention)
            embed.add_field(name="Причина", value=reason)
            embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
            await msg.edit(content=None, embed=embed)
            
        except disnake.Forbidden:
            embed = disnake.Embed(
                title="❌ Ошибка",
                description="У меня нет прав забанить этого пользователя!",
                color=disnake.Color.red()
            )
            await ctx.send(embed=embed, delete_after=10)

    # ======================= РАЗБАН =======================
    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def разбан(self, ctx, user_id: int):
        if user_id in self.protected_users:
            embed = disnake.Embed(
                title="❌ Ошибка",
                description="Этого пользователя нельзя разбанить!",
                color=disnake.Color.red()
            )
            return await ctx.send(embed=embed, delete_after=10)
        
        try:
            msg = await ctx.send(f"🛑 Разбаниваю **ID: {user_id}**...")
            user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(user)
            
            embed = disnake.Embed(title="🔓 Участник разбанен", color=disnake.Color.green())
            embed.add_field(name="Участник", value=f"{user.mention} (ID: {user.id})")
            embed.add_field(name="Модератор", value=ctx.author.mention)
            embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
            await msg.edit(content=None, embed=embed)
            
        except disnake.NotFound:
            embed = disnake.Embed(
                title="❌ Ошибка",
                description="Пользователь не забанен или не найден!",
                color=disnake.Color.red()
            )
            await ctx.send(embed=embed, delete_after=10)

    # ======================= МУТ =======================
    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def мут(self, ctx, member: disnake.Member, duration: int, *, reason="Не указана"):
        msg = await ctx.send(f"🔇 Мучу **{member}**...")
        await member.timeout(duration=timedelta(seconds=duration), reason=reason)
        embed = disnake.Embed(title="🔇 Участник замьючен", color=disnake.Color.orange())
        embed.add_field(name="Участник", value=member.mention)
        embed.add_field(name="Модератор", value=ctx.author.mention)
        embed.add_field(name="Длительность", value=f"{duration} секунд")
        embed.add_field(name="Причина", value=reason)
        embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
        await msg.edit(content=None, embed=embed)

    # ======================= РАЗМУТ =======================
    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def размут(self, ctx, member: disnake.Member):
        msg = await ctx.send(f"🔊 Размучиваю **{member}**...")
        await member.timeout(duration=None)
        embed = disnake.Embed(title="🔊 Участник размьючен", color=disnake.Color.green())
        embed.add_field(name="Участник", value=member.mention)
        embed.add_field(name="Модератор", value=ctx.author.mention)
        embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
        await msg.edit(content=None, embed=embed)

    # ======================= КИК =======================
    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def кик(self, ctx, member: disnake.Member, *, reason="Не указана"):
        msg = await ctx.send(f"👢 Кикаю **{member}**...")
        await member.kick(reason=reason)
        embed = disnake.Embed(title="👢 Участник кикнут", color=disnake.Color.dark_orange())
        embed.add_field(name="Участник", value=member.mention)
        embed.add_field(name="Модератор", value=ctx.author.mention)
        embed.add_field(name="Причина", value=reason)
        embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
        await msg.edit(content=None, embed=embed)

    # ======================= ОЧИСТКА =======================
    @commands.command(aliases=["clear", "clr"])
    @commands.has_permissions(manage_messages=True)
    async def очистка(self, ctx, amount: int, member: disnake.Member = None):
        msg = await ctx.send(f"🧹 Очищаю сообщения...")
        def check(m):
            return m.author == member if member else True
        deleted = await ctx.channel.purge(limit=amount, check=check, bulk=True, before=msg)
        embed = disnake.Embed(title="🧹 Сообщения удалены", color=disnake.Color.blue())
        embed.add_field(name="Количество", value=f"Удалено {len(deleted)} сообщений")
        if member: embed.add_field(name="Участник", value=member.mention)
        embed.add_field(name="Модератор", value=ctx.author.mention)
        embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevi")
        await msg.edit(content=None, embed=embed)
        await msg.delete(delay=10)

    # ======================= СЛОУМОД =======================
    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def слоумод(self, ctx, seconds: int):
        msg = await ctx.send(f"⏱️ Устанавливаю слоумод...")
        await ctx.channel.edit(slowmode_delay=seconds)
        embed = disnake.Embed(title="⏱️ Слоумод изменен", color=disnake.Color.purple())
        embed.add_field(name="Задержка", value=f"{seconds} секунд")
        embed.add_field(name="Модератор", value=ctx.author.mention)
        embed.set_footer(text=f"Сегодня в {datetime.now().strftime('%H:%M')} | Cevil")
        await msg.edit(content=None, embed=embed)

def setup(bot):
    bot.add_cog(ModerationCog(bot))