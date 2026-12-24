import asyncio
import logging

import discord

log = logging.getLogger("nofail")
tasks = set()
defaults = {"wait": 2.0, "message": "something broke, try again", "log_channel": None}
updates = (
    discord.InteractionResponseType.deferred_message_update,
    discord.InteractionResponseType.message_update,
)


def get_settings(client):
    return getattr(client, "nofail_settings", defaults)


def get_lock(interaction):
    return interaction.extras.setdefault("nofail_lock", asyncio.Lock())


def private(func):
    getattr(func, "callback", func).nofail_private = True
    return func


def is_private(interaction):
    command = getattr(interaction, "command", None)
    return getattr(getattr(command, "callback", None), "nofail_private", False)


def original(target, name):
    return getattr(target, "nofail_" + name, None) or getattr(target, name)


def mark(interaction, thinking, hidden=False):
    interaction.extras["nofail"] = {"thinking": thinking, "hidden": hidden, "private": hidden, "asked": False}


async def defer_now(interaction, thinking=True):
    async with get_lock(interaction):
        if interaction.response.is_done():
            return
        hidden = thinking and is_private(interaction)
        try:
            await original(interaction.response, "defer")(thinking=thinking, ephemeral=hidden)
        except (discord.HTTPException, discord.InteractionResponded) as error:
            log.warning("could not defer: %s", error)
            return
        mark(interaction, thinking, hidden)


async def defer_later(interaction, wait, thinking):
    await asyncio.sleep(wait)
    await defer_now(interaction, thinking)


def start_timer(interaction, wait, thinking=True):
    task = asyncio.create_task(defer_later(interaction, wait, thinking))
    tasks.add(task)
    task.add_done_callback(tasks.discard)
    return task


async def remove_thinking(interaction):
    first = await interaction.original_response()
    if first.flags.loading:
        await original(interaction, "edit_original_response")(content="ok")
        await interaction.delete_original_response()


async def follow_up(interaction, state, content, options):
    delete_after = options.pop("delete_after", None)
    options.pop("wait", None)
    options = {key: value for key, value in options.items() if value is not None}
    if content is not None:
        options["content"] = content

    if is_private(interaction) or (state and state["private"]):
        options["ephemeral"] = True
    if state and state["thinking"] and not state["hidden"] and options.get("ephemeral"):
        await remove_thinking(interaction)

    webhook = getattr(interaction.followup, "webhook", interaction.followup)
    sent = await webhook.send(wait=True, **options)

    if delete_after is not None:
        await sent.delete(delay=delete_after)
    return sent


async def answer(interaction, content, options):
    state = interaction.extras.pop("nofail", None)
    try:
        return await follow_up(interaction, state, content, options)
    except Exception:
        if state:
            interaction.extras["nofail"] = state
        raise


async def reply(interaction, content=None, **options):
    async with get_lock(interaction):
        if interaction.response.is_done():
            return await answer(interaction, content, options)
        if is_private(interaction):
            options["ephemeral"] = True
        await original(interaction.response, "send_message")(content, **options)
        return None


async def edit(interaction, **options):
    async with get_lock(interaction):
        if not interaction.response.is_done():
            await original(interaction.response, "edit_message")(**options)
            return
        if interaction.response.type in updates:
            await original(interaction, "edit_original_response")(**options)
        else:
            await interaction.message.edit(**options)
        interaction.extras.pop("nofail", None)
