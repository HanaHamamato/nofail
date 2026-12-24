# nofail

stops your discord.py bot from just failing. slow commands, crashes, dead buttons.

## install

```
pip install git+https://github.com/HanaHamamato/nofail
```
or just:
```
pip install nofail
```

## start

```python
import nofail

nofail.protect(bot)
```

now keep writing commands like normal, even slow ones:

```python
@bot.tree.command()
async def slow(interaction):
    await asyncio.sleep(10)
    await interaction.response.send_message("done")
```

## new in 1.0

- your normal code just works now
- dropdown menus that survive restarts
- pages for long lists
- a checkup that tells you what's set up wrong
- `@nofail.private` for secret commands
- no more stuck "thinking..."
- hybrid commands get crash messages too

## private commands

```python
@bot.tree.command()
@nofail.private
async def secret(interaction):
    await asyncio.sleep(10)
    await interaction.response.send_message("only you can see this")
```

put this on slow commands that answer in private. without it people see "thinking..." for a second.

## buttons

```python
@nofail.button("close:{user}", label="close", owner="user")
async def close(interaction, user: int):
    await interaction.response.send_message("closed")

@bot.tree.command()
async def ticket(interaction):
    view = nofail.view(close(user=interaction.user.id))
    await interaction.response.send_message("your ticket", view=view)
```

- the stuff in `{}` gets saved inside the button, so it survives restarts
- `owner="user"` means only that user can click it
- `once=True` turns it off after one use. if it crashes it turns back on

## menus

```python
@nofail.menu("color:{user}", options=["red", "blue"], owner="user")
async def color(interaction, picked, user: int):
    await interaction.response.send_message(f"you picked {picked}")
```

send it with `nofail.view(color(user=interaction.user.id))`. use `multiple=True` to pick more than one, or `color(user=..., options=[...])` to change the options.

## pages and yes/no

```python
await nofail.pages(interaction, names, per_page=10, title="members")

if await nofail.confirm(interaction, "delete it?"):
    await nofail.reply(interaction, "gone")
```

## settings

```python
nofail.protect(bot, wait=1.5, message="oops", log_channel=123456789, freeze=2, checkup=False)
```

- `wait` is how long before it tells discord to hang on
- `message` is what people see when a command crashes
- `log_channel` is a channel id for crash reports. keep it private, errors can have secret stuff in them
- `freeze` tells you which line is freezing your bot after this many seconds. `None` turns it off
- `checkup` looks for setup mistakes 10 seconds after the bot starts

## good to know

- only buttons and menus made with nofail survive restarts
- waiting yes/no questions and pages don't survive restarts
- popup forms have to open right away, and `once` buttons can't open them
- the freeze detector only tells you, it can't unfreeze anything
- `@nofail.private` can't hide replies to `!` commands
- if you have your own `bot.tree.on_error`, set it after `protect`
- if you have your own `on_command_error`, hybrid crashes go to yours
- it changes a few discord.py functions under the hood, so a new discord.py version could break something. tested with 2.4.0 and 2.7.1

## try the example

put your bot token in an environment variable called `TOKEN` (and a channel id in `LOG_CHANNEL` if you want crash reports), then:

```
pip install .
python examples/bot.py
```

## tests

```
python -m unittest discover tests
```

## license

MIT
