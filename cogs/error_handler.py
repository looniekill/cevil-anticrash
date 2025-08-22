import disnake
from disnake.ext import commands

class ErrorHandlerCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send(f"❌ {ctx.author.mention}, у вас недостаточно прав для выполнения этой команды!")

        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ {ctx.author.mention}, вы пропустили обязательный аргумент: `{error.param.name}`")

        elif isinstance(error, commands.BadArgument):
            await ctx.send(f"❌ {ctx.author.mention}, неверный аргумент: {error}")

        elif isinstance(error, commands.MemberNotFound):
            await ctx.send(f"❌ {ctx.author.mention}, участник не найден!")

        elif isinstance(error, commands.UserNotFound):
            await ctx.send(f"❌ {ctx.author.mention}, пользователь не найден!")

        elif isinstance(error, commands.CommandNotFound):
            pass

        else:
            await ctx.send(f"❌ Произошла неизвестная ошибка: {error}")
            raise error

def setup(bot):
    bot.add_cog(ErrorHandlerCog(bot))