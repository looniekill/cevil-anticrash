import disnake
from disnake.ext import commands
from disnake import ButtonStyle, Embed

ROLE_USER = 1395092716521656400

class Verify(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(description="Создать и закрепить сообщение с изображением и кнопками для получения ролей.")
    @commands.has_permissions(administrator=True)
    async def verify(self, ctx):
        embed = Embed()
        embed.set_image(url="attachment://banner.png")

        button = disnake.ui.Button(
            style=ButtonStyle.secondary,
            emoji="<:__:1327975361287553077>",
            custom_id="get_user_role",
        )

        view = disnake.ui.View()
        view.add_item(button)

        message = await ctx.send(
            embed=embed,
            file=disnake.File("banner.png"),
            view=view
        )

        await message.pin()

    @commands.Cog.listener()
    async def on_interaction(self, interaction: disnake.Interaction):
        if interaction.type == disnake.InteractionType.component:
            if interaction.data["custom_id"] == "get_user_role":
                await self.toggle_role(interaction, ROLE_USER)

    async def toggle_role(self, interaction, role_id):
        role = interaction.guild.get_role(role_id)
        if role:
            if role not in interaction.user.roles:
                await interaction.user.add_roles(role)
                await interaction.response.send_message("Вы прошли верификацию!", ephemeral=True)
            else:
                await interaction.response.send_message("У вас уже есть эта роль.", ephemeral=True)
        else:
            await interaction.response.send_message("Не удалось найти роль.", ephemeral=True)

def setup(bot):
    bot.add_cog(Verify(bot))