import asyncio
import logging

import discord

from .defer import get_settings

log = logging.getLogger("nofail")

needs = {
    "on_member_join": ("members", "never runs"),
    "on_member_remove": ("members", "never runs"),
    "on_member_update": ("members", "never runs"),
    "on_presence_update": ("presences", "never runs"),
    "on_message": ("message_content", "will mostly see empty messages"),
}


def listens(client, event):
    if getattr(client, "extra_events", {}).get(event) or event in vars(client):
        return True
    for cls in type(client).__mro__:
        if cls.__module__.startswith("discord."):
            return False
        if event in vars(cls):
            return True
    return False


async def check_commands(tree):
    try:
        synced = {command.name for command in await tree.fetch_commands()}
    except discord.DiscordException as error:
        return [f"couldn't check your commands: {error}"]

    local = {command.name for command in tree.get_commands()}
    problems = []
    if local - synced:
        names = ", ".join(sorted(local - synced))
        problems.append(f"not synced globally (fine if you only sync to one server): {names}")
    if synced - local:
        names = ", ".join(sorted(synced - local))
        problems.append(f"discord still shows commands your code doesn't have: {names}")
    return problems


def check_log_channel(client):
    channel_id = get_settings(client)["log_channel"]
    if not channel_id:
        return []
    channel = client.get_channel(channel_id)
    if channel is None:
        return ["i can't see your log_channel, check the id"]
    allowed = channel.permissions_for(channel.guild.me)
    if not (allowed.view_channel and allowed.send_messages and allowed.attach_files):
        return ["i need view, send and attach files permissions in your log_channel"]
    return []


async def checkup(client, tree=None):
    tree = tree or client.tree
    problems = []
    for event, (intent, result) in needs.items():
        if listens(client, event) and not getattr(client.intents, intent):
            problems.append(f"you use {event} but the {intent} intent is off, so it {result}")

    problems += await check_commands(tree)
    problems += check_log_channel(client)

    for problem in problems:
        log.warning("checkup: %s", problem)
    return problems


def check_on_ready(client, tree, delay=10):
    if not hasattr(client, "add_listener"):
        return
    done = False

    async def on_ready():
        nonlocal done
        if done:
            return
        done = True
        await asyncio.sleep(delay)
        try:
            await checkup(client, tree)
        except Exception as error:
            log.warning("checkup failed: %s", error)

    client.add_listener(on_ready, "on_ready")
