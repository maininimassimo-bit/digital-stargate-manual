"""Check the ordinary exit of the same original PixInsight witness process."""
from hashlib import sha256
from pathlib import Path
import runpy

ROOT=Path(__file__).parent.parent
CONSOLE="2e1e1c7bcebbab3b586707a1d4abb1347c5f3d44134ee97d4fa0f13e33af0bd9"

def digest(data):
    return sha256(data).hexdigest()

def need(value,message):
    if not value:
        raise ValueError(message)

def load():
    p=ROOT/"BKL046-NGC288-ricevuta-console-R4-20261205/verifica.py"
    need(digest(p.read_bytes())==CONSOLE,"NGC288_CONSOLE_ADAPTER_PIN")
    console=runpy.run_path(str(p))
    return console,console["load"]()

def after_exit(libs, *, pre_raw,pre_pin,exited,close_meta,capture_meta,**authority):
    console,context=libs
    _,deps=context
    _,r4,dq,_=deps
    need(type(pre_raw) is bytes and digest(pre_raw)==pre_pin,"NGC288_PRECLOSE_BYTES")
    recomputed=console["evaluate"](context,capture_meta=capture_meta,**authority)
    raw=dq["decode"](pre_raw)
    need(dq["encode"](raw)==dq["encode"](recomputed),"NGC288_PRECLOSE_SCOPE")
    process=raw["process"]
    passed=r4["handle"](exited,"ORIGINAL_HANDLE_EXIT_OBSERVED")
    need({key:process[key] for key in ("pid","creationFiletime","imageSha256")}==passed and
         type(exited.get("session")) is int and exited["session"]==process["session"],
         "NGC288_EXIT_PROCESS_IDENTITY")
    need(type(close_meta) is dict and set(close_meta)=={
        "schema","reservation","ticketSha256","pid","session","creationFiletime","action","requestedFiletime"
    },"NGC288_CLOSE_RECEIPT_FIELDS")
    match={"schema":"BKL046_NGC288_WINDOW_CLOSE_RECEIPT_V1","reservation":raw["reservation"],
           "ticketSha256":raw["ticketSha256"],"pid":process["pid"],"session":process["session"],
           "creationFiletime":process["creationFiletime"],"action":"ORDINARY_WINDOW_CLOSE",
           "requestedFiletime":close_meta["requestedFiletime"]}
    need(dq["encode"](close_meta)==dq["encode"](match),"NGC288_CLOSE_RECEIPT_SCOPE")
    need(r4["ticks"](capture_meta["observedFiletime"])<=r4["ticks"](close_meta["requestedFiletime"])
         <=r4["ticks"](exited.get("originalHandleExitFiletime")),"NGC288_EXIT_TIMELINE")
    code=exited.get("originalHandleExitCode")
    polled=exited.get("popenExitAfter")
    need(type(code) is int and type(polled) is int and 0<=code<2**32 and code==polled,
         "NGC288_EXIT_CODE_UNOBSERVED")
    return {"schema":"BKL046_NGC288_FITS_WITNESS_CLOSED_V1","mode":raw["mode"],
            "precloseSha256":pre_pin,"consoleSha256":raw["consoleSha256"],"reservation":raw["reservation"],
            "process":process,"originalHandleExitCode":code,"closeReceiptSha256":digest(dq["encode"](close_meta)),
            "witnessPassed":code==0 and raw["consoleSupportsReading"],
            "nativeExecutionObserved":raw["nativeObserved"],"authorizesScience":False,"authorizesRelease":False}
