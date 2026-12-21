"""Built-in capability extensions registered in the shared SDK inventory."""

from threading import RLock

_lock = RLock()
_loaded = False
_packaged: dict = {}


def load() -> None:
    global _loaded
    with _lock:
        if _loaded:
            return
        from balaji.mcp.sdk import inventory

        before = {tool.id for tool in inventory.all()}
        from . import browser, documents, memory, scopedfs

        scopedfs.register()
        from balaji.platforms import current

        current().desktop.register_capabilities()
        memory.register()
        documents.register()
        browser.register()
        from balaji import scheduler

        scheduler.register()
        _packaged.update({tool.id: tool for tool in inventory.all() if tool.id not in before})
        _loaded = True


def is_packaged(tool) -> bool:
    return _packaged.get(tool.id) is tool
