import unittest

import discord
from discord.ext import commands

import nofail
from fakes import FakeInteraction
from nofail.defer import is_private, mark
from nofail.patch import install


def slow_interaction():
    install()
    interaction = FakeInteraction()
    interaction.response = discord.InteractionResponse(interaction)
    interaction.response._response_type = discord.InteractionResponseType.deferred_channel_message
    mark(interaction, thinking=True)
    return interaction


class PatchTest(unittest.IsolatedAsyncioTestCase):
    async def test_normal_code_works(self):
        interaction = slow_interaction()
        await interaction.response.send_message("hi")
        self.assertEqual(interaction.followup.sent, ["hi"])
        self.assertFalse(interaction.removed)

    async def test_private_stays_private(self):
        interaction = slow_interaction()
        await interaction.response.send_message("secret", ephemeral=True)
        self.assertEqual(interaction.followup.private, [True])
        self.assertTrue(interaction.removed)

    async def test_replying_twice_still_errors(self):
        interaction = slow_interaction()
        await interaction.response.send_message("one")
        with self.assertRaises(discord.InteractionResponded):
            await interaction.response.send_message("two")

    async def test_private_works_in_any_order(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())

        @nofail.private
        @bot.tree.command()
        async def above(interaction):
            pass

        @bot.tree.command()
        @nofail.private
        async def below(interaction):
            pass

        for command in (above, below):
            interaction = FakeInteraction()
            interaction.command = command
            self.assertTrue(is_private(interaction))


if __name__ == "__main__":
    unittest.main()
