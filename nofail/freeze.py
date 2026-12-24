import asyncio
import logging
import os
import sys
import sysconfig
import threading
import time
import traceback

log = logging.getLogger("nofail")
stdlib = os.path.normcase(sysconfig.get_paths()["stdlib"])
here = os.path.normcase(os.path.dirname(__file__) + os.sep)


def is_library(path):
    path = os.path.normcase(path)
    return path.startswith((stdlib, here, "<")) or "site-packages" in path or "dist-packages" in path


def find_line(thread_id):
    frame = sys._current_frames().get(thread_id)
    if frame is None:
        return "somewhere i can't see"
    stack = traceback.extract_stack(frame)
    mine = [line for line in stack if not is_library(line.filename)]
    last = (mine or stack)[-1]
    return f"{last.filename} line {last.lineno}: {last.line}"


def check_forever(client, limit):
    thread_id = None

    def ping(done):
        nonlocal thread_id
        thread_id = threading.get_ident()
        done.set()

    while True:
        time.sleep(0.1)
        loop = getattr(client, "loop", None)
        if not isinstance(loop, asyncio.AbstractEventLoop) or not loop.is_running():
            continue

        done = threading.Event()
        start = time.monotonic()
        try:
            loop.call_soon_threadsafe(ping, done)
        except RuntimeError:
            continue

        if done.wait(limit) or not loop.is_running() or thread_id is None:
            continue

        log.warning("your bot is frozen at %s", find_line(thread_id))
        while loop.is_running() and not done.wait(0.5):
            pass
        if done.is_set():
            log.warning("unfrozen after %.1f seconds", time.monotonic() - start)


def watch(client, limit):
    if getattr(client, "nofail_watching", False):
        return
    client.nofail_watching = True
    threading.Thread(target=check_forever, args=(client, limit), daemon=True).start()
