"""Bind CFA coverage products to observations from the original R4/Popen handles."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat


PATTERNS = ("RGGB","GRBG","GBRG","BGGR")
ARMS = ("distinct","repeated","weighted","matching","nonmatching")
LEGACY = "7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f"
PJSR = "a9efb55d824d9b729b5ea7016b2450e205be68c80b28a19471bf7e3ee1e9ff4a"
COMP = "26c7a2c844cb03f258e44c6dca7cdd94f15f4089cd9545644a4c3c708c143649"
OPERATION = "BKL046_CFA_COVERAGE_DSG_SHARED_001"


def sha(data):
    return sha256(data).hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def decode(raw):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, "DUPLICATE_FIELD")
            obj[key] = value
        return obj
    return json.loads(raw, object_pairs_hook=unique)


def read(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024
            and path.resolve(strict=True) == path, "NONCANONICAL_EVIDENCE_FILE")
    return path.read_bytes()


def legacy(path):
    raw = read(path)
    require(sha(raw) == LEGACY, "IDENTITY_ADAPTER_CHANGED")
    env = {"__name__":"pinned_r4_handle_helpers"}
    exec(compile(raw,str(path),"exec"),env)
    return env


def outputs(stage, stage_pin, source_pin):
    intent = decode(read(stage/"launch-intent.json"))
    require(intent["schema"]=="BKL046_CFA_COVERAGE_REVIEW_CANDIDATE_V1"
            and intent["comparatorSha256"]==COMP and intent["pjsrSha256"]==PJSR
            and intent["entrySha256"]==source_pin and intent["stageManifestSha256"]==stage_pin,
            "LAUNCH_INTENT_DIFFERS")
    require(sha(read(stage/"stage-manifest.json"))==stage_pin and sha(read(stage/"entry.js"))==source_pin,
            "STAGE_OR_SCRIPT_CHANGED")
    receipt = read(stage/"products"/"receipt.json")
    data = decode(receipt)
    require(data.get("stageSha256")==stage_pin and data.get("build")==1719 and data.get("complete") is True
            and isinstance(data.get("cases"),list) and len(data["cases"])==20, "INCOMPLETE_RECEIPT")
    expected = [(p,a) for p in PATTERNS for a in ARMS]
    require([(row["pattern"],row["arm"]) for row in data["cases"]]==expected, "WRONG_SERIES_ORDER")
    pins = {}
    for row in data["cases"]:
        key = row["pattern"]+"/"+row["arm"]
        files = [stage/"products"/key/name for name in ("rgb.fits","weights.fits")]
        require(row["paths"]==[file.as_posix() for file in files]
                and row["weightMeaning"]=="UNCLASSIFIED_NATIVE_WEIGHT_WINDOW", "UNBOUND_EXPORT")
        for file in files:
            raw = read(file)
            require(bool(raw), "EMPTY_EXPORT")
            pins[file.relative_to(stage).as_posix()] = sha(raw)
    require(len(pins)==40, "WRONG_EXPORT_COUNT")
    return dict(receiptSha256=sha(receipt),outputHashes=pins)


def before_exit(identity_adapter, stage, stage_pin, source_pin, records, frame, native, launch, observed):
    r4 = legacy(identity_adapter)
    require(set(records)=={"active","acquired","original"} and records["active"]==records["acquired"],
            "ACTIVE_ACQUIRED_DIFFER")
    active = r4["record"](records["active"], decode, r4["ACTIVE_FIELDS"])
    own = r4["record"](records["original"], decode, {"pid","callerPid","creationFiletime"})
    reservation = active["reservation"]
    require(active["operation"]==OPERATION and active["milestone"]=="BKL-046"
            and active["protocol"]=="DSG_PI_SERIAL_V1"
            and isinstance(reservation,str)
            and re.fullmatch(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}",reservation)
            and reservation not in r4["RETIRED"], "FOREIGN_RESERVATION")
    owners = (own["pid"],own["callerPid"],active["coordinatorPid"])
    require(all(r4["pid"](pid) for pid in owners) and len(set(owners))==3
            and type(own["creationFiletime"]) is int and 0<own["creationFiletime"]<2**64, "WRONG_PARENT_IDENTITY")
    expected = dict(operation=OPERATION,reservation=reservation,manifestSha256=r4["R4_MANIFEST"],
                    pid=own["pid"],callerPid=own["callerPid"],creationFiletime=str(own["creationFiletime"]),
                    activeSha256=sha(records["active"]),originalSha256=sha(records["original"]))
    require(r4["canonical"](frame)==r4["canonical"](expected), "R4_FRAME_DIFFERS")
    child = r4["handle"](native,"ORIGINAL_HANDLE_RUNNING")
    require(child["pid"] not in owners and native["originalHandleExitCode"]==259
            and native["popenExitAfter"] is None and native["originalHandleExitFiletime"]=="0"
            and r4["filetime"](active["startedUTC"])<=own["creationFiletime"]<=r4["filetime"](launch)
            <=r4["ticks"](child["creationFiletime"])<=r4["filetime"](observed), "WRONG_NATIVE_IDENTITY")
    binding = dict(identity=expected,native=child,sourceSha256=source_pin,stageSha256=stage_pin,
                   observedFiletime=r4["filetime"](observed),**outputs(stage,stage_pin,source_pin))
    return binding, sha(r4["canonical"](binding))


def after_exit(identity_adapter, stage, binding, binding_pin, records, native_exit):
    r4 = legacy(identity_adapter)
    require(sha(r4["canonical"](binding))==binding_pin, "BINDING_CHANGED")
    original = binding["identity"]
    require(records["active"]==records["acquired"] and sha(records["active"])==original["activeSha256"]
            and sha(records["original"])==original["originalSha256"], "R4_RECORDS_CHANGED")
    require(r4["handle"](native_exit,"ORIGINAL_HANDLE_EXIT_OBSERVED")==binding["native"], "NATIVE_HANDLE_CHANGED")
    exit_filetime = r4["ticks"](native_exit["originalHandleExitFiletime"])
    require(type(native_exit["originalHandleExitCode"]) is int and type(native_exit["popenExitAfter"]) is int
            and native_exit["originalHandleExitCode"]==native_exit["popenExitAfter"]==0
            and exit_filetime>=binding["observedFiletime"], "NATIVE_EXIT_UNCONFIRMED")
    frozen = outputs(stage,binding["stageSha256"],binding["sourceSha256"])
    require(all(binding[k]==v for k,v in frozen.items()), "NATIVE_PRODUCTS_CHANGED")
    return dict(bindingSha256=binding_pin,exitFiletime=str(exit_filetime),**frozen,
                commonReleaseAuthorized=False,scientificClosures=0)
