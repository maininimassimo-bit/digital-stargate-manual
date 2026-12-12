from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys
from types import SimpleNamespace


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PINS={
    "adapter": "30562ab0fc7336fa2daee8eb952898a542f3f12044c7e8baa6fbb925df654084",
    "observer": "afceb32c4b2e0efe380af77e0ddfbcaa133c5b1df92467d94426da1a0872a303",
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def module(leaf,key):
    path=BASE/leaf
    need(sha256(path.read_bytes()).hexdigest()==PINS[key],"dependency pin")
    return runpy.run_path(str(path))


def frame_bmp():
    return b"BM"+struct.pack("<I4xI",58,54)+struct.pack("<IiiHHIIiiII",40,1,1,1,32,0,4,0,0,0,0)+bytes(4)


def testcase(mode,sequence,adapter,observer,context):
    ref,q,_,_=context
    records,kwargs,exit_facts=adapter["fixture"](context,"detector")
    raw=kwargs["native_receipt"]
    frame=kwargs["frame"]
    calls=[]
    window=dict(pid=kwargs["native"]["pid"],creationFiletime=kwargs["native"]["creationFiletime"],
                session=kwargs["session"],hwnd=371)
    markers=("DSG_N11B_WAIT "+frame["reservation"]+" "+"b"*64+"\n"+
             "DSG_N11B_DONE "+frame["reservation"]+" "+"b"*64+" "+kwargs["receipt_pin"])
    clock=iter((kwargs["launch_started"],kwargs["observed"]))
    if mode=="wrongAdmission":
        frame=dict(frame,operation="BKL046_FOREIGN")

    def read_records():
        if mode=="registryChanged" and "start" in calls:
            return (records[0]+b" ",*records[1:])
        return records

    def snapshot():
        return dict(window,pid=window["pid"]+1) if mode=="foreignWindow" else window

    def read_receipt():
        return raw+b" " if mode=="terminalChanged" and "close" in calls else raw

    def console():
        if mode=="markerAltered":
            return markers.replace(kwargs["receipt_pin"],"f"*64)
        if mode=="consoleChangedBeforeClose" and "permit" in calls:
            return markers+"\nchanged"
        return markers

    @contextmanager
    def hold(process):
        need(process is owned,"not original process")
        calls.append("hold")
        yield SimpleNamespace(read_receipt=read_receipt,snapshot=snapshot,read_console=console,
                              capture=lambda:frame_bmp(),close_original_once=lambda:calls.append("close"))

    @contextmanager
    def start(command):
        need(command==("fixture",),"unexpected command")
        calls.append("start")
        yield owned

    def publish(baseline,expected,stage,pin,native,verify):
        need(baseline==records and expected==frame and native==kwargs["native"],"ticket binding")
        need(verify()==native,"revalidation changed")
        calls.append("ticket")

    def permit(*args):
        calls.append("permit")
        return mode!="noCloseAuthority"

    def wait():
        need(calls.count("close")==1,"close count")
        calls.append("wait")
        return dict(exit_facts,pid=exit_facts["pid"]+1) if mode=="wrongFinalHandle" else exit_facts

    owned=SimpleNamespace(observe=lambda:kwargs["native"],wait_original_exit=wait)
    host=SimpleNamespace(live_records=read_records,command=lambda *args:("fixture",),start_owned=start,
              utc_now=lambda:next(clock),publish_ticket=publish,hold_evidence=hold,close_permitted=permit,
              persist_capture=lambda *args:calls.append("capture"),persist_terminal=lambda *args:calls.append("terminal"))
    try:
        result=sequence(adapter=adapter,observer=observer,context=context,stage_raw=kwargs["stage"],
                        stage_pin=kwargs["stage_pin"],frame=frame,host=host)
    except ValueError as exc:
        expected={
            "wrongAdmission":"N11B_R4_FRAME","registryChanged":"N11B_SEQUENCE_RECORDS",
            "foreignWindow":"N11B_SEQUENCE_WINDOW_OWNER","markerAltered":"N11B_CONSOLE_MARKER_BINDING",
            "noCloseAuthority":"N11B_SEQUENCE_CLOSE_AUTHORITY",
            "consoleChangedBeforeClose":"N11B_CONSOLE_CHANGED_BEFORE_CLOSE",
            "wrongFinalHandle":"N11B_NATIVE_IDENTITY_CHANGED","terminalChanged":"N11B_RECEIPT_CHANGED_AFTER_EXIT",
        }.get(mode)
        need(str(exc)==expected,str(exc))
        need("terminal" not in calls,"invalid terminal record persisted")
        if mode=="wrongAdmission":
            need(not calls,"unexpected startup")
        if mode not in ("terminalChanged","wrongFinalHandle"):
            need("close" not in calls,"unexpected close")
        return dict(mode=mode,result=expected,closeRequests=calls.count("close"))
    need(mode=="success" and calls==["start","ticket","hold","capture","permit","close","wait","terminal"],
         "incorrect call order")
    need(result["sameOriginalExitedZero"] and result["normalCommonReleaseAuthorized"] is False,
         "unexpected terminal disposition")
    return dict(mode=mode,result="SEALED_TERMINAL",closeRequests=1)


def main():
    report=Path(sys.argv[1])
    adapter=module("BKL046-N11B-Drizzle-adattatore-nativo-R4-20261204/adattatore.py","adapter")
    observer=module("BKL046-N11B-Drizzle-console-finestra-20261204/osserva.py","observer")
    context=adapter["load"](Path("O:/BKL046-ACS-WFC-runtime-7.2.0"))
    sequence=runpy.run_path(str(HERE/"supervisore.py"))["supervise"]
    cases=[testcase(mode,sequence,adapter,observer,context) for mode in (
        "success","wrongAdmission","registryChanged","foreignWindow","markerAltered","noCloseAuthority",
        "consoleChangedBeforeClose","wrongFinalHandle","terminalChanged")]
    data=dict(schema="BKL046_N11B_SUPERVISOR_SEQUENCE_REPLICA_V1",pins=PINS,cases=cases,
              originalHostCallbacksSimulated=True,nativeExecutions=0,canonicalAdmission=False,
              releaseRequests=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2)
        out.write("\n")
    print(json.dumps(cases))


if __name__=="__main__":
    main()