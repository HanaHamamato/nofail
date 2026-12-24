import asyncio
import time
import unittest
from types import SimpleNamespace

from nofail.freeze import watch


class FreezeTest(unittest.IsolatedAsyncioTestCase):
    async def test_shows_the_line(self):
        loop = asyncio.get_running_loop()
        loop.slow_callback_duration = 5
        watch(SimpleNamespace(loop=loop), 0.1)
        await asyncio.sleep(0.3)
        with self.assertLogs("nofail", "WARNING") as logs:
            time.sleep(0.6)
            await asyncio.sleep(0.8)
        self.assertIn("time.sleep(0.6)", logs.output[0])


if __name__ == "__main__":
    unittest.main()
