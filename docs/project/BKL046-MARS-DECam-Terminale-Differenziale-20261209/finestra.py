"""Use the pinned Windows capture and ordinary-close helper for the differential plan."""

from base64 import b64encode
import ctypes
import json
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep

from terminale import OPERATION, digest
from trasporto import canonical, require


SOURCE = Path("O:/BKL046-MARS-DECam-Gaia-chiusura-v1/finestra.ps1")
SOURCE_SHA = "c84f92f077ed0492c81d9ab078ec62e24d8ad6c16d39d4808adc212504565450"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def window_call(ticket, frame, *, close):
    source = SOURCE.read_bytes()
    require(digest(source) == SOURCE_SHA and ticket["operation"] == OPERATION, "DECAM_WINDOW_HELPER_PIN")
    script = source.decode("utf-8-sig")
    anchor = "$id = Get-Content -LiteralPath $Ticket -Raw | ConvertFrom-Json"
    old = "BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
    marker = "    $pinned = [ordered]@{"
    require(script.count(anchor) == script.count(old) == script.count(marker) == 1, "DECAM_WINDOW_HELPER_ANCHOR")
    released = (
        '    if (Test-Path -LiteralPath (Join-Path $id.registry "$reservation-released.json")) {\n'
        "        throw 'MARS_WINDOW_R4_RELEASED'\n"
        "    }\n"
    )
    script = script.replace(old, OPERATION).replace(marker, released + marker)
    script = script.replace(anchor, "$id = " + quote(canonical(ticket).decode("ascii")) + " | ConvertFrom-Json")
    command = "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n& {\n" + script + "\n}"
    command += " -Mode " + ("Close" if close else "Capture") + " -Png " + quote(frame)
    command += " -Ticket " + quote(frame.with_name("close-ticket.json"))
    encoded = b64encode(command.encode("utf-16le")).decode("ascii")
    result = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=12,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        reason = re.search(rb"(?:MARS_WINDOW|QT_WINDOW|QT_CLOSE)_[A-Z_]+", result.stderr)
        raise ValueError(reason[0].decode("ascii") if reason else "DECAM_WINDOW_HELPER")
    return json.loads(result.stdout)


def wait_window_gone(hwnd, seconds=4):
    exists = ctypes.WinDLL("user32").IsWindow
    exists.argtypes = [ctypes.c_void_p]
    exists.restype = ctypes.c_int
    end = monotonic()+seconds
    while exists(hwnd) and monotonic() < end:
        sleep(.05)
    return not exists(hwnd)
