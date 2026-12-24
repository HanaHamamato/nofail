import asyncio
import unittest

import nofail
from fakes import FakeInteraction

clicks = []


@nofail.button("mine:{user}", owner="user")
async def mine(interaction, user: int):
    clicks.append(user)


@nofail.button("slow:{number}")
async def slow(interaction, number: int):
    await asyncio.sleep(0.1)
    clicks.append(number)


@nofail.button("once:{number}", once=True)
async def once(interaction, number: int):
    clicks.append(number)


@nofail.button("broken:{number}", once=True)
async def broken(interaction, number: int):
    print(1 / 0)


class ButtonTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        clicks.clear()

    async def click(self, button, interaction):
        nofail.view(button)
        await button.callback(interaction)

    async def test_id(self):
        self.assertEqual(mine(user=5).custom_id, "nf:mine:5")

    async def test_owner_can_click(self):
        await self.click(mine(user=1), FakeInteraction(user_id=1))
        self.assertEqual(clicks, [1])

    async def test_other_people_cant(self):
        interaction = FakeInteraction(user_id=2)
        await self.click(mine(user=1), interaction)
        self.assertEqual(clicks, [])
        self.assertEqual(interaction.response.sent, ["this isn't yours"])

    async def test_double_click(self):
        button = slow(number=3)
        nofail.view(button)
        await asyncio.gather(button.callback(FakeInteraction()), button.callback(FakeInteraction()))
        self.assertEqual(clicks, [3])

    async def test_once_turns_off(self):
        interaction = FakeInteraction()
        await self.click(once(number=4), interaction)
        self.assertEqual(interaction.response.disabled, [True])

    async def test_crash_gives_code(self):
        interaction = FakeInteraction()
        with self.assertLogs("nofail", "ERROR"):
            await self.click(broken(number=1), interaction)
        self.assertEqual(interaction.edits, [False])
        self.assertIn("(code ", interaction.followup.sent[0])


if __name__ == "__main__":
    unittest.main()
