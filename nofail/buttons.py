import inspect
import re

import discord

from .defer import defer_now, get_settings, mark, reply, start_timer
from .errors import report
from .patch import install

registry = {}
clients = []
running = set()


def make_regex(pattern):
    regex = "nf:"
    for index, part in enumerate(re.split(r"\{(\w+)\}", pattern)):
        regex += f"(?P<{part}>[^:]+)" if index % 2 else re.escape(part)
    return regex


def make_id(pattern, names, values):
    if set(values) != set(names):
        raise ValueError(f"{pattern} needs these: {', '.join(names) or 'nothing'}")
    if any(not value or ":" in value for value in values.values()):
        raise ValueError("values can't be empty or have : in them")
    custom_id = "nf:" + pattern.format(**values)
    if len(custom_id) > 100:
        raise ValueError("id is too long, discord allows 100 characters")
    return custom_id


async def run(component, interaction, func, numbers, once, picked):
    if once:
        component.item.disabled = True
        await interaction.response.edit_message(view=component.view)
        mark(interaction, thinking=False)
    else:
        start_timer(interaction, get_settings(interaction.client)["wait"], thinking=False)

    try:
        values = {k: int(v) if k in numbers else v for k, v in component.fields.items()}
        args = [picked(component.item)] if picked else []
        await func(interaction, *args, **values)
    except Exception as error:
        if once:
            component.item.disabled = False
            await interaction.edit_original_response(view=component.view)
        await report(interaction, error, func.__name__)
    else:
        await defer_now(interaction, thinking=False)


def persistent(pattern, func, kind, build, owner=None, once=False, picked=None):
    install()
    names = re.findall(r"\{(\w+)\}", pattern)
    regex = make_regex(pattern)
    if owner and owner not in names:
        raise ValueError(f"owner is {owner} but {pattern} doesn't have it")

    shape = re.sub(r"\?P<\w+>", "", regex)
    full_name = f"{func.__module__}.{func.__qualname__}"
    if shape in registry and registry[shape][0] != full_name:
        raise ValueError(f"{pattern} looks the same as another button or menu")

    params = inspect.signature(func).parameters
    numbers = {n for n in names if n in params and params[n].annotation in (int, "int")}

    class Component(discord.ui.DynamicItem[kind], template=regex):
        def __init__(self, fields, item=None, extra=None):
            if item is None:
                item = build(make_id(pattern, names, fields), **(extra or {}))
            super().__init__(item)
            self.fields = fields

        @classmethod
        async def from_custom_id(cls, interaction, item, match):
            return cls(match.groupdict(), item)

        async def callback(self, interaction):
            if owner and self.fields[owner] != str(interaction.user.id):
                await reply(interaction, "this isn't yours", ephemeral=True)
                return

            user = None if once else interaction.user.id
            key = (interaction.message.id, self.custom_id, user)
            if key in running:
                await interaction.response.defer()
                return

            running.add(key)
            try:
                await run(self, interaction, func, numbers, once, picked)
            finally:
                running.discard(key)

    registry[shape] = (full_name, Component)
    for client in clients:
        client.add_dynamic_items(Component)

    def make(**values):
        extra = {}
        if picked and "options" in values:
            extra["options"] = values.pop("options")
        return Component({k: str(v) for k, v in values.items()}, extra=extra)

    return make


def button(pattern, label=None, style=discord.ButtonStyle.grey, emoji=None, owner=None, once=False):
    def decorator(func):
        text = label or func.__name__.replace("_", " ")

        def build(custom_id):
            return discord.ui.Button(label=text, style=style, emoji=emoji, custom_id=custom_id)

        return persistent(pattern, func, discord.ui.Button, build, owner, once)

    return decorator


def view(*items):
    result = discord.ui.View(timeout=None)
    for item in items:
        result.add_item(item)
    return result


def register(client):
    if client not in clients:
        clients.append(client)
    if registry:
        client.add_dynamic_items(*(item for _, item in registry.values()))
