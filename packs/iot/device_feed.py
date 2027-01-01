"""Accept one device per feed. Bind its asset from verified broker permissions."""

from inspect import iscoroutine, iscoroutinefunction
from threading import Lock

from kit_adapters.common import identifier
from kit_adapters.mqtt import receive
from kit_adapters.twin import MAX_SAFE


class DeviceFeed:
    """Single consumer. For multiple workers use transactional per-asset revisions."""

    def __init__(self, asset, last_revision=0):
        self.asset = identifier(asset)
        if type(last_revision) is not int or not 0 <= last_revision <= MAX_SAFE:
            raise ValueError("Invalid starting revision")
        self.revision = last_revision
        self._writing = Lock()

    def consume(self, message, persist):
        """The synchronous writer must commit before returning None or True."""
        if not self._writing.acquire(blocking=False):
            raise RuntimeError("A write is already in progress for this feed")
        try:
            event = receive(message, self.asset, self.revision)
            if iscoroutinefunction(persist):
                raise TypeError("Use a synchronous persistence callback")
            result = persist(event.copy())
            if result is False:
                raise RuntimeError("Reading was not persisted")
            if result is not None and result is not True:
                if iscoroutine(result):
                    result.close()
                raise TypeError("Persist synchronously and return None or True after commit")
            self.revision = event["revision"]
            return event
        finally:
            self._writing.release()
