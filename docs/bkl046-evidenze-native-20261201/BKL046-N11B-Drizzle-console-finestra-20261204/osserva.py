from hashlib import sha256
import re
import struct


WAIT = "DSG_N11B_WAIT"
DONE = "DSG_N11B_DONE"
MARKER = re.compile(r"^(DSG_N11B_WAIT|DSG_N11B_DONE) "
                    r"([a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}) "
                    r"([a-f0-9]{64})(?: ([a-f0-9]{64}))?$")
MARS = "fe07f35f-ab77-430a-87b7-a529f2187768"
PIN = re.compile(r"[a-f0-9]{64}")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def transcript(text, reservation, entry, receipt):
    need(type(text) is str and 0<len(text)<=262144 and "\x00" not in text,"N11B_CONSOLE_BYTES")
    need(type(reservation) is str and reservation!=MARS and type(entry) is str and PIN.fullmatch(entry)
         and type(receipt) is str and PIN.fullmatch(receipt),"N11B_CONSOLE_SCOPE")
    found=[]
    for line in text.replace("\r\n","\n").split("\n"):
        stripped=line.strip(" \t")
        if not stripped.startswith("DSG_N11B_"):
            continue
        match=MARKER.fullmatch(stripped)
        need(match is not None,"N11B_CONSOLE_MARKER_SHAPE")
        found.append(match.groups())
    need(found==[(WAIT,reservation,entry,None),(DONE,reservation,entry,receipt)],
         "N11B_CONSOLE_MARKER_BINDING")


def screenshot(frame):
    need(type(frame) is bytes and 54<len(frame)<=128*1024*1024 and frame[:2]==b"BM","N11B_CONSOLE_IMAGE")
    declared,offset=struct.unpack_from("<I4xI",frame,2)
    header,width,height,planes,bits,compression=struct.unpack_from("<IiiHHI",frame,14)
    need(declared==len(frame) and offset==54 and header==40 and 0<width<=8192 and 0<abs(height)<=8192
         and (planes,bits,compression)==(1,32,0) and offset+width*abs(height)*4==len(frame),
         "N11B_CONSOLE_IMAGE_SHAPE")
    return [width,abs(height)]


def evidence(*, identity, snapshot, read_text, capture, receipt_raw, binding):
    """Use callbacks already attached to the original live handle and its child console control."""
    need(type(identity) is dict and set(identity)>={"pid","creationFiletime","session","hwnd"}
         and all(type(identity[k]) is int and identity[k]>0 for k in ("pid","session","hwnd"))
         and type(identity["creationFiletime"]) is str and re.fullmatch(r"[1-9][0-9]{0,19}",identity["creationFiletime"]),
         "N11B_CONSOLE_ORIGINAL_IDENTITY")
    need(type(receipt_raw) is bytes and 0<len(receipt_raw)<=1_000_000 and digest(receipt_raw)==binding["receiptSha256"],
         "N11B_CONSOLE_RECEIPT_PIN")
    need(snapshot()==identity,"N11B_CONSOLE_FOREIGN_WINDOW")
    before=read_text()
    transcript(before,binding["reservation"],binding["entrySha256"],binding["receiptSha256"])
    need(snapshot()==identity,"N11B_CONSOLE_FOREIGN_WINDOW")
    frame=capture()
    pixels=screenshot(frame)
    reread=read_text()
    need(snapshot()==identity and before==reread,"N11B_CONSOLE_CHANGED_DURING_CAPTURE")
    return dict(schema="BKL046_N11B_BOUND_CONSOLE_V1",window=identity.copy(),
                reservation=binding["reservation"],entrySha256=binding["entrySha256"],
                receiptSha256=binding["receiptSha256"],consoleSha256=digest(before.encode("utf-8")),
                frameSha256=digest(frame),framePixels=pixels,authorizesClose=False),before,frame


def before_close(proof, *, snapshot, read_text, receipt_raw):
    """A final readback equality check. The caller still owns UI authorization and normal close."""
    need(snapshot()==proof["window"],"N11B_CONSOLE_FOREIGN_WINDOW")
    need(digest(receipt_raw)==proof["receiptSha256"],"N11B_CONSOLE_RECEIPT_PIN")
    text=read_text()
    transcript(text,proof["reservation"],proof["entrySha256"],proof["receiptSha256"])
    need(snapshot()==proof["window"] and digest(text.encode("utf-8"))==proof["consoleSha256"],
         "N11B_CONSOLE_CHANGED_BEFORE_CLOSE")
    return True