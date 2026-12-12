"""Publish the N11B ticket once on a held Windows staging directory."""
import os
from pathlib import Path
import tempfile
import time


class PublicationUnconfirmed(RuntimeError):
    """The final filename may already be visible. Retain the reservation."""


def publish(directory, raw, verify_current, deadline):
    """verify_current checks the same R4 records and same held original process."""
    stage = Path(directory)
    if os.name != "nt" or not stage.is_absolute() or stage.drive != "O:" or not stage.is_dir():
        raise ValueError("N11B_TICKET_VOLUME")
    if type(raw) is not bytes or not 1 <= len(raw) <= 64 * 1024:
        raise ValueError("N11B_TICKET_PAYLOAD")
    target = stage/"ticket.json"

    def check():
        if time.monotonic() >= deadline:
            raise TimeoutError("N11B_TICKET_DEADLINE")
        verify_current()
        if time.monotonic() >= deadline:
            raise TimeoutError("N11B_TICKET_DEADLINE")

    check()
    fd, pending_name = tempfile.mkstemp(prefix=".n11b-ticket-", suffix=".pending", dir=stage)
    pending = Path(pending_name)
    published = False
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if pending.read_bytes() != raw:
            raise ValueError("N11B_PENDING_READBACK")
        check()
        # Windows rename on this same directory fails when the destination exists.
        os.rename(pending, target)
        published = True
        try:
            if target.read_bytes() != raw:
                raise ValueError("N11B_TICKET_READBACK")
            check()
        except Exception as error:
            raise PublicationUnconfirmed("N11B_TICKET_PUBLICATION_UNCONFIRMED") from error
    finally:
        if not published:
            pending.unlink(missing_ok=True)
    return target