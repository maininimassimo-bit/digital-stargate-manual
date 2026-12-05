"""Derive and verify the visual receipt marker for the N11B console."""
from hashlib import sha256
import re
from uuid import UUID


PIN = re.compile(r"[0-9a-f]{64}")
VISUAL = re.compile(r"DSG [0-9]{6} [0-9]{6} [0-9]{6}")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def derive(reservation, entry_sha256, receipt_sha256):
    try:
        scope = UUID(reservation)
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError("N11B_VISUAL_RESERVATION") from error
    need(str(scope) == reservation and scope.version == 4, "N11B_VISUAL_RESERVATION")
    need(all(type(item) is str and PIN.fullmatch(item) for item in (entry_sha256, receipt_sha256)),
         "N11B_VISUAL_DIGEST")
    raw = "\n".join(("BKL046-N11B-VISUAL-V1", reservation, entry_sha256, receipt_sha256)).encode("ascii")
    digits = f"{int.from_bytes(sha256(raw).digest()[:8], 'big') % 10**18:018d}"
    return f"DSG {digits[:6]} {digits[6:12]} {digits[12:]}"


def verify(transcript, visual_lines, expected):
    """Call after verification of the full transcript and the original window."""
    need(type(expected) is str and VISUAL.fullmatch(expected), "N11B_VISUAL_EXPECTED")
    need(type(transcript) is bytes and 0 < len(transcript) <= 262144, "N11B_VISUAL_TRANSCRIPT")
    lines = transcript.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
    logged = [line[line.index("DSG "):] for line in lines if "DSG " in line]
    need(logged == [expected], "N11B_VISUAL_TRANSCRIPT_BINDING")
    need(isinstance(visual_lines, (tuple, list)) and 0 < len(visual_lines) <= 4096
         and all(type(line) is str and len(line) <= 4096 for line in visual_lines), "N11B_VISUAL_LINES")
    visual = [line for line in visual_lines if line.startswith("DSG ")]
    need(visual == [expected], "N11B_VISUAL_WINDOW_BINDING")
    return True
