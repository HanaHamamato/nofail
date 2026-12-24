import discord

from .defer import reply


class Pages(discord.ui.View):
    def __init__(self, user_id, chunks, title, timeout):
        super().__init__(timeout=timeout)
        self.user_id = user_id
        self.chunks = chunks
        self.title = title
        self.index = 0
        self.message = None
        self.update()

    def embed(self):
        embed = discord.Embed(title=self.title, description=self.chunks[self.index])
        embed.set_footer(text=f"page {self.index + 1} of {len(self.chunks)}")
        return embed

    def update(self):
        self.back.disabled = self.index == 0
        self.forward.disabled = self.index == len(self.chunks) - 1

    async def interaction_check(self, interaction):
        if interaction.user.id == self.user_id:
            return True
        await interaction.response.send_message("this isn't yours", ephemeral=True)
        return False

    async def turn(self, interaction, step):
        self.index = max(0, min(self.index + step, len(self.chunks) - 1))
        self.update()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="back")
    async def back(self, interaction, button):
        await self.turn(interaction, -1)

    @discord.ui.button(label="next")
    async def forward(self, interaction, button):
        await self.turn(interaction, 1)

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass


async def pages(interaction, items, per_page=10, title=None, ephemeral=False, timeout=180):
    lines = [str(item) for item in items] or ["nothing here"]
    chunks = ["\n".join(lines[i:i + per_page])[:4096] for i in range(0, len(lines), per_page)]
    book = Pages(interaction.user.id, chunks, title, timeout)

    if len(chunks) == 1:
        book.stop()
        await reply(interaction, embed=book.embed(), ephemeral=ephemeral)
        return

    message = await reply(interaction, embed=book.embed(), view=book, ephemeral=ephemeral)
    book.message = message or await interaction.original_response()
