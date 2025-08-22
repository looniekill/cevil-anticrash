from disnake.ext import commands
import disnake

main_channels = 1396616141283000390
fi_role = 1395092698850918400

class MainRequestView(disnake.ui.View):
    def __init__(self, user, role):
        super().__init__(timeout=None)
        self.user = user
        self.role = role

    @disnake.ui.button(label="Одобрить", style=disnake.ButtonStyle.success, custom_id="main_request_accept")
    async def request_accept(self, button, interaction):
        button.disabled = True
        self.request_reject.disabled = True
        self.request_under_consideration.disabled = True
        embed = interaction.message.embeds[0]
        embed.title = f"Заявка одобрена"
        embed.description = f"Модератор: {interaction.user.display_name} / {interaction.user.mention}"
        await interaction.response.edit_message(embed=embed, view=self)
        role = interaction.guild.get_role(self.role)
        if role:
            await self.user.add_roles(role)
        try:
            await self.user.send(f"Ваша заявка в {interaction.guild.name} одобрена\n\nСтавьте приписку cevil")
        except disnake.errors.Forbidden:
            pass

    @disnake.ui.button(label="Отклонить", style=disnake.ButtonStyle.danger, custom_id="main_request_reject")
    async def request_reject(self, button, interaction):
        button.disabled = True
        self.request_accept.disabled = True
        self.request_under_consideration.disabled = True
        embed = interaction.message.embeds[0]
        embed.title = f"Заявка отклонена"
        embed.description = f"Модератор: {interaction.user.display_name} / {interaction.user.mention}"
        await interaction.response.edit_message(embed=embed, view=self)
        try:
            await self.user.send(f"Ваша заявка в {interaction.guild.name} была отклонена")
        except disnake.errors.Forbidden:
            pass

    @disnake.ui.button(label="На рассмотрении", style=disnake.ButtonStyle.secondary, custom_id="main_request_under_consideration")
    async def request_under_consideration(self, button, interaction):
        button.disabled = True
        embed = interaction.message.embeds[0]
        embed.title = f"Заявка на рассмотрении ({self.user.display_name})"
        embed.description = f"Модератор: {interaction.user.display_name} / {interaction.user.mention}"
        await interaction.response.edit_message(embed=embed, view=self)
        try:
            await self.user.send(f"Ваша заявка на {interaction.guild.name} находится на рассмотрении")
        except disnake.errors.Forbidden:
            pass

class Mainfi(disnake.ui.Modal):
    def __init__(self):
        components = [
            disnake.ui.TextInput(label="Как вас зовут?", placeholder="Ваше имя", max_length=1478, custom_id="имя"),
            disnake.ui.TextInput(label="Сколько вам лет?", placeholder="Ваш Возраст", max_length=2, custom_id="возраст"),
            disnake.ui.TextInput(label="Оцените ваши умения", placeholder="От 1 до 10", max_length=2, custom_id="умения"),
        ]
        super().__init__(title="Заявка на Main", components=components)

    async def callback(self, interaction):
        channel = interaction.guild.get_channel(main_channels)
        ping_role = "<@&1395092727330242652>"
        embed = disnake.Embed(title="Заявка на Main", color=0xaee3cc)
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.add_field(name="Как Вас зовут?", value=interaction.text_values["имя"], inline=False)
        embed.add_field(name="Сколько вам лет?", value=interaction.text_values["возраст"], inline=False)
        embed.add_field(name="Оцените ваши умения", value=interaction.text_values["умения"], inline=False)
        view = MainRequestView(interaction.user, fi_role)
        await channel.send(f"{ping_role}", embed=embed, view=view)
        await interaction.response.send_message("Заявка отправлена, вас оповестят в личных сообщениях", ephemeral=True)

class RequestView(disnake.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @disnake.ui.button(label="Main", style=disnake.ButtonStyle.secondary, custom_id="main_button_i")
    async def verification_button_i(self, button, interaction):
        await interaction.response.send_modal(Mainfi())

class Nabor(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(RequestView())

    @commands.command(name="nabor")
    @commands.has_permissions(administrator=True)
    async def send_verification(self, ctx):
        embed1 = disnake.Embed(title="Набор в Cevil Squad", color=0xaa3b3b)
        embed1.set_image(url="https://i.postimg.cc/d0Y3QLbz/cevil-banner-2-0.png")
        
        await ctx.send(embeds=[embed1], view=RequestView())
        
def setup(bot):
    bot.add_cog(Nabor(bot))