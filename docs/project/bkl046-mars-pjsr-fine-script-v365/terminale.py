"""Bind a terminal marker and two ready observations to the already owned process."""
from hashlib import sha256
import re
from time import monotonic
from uuid import UUID

OPERATION="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
PREFIX="DSG_BKL046_PJSR_TERMINAL_V2"
HEX=re.compile("[a-f0-9]{64}")
OBJECTS={"consoleDocumentId","windowInteractionState","consoleIdle","ownedModalWindows",
         "otherVisibleWindows","visibleDataDocuments","transcript","pid","hwnd","session",
         "creationFiletime","windowClass","inspectionTime"}
IDENTITY=("pid","hwnd","session","creationFiletime","windowClass")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def expected_marker(scope, frame_sha256):
    reservation=scope["reservation"]
    need(scope["operation"]==OPERATION and str(UUID(reservation))==reservation and
         re.fullmatch("[a-f0-9]{32}",scope["request"]) and re.fullmatch("[a-f0-9]{32}",scope["nonce"]) and
         HEX.fullmatch(frame_sha256),"PJSR_TERMINAL_SCOPE")
    return f"{PREFIX} {OPERATION} {reservation} {scope['request']} {scope['nonce']} {frame_sha256} OPEN_IMAGES=0"


def inspect_one(row,window,marker):
    need(type(row) is dict and set(row)==OBJECTS and
         all(type(row[key]) is type(window[key]) and row[key]==window[key] for key in IDENTITY),
         "PJSR_TERMINAL_WINDOW_IDENTITY")
    age=monotonic()-row["inspectionTime"]
    need(0<=age<=2 and type(row["consoleDocumentId"]) is str and 0<len(row["consoleDocumentId"])<=200,
         "PJSR_TERMINAL_OBSERVATION_STALE")
    need(row["windowInteractionState"]=="ReadyForUserInteraction" and row["consoleIdle"] is True and
         all(type(row[x]) is int and row[x]==0 for x in
             ("ownedModalWindows","otherVisibleWindows","visibleDataDocuments")),"PJSR_TERMINAL_BUSY_OR_DOCUMENT")
    text=row["transcript"]
    need(type(text) is str and 0<len(text)<=65536 and "\x00" not in text,"PJSR_TERMINAL_TRANSCRIPT")
    lines=[line.strip("\r") for line in text.split("\n") if line.strip()]
    related=[line for line in lines if PREFIX in line]
    need(related==[marker],"PJSR_TERMINAL_MARKER_BINDING")
    # The marker must be the final substantive line. Idle/readiness come from separate live controls.
    need(lines[-1]==marker,"PJSR_TERMINAL_TRAILING_OUTPUT")
    return sha256(text.encode("utf-8")).hexdigest()


def read_terminal(scope,frame_sha256,window,*,revalidate,observe):
    """Use only the production observer bound to the reviewed console and workspace selectors."""
    marker=expected_marker(scope,frame_sha256)
    need(revalidate()==window,"PJSR_TERMINAL_WINDOW_DRIFT")
    first=observe(dict(window))
    first_sha=inspect_one(first,window,marker)
    need(revalidate()==window,"PJSR_TERMINAL_WINDOW_DRIFT")
    last=observe(dict(window))
    last_sha=inspect_one(last,window,marker)
    need(revalidate()==window,"PJSR_TERMINAL_WINDOW_DRIFT")
    need(first["inspectionTime"]<=last["inspectionTime"] and monotonic()-last["inspectionTime"]<=2 and
         first["consoleDocumentId"]==last["consoleDocumentId"] and first_sha==last_sha,
         "PJSR_TERMINAL_OBSERVATION_DRIFT")
    return {"schema":"BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2",
            "reservation":scope["reservation"],"request":scope["request"],"frameSha256":frame_sha256,
            "marker":marker,"transcriptSha256":last_sha,"imageWindowCount":0,
            "window":{key:window[key] for key in IDENTITY}}
