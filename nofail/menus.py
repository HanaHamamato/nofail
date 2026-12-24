import discord

from .buttons import persistent


def menu(pattern, options=(), placeholder=None, multiple=False, owner=None, once=False):
    default = options

    def build(custom_id, options=default):
        choices = [o if isinstance(o, discord.SelectOption) else discord.SelectOption(label=str(o)) for o in options]
        if not choices:
            raise ValueError("a menu needs at least one option")
        most = len(choices) if multiple else 1
        return discord.ui.Select(custom_id=custom_id, placeholder=placeholder, options=choices, max_values=most)

    def picked(select):
        return list(select.values) if multiple else select.values[0]

    def decorator(func):
        return persistent(pattern, func, discord.ui.Select, build, owner, once, picked)

    return decorator
