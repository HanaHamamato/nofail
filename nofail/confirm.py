import discord

from .defer import reply


class YesNo(discord.ui.View):
    def __init__(self, user_id, timeout):
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.answer = False

    async def interaction_check(self, interaction):
        if interaction.user.id == self.user_id:
            return True
        await interaction.response.send_message("this isn't yours", ephemeral=True)
        return False

    async def pick(self, interaction, answer):
        self.answer = answer
        self.stop()
        await interaction.response.edit_message(view=None)

    @discord.ui.button(label="yes", style=discord.ButtonStyle.green)
    async def yes(self, interaction, button):
        await self.pick(interaction, True)

    @discord.ui.button(label="no", style=discord.ButtonStyle.grey)
    async def no(self, interaction, button):
        await self.pick(interaction, False)


async def confirm(interaction, question, timeout=60, ephemeral=True):
    buttons = YesNo(interaction.user.id, timeout)
    message = await reply(interaction, question, view=buttons, ephemeral=ephemeral)
    if message is None:
        message = await interaction.original_response()

    if await buttons.wait():
        try:
            await message.edit(view=None)
        except discord.HTTPException:
            pass
    return buttons.answer
