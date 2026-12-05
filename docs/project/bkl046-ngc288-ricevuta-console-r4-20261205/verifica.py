"""Validate the NGC288 witness console bytes against the original R4 ticket."""
from hashlib import sha256
import math
from pathlib import Path
import runpy
from zipfile import ZipFile

ROOT=Path(__file__).parent.parent
TICKET_ADAPTER="b94d5adb30c55097ee9333ee708bd98b25d9870ad6702446ad2541e6b43d5e52"
PREFIX=b"NGC288_FITS_READ_OBSERVATION "
MODES={"direct","flip-x","flip-y","flip-both"}

def digest(raw):
    return sha256(raw).hexdigest()

def need(value,message):
    if not value:
        raise ValueError(message)

def load():
    path=ROOT/"BKL046-NGC288-legame-sonda-R4-20261205/lega.py"
    need(digest(path.read_bytes())==TICKET_ADAPTER,"NGC288_TICKET_ADAPTER_PIN")
    ticket=runpy.run_path(str(path))
    return ticket,ticket["load"]()

def require_number(number,message):
    need(type(number) in (int,float) and math.isfinite(number),message)

def verify_observation(obs,planes):
    need(type(obs) is dict and set(obs)=={"schema","verified","rejected","matches","commonOrientations","consistent"}
         and obs["schema"]=="BKL046_NGC288_FITS_READ_OBSERVATION_V1","NGC288_OBSERVATION_SCHEMA")
    seen=set()
    common=set(MODES)
    verified=obs["verified"]
    rejected=obs["rejected"]
    matches=obs["matches"]
    need(type(verified) is list and type(rejected) is list and type(matches) is dict and
         verified==sorted(matches) and set(verified)<=set(planes),"NGC288_CONSOLE_ROSTER")
    for leaf in verified:
        entry=matches[leaf]
        seen.add(leaf)
        need(type(entry) is dict and set(entry)=={"decodedBits","decodedReal","alternatives"} and
             type(entry["decodedBits"]) is int and entry["decodedBits"] in (8,16,32,64) and
             type(entry["decodedReal"]) is bool and type(entry["alternatives"]) is list and entry["alternatives"],
             "NGC288_CONSOLE_PLANE")
        orientations=set()
        plan=planes[leaf]
        span=max(plan["data"])-min(plan["data"])
        tolerance=.249 if plan["bitpix"]>0 else max(1e-10,span*2e-6)
        for mode in entry["alternatives"]:
            orient=mode.get("orientation")
            need(orient in MODES and orient not in orientations,"NGC288_PLANE_ORIENTATION")
            orientations.add(orient)
            if mode.get("constant") is True:
                need(span==0 and set(mode)=={"orientation","constant","observed"},"NGC288_CONSTANT_PLANE")
                require_number(mode["observed"],"NGC288_CONSTANT_SAMPLE")
            else:
                need(span>0 and set(mode)=={"orientation","gain","intercept","maxPhysicalResidual","tolerance","constant"}
                     and mode["constant"] is False,"NGC288_AFFINE_SAMPLE_SCHEMA")
                for key in ("gain","intercept","maxPhysicalResidual","tolerance"):
                    require_number(mode[key],"NGC288_AFFINE_SAMPLE_TYPE")
                need(mode["gain"]>0 and 0<=mode["maxPhysicalResidual"]<=tolerance
                     and abs(mode["tolerance"]-tolerance)<1e-12,"NGC288_AFFINE_SAMPLE_LIMIT")
        common.intersection_update(orientations)
    for row in rejected:
        need(type(row) is dict and set(row)=={"leaf","error"} and row["leaf"] in planes and
             row["leaf"] not in seen and isinstance(row["error"],str) and 0<len(row["error"])<=512,
             "NGC288_CONSOLE_REJECTION")
        seen.add(row["leaf"])
    need(seen==set(planes),"NGC288_CONSOLE_NOT_COMPLETE")
    given=obs["commonOrientations"]
    need(type(given) is list and len(set(given))==len(given) and set(given)==common,"NGC288_GLOBAL_ORIENTATION")
    compatible=len(verified)==len(planes) and len(common)==1
    need(obs["consistent"] is compatible,"NGC288_CONSOLE_FALSE_PASS")
    return compatible

def evaluate(libs, *, ticket_raw,ticket_pin,capture_meta,console_raw,**authority):
    ticket,deps=libs
    _,r4,dq,_=deps
    need(type(capture_meta) is dict,"NGC288_CONSOLE_IDENTITY")
    need(type(console_raw) is bytes and 0<len(console_raw)<=262144,"NGC288_CONSOLE_LENGTH")
    packet=ticket["check"](deps,ticket_raw,ticket_pin,**authority)
    process=packet["process"]
    frame=packet["frame"]
    expected={"schema":"BKL046_NGC288_CONSOLE_CAPTURE_V1","mode":packet["mode"],
              "reservation":frame["reservation"],"operation":frame["operation"],"ticketSha256":ticket_pin,
              "pid":process["pid"],"session":process["session"],"creationFiletime":process["creationFiletime"],
              "observedFiletime":capture_meta.get("observedFiletime"),"consoleSha256":digest(console_raw)}
    need(type(capture_meta) is dict and dq["encode"](capture_meta)==dq["encode"](expected),"NGC288_CONSOLE_IDENTITY")
    need(r4["ticks"](capture_meta["observedFiletime"])>=r4["ticks"](process["creationFiletime"]),
         "NGC288_CONSOLE_TIMELINE")
    markers=[row[len(PREFIX):] for row in console_raw.splitlines() if row.startswith(PREFIX)]
    need(len(markers)==1,"NGC288_CONSOLE_MARKER")
    with ZipFile(authority["archive"]) as archive:
        plan_bytes=archive.read("sonda/plan.json")
        need(digest(plan_bytes)==packet["planSha256"],"NGC288_CONSOLE_PLAN_PIN")
        planes=dq["decode"](plan_bytes)["planes"]
    obs=dq["decode"](markers[0])
    compatible=verify_observation(obs,planes)
    return {
        "schema":"BKL046_NGC288_BOUND_CONSOLE_V1","mode":packet["mode"],
        "reservation":frame["reservation"],"process":process,"ticketSha256":ticket_pin,
        "consoleSha256":expected["consoleSha256"],"consoleSupportsReading":compatible,
        "nativeObserved":packet["mode"]=="NATIVE_READER_WITNESS",
        "authorizesScience":False,"authorizesRelease":False,
    }
