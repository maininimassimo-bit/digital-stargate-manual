"""Bind a frozen NGC288 witness to a caller-authenticated canonical R4 observation."""
from hashlib import sha256
from pathlib import Path
import runpy

ROOT=Path(__file__).parent.parent
OPERATION="BKL046_NGC288_FITS_READER_WITNESS_001"
ARCHIVE="3d5f5b68d8bf2b0ce7965f46f169801a937d3ff5119c293e2ba7fa4dcfd0d92b"
BINDING="449e00fda95b32cf95674178100586cff1ac832bc3a57a074e40f2dad4b69f16"

def pinned(name, expected):
    path=ROOT/name
    body=path.read_bytes()
    if sha256(body).hexdigest()!=expected:
        raise ValueError(f"Unverified dependency: {path.name}")
    return runpy.run_path(str(path))

def load():
    ticket=pinned("BKL046-Orion-F658N-ticket-candidata-R4-20261204/ticket.py",
                  "22f1ae873e5621b3bb2865a2217fa833aa020d2cebe68c932b83a780d7f930fe")
    r4=pinned("DSG-Shared-BKL046-Drizzle-R4-evidence-0bf67a31294a/r4_drizzle.py",
              "7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f")
    dq=pinned("BKL046-N11B-Drizzle-DQ-geometria-20261204/valuta.py",
              "d24e2a178bae96b6b99f1f2104a79123f22be7da1553048fa13f65df6adbf294")
    package=pinned("BKL046-NGC288-riscontro-lettura-fits-20261205/pacchetto.py",
                   "028e1d0f4b037c283d73faab13582a5b8efbc449e6e3789d61d62af144f1c1cf")
    return ticket,r4,dq,package

def issue(libs, *, records,frame,handle,archive,mode,released_raw):
    """Call only with bytes and an original handle observed by the R4 parent."""
    if released_raw is not None:
        raise ValueError("NGC288_ALREADY_RELEASED")
    if mode not in ("REPLICA","NATIVE_READER_WITNESS"):
        raise ValueError("NGC288_WITNESS_MODE")
    ticket,r4,dq,package=libs
    expectation,process=ticket["bind_frame"](({"OPERATION":OPERATION},r4,(None,dq)),
                                             records,frame,handle)
    bundle=package["verify"](archive)
    if bundle["sha256"]!=ARCHIVE or bundle["bindingSha256"]!=BINDING:
        raise ValueError("NGC288_BUNDLE_PIN")
    return {"schema":"BKL046_NGC288_FITS_RUNTIME_TICKET_V1","mode":mode,
            "frame":expectation,"process":process,"bundleSha256":ARCHIVE,
            "bindingSha256":BINDING,"planSha256":bundle["planSha256"],"scriptSha256":bundle["scriptSha256"],
            "readerWitnessOnly":True,"admissionEstablishedByThisTool":False,"authorizesRelease":False}

def check(libs,ticket_bytes,expected_sha256,**authority):
    if type(ticket_bytes) is not bytes or sha256(ticket_bytes).hexdigest()!=expected_sha256:
        raise ValueError("NGC288_TICKET_BYTES_CHANGED")
    fresh=issue(libs,**authority)
    if libs[2]["encode"](libs[2]["decode"](ticket_bytes))!=libs[2]["encode"](fresh):
        raise ValueError("NGC288_TICKET_SCOPE_CHANGED")
    return fresh
