import io
import logging
import secrets
import traceback

import discord
from discord import app_commands
from discord.ext import commands

from .defer import get_settings, reply

log = logging.getLogger("nofail")

cooldowns = (app_commands.CommandOnCooldown, commands.CommandOnCooldown)
missing = (app_commands.BotMissingPermissions, commands.BotMissingPermissions, discord.Forbidden)
checks = (app_commands.CheckFailure, commands.CheckFailure)


def unwrap(error):
    while isinstance(getattr(error, "original", None), Exception):
        error = error.original
    return error


def pick_message(error):
    if isinstance(error, cooldowns):
        return f"slow down, try again in {error.retry_after:.0f}s"
    if isinstance(error, missing):
        return "i don't have permission to do that"
    if isinstance(error, checks):
        return "you can't use this command"
    return None


async def send_to_log(client, channel_id, code, name, error):
    text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    file = discord.File(io.BytesIO(text.encode()), "error.txt")
    try:
        channel = client.get_partial_messageable(channel_id)
        await channel.send(f"{name} crashed, code `{code}`", file=file)
    except discord.HTTPException as problem:
        log.warning("could not send the crash to your log channel: %s", problem)


async def report(interaction, error, name):
    settings = get_settings(interaction.client)
    error = unwrap(error)
    message = pick_message(error)
    code = None

    if not isinstance(error, checks):
        code = secrets.token_hex(2)
        log.error("%s crashed (code %s)", name, code, exc_info=error)
    if message is None:
        message = f"{settings['message']} (code {code})"

    try:
        await reply(interaction, message, ephemeral=True)
    except (discord.HTTPException, discord.InteractionResponded):
        log.warning("could not tell the user about the error")

    if code and settings["log_channel"]:
        await send_to_log(interaction.client, settings["log_channel"], code, name, error)


def handle_errors(tree):
    async def on_error(interaction, error):
        command = interaction.command
        if command and command._has_any_error_handlers():
            return
        name = command.qualified_name if command else "unknown command"
        await report(interaction, error, name)

    tree.error(on_error)


def handle_hybrid(bot):
    old = getattr(bot, "on_command_error", None)
    if getattr(old, "__func__", None) is not commands.Bot.on_command_error:
        return

    async def on_command_error(ctx, error):
        handled = bot.extra_events.get("on_command_error")
        if ctx.command and ctx.command.has_error_handler():
            handled = True
        if ctx.cog and ctx.cog.has_error_handler():
            handled = True
        if ctx.interaction is None or handled:
            return await old(ctx, error)

        name = ctx.command.qualified_name if ctx.command else "unknown command"
        await report(ctx.interaction, error, name)

    bot.on_command_error = on_command_error
