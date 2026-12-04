"""Exercise V2 evidence against frames from the live original WinForms test witness."""
from base64 import b64encode
import ctypes
from ctypes import wintypes as W
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys

HERE=Path(__file__).parent
BASE=HERE.parent
OLD=BASE/"BKL046-N11B-Drizzle-OCR-testimone-WinForms-20261204"
V2=BASE/"BKL046-N11B-Drizzle-marker-ruoli-V2-20261204"
ROWS=BASE/"BKL046-N11B-Drizzle-OCR-righe-20261204"/"segmenta.ps1"
PS=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
PINS={"windows":"e7b95931c51a6ecda9d471a946de2686632fb758b1f4819e5afa21740b979b88",
      "capture":"8f4d302f5af1177d026c2c4c6ee2fbf1039370672d65837496e2a4661ed7fa3c",
      "binding":"6e5d61efdec4db35201c9a991cf472fb647a4c5745f0a7783d316d4f15f8b2b0",
      "rows":"9b20afff023cd2a213700374159f28b75778815e0ec6eb87ba36d94417830ec5",
      "state":"c602171ddd23a47b53ce50c026fefa8b3456d7dee9c1c9533c7a4e71a2b7cb7f"}

def pinned(file,key):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw.decode("utf-8-sig")

def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Pinned adaptation boundary differs: {old[:80]}")
    return text.replace(old,new)

def q(value):
    return "'"+str(value).replace("'","''")+"'"

def cmd(text,args):
    command=("& {\n"+text+"\n} "+args).encode("utf-16-le")
    return [str(PS),"-NoProfile","-NonInteractive","-EncodedCommand",b64encode(command).decode()]

def call(text,args,env=None):
    child=sp.run(cmd(text,args),env=env,capture_output=True,timeout=85,creationflags=sp.CREATE_NO_WINDOW)
    if child.returncode:
        raise RuntimeError(child.stderr.decode(errors="replace")[-3500:])
    return child.stdout

class Identity:
    def __init__(self, process, handle):
        self.handle=handle
        self.process=process
        self.user=ctypes.WinDLL("user32",use_last_error=True)
        self.kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        self.user.GetWindowThreadProcessId.argtypes=(W.HWND,ctypes.POINTER(W.DWORD))
        self.user.GetWindowThreadProcessId.restype=W.DWORD
        self.kernel.ProcessIdToSessionId.argtypes=(W.DWORD,ctypes.POINTER(W.DWORD))
        self.kernel.GetProcessTimes.argtypes=(W.HANDLE,*(ctypes.POINTER(W.FILETIME),)*4)
    def __call__(self):
        pid,session=W.DWORD(), W.DWORD()
        values=[W.FILETIME() for _ in range(4)]
        if (self.process.poll() is not None or not self.user.GetWindowThreadProcessId(self.handle,ctypes.byref(pid))
            or pid.value!=self.process.pid or not self.kernel.ProcessIdToSessionId(pid,ctypes.byref(session))
            or not self.kernel.GetProcessTimes(int(self.process._handle),*(ctypes.byref(v) for v in values))):
            raise ValueError("N11B_FIXTURE_WINDOW_CHANGED")
        created=(values[0].dwHighDateTime<<32)|values[0].dwLowDateTime
        return dict(pid=pid.value,hwnd=self.handle,session=session.value,creationFiletime=str(created))

def frame_reader():
    source=pinned(ROWS,"rows")
    header=source[:source.index("$casePath=Join-Path $InputFolder")]
    text=once(header,"param([string]$InputFolder,[string]$Folder,[string]$Report,[string]$CaseSha256,[string]$CaptureSha256)",
              "param([string]$Frame,[string]$Folder,[string]$Report,[string]$Digest)")
    return text+'''
if((Get-FileHash -LiteralPath $Frame).Hash -ine $Digest){throw "OCR_LINKED_FRAME_BEFORE"}
$parts=@([N11BVisualLineCrop]::Prepare($Frame,$Folder,$false))
$rows=[Collections.Generic.List[object]]::new()
foreach($part in $parts){
   $recognized=@(Read-Bitmap $part)
   if($recognized.Count -eq 1){ $rows.Add((Marker-Digits $recognized[0])) } else {$rows.Add($null)}
}
if((Get-FileHash -LiteralPath $Frame).Hash -ine $Digest){throw "OCR_LINKED_FRAME_AFTER"}
[ordered]@{frameSha256=$Digest;physicalRows=@($rows.ToArray())} |
   ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $Report -Encoding utf8
'''

def main():
    scratch=Path(sys.argv[1]).resolve()
    scratch.mkdir()
    assert pinned(V2/"codice.py","binding") and pinned(OLD/"collauda.py","state")
    binding_code=runpy.run_path(str(V2/"codice.py"))
    state=runpy.run_path(str(OLD/"collauda.py"))["state"]
    canonical=state()
    uid="08df6a6d-1320-48b2-a0dc-5fab5613abae"
    entry="c"*64
    receipt=b'{"schema":"visual-role-live-fixture"}'
    receipt_pin=sha256(receipt).hexdigest()
    roles=(binding_code["derive"]("WAIT",uid,entry),binding_code["derive"]("DONE",uid,entry,receipt_pin))
    binding=dict(reservation=uid,entrySha256=entry,receiptSha256=receipt_pin)
    transcript=scratch/"registro-laboratorio.txt"
    transcript.write_text("\n".join((f"DSG_N11B_WAIT {uid} {entry}",roles[0],
                                    f"DSG_N11B_DONE {uid} {entry} {receipt_pin}",roles[1])),encoding="ascii")
    variants={"positive":[*roles],"duplicate":[*roles,roles[1]],"missing":[roles[0]],"reversed":[*reversed(roles)]}
    specs=[dict(label=name,pixels=18,dark=True,lines=lines,expected=list(roles)) for name,lines in variants.items()]
    fixture_plan=scratch/"casi.json"
    fixture_plan.write_text(json.dumps(specs),encoding="ascii")
    capture=pinned(OLD/"osserva.ps1","capture")
    capture=once(capture,"bmp.Save(file,ImageFormat.Png);","bmp.Save(file,ImageFormat.Bmp);")
    capture=once(capture,"'direct.png'","'direct.bmp'")
    capture=once(capture,"expectedPositive=$fixture.label -ceq 'positive'",
                 "expectedPositive=$fixture.label -ceq 'positive'; hwnd=[string]$handle")
    for mode in ("DSG_OCR_OBSERVER","DSG_OCR_SEGMENT_SCRIPT"):
        os.environ[mode]=str(ROWS)
    process=sp.Popen(cmd(pinned(OLD/"finestra.ps1","windows"),"-Folder "+q(scratch)),stdin=sp.DEVNULL,
                     stdout=sp.DEVNULL,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
    result=[]
    try:
        index=scratch/"catture.json"
        call(capture," ".join(("-FixtureFolder",q(scratch),"-CaseFile",q(fixture_plan),
                              "-Report",q(index),"-FixturePid",str(process.pid))))
        data=json.loads(index.read_bytes())
        captures=[row for row in data["cases"] if row["variant"]=="direct"]
        if [row["case"] for row in captures]!=list(variants):
            raise ValueError("Capture inventory differs")

        for i,row in enumerate(captures,1):
            folder=scratch/f"sample-{i:02}"
            frame=folder/"direct.bmp"
            parser=frame_reader()
            snap=Identity(process,int(row["hwnd"]))
            identity=snap()
            stored=frame.read_bytes()
            if sha256(stored).hexdigest()!=row["imageSha256"]:
                raise ValueError("Captured frame changed")
            def visual(exact_frame):
                if exact_frame!=stored or snap()!=identity:
                    raise ValueError("Linked capture differs")
                digest=sha256(exact_frame).hexdigest()
                crops=folder/"ocr"
                crops.mkdir()
                output=folder/"ocr.json"
                call(parser," ".join(("-Frame",q(frame),"-Folder",q(crops),"-Report",q(output),"-Digest",q(digest))))
                measured=json.loads(output.read_text(encoding="utf-8-sig"))
                return measured|{"window":snap()}
            try:
                accepted=binding_code["evidence"](identity=identity,snapshot=snap,read_text=lambda:transcript.read_text(encoding="ascii"),
                    capture=lambda:stored,read_visual=visual,receipt_raw=receipt,binding=binding)
            except ValueError as error:
                state_name=str(error)
                if state_name not in {"N11B_VISUAL_PHYSICAL_COUNT","N11B_VISUAL_UNREADABLE_ROW","N11B_VISUAL_ROLE_ORDER"}:
                    raise
            else:
                if row["case"]!="positive" or accepted["authorizesClose"]:
                    raise ValueError("Unexpected authorization from live fixture")
                state_name="ACCEPTED_READ_ONLY"
            ocr=json.loads((folder/"ocr.json").read_text(encoding="utf-8-sig"))
            result.append(dict(case=row["case"],outcome=state_name,physicalRows=len(ocr["physicalRows"]),
                               unreadable=sum(a is None for a in ocr["physicalRows"]),frameSha256=row["imageSha256"]))
        first=scratch/"sample-01"
        positive=json.loads((first/"ocr.json").read_text(encoding="utf-8-sig"))
        if result[0]["outcome"]!="ACCEPTED_READ_ONLY":
            raise ValueError("Positive live V2 fixture did not pass")
        actual=(first/"direct.bmp").read_bytes()
        duplicate=json.loads((scratch/"sample-02"/"ocr.json").read_text(encoding="utf-8-sig"))
        ident=Identity(process,int(captures[0]["hwnd"]))
        own=ident()
        alterations=(
            ("differentFrameReadback",positive|{"frameSha256":duplicate["frameSha256"],"window":own}),
            ("differentWindowReadback",positive|{"window":dict(own,hwnd=own["hwnd"]+1)}),
        )
        for name,reported in alterations:
            try:
                binding_code["evidence"](identity=own,snapshot=ident,read_text=lambda:transcript.read_text(encoding="ascii"),
                    capture=lambda:actual,read_visual=lambda _:reported,receipt_raw=receipt,binding=binding)
            except ValueError as error:
                if str(error)!="N11B_VISUAL_CAPTURE_BINDING":
                    raise
                result.append(dict(case=name,outcome=str(error)))
            else:
                raise ValueError("False binding accepted")
    finally:
        (scratch/"stop").touch(exist_ok=True)
        try:
            _,stderr=process.communicate(timeout=6)
        except sp.TimeoutExpired:
            process.terminate()
            _,stderr=process.communicate(timeout=4)
    if process.returncode:
        raise RuntimeError(stderr.decode(errors="replace")[-2000:])
    if state()!=canonical:
        raise ValueError("Canonical reservation changed")
    payload=dict(schema="BKL046_N11B_WINFORMS_BOUND_VISUAL_V2",pins=PINS,outcomes=result,
                 windowOwnerVerified=True,canonicalReservationUnchanged=True,
                 consoleTranscriptIsFixture=True,authorizesClose=False,nativeExecutions=0)
    with (scratch/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(json.dumps(result))

if __name__=="__main__":
    main()
