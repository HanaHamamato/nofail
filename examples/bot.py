import asyncio
import os
import time

import discord
from discord.ext import commands

import nofail

bot = commands.Bot(command_prefix=commands.when_mentioned, intents=discord.Intents.default())
nofail.protect(bot, log_channel=int(os.environ.get("LOG_CHANNEL", 0)))


@nofail.button("wave:{user}", label="wave", owner="user")
async def wave(interaction, user: int):
    await interaction.response.send_message(f"<@{user}> waves")


@nofail.button("claim:{coins}", label="claim", style=discord.ButtonStyle.green, once=True)
async def claim(interaction, coins: int):
    await interaction.response.send_message(f"{interaction.user.mention} got {coins} coins")


@nofail.menu("color:{user}", options=["red", "green", "blue"], placeholder="pick a color", owner="user")
async def color(interaction, picked, user: int):
    await interaction.response.send_message(f"you picked {picked}", ephemeral=True)


@bot.tree.command()
async def slow(interaction: discord.Interaction):
    await asyncio.sleep(5)
    await interaction.response.send_message("done")


@bot.tree.command()
@nofail.private
async def secret(interaction: discord.Interaction):
    await asyncio.sleep(5)
    await interaction.response.send_message("only you can see this")


@bot.tree.command()
async def broken(interaction: discord.Interaction):
    print(1 / 0)


@bot.tree.command()
async def panel(interaction: discord.Interaction):
    me = interaction.user.id
    view = nofail.view(wave(user=me), claim(coins=50), color(user=me))
    await interaction.response.send_message("try these, then restart the bot and try again", view=view)


@bot.tree.command()
async def numbers(interaction: discord.Interaction):
    await nofail.pages(interaction, range(1, 101), title="numbers")


@bot.tree.command()
async def delete(interaction: discord.Interaction):
    if await nofail.confirm(interaction, "delete it?"):
        await nofail.reply(interaction, "deleted (not really)", ephemeral=True)
    else:
        await nofail.reply(interaction, "ok, keeping it", ephemeral=True)


@bot.tree.command()
async def freeze(interaction: discord.Interaction):
    time.sleep(2)
    await interaction.response.send_message("look at your console")


@bot.hybrid_command()
async def ping(ctx):
    await ctx.send("pong")


@bot.event
async def setup_hook():
    await bot.tree.sync()


bot.run(os.environ["TOKEN"])
