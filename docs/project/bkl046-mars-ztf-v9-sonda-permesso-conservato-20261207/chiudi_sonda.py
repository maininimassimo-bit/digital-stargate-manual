"""Close only the original orientation probe after its completed observation."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from cattura_finestra import capture_original
from conferma import require,wire
from finestra_nativa import bind_window,owned_visible,user
from fonte_r4 import from_pairs,identity,open_record,record_identity
from ricevuta_orientamento import RESULT
from verifica import OPERATION,verify_observations

HEX=re.compile(r"[a-f0-9]{64}")
PENDING="orientation-close-observation.json"
FRAME="orientation-original-window.png"
FRAME_CAP=16*1024**2
INTENT="orientation-close-intent.json"
EXIT="orientation-exit-release.json"
PERMIT="orientation-release-permit.json"
RECEIPT_CAP=64*1024
post=user.PostMessageW
post.argtypes=(w.HWND,w.UINT,w.WPARAM,w.LPARAM)
post.restype=w.BOOL


def digest(raw):
    return sha256(raw).hexdigest()


def read_held(path,maximum):
    pin=identity(path)
    with open_record(path) as file:
        raw=file.read(maximum+1)
        require(0<len(raw)<=maximum and pin==identity(path)==record_identity(os.fstat(file.fileno())),
                "ZTF_ORIENTATION_CLOSE_FILE")
    return raw,pin


def durable(target,data):
    with target.open("xb") as file:
        require(file.write(data)==len(data),"ZTF_ORIENTATION_CLOSE_WRITE")
        file.flush()
        os.fsync(file.fileno())
    require(read_held(target,len(data))[0]==data,"ZTF_ORIENTATION_CLOSE_READBACK")


def read_observation(root,admitted,original,script_sha256,max_arcsec):
    raw,pin=read_held(root/RESULT,RECEIPT_CAP)
    row=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(row) is dict and wire(row)==raw and
        set(row)=={"schema","admission","pid","creationFiletime","scriptSha256","rawObservations","selected"} and
        row["schema"]=="BKL046_ZTF_ORIENTATION_OBSERVATION_RECEIPT_V1" and row["admission"]==admitted and
        row["pid"]==original["pid"] and row["creationFiletime"]==original["creationFiletime"] and
        row["scriptSha256"]==script_sha256,"ZTF_ORIENTATION_CLOSE_OBSERVATION")
    observed=row["rawObservations"]
    scope=observed["scope"]
    require(all(scope[k]==admitted[k] for k in ("operation","session","reservation")) and
            row["selected"]==verify_observations(observed,expected_scope=scope,expected_pid=original["pid"],
                                                   max_arcsec=max_arcsec),"ZTF_ORIENTATION_CLOSE_ORIENTATION")
    return raw,pin,scope


def close_orientation(*,work,admitted,claim,application,read_live,script_sha256,max_arcsec,title,window_class,
                      authorize_close,consume_close,authorize_release,seconds,read_release_permit=None):
    root=Path(work)
    require(admitted["operation"]==OPERATION and root.is_absolute() and root.drive=="O:" and
        root.name==admitted["reservation"] and HEX.fullmatch(script_sha256) and 0<seconds<=30 and
        claim["action"]=="ACQUIRE" and HEX.fullmatch(claim["claimSha256"]),"ZTF_ORIENTATION_CLOSE_SCOPE")
    root_pin=identity(root,directory=True)
    original=application.observe()
    require(original["pid"]!=admitted["originalParentPid"] and original["session"]==admitted["session"],
            "ZTF_ORIENTATION_CLOSE_ORIGINAL")
    raw,receipt_pin,scope=read_observation(root,admitted,original,script_sha256,max_arcsec)

    def verify_live(proposed):
        return proposed==scope and read_live()==admitted and identity(root,directory=True)==root_pin

    window,revalidate=bind_window(application,original,scope=scope,title=title,expected_class=window_class,
        check_admission=verify_live)
    frame,_=capture_original(window,revalidate,scope)()
    request=dict(action="CLOSE_ORIENTATION_PROBE",operation=OPERATION,reservation=scope["reservation"],
        request=scope["request"],session=original["session"],pid=original["pid"],hwnd=window["hwnd"],
        creationFiletime=original["creationFiletime"],observationSha256=digest(raw),
        screenshotSha256=digest(frame),windowSha256=digest(wire(window)),scriptSha256=script_sha256,claimSha256=claim["claimSha256"])
    deadline=monotonic()+9

    def guard():
        require(monotonic()<deadline and verify_live(scope) and application.observe()==original and
            read_held(root/RESULT,RECEIPT_CAP)==(raw,receipt_pin) and revalidate()==window,
            "ZTF_ORIENTATION_CLOSE_DRIFT")

    guard()
    durable(root/FRAME,frame)
    frame_pin=read_held(root/FRAME,FRAME_CAP)
    pending=wire(dict(schema="BKL046_ZTF_ORIENTATION_CLOSE_OBSERVATION_V1",request=request,window=window))
    durable(root/PENDING,pending)
    pending_pin=read_held(root/PENDING,RECEIPT_CAP)
    require(frame_pin[0]==frame and pending_pin[0]==pending,"ZTF_ORIENTATION_CLOSE_PUBLICATION_DRIFT")

    def verify_publication():
        require(read_held(root/FRAME,FRAME_CAP)==frame_pin and read_held(root/PENDING,RECEIPT_CAP)==pending_pin,
                "ZTF_ORIENTATION_CLOSE_PUBLICATION_DRIFT")

    permit=authorize_close(dict(request))
    require(permit is not None,"ZTF_ORIENTATION_CLOSE_PERMISSION")
    guard()
    verify_publication()
    durable(root/INTENT,wire(dict(schema="BKL046_ZTF_ORIENTATION_CLOSE_INTENT_V1",request=request,window=window)))
    guard()
    require(consume_close(permit,dict(request)) is True,"ZTF_ORIENTATION_CLOSE_PERMISSION")
    guard()
    verify_publication()
    if not post(window["hwnd"],0x0010,0,0):
        raise ct.WinError(ct.get_last_error())
    application.process.wait(timeout=seconds)
    facts=application.verify_exit()
    require(facts["pid"]==original["pid"] and str(facts["creationFiletime"])==original["creationFiletime"] and
        facts["session"]==original["session"] and facts["exitCode"]==0 and not user.IsWindow(window["hwnd"]) and
        not owned_visible(original["pid"]) and verify_live(scope),
        "ZTF_ORIENTATION_CLOSE_EXIT")
    proof=dict(request,exitCode=0,windowGone=True,originalHandleVerified=True)
    expected=dict(action="RELEASE_ORIENTATION_PROBE",reservation=scope["reservation"],
        claimSha256=claim["claimSha256"],observationSha256=digest(raw))
    require(authorize_release(dict(proof))==expected,"ZTF_ORIENTATION_CLOSE_RELEASE_PERMISSION")
    require(verify_live(scope) and read_held(root/RESULT,RECEIPT_CAP)==(raw,receipt_pin),
            "ZTF_ORIENTATION_CLOSE_RELEASE_DRIFT")
    verify_publication()
    content=wire(dict(schema="BKL046_ZTF_ORIENTATION_EXIT_RELEASE_V1",admission=admitted,proof=proof,decision=expected))
    if read_release_permit is not None:
        packet=read_release_permit()
        require(type(packet) is bytes and 0<len(packet)<=4096,"ZTF_ORIENTATION_CLOSE_RELEASE_PERMIT")
        durable(root/PERMIT,packet)
        content=wire(dict(schema="BKL046_ZTF_ORIENTATION_SIGNED_EXIT_RELEASE_V1",admission=admitted,
            proof=proof,decision=expected,operatorPermitSha256=digest(packet)))
    durable(root/EXIT,content)
    return dict(evidenceSha256=digest(content),originalExitVerified=True)
