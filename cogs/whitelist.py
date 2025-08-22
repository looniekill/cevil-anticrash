import disnake
from disnake.ext import commands
from disnake.ui import Button, View, Select
from database import Database

class WhitelistSelect(Select):
    def __init__(self, permissions, member):
        self.permissions = permissions
        self.member = member
        options = [
            disnake.SelectOption(label=f"{desc}", value=key) 
            for key, (desc, value) in permissions.items() if value == 'False'
        ]
        super().__init__(placeholder="Выберите права для изменения", options=options, max_values=len(options))
    
    async def callback(self, interaction: disnake.Interaction):
        selected_permissions = self.values
        selected_permission_names = [option.label.split(' = ')[0] for option in self.options if option.value in selected_permissions]
        embed2 = disnake.Embed(color=0x2B2D31)
        embed2.add_field(name="", value=f"**<@{interaction.author.id}>, Вы выбрали следующие изменения `{', '.join(selected_permission_names)}` для участника <@{self.member.id}>.**", inline=True)
        embed2.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url)
        embed2.set_author(name=f"{interaction.guild.name}", icon_url=interaction.guild.icon.url if interaction.guild.icon else interaction.guild.default_icon.url)
        await interaction.response.edit_message(embed=embed2, view=None)
        db = Database()
        for permission in selected_permissions:
            db.update_whitelist_permission(self.member.id, permission, 'True')

class WhitelistDelSelect(Select):
    def __init__(self, permissions, member):
        self.permissions = permissions
        self.member = member
        options = [
            disnake.SelectOption(label=f"{desc}", value=key) 
            for key, (desc, value) in permissions.items() if value == 'True'
        ]
        super().__init__(placeholder="Выберите права для изменения", options=options, max_values=len(options))
    
    async def callback(self, interaction: disnake.Interaction):
        selected_permissions = self.values
        selected_permission_names = [option.label.split(' = ')[0] for option in self.options if option.value in selected_permissions]
        embed2 = disnake.Embed(color=0x2B2D31)
        embed2.add_field(name="", value=f"**<@{interaction.author.id}>, Вы выбрали следующие изменения `{', '.join(selected_permission_names)}` для участника <@{self.member.id}>.**", inline=True)
        embed2.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url)
        embed2.set_author(name=f"{interaction.guild.name}", icon_url=interaction.guild.icon.url if interaction.guild.icon else interaction.guild.default_icon.url)
        await interaction.response.edit_message(embed=embed2, view=None)
        db = Database()
        for permission in selected_permissions:
            db.update_whitelist_permission(self.member.id, permission, 'False')

class Whitelist(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = Database()
    
    async def check_all_true(self, member_id):
        return self.db.is_all_permissions_true(member_id)
    
    async def check_all_false(self, member_id):
        return self.db.is_all_permissions_false(member_id)
    
    @commands.slash_command(name="whitelist", description="Меню Вайт листа")
    async def whitelist(self, interaction: disnake.ApplicationCommandInteraction, пользователь: disnake.Member):
        role_id = 1392488637693694032
        if disnake.utils.get(interaction.user.roles, id=role_id) is None:
            return await interaction.response.send_message("У вас нет доступа к этой команде.", ephemeral=True)
        member = пользователь
        author = interaction.author
        self.db.get_perm_whitelist(member, 'ping')
        permissions = self.db.get_all_permissions(member.id)
        all_true = await self.check_all_true(member.id)
        all_false = await self.check_all_false(member.id)
        embed1 = disnake.Embed(color=0x2B2D31)
        embed1.add_field(name="", value=f"**<@{interaction.author.id}>, Выберите взаимодействие с вайт листом пользователя <@{member.id}>**", inline=True)
        embed1.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url)
        embed1.set_author(name=f"{interaction.guild.name}", icon_url=interaction.guild.icon.url if interaction.guild.icon else interaction.guild.default_icon.url)
        add = Button(style=disnake.ButtonStyle.gray, label='Выдать', disabled=all_true)
        dell = Button(style=disnake.ButtonStyle.gray, label='Снять', disabled=all_false)
        cancel = Button(style=disnake.ButtonStyle.danger, label='Отмена', row=2)
        view_one = View(timeout=None)
        view_one.add_item(add)
        view_one.add_item(dell)
        view_one.add_item(cancel)
        await interaction.response.send_message(embed=embed1, view=view_one)
        
        async def add_callback(button_interaction):
            if button_interaction.user.id == author.id:
                embed2 = disnake.Embed(color=0x2B2D31)
                embed2.add_field(name="", value=f"**<@{interaction.author.id}>, Выберите что хотите ему добавить в вайт лист пользователю <@{member.id}>**", inline=True)
                embed2.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url)
                embed2.set_author(name=f"{interaction.guild.name}", icon_url=interaction.guild.icon.url if interaction.guild.icon else interaction.guild.default_icon.url)
                view_two = View(timeout=None)
                view_two.add_item(WhitelistSelect(permissions, member))
                await button_interaction.response.edit_message(embed=embed2, view=view_two)
        
        add.callback = add_callback
        
        async def dell_callback(button_interaction):
            if button_interaction.user.id == author.id:
                embed2 = disnake.Embed(color=0x2B2D31)
                embed2.add_field(name="", value=f"**<@{interaction.author.id}>, Выберите что хотите ему убрать из вайт листа у пользователя <@{member.id}>**", inline=True)
                embed2.set_thumbnail(url=interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url)
                embed2.set_author(name=f"{interaction.guild.name}", icon_url=interaction.guild.icon.url if interaction.guild.icon else interaction.guild.default_icon.url)
                view_three = View(timeout=None)
                view_three.add_item(WhitelistDelSelect(permissions, member))
                await button_interaction.response.edit_message(embed=embed2, view=view_three)
        
        dell.callback = dell_callback
        
        async def cancel_callback(button_interaction):
            if button_interaction.user.id == author.id:
                await button_interaction.message.delete()
        
        cancel.callback = cancel_callback

def setup(bot):
    bot.add_cog(Whitelist(bot))