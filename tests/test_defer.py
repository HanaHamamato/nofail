import asyncio
import unittest

from fakes import FakeInteraction
from nofail.defer import reply
from nofail.patch import auto_defer


class FakeTree:
    def __init__(self, command):
        self.command = command

    async def _call(self, interaction):
        await self.command(interaction)


async def fast(interaction):
    await reply(interaction, "done")


async def slow(interaction):
    await asyncio.sleep(0.2)
    await reply(interaction, "done")


async def silent(interaction):
    await asyncio.sleep(0.2)


class DeferTest(unittest.IsolatedAsyncioTestCase):
    async def run_command(self, command):
        tree = FakeTree(command)
        auto_defer(tree, 0.05)
        interaction = FakeInteraction()
        await tree._call(interaction)
        return interaction

    async def test_fast_command(self):
        interaction = await self.run_command(fast)
        self.assertEqual(interaction.response.sent, ["done"])

    async def test_slow_command(self):
        interaction = await self.run_command(slow)
        self.assertEqual(interaction.response.type, "deferred")
        self.assertEqual(interaction.followup.sent, ["done"])

    async def test_no_stuck_thinking(self):
        with self.assertLogs("nofail", "WARNING"):
            interaction = await self.run_command(silent)
        self.assertTrue(interaction.removed)


if __name__ == "__main__":
    unittest.main()
