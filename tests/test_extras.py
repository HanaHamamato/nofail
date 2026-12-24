import unittest

import discord

import nofail
from fakes import FakeInteraction
from nofail.checkup import listens

picks = []


@nofail.menu("food:{user}", options=["pizza", "soup"], owner="user")
async def food(interaction, picked, user: int):
    picks.append(picked)


class ExtrasTest(unittest.IsolatedAsyncioTestCase):
    async def test_menu_options(self):
        menu = food(user=1)
        self.assertEqual(menu.custom_id, "nf:food:1")
        self.assertEqual([option.label for option in menu.item.options], ["pizza", "soup"])

    async def test_menu_owner(self):
        interaction = FakeInteraction(user_id=2)
        menu = food(user=1)
        nofail.view(menu)
        await menu.callback(interaction)
        self.assertEqual(picks, [])
        self.assertEqual(interaction.response.sent, ["this isn't yours"])

    async def test_pages(self):
        interaction = FakeInteraction()
        await nofail.pages(interaction, range(25), per_page=10)
        embed = interaction.response.embeds[0]
        self.assertEqual(embed.footer.text, "page 1 of 3")
        self.assertEqual(embed.description.split("\n")[-1], "9")

    async def test_checkup_finds_events(self):
        client = discord.Client(intents=discord.Intents.default())
        self.assertFalse(listens(client, "on_member_join"))

        @client.event
        async def on_member_join(member):
            pass

        self.assertTrue(listens(client, "on_member_join"))


if __name__ == "__main__":
    unittest.main()
