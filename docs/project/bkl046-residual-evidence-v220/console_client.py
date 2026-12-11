"""Call the pinned Node console client from the original Python parent."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import time


def observer(policy, subject):
    console = dict(policy["console"])
    node = Path(policy["node"])
    wire = Path(policy["consoleWire"])
    if sha256(node.read_bytes()).hexdigest() != policy["nodeSha256"]:
        raise ValueError("console Node runtime changed")
    if sha256(wire.read_bytes()).hexdigest() != subject["memberSha256"]["runtime/console_wire.cjs"]:
        raise ValueError("console wire code changed")
    helper = wire.with_name("console_firmata.cjs")
    if sha256(helper.read_bytes()).hexdigest() != subject["memberSha256"]["runtime/console_firmata.cjs"]:
        raise ValueError("console signed packet code changed")
    if console["subjectSha256"] != policy["subjectSha256"]:
        raise ValueError("console enrollment differs from launch subject")

    used = False

    def read(owned,binding):
        nonlocal used
        if used:
            raise ValueError("console request already consumed")
        used = True
        now = time.time_ns()//1_000_000
        ticket = dict(hwnd=str(owned["hwnd"]), identity=owned, context=binding,
                      started=now, expires=now+15000)
        request = json.dumps(dict(policy=console,ticket=ticket)).encode()
        result = subprocess.run([str(node),str(wire)],input=request,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,timeout=18,creationflags=subprocess.CREATE_NO_WINDOW,
            env={k:v for k,v in os.environ.items() if k.upper() not in {"NODE_OPTIONS","NODE_PATH"}})
        if result.returncode!=0 or not 0<len(result.stdout)<=100000:
            raise ValueError("signed console observation unavailable")
        return json.loads(result.stdout)

    return read
