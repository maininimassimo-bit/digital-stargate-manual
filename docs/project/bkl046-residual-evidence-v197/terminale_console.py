"""Accept one terminal marker from the bound original process's console transcript."""
from hashlib import sha256
import re

PREFIX = "DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2"
MARKER = re.compile(
    rf"{PREFIX} ([a-f0-9]{{8}}-[a-f0-9]{{4}}-[a-f0-9]{{4}}-[a-f0-9]{{4}}-[a-f0-9]{{12}})"
    r" ([a-f0-9]{64}) ([a-f0-9]{64}) ([a-f0-9]{64})"
)


def terminal_pin(transcript, directory, expected, verify_live_original, read_stable):
    if len(transcript) > 1024 * 1024:
        raise ValueError("terminal transcript exceeds limit")
    lines = [line for line in transcript.splitlines() if PREFIX in line]
    if len(lines) != 1 or (marker := MARKER.fullmatch(lines[0])) is None:
        raise ValueError("expected one exact terminal marker")
    reservation, descriptor, binding, pin = marker.groups()
    if (reservation, descriptor, binding) != tuple(
        expected[key] for key in ("reservation", "descriptorSha256", "bindingSha256")
    ):
        raise ValueError("terminal marker belongs to a different request")
    if verify_live_original() != expected["generation"]:
        raise ValueError("original authority changed before terminal readback")
    raw, _ = read_stable(directory / "terminal.json", limit=4096)
    if sha256(raw).hexdigest() != pin:
        raise ValueError("terminal marker does not match receipt bytes")
    if verify_live_original() != expected["generation"]:
        raise ValueError("original authority changed after terminal readback")
    return pin
