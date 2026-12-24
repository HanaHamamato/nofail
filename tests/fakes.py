from types import SimpleNamespace

import discord


class FakeResponse:
    def __init__(self):
        self.type = None
        self.sent = []
        self.embeds = []
        self.disabled = []

    def is_done(self):
        return self.type is not None

    async def defer(self, thinking=False, ephemeral=False):
        self.type = "deferred"

    async def send_message(self, content=None, **options):
        self.type = "message"
        self.sent.append(content)
        self.embeds.append(options.get("embed"))

    async def edit_message(self, view):
        self.type = "edit"
        buttons = view.to_components()[0]["components"]
        self.disabled.append(buttons[0].get("disabled", False))


class FakeFollowup:
    def __init__(self):
        self.sent = []
        self.private = []

    async def send(self, content=None, **options):
        self.sent.append(content)
        self.private.append(options.get("ephemeral", False))


class FakeInteraction:
    type = discord.InteractionType.application_command
    command = None
    command_failed = False

    def __init__(self, user_id=1):
        self.extras = {}
        self.response = FakeResponse()
        self.followup = FakeFollowup()
        self.user = SimpleNamespace(id=user_id)
        self.message = SimpleNamespace(id=10)
        self.client = SimpleNamespace()
        self.edits = []
        self.removed = False

    async def original_response(self):
        return SimpleNamespace(flags=SimpleNamespace(loading=True))

    async def delete_original_response(self):
        self.removed = True

    async def edit_original_response(self, view=None, content=None):
        if view:
            buttons = view.to_components()[0]["components"]
            self.edits.append(buttons[0].get("disabled", False))
