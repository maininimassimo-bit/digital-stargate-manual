"""Publish verified review inputs, with the approval record as the commit point."""
from base64 import b64decode, b64encode
from contextlib import ExitStack
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import sys
from time import time_ns
from uuid import uuid4


INSTALL = Path("C:/ProgramData/DSG-DECam-V4/receipt-r5")
ACTIVATOR_PIN = "34133b967cb6adf08aa70ea5ca1d16f01f601d76d3b69ce1698cd4f19da680fe"
LIMITS = {"request": 262144, "approval": 8192, "policy": 4096, "verdict": 4096, "report": 8192}
MAX = 393216


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_activator(root):
    path = root / "admin/avvia.py"
    need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_nlink == 1,
         "DECAM_REVIEW_DELIVERY_ACTIVATOR_PATH")
    raw = path.read_bytes()
    need(digest(raw) == ACTIVATOR_PIN, "DECAM_REVIEW_DELIVERY_ACTIVATOR_PIN")
    scope = {"__name__": "pinned_review_delivery", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def decode_inputs(raw, decode):
    need(0 < len(raw) <= MAX, "DECAM_REVIEW_DELIVERY_LENGTH")
    packet = decode(raw)
    need(type(packet) is dict and set(packet) == set(LIMITS), "DECAM_REVIEW_DELIVERY_FIELDS")
    result = {}
    for key, limit in LIMITS.items():
        encoded = packet[key]
        need(type(encoded) is str and len(encoded) <= (limit + 2) // 3 * 4, "DECAM_REVIEW_DELIVERY_ENCODING")
        data = b64decode(encoded, validate=True)
        need(0 < len(data) <= limit and b64encode(data).decode() == encoded, "DECAM_REVIEW_DELIVERY_ENCODING")
        result[key] = data
    return result


def publish(entries, *, stable, write, fence, before=None):
    existing = {}
    for path, data, limit in entries:
        if os.path.lexists(path):
            record = stable(path, limit)
            need(record[0] == data, "DECAM_REVIEW_DELIVERY_COLLISION")
            existing[path] = record
    if entries[-1][0] in existing:
        need(len(existing) == len(entries), "DECAM_REVIEW_DELIVERY_APPROVAL_INCOMPLETE")
        fence()
        return "ALREADY_PRESENT"
    for path, data, limit in entries:
        fence()
        if before is not None:
            before(path)
        if path not in existing:
            pending = path.with_name("." + path.name + "-" + uuid4().hex)
            write(pending, data)
            need(stable(pending, limit)[0] == data, "DECAM_REVIEW_DELIVERY_READBACK")
            fence()
            pending.rename(path)
        need(stable(path, limit)[0] == data, "DECAM_REVIEW_DELIVERY_READBACK")
    return "STAGED"


def stage(root, raw, *, activation, observe, owner):
    layout, ops, tools, ship, access, _, _, service = activation["runtime"](root)
    stable = service["load"](service["STABLE"])["stable"]
    decode = service["decode"]
    inputs = decode_inputs(raw, decode)
    request, approval = inputs["request"], inputs["approval"]
    command = decode(request)
    need(type(command) is dict and command.get("role") in ("arb", "rq"), "DECAM_REVIEW_DELIVERY_ROLE")
    role, pin = command["role"], digest(request)
    folder = root / "roles" / role
    entries = [
        (root / "review-policy.json", inputs["policy"], LIMITS["policy"]),
        (folder / "approved" / (pin + ".verdict.json"), inputs["verdict"], LIMITS["verdict"]),
        (folder / "approved" / (pin + ".report.txt"), inputs["report"], LIMITS["report"]),
        (folder / "inbox" / (pin + ".json"), request, LIMITS["request"]),
        (folder / "approved" / (pin + ".json"), approval, LIMITS["approval"]),
    ]
    compartments = layout["compartments"](owner)
    with ExitStack() as stack:
        fences = []
        for path in ("", "roles", "roles/" + role, "roles/" + role + "/inbox", "roles/" + role + "/approved"):
            handle, confirm = stack.enter_context(ship["retained"](root / path))
            tools["verify_acl"](handle, compartments[path], access)
            fences.append(confirm)
        stack.enter_context(ops["lock"](root / "activation.lock", access))
        _, expires = activation["request_and_approval"](request, approval, role=role, pin=pin,
                                                       decode=decode, now=time_ns() // 1_000_000)
        observed = observe(service)
        policy_pin = observed.get("reviewPolicySha256")
        need(observed.get("status") == "ATTESTED" and policy_pin == digest(inputs["policy"]),
             "DECAM_REVIEW_DELIVERY_OWNER_POLICY")
        index_file = root / "commissioning-index.json"
        index = stable(index_file, 4096)
        need(index[0] == activation["commissioning_index"](root), "DECAM_REVIEW_PREFLIGHT_INSTALLED_SCOPE")
        activation["verify_review_preflight"](root, service, request, approval,
            [(path, limit, (data,)) for path, data, limit in entries[:3]], index[0], policy_pin, pin)

        def verify():
            for confirm in fences:
                confirm()
            need(time_ns() // 1_000_000 < expires and stable(index_file, 4096) == index,
                 "DECAM_REVIEW_DELIVERY_DRIFT")

        result = publish(entries, stable=stable, write=tools["write_once"], fence=verify)
    return {"status": result, "role": role, "requestSha256": pin, "approvalSha256": digest(approval),
            "commissioningIndexSha256": digest(index[0]), "serviceStarted": False, "admissionRequested": False}


if __name__ == "__main__":
    try:
        activation = read_activator(INSTALL)
        need(len(sys.argv) == 1 and socket.gethostname().casefold() == "dsg-shared" and
             ct.windll.shell32.IsUserAnAdmin() and Path(sys.executable) == activation["PYTHON"],
             "DECAM_REVIEW_DELIVERY_ADMIN_CONTEXT")
        activation["read"](activation["PYTHON"], activation["PYTHON_PIN"])
        print(json.dumps(stage(INSTALL, sys.stdin.buffer.read(MAX + 1), activation=activation,
                               observe=lambda service:service["load"](service["TRUST"])["live"](),
                               owner=activation["OWNER"]), sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError) as error:
        label = str(error)
        print(label if label.startswith("DECAM_") else "DECAM_REVIEW_DELIVERY_FAILED", file=sys.stderr)
        raise SystemExit(13)
