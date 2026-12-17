"""Bind visual WAIT/DONE rows to the same verified transcript, frame, and window."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
from uuid import UUID

BASE=Path(__file__).parent.parent
CONSOLE=BASE/"BKL046-N11B-Drizzle-console-finestra-20261204"/"osserva.py"
CONSOLE_PIN="afceb32c4b2e0efe380af77e0ddfbcaa133c5b1df92467d94426da1a0872a303"
PIN=re.compile(r"[a-f0-9]{64}")
VISUAL=re.compile(r"DSG [0-9]{6} [0-9]{6} [0-9]{6}")
DIGITS=re.compile(r"[0-9]{18}")
MARS="fe07f35f-ab77-430a-87b7-a529f2187768"

def need(ok,message):
    if not ok:
        raise ValueError(message)

def sha(raw):
    return sha256(raw).hexdigest()

def reader():
    need(sha(CONSOLE.read_bytes())==CONSOLE_PIN,"N11B_VISUAL_OBSERVER_PIN")
    return runpy.run_path(str(CONSOLE))

def derive(role,reservation,entry,receipt=None):
    try:
        scope=UUID(reservation)
    except (AttributeError,TypeError,ValueError) as error:
        raise ValueError("N11B_VISUAL_RESERVATION") from error
    need(str(scope)==reservation and scope.version==4 and reservation!=MARS,"N11B_VISUAL_RESERVATION")
    need(type(entry) is str and PIN.fullmatch(entry),"N11B_VISUAL_ENTRY")
    if role=="WAIT":
        need(receipt is None,"N11B_VISUAL_WAIT_RECEIPT")
    elif role=="DONE":
        need(type(receipt) is str and PIN.fullmatch(receipt),"N11B_VISUAL_DONE_RECEIPT")
    else:
        raise ValueError("N11B_VISUAL_ROLE")
    raw="\n".join(("BKL046-N11B-VISUAL-V2",role,reservation,entry,*(() if receipt is None else (receipt,))))
    digits=f"{int.from_bytes(sha256(raw.encode('ascii')).digest()[:8],'big')%10**18:018d}"
    return f"DSG {digits[:6]} {digits[6:12]} {digits[12:]}"

def digits(row):
    need(type(row) is str and VISUAL.fullmatch(row),"N11B_VISUAL_MARKER_SHAPE")
    return row[4:].replace(" ","")

def verify_rows(expected, physical_rows):
    """The trusted image parser accounts for every physical row in its bound marker ROI."""
    need(type(expected) is tuple and len(expected)==2,"N11B_VISUAL_EXPECTED")
    wanted=[digits(row) for row in expected]
    need(wanted[0]!=wanted[1],"N11B_VISUAL_ROLE_COLLISION")
    need(type(physical_rows) is list and len(physical_rows)==2,"N11B_VISUAL_PHYSICAL_COUNT")
    need(all(type(row) is str and DIGITS.fullmatch(row) for row in physical_rows),"N11B_VISUAL_UNREADABLE_ROW")
    need(physical_rows==wanted,"N11B_VISUAL_ROLE_ORDER")

def evidence(*, identity, snapshot, read_text, capture, read_visual, receipt_raw, binding):
    """A read-only supplement to the original observer and never a close authorization."""
    original=reader()
    proof,text,frame=original["evidence"](identity=identity,snapshot=snapshot,read_text=read_text,
                                           capture=capture,receipt_raw=receipt_raw,binding=binding)
    reservation,entry,receipt=(binding[key] for key in ("reservation","entrySha256","receiptSha256"))
    expected=(derive("WAIT",reservation,entry),derive("DONE",reservation,entry,receipt))
    full_wait=f"DSG_N11B_WAIT {reservation} {entry}"
    full_done=f"DSG_N11B_DONE {reservation} {entry} {receipt}"
    recorded=[]
    for line in text.replace("\r\n","\n").split("\n"):
        line=line.strip(" \t")
        if line.startswith(("DSG_N11B_","DSG ")):
            recorded.append(line)
    need(recorded==[full_wait,expected[0],full_done,expected[1]],"N11B_VISUAL_TRANSCRIPT_ROLE_BINDING")
    need(snapshot()==identity,"N11B_VISUAL_ORIGINAL_WINDOW")
    visual=read_visual(frame)
    need(type(visual) is dict and set(visual)=={"frameSha256","window","physicalRows"},
         "N11B_VISUAL_CAPTURE_RESULT")
    need(visual["frameSha256"]==proof["frameSha256"] and visual["window"]==identity,
         "N11B_VISUAL_CAPTURE_BINDING")
    verify_rows(expected,visual["physicalRows"])
    original["before_close"](proof,snapshot=snapshot,read_text=read_text,receipt_raw=receipt_raw)
    return dict(schema="BKL046_N11B_BOUND_VISUAL_ROWS_V2",evidence=proof,markers=list(expected),
                authorizesClose=False)
