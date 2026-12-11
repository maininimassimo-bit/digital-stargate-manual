"""One-shot Windows SCM dispatcher for DECam deployment mandate issuance."""
from base64 import b64decode
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent
INSTALL = Path("C:/ProgramData/DSG-DECam-V4/deployment-r5")
RUNTIME = "BKL046-MARS-DECam-Dispatch-Deployment-R5-20261210"
SERVICE = "DSGDecamV4Deployment"
PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
NODE = PYTHON.parent.parent / "node.exe"
SCM = PYTHON.parent.parent / "service_scm.py"
PYTHON_PIN = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_PIN = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SCM_PIN = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
ENTRY_PIN = "60fd97ec08355d60e3f9f4a32e79365f6971cf2a3dde284b0bf13f840fbdfe88"
CONTROL = ("BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/controllo.py",
           "cf99e666c213c38a161175e206611c73bed751d1b392d1e47390f42a6deaf9c9")
DELIVERY = ("BKL046-MARS-DECam-Consegna-SCM-R5-20261210/consegna-protetta.py",
            "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06")
TOKEN = ("BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py",
         "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2")
ROLE = ("BKL046-MARS-DECam-Custodia-Deployment-R5-20261210/verifica-ruolo.py",
        "97632024c04af9074b897b224795992c9ac70720406f771711bc47a504d3c7c6")
HEX = re.compile("[a-f0-9]{64}")
ID = re.compile("[0-9]{1,20}:[0-9]{1,20}:[0-9]{1,20}")
MAX_INPUT = 131072
MAX_RESPONSE = 132096


def need(test, label):
    if not test:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(value):
    return type(value) is str and bool(HEX.fullmatch(value))


def checked(file, expected):
    need(file.is_absolute() and file.resolve(strict=True) == file, "DECAM_DEPLOYMENT_DISPATCH_CODE_PATH")
    raw = file.read_bytes()
    need(digest(raw) == expected, "DECAM_DEPLOYMENT_DISPATCH_CODE_PIN")
    return raw


def load(file, expected):
    raw = checked(file, expected)
    module = {"__name__": "pinned_deployment_dispatch", "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), module)
    return module


def component(spec):
    leaf, expected = spec
    return load(HERE.parent / leaf, expected)


def unique(pairs):
    row = dict(pairs)
    need(len(row) == len(pairs), "DECAM_DEPLOYMENT_DISPATCH_DUPLICATE")
    return row


def decode(raw):
    return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=unique)


def encode(row):
    return json.dumps(row, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def image_path(request_pin, policy_pin):
    need(pin(request_pin) and pin(policy_pin), "DECAM_DEPLOYMENT_DISPATCH_ARGUMENTS")
    return f'"{PYTHON}" -I -S -B "{INSTALL / "runtime" / RUNTIME / "dispatcher.py"}" {request_pin} {policy_pin}'


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def confirm_response(raw, handoff_pin):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_RESPONSE, "DECAM_DEPLOYMENT_DISPATCH_RESPONSE")
    row = decode(raw)
    need(type(row) is dict and set(row) == {"schema","job","handoffSha256","jobFileSha256","signedJobSha256"}
         and row["schema"] == "BKL046_DECAM_DEPLOYMENT_RESPONSE_R5_V1" and row["handoffSha256"] == handoff_pin
         and pin(row["jobFileSha256"]) and pin(row["signedJobSha256"]), "DECAM_DEPLOYMENT_DISPATCH_RESPONSE")
    job = b64decode(row["job"], validate=True)
    need(0 < len(job) <= 98304 and digest(job) == row["jobFileSha256"], "DECAM_DEPLOYMENT_DISPATCH_JOB")
    envelope = decode(job)
    need(type(envelope) is dict and set(envelope) == {"chain","job","trustObservation"},
         "DECAM_DEPLOYMENT_DISPATCH_JOB")
    signed_job = b64decode(envelope["job"], validate=True)
    need(digest(signed_job) == row["signedJobSha256"] and decode(signed_job)["body"]["handoffSha256"] == handoff_pin,
         "DECAM_DEPLOYMENT_DISPATCH_JOB")
    return row


def workload(stop, *, installation, request_pin, policy_pin, image_pin, stable, retain, invoke):
    need(pin(request_pin) and pin(policy_pin) and pin(image_pin) and not stop.is_set(),
         "DECAM_DEPLOYMENT_DISPATCH_SCOPE")
    inbox, outbox = installation / "inbox", installation / "outbox"
    request = inbox / (request_pin + ".json")
    policy = installation / "policy.json"
    final = outbox / (request_pin + ".json")
    pending = final.with_suffix(".pending")

    with ExitStack() as stack:
        fences = [stack.enter_context(retain(directory))[1] for directory in (inbox,outbox)]
        need(absent(final) and absent(pending), "DECAM_DEPLOYMENT_DISPATCH_ALREADY_ISSUED")
        request_before, policy_before = stable(request, MAX_INPUT), stable(policy, 4096)
        need(digest(request_before[0]) == request_pin and digest(policy_before[0]) == policy_pin,
             "DECAM_DEPLOYMENT_DISPATCH_INPUT_PIN")
        settings, payload = decode(policy_before[0]), decode(request_before[0])
        need(type(settings) is dict and set(settings) == {"schema","consumptionIdentity"}
             and settings["schema"] == "BKL046_DECAM_DEPLOYMENT_POLICY_R5_V1"
             and type(settings["consumptionIdentity"]) is str and ID.fullmatch(settings["consumptionIdentity"]),
             "DECAM_DEPLOYMENT_DISPATCH_POLICY")
        need(type(payload) is dict and pin(payload.get("handoffSha256")),
             "DECAM_DEPLOYMENT_DISPATCH_INPUT")

        def confirm_inputs():
            for confirm in fences:
                confirm()
            need(not stop.is_set() and stable(request, MAX_INPUT) == request_before
                 and stable(policy, 4096) == policy_before, "DECAM_DEPLOYMENT_DISPATCH_INPUT_DRIFT")

        confirm_inputs()
        command = encode({"scope":{"servicePid":os.getpid(),"imagePathSha256":image_pin,
                                    "consumptionIdentity":settings["consumptionIdentity"]},"request":payload})
        need(len(command) <= MAX_INPUT, "DECAM_DEPLOYMENT_DISPATCH_LENGTH")
        response = invoke(command)
        confirm_response(response, payload["handoffSha256"])
        confirm_inputs()
        with pending.open("xb") as target:
            target.write(response)
            target.flush()
            os.fsync(target.fileno())
        expected = stable(pending, MAX_RESPONSE)
        need(expected[0] == response and absent(final), "DECAM_DEPLOYMENT_DISPATCH_OUTPUT")
        confirm_inputs()
        pending.rename(final)
        for confirm in fences:
            confirm()
        need(stable(final, MAX_RESPONSE) == expected and not stop.is_set(), "DECAM_DEPLOYMENT_DISPATCH_OUTPUT")
    stop.set()


def invoke_node(command):
    checked(NODE, NODE_PIN)
    entry = HERE / "emissione.cjs"
    checked(entry, ENTRY_PIN)
    environment = {key:value for key,value in os.environ.items() if not key.upper().startswith("NODE_")}
    process = subprocess.run([NODE,entry], input=command, capture_output=True, timeout=38,
                             env=environment, creationflags=subprocess.CREATE_NO_WINDOW)
    if process.returncode:
        label = process.stderr.decode("ascii", "replace").strip()
        raise ValueError(label if re.fullmatch("(?:DECAM|MARS_AUTH)_[A-Z0-9_]{1,70}",label)
                         else "DECAM_DEPLOYMENT_DISPATCH_CHILD")
    return process.stdout


def require_role():
    role, token = component(ROLE), component(TOKEN)
    token["assert_not_impersonating"]()
    session = w.DWORD()
    if not token["process_session"](os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    with token["primary_token"]() as handle:
        role["verify_role"](token["observe"](handle),session.value)


def main(request_pin, policy_pin):
    command = image_path(request_pin,policy_pin)
    need(HERE == INSTALL / "runtime" / RUNTIME and Path(sys.executable) == PYTHON,
         "DECAM_DEPLOYMENT_DISPATCH_INSTALLATION")
    checked(PYTHON,PYTHON_PIN)
    require_role()
    scm = load(SCM,SCM_PIN)
    scm["NAME"] = SERVICE

    def prepare():
        stable, retain = component(CONTROL)["stable"], component(DELIVERY)["retained"]
        return lambda stop: workload(stop, installation=INSTALL, request_pin=request_pin, policy_pin=policy_pin,
                                     image_pin=digest(command.encode("utf-8")), stable=stable, retain=retain, invoke=invoke_node)

    return scm["dispatch"](prepare)


if __name__ == "__main__":
    try:
        need(len(sys.argv)==3,"DECAM_DEPLOYMENT_DISPATCH_ARGUMENTS")
        raise SystemExit(main(*sys.argv[1:]))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label = str(error)
        print(label if label.startswith("DECAM_") else "DECAM_DEPLOYMENT_DISPATCH_FAILED",file=sys.stderr)
        raise SystemExit(13)