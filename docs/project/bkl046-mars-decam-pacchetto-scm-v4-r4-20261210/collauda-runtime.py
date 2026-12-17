from hashlib import sha256
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).parent
bridge = runpy.run_path(str(ROOT / "ponte.py"))
calls = []
now = [0.0]


def winerror(code):
    error = OSError(str(code))
    error.winerror = code
    return error


def service():
    calls.append("scm")


def handle():
    calls.append("open")
    if calls.count("open") < 3:
        raise winerror(5)
    return "retained"


def delay(seconds):
    now[0] += seconds


assert bridge["await_process"](handle, service, clock=lambda: now[0], delay=delay) == "retained"
assert calls == ["scm", "open"] * 3


def refuse(callback, code):
    try:
        callback()
    except OSError as error:
        assert error.winerror == code
    else:
        raise AssertionError(code)


def denied():
    raise winerror(5)


def other():
    raise winerror(6)


refuse(lambda: bridge["await_process"](denied, service, timeout=.1, clock=lambda: now[0], delay=delay), 5)
previous = now[0]
refuse(lambda: bridge["await_process"](other, service, clock=lambda: now[0], delay=delay), 6)
assert now[0] == previous
r3 = runpy.run_path(str(ROOT.parent / "BKL046-MARS-DECam-Pacchetto-SCM-V4-R3-20261210/collauda.py"))
for name, key in (("runtime.zip", "ARCHIVE_SHA"), ("manifest-runtime.json", "MANIFEST_SHA")):
    assert sha256((ROOT / name).read_bytes()).hexdigest() == r3[key]
r3["main"]()
