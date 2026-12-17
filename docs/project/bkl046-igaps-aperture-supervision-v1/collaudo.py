"""Replay the generated aperture seal through the supervisor on a window fixture."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), sys.argv[1]]
from native_parent import NativeParent
import supervisor_ui
import terminal_console
from terminal_contract import SCOPE, marker, verify_seal

raw = Path(sys.argv[2]).read_bytes()
record = json.loads(raw)
context = {key: record[key] for key in SCOPE}
identity = dict(pid=5530, creationFiletime="134400000010000002", sessionId=1, windowId="0x123")
context.update(originalParent={key: record[key] for key in ("pid", "creationFiletime")},
               process=identity, sealSha256=sha256(raw).hexdigest())
line = marker(context)
verify_seal(raw, context)
frame = b"fixture-window-image"
sent = datetime(2026, 11, 30, tzinfo=timezone.utc)
birth = ((sent + timedelta(seconds=1) - supervisor_ui.EPOCH).days * 86400 +
         (sent + timedelta(seconds=1) - supervisor_ui.EPOCH).seconds) * 10_000_000


def run(mode):
    seen = []
    exit_sent = False
    reads = 0

    class Window:
        def __init__(self, original):
            assert original is child
            self.identity = dict(pid=identity["pid"], creationFiletime=identity["creationFiletime"],
                                 session=identity["sessionId"], hwnd=int(identity["windowId"], 16))

        def verify_live(self):
            assert not exit_sent

        def capture_bmp(self, *, timeout):
            seen.append("capture")
            return frame

        def request_close_once(self):
            nonlocal exit_sent
            assert not exit_sent
            exit_sent = True
            seen.append("close")

    class Child:
        def wait(self, timeout):
            assert exit_sent
            seen.append("exit")
            return dict(pid=identity["pid"], creationFiletime=identity["creationFiletime"],
                        exited=mode != "exit-uncertain", exitCode=0,
                        observationExpired=mode == "exit-uncertain", exitFiletime=str(birth))

    def seal():
        nonlocal reads
        reads += 1
        if mode == "seal-before-close" and "authorize-close" in seen:
            return raw + b" "
        return raw

    def title(hwnd, buffer, size):
        assert hwnd == int(identity["windowId"], 16)
        buffer.value = "Fixture"
        return len(buffer.value)

    def console(bound, title):
        snapshot = bound.window_snapshot(lambda current: current == title)
        seen.append("console")
        candidates = [line]
        if mode == "foreign-marker":
            candidates = [line.replace(context["reservation"], context["requestId"])]
        if mode == "duplicate-marker":
            candidates = [line + "\n" + line]
        if mode == "native-fault":
            candidates = [line + "\nPCL Win32 system exception"]
        if mode == "changed-console" and seen.count("console") == 2:
            candidates = [line + "\nchanged"]
        return snapshot, candidates

    def allow(action, payload):
        assert action == "CLOSE"
        assert payload["sealSha256"] == context["sealSha256"]
        assert payload["captureSha256"] == sha256(frame).hexdigest()
        assert all(payload[key] == identity[key] for key in identity)
        assert payload["reservation"] == context["reservation"]
        seen.append("authorize-close")
        return mode != "close-denied"

    child = Child()
    supervisor_ui.BoundedOwnedWindow = Window
    supervisor_ui.Windows = lambda: SimpleNamespace(u=SimpleNamespace(IsWindow=lambda hwnd: False))
    supervisor_ui.utc = lambda: sent.isoformat()
    terminal_console.get_title = title
    terminal_console.read_owned_text = console
    binding = {key: context[key] for key in (*SCOPE, "originalParent")}
    parent = NativeParent(here,binding,lambda: binding,allow,None)
    parent.original = child
    parent.identity = identity
    parent.state = "SELECTED"
    result = None
    error = None
    attempt = deepcopy(context)
    if mode == "wrong-parent":
        attempt["originalParent"]["pid"] += 1
    try:
        result = parent.terminal(attempt,seal)
    except (ValueError, RuntimeError) as failure:
        error = str(failure)
    if mode == "success":
        assert error is None and parent.state == "NATIVE_EXITED" and reads == 4
        assert result["console"] == line.encode() and result["frame"] == frame
        assert result["exit"]["sameHandle"] and result["exit"]["normalClose"]
        assert seen == ["console","capture","console","authorize-close","console","close","exit"]
    else:
        expected = {
            "foreign-marker":"IGAPS_APERTURE_CONSOLE_WRONG_OR_DUPLICATE_MARKER",
            "duplicate-marker":"IGAPS_APERTURE_CONSOLE_WRONG_OR_DUPLICATE_MARKER",
            "native-fault":"IGAPS_APERTURE_CONSOLE_FAULT",
            "changed-console":"IGAPS_CONSOLE_CHANGED_DURING_CAPTURE",
            "close-denied":"IGAPS_PARENT_CLOSE_DENIED",
            "seal-before-close":"IGAPS_APERTURE_TERMINAL_SEAL_PIN",
            "exit-uncertain":"IGAPS_UI_EXIT_UNCONFIRMED",
            "wrong-parent":"IGAPS_PARENT_TERMINAL_BINDING",
        }
        assert error == expected[mode] and parent.state == "HOLD", (mode,error)
        assert seen.count("close") == int(mode == "exit-uncertain")
    return dict(mode=mode, state=parent.state, events=seen, error=error)


modes = ("success","foreign-marker","duplicate-marker","native-fault","changed-console",
         "close-denied","seal-before-close","exit-uncertain","wrong-parent")
print(json.dumps(dict(results=[run(mode) for mode in modes], hardwareWindowEmulated=True,
                      canonicalAdmissionRequested=False, pixInsightStarted=False),indent=2))
