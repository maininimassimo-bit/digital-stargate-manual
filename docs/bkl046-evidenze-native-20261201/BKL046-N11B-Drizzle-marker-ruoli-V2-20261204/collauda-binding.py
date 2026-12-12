"""Explicit refusals for visual duplicates and for stale or foreign evidence."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys

HERE=Path(__file__).parent
m=runpy.run_path(str(HERE/"codice.py"))
reservation="c470f963-767d-4c55-b576-a02cdd6f522c"
entry="1"*64
receipt=b'{"schema":"laboratory"}'
digest=sha256(receipt).hexdigest()
binding=dict(reservation=reservation,entrySha256=entry,receiptSha256=digest)
markers=(m["derive"]("WAIT",reservation,entry),m["derive"]("DONE",reservation,entry,digest))
wait=f"DSG_N11B_WAIT {reservation} {entry}"
done=f"DSG_N11B_DONE {reservation} {entry} {digest}"
record="\n".join((wait,markers[0],done,markers[1]))
identity=dict(pid=1234,creationFiletime="134407791390663561",session=2,hwnd=5678)
frame=(b"BM"+struct.pack("<I4xI",58,54)+struct.pack("<IiiHHI",40,1,1,1,32,0)+bytes(24))

def args():
    return dict(identity=identity,snapshot=lambda:identity,read_text=lambda:record,capture=lambda:frame,
                receipt_raw=receipt,binding=binding,
                read_visual=lambda frame:{ "frameSha256":sha256(frame).hexdigest(),
                                            "window":identity,"physicalRows":[m["digits"](line) for line in markers]})

def test_readings():
    root=HERE.parent/"BKL046-N11B-Drizzle-OCR-righe-20261204"
    fixtures=(("a","086287ac2d5b7d724a4031513612079838f5562a86cb3bc5ec8175aaf4892af4",
                  "15bf45dd879dfe0abe76f59eb466ea06fe34d72e78a5bd93b812592f8d046ec0"),
              ("b","ba34c00855c61c110254e8d76581b669222927fc3bf4fc2ed2a911b8b3a31109",
                  "7c3cab0c57afccb28f7ffecec829489a5c636137ee8e8071f7dd85f25a2dbe6c"))
    findings=[]
    for suffix,pin,readback in fixtures:
        raw=(root/f"testimone-{suffix}"/"riscontro.json").read_bytes()
        new=(root/f"riscontro-{suffix}.json").read_bytes()
        assert sha256(raw).hexdigest()==pin and sha256(new).hexdigest()==readback
        [duplicate]=[x for x in json.loads(raw)["cases"] if x["accepted"] and not x["expectedPositive"]]
        assert duplicate["case"]=="duplicate" and duplicate["recognizedCodes"]==2
        [image]=[x for x in json.loads(new)["cases"] if x["case"]=="duplicate" and x["variant"]=="gray"
                 and x["dark"]==duplicate["dark"] and x["pixels"]==duplicate["pixels"]]
        assert image["cropCount"]==3 and not image["accepted"]
        findings.append(dict(batch=suffix,previousAccepted=True,physicalRows=image["cropCount"]))
    return findings

def main():
    report=Path(sys.argv[1])
    normal=args()
    outcome=m["evidence"](**normal)
    assert not outcome["authorizesClose"] and not outcome["evidence"]["authorizesClose"]
    visual=normal["read_visual"](frame)
    a,b=visual["physicalRows"]
    wrong=lambda **updates:lambda _:dict(visual,**updates)
    readings=iter((record,record,record+"\nforeign appendix"))
    cases=(
        ("duplicatedTranscript",{"read_text":lambda:record+"\n"+markers[1]},"N11B_VISUAL_TRANSCRIPT_ROLE_BINDING"),
        ("duplicatedPhysical",{"read_visual":wrong(physicalRows=[a,b,b])},"N11B_VISUAL_PHYSICAL_COUNT"),
        ("omittedDuplicateByOcr",{"read_visual":wrong(physicalRows=[a,b,None])},"N11B_VISUAL_PHYSICAL_COUNT"),
        ("missing",{"read_visual":wrong(physicalRows=[a])},"N11B_VISUAL_PHYSICAL_COUNT"),
        ("reversed",{"read_visual":wrong(physicalRows=[b,a])},"N11B_VISUAL_ROLE_ORDER"),
        ("wrongDigits",{"read_visual":wrong(physicalRows=[a,"0"*18])},"N11B_VISUAL_ROLE_ORDER"),
        ("unreadable",{"read_visual":wrong(physicalRows=[a,None])},"N11B_VISUAL_UNREADABLE_ROW"),
        ("foreignWindow",{"read_visual":wrong(window=dict(identity,pid=2345))},"N11B_VISUAL_CAPTURE_BINDING"),
        ("foreignFrame",{"read_visual":wrong(frameSha256="0"*64)},"N11B_VISUAL_CAPTURE_BINDING"),
        ("swappedTranscriptRoles",{"read_text":lambda:record.replace(markers[0],"temporary").replace(markers[1],markers[0]).replace("temporary",markers[1])},
         "N11B_VISUAL_TRANSCRIPT_ROLE_BINDING"),
        ("afterCaptureChange",{"read_text":lambda:next(readings)},"N11B_CONSOLE_CHANGED_BEFORE_CLOSE"),
        ("receiptChanged",{"receipt_raw":b"{}"},"N11B_CONSOLE_RECEIPT_PIN"),
    )
    outcomes=[]
    for case,changed,expected in cases:
        try:
            m["evidence"](**(args()|changed))
        except ValueError as error:
            if str(error)!=expected:
                raise
            outcomes.append(dict(case=case,refused=expected))
        else:
            raise ValueError(f"Expected refusal: {case}")
    data=dict(schema="BKL046_N11B_VISUAL_ROWS_V2_REVIEW_FIXTURES",passed=True,refusals=outcomes,
              oldRealDuplicateCaptures=test_readings(),authorizesClose=False,nativeExecutions=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")
    print(f"{len(outcomes)} refusals and two archived duplicate captures")

if __name__=="__main__":
    main()
