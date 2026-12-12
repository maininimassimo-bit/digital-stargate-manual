"""Verify retained UI evidence before accepting custody of a bound PJSR result."""
from hashlib import sha256
import json
from pathlib import Path
import re
from types import ModuleType

CLOSE_PIN = "6d82a79b421cd11d264d64b5b6b85e702055648567d28e420312b77fe347aef2"
PREFIX = "DSG_BKL046_BN_TERMINAL_V1 "
SCOPE_KEYS = ("operation", "reservation", "requestSha256")
PROCESS_KEYS = ("pid", "creationFiletime", "imageSha256")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def verify(root, read, decode, scope, child, staged, raw, evidence, origin):
    """The caller supplies the archived UI records and the original process exit."""
    require(origin in ("fixture", "windows-observer"), "WINDOW_ORIGIN_INVALID")
    names = {"manifest.json", "action.json", "after.json", "frame.jpg", "tree.txt", "console.txt"}
    require({item.name for item in evidence.iterdir()} == names, "WINDOW_EVIDENCE_INVENTORY")
    manifest = decode(read(evidence/"manifest.json",8<<10))
    action = decode(read(evidence/"action.json",8<<10))
    after = decode(read(evidence/"after.json",8<<10))
    binding = {key:scope[key] for key in SCOPE_KEYS}
    process = {key:child[key] for key in PROCESS_KEYS}
    for record in (manifest, action, after):
        require(all(record.get(key) == value for key,value in {**binding, **process}.items()),
                "WINDOW_REQUEST_OR_PROCESS_MISMATCH")
    require(child["parentPid"] == scope["pid"] and manifest["parentPid"] == scope["pid"],
            "WINDOW_PARENT_MISMATCH")
    finish = read(raw/"capture-finish.json",16<<10)
    source = staged["capture-entry.js"]
    require(manifest["schema"]=="BKL046-BN-preclose-v1" and manifest["origin"]==origin
            and manifest["sourceSha256"]==source
            and manifest["bindingSha256"]==staged["admission-binding.json"]
            and manifest["finishSha256"]==digest(finish),"WINDOW_CAPTURE_BINDING_MISMATCH")
    require(isinstance(manifest["hwnd"],str) and re.fullmatch(r"[1-9][0-9]{0,19}",manifest["hwnd"])
            and type(manifest["session"]) is int and manifest["session"]>0
            and after["hwnd"] == manifest["hwnd"] and after["windowAbsent"] is True,
            "WINDOW_DISAPPEARANCE_UNCONFIRMED")
    require(manifest["review"] == {"engineIdle":True,"imagesOpen":0,"unsavedDocumentsOpen":0,
                                  "activeDialogs":0},"WINDOW_IDLE_UNCONFIRMED")
    frame = read(evidence/"frame.jpg",16<<20)
    tree = read(evidence/"tree.txt",256<<10)
    console = read(evidence/"console.txt",64<<10)
    expected = PREFIX+" ".join((scope["operation"],scope["reservation"],source,digest(finish)))
    require(console.decode("utf-8").splitlines()==[expected]
            and read(raw/"console.txt",64<<10)==console
            and sum(re.fullmatch(r"\s*\d+ text field .*? Value: "+re.escape(expected)+r"(?: ID: \d+)?\s*", line) is not None for line in tree.decode("utf-8").splitlines())==1,
            "WINDOW_TERMINAL_MISMATCH")
    hashes = {"frameSha256":digest(frame),"treeSha256":digest(tree),"consoleSha256":digest(console)}
    require(manifest["hashes"] == hashes,"WINDOW_PAYLOAD_CHANGED")

    close = ModuleType("close_verify")
    script = read(root/"BKL046-BN-chiusura-interattiva-v619/verifica.py",64<<10)
    require(digest(script)==CLOSE_PIN,"WINDOW_CLOSE_VERIFIER_CHANGED")
    exec(compile(script,"close_verify","exec"),close.__dict__)
    require(close.time_filetime(after["observedUTC"]) >= int(child["exitFiletime"]),
            "WINDOW_AFTER_OBSERVATION_BEFORE_EXIT")
    result = close.verify(process | {"parentPid":scope["pid"]},manifest,action,child,frame,tree,True)
    return {**binding,"origin":origin,**result,"consoleSha256":hashes["consoleSha256"]}
