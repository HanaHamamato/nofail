import logging
from types import SimpleNamespace

import discord

from .defer import answer, get_lock, is_private, original, remove_thinking, start_timer

log = logging.getLogger("nofail")


async def send_message(response, content=None, **options):
    interaction = response._parent
    async with get_lock(interaction):
        if "nofail" in interaction.extras:
            sent = await answer(interaction, content, options)
            return SimpleNamespace(resource=sent)
        if is_private(interaction):
            options["ephemeral"] = True
        return await response.nofail_send_message(content, **options)


async def defer(response, **options):
    interaction = response._parent
    async with get_lock(interaction):
        state = interaction.extras.get("nofail")
        if state and not state["asked"]:
            state["asked"] = True
            state["private"] = state["private"] or options.get("ephemeral", False)
            return None
        if is_private(interaction):
            options["ephemeral"] = True
        return await response.nofail_defer(**options)


async def edit_message(response, **options):
    interaction = response._parent
    async with get_lock(interaction):
        state = interaction.extras.get("nofail")
        if not state or state["thinking"]:
            return await response.nofail_edit_message(**options)

        delete_after = options.pop("delete_after", None)
        message = await original(interaction, "edit_original_response")(**options)
        interaction.extras.pop("nofail", None)
        if delete_after is not None:
            await message.delete(delay=delete_after)
        return None


async def send_modal(response, modal):
    if "nofail" in response._parent.extras:
        log.warning("popup forms have to open right away, this command was too slow")
    return await response.nofail_send_modal(modal)


async def edit_original_response(interaction, **options):
    state = interaction.extras.get("nofail")
    if state:
        if state["private"] and not state["hidden"]:
            raise RuntimeError("this has to be private, put @nofail.private on the command")
        interaction.extras.pop("nofail")
    return await interaction.nofail_edit_original_response(**options)


class Followup:
    def __init__(self, interaction, webhook):
        self.interaction = interaction
        self.webhook = webhook

    def __getattr__(self, name):
        return getattr(self.webhook, name)

    async def send(self, content=None, **options):
        async with get_lock(self.interaction):
            if "nofail" in self.interaction.extras or is_private(self.interaction):
                return await answer(self.interaction, content, options)
        if content is not None:
            options["content"] = content
        return await self.webhook.send(**options)


def swap(target, name, new):
    setattr(target, "nofail_" + name, getattr(target, name))
    setattr(target, name, new)


def install():
    if hasattr(discord.InteractionResponse, "nofail_send_message"):
        return
    for new in (send_message, defer, edit_message, send_modal):
        swap(discord.InteractionResponse, new.__name__, new)
    swap(discord.Interaction, "edit_original_response", edit_original_response)


async def clean_up(interaction, task):
    async with get_lock(interaction):
        task.cancel()
        state = interaction.extras.get("nofail")
        waiting = state and state["thinking"] and not state["asked"]
        if not waiting and interaction.response.is_done():
            return

        if not interaction.command_failed:
            name = interaction.command.qualified_name if interaction.command else "unknown"
            log.warning("command %s finished without replying", name)

        if waiting:
            interaction.extras.pop("nofail")
            try:
                await remove_thinking(interaction)
            except discord.HTTPException as error:
                log.warning("could not remove the thinking message: %s", error)


def auto_defer(tree, wait):
    install()
    old_call = tree._call

    async def call(interaction):
        if interaction.type is not discord.InteractionType.application_command:
            return await old_call(interaction)

        if isinstance(interaction, discord.Interaction):
            interaction._cs_followup = Followup(interaction, interaction.followup)

        task = start_timer(interaction, wait)
        await old_call(interaction)
        await clean_up(interaction, task)

    tree._call = call
