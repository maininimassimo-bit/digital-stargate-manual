"""Run a pair of disposable Windows fixture processes, leaving canonical R4 read-only."""
from base64 import b64encode
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys

HERE=Path(__file__).parent
PS=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
STATE=Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state")
RESERVATION="fe07f35f-ab77-430a-87b7-a529f2187768"
PIN="df13183a770fd1e9301316f390a89943d1c96d8cfc3442aaa78ca52b60ac1785"
ENTRY="13453185fd4acfbc8211071fe380716c584bb27fc516930cb800ad14767192dc"

def state():
    names=("active.json",f"{RESERVATION}-acquired.json",f"{RESERVATION}-original.json")
    pins=[sha256((STATE/name).read_bytes()).hexdigest() for name in names]
    if pins!=["dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"]*2+[
        "628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4"]:
        raise ValueError("Held reservation differs")
    if (STATE/f"{RESERVATION}-released.json").exists():
        raise ValueError("Unexpected release")
    return pins

def cmd(path,arguments):
    text=path.read_text(encoding="utf-8-sig")
    encoded=b64encode(("& {\n"+text+"\n} "+arguments).encode("utf-16-le")).decode()
    return [str(PS),"-NoProfile","-NonInteractive","-EncodedCommand",encoded]

def q(value):
    return "'"+str(value).replace("'","''")+"'"

def main():
    scratch=Path(sys.argv[1]).resolve()
    scratch.mkdir()
    target=scratch/"riscontro.json"
    initial=state()
    user=ctypes.WinDLL("user32")
    user.GetForegroundWindow.restype=ctypes.c_void_p
    foreground=user.GetForegroundWindow()
    source=HERE.parent/"BKL046-N11B-Drizzle-codice-visivo-20261204"/"codice.py"
    if sha256(source.read_bytes()).hexdigest()!=PIN:
        raise ValueError("Pinned marker derivation changed")
    derive=runpy.run_path(str(source))["derive"]
    # Fixed laboratory binding, distinct from canonical R4.
    audit_uuid="c8715644-b8ae-4d18-823d-317e01801971"
    a,b,foreign=(derive(audit_uuid,ENTRY,x*64) for x in "123")
    variants={"positive":[a,b],"foreign":[a,foreign],"missing":[a],
              "reversed":[b,a],"duplicate":[a,b,b]}
    plan=[]
    for pixels in (14,18,22):
        for dark in (False,True):
            for label,lines in variants.items():
                plan.append(dict(label=label,pixels=pixels,dark=dark,lines=lines,expected=[a,b]))
    casefile=scratch/"casi.json"
    casefile.write_text(json.dumps(plan),encoding="ascii")
    env=os.environ.copy()
    env["DSG_OCR_OBSERVER"]=str(HERE/"osserva.ps1")
    worker=sp.Popen(cmd(HERE/"finestra.ps1","-Folder "+q(scratch)),stdin=sp.DEVNULL,
                    stdout=sp.DEVNULL,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
    try:
        args=" ".join(("-FixtureFolder",q(scratch),"-CaseFile",q(casefile),"-Report",q(target),
                       "-FixturePid",str(worker.pid)))
        done=sp.run(cmd(HERE/"osserva.ps1",args),env=env,capture_output=True,timeout=105,creationflags=sp.CREATE_NO_WINDOW)
        if done.returncode:
            raise RuntimeError(done.stderr.decode(errors="replace")[-3500:])
    finally:
        (scratch/"stop").touch(exist_ok=True)
        try:
            _,stderr=worker.communicate(timeout=6)
        except sp.TimeoutExpired:
            worker.terminate()  # exact laboratory process handle only
            _,stderr=worker.communicate(timeout=4)
    if worker.returncode:
        raise RuntimeError(stderr.decode(errors="replace")[-3500:])
    document=json.loads(target.read_bytes())
    summary={}
    for variant in ("direct","twice"):
        rows=[row for row in document["cases"] if row["variant"]==variant]
        if len(rows)!=30:
            raise ValueError("Incomplete fixture matrix")
        positives=[row for row in rows if row["expectedPositive"]]
        negatives=[row for row in rows if not row["expectedPositive"]]
        summary[variant]=dict(positiveRecognized=sum(row["accepted"] for row in positives),
                              positiveAttempts=len(positives),
                              negativeAccepted=sum(row["accepted"] for row in negatives),negativeAttempts=len(negatives))
    if state()!=initial:
        raise ValueError("Canonical reservation changed")
    result=dict(schema="BKL046_N11B_WINFORMS_OCR_CAPTURE_V1",summary=summary,
                foregroundIdenticalBeforeAfter=user.GetForegroundWindow()==foreground,
                canonicalReservationUnchanged=True,nativeExecutions=0,classifiesQt=False)
    with (scratch/"sintesi.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(result))

if __name__=="__main__":
    main()
