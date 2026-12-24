from .buttons import button, register, view
from .checkup import check_on_ready, checkup
from .confirm import confirm
from .defer import edit, private, reply
from .errors import handle_errors, handle_hybrid
from .freeze import watch
from .menus import menu
from .pages import pages
from .patch import auto_defer

__all__ = ["button", "checkup", "confirm", "edit", "menu", "pages", "private", "protect", "reply", "view"]


def protect(bot, wait=2.0, message="something broke, try again", log_channel=None, freeze=1.0, checkup=True):
    tree = getattr(bot, "tree", bot)
    client = tree.client
    client.nofail_settings = {"wait": wait, "message": message, "log_channel": log_channel}
    register(client)

    if not getattr(tree, "nofail_ready", False):
        tree.nofail_ready = True
        auto_defer(tree, wait)
        handle_errors(tree)
        handle_hybrid(client)
        if checkup:
            check_on_ready(client, tree)

    if freeze:
        watch(client, freeze)
