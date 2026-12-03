"""Start the DECam candidate only from a reviewed, currently admitted scope."""
from hashlib import sha256
from os import environ, fsync, getpid
from pathlib import Path
import json
import re
from time import time_ns

PI=Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
PI_HASH="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
OPERATION="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
FRAGMENT="82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499"
HEX=re.compile("[0-9a-f]{64}")

def require(value,error):
    if not value:
        raise ValueError(error)

def digest(value):
    return sha256(value).hexdigest()

def write_once(path,data):
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        fsync(file.fileno())

class DecamNativeStart:
    """Stage exact, held inputs before issuance. Launch only after permit consumption."""

    def __init__(self,owner,*,check_image,open_locks,scan_pixinsight):
        self._owner=owner
        self._check_image=check_image
        self._open_locks=open_locks
        self._scan=scan_pixinsight
        self._prepare_attempted=False
        self._start_attempted=False
        self._prepared=None
        self._locks=None

    def prepare(self,*,scope,directory,payload,fragment,render_report,observe,check_custody,check_capacity):
        require(not self._prepare_attempted,"DECAM_NATIVE_PREPARE_CONSUMED")
        self._prepare_attempted=True
        scope=dict(scope)
        require(scope["operation"]==OPERATION and type(scope["originalParentPid"]) is int and
                scope["originalParentPid"]==getpid() and type(scope["session"]) is int and scope["session"]>0,
                "DECAM_NATIVE_START_SCOPE")
        directory=Path(directory)
        require(directory.is_absolute() and directory.drive.upper()=="O:" and
                directory.name==scope["reservation"] and directory.resolve(strict=True)==directory and
                not tuple(directory.iterdir()),"DECAM_NATIVE_START_DIRECTORY")
        require(type(payload) is bytes and payload.startswith(b"#engine v8\n") and
                digest(payload)==render_report["startupSha256"] and type(fragment) is bytes and digest(fragment)==FRAGMENT and
                isinstance(render_report["bindingSha256"],str) and HEX.fullmatch(render_report["bindingSha256"]),
                "DECAM_NATIVE_START_MATERIAL")

        def guard():
            require(observe(scope) is True and check_custody() is True and check_capacity(directory) is True,
                    "DECAM_NATIVE_START_GUARD")
        guard()
        require(not self._scan() and self._check_image(PI,PI_HASH) is True,"DECAM_NATIVE_PREPARE_RUNTIME")
        startup=directory/"decam-startup.js"
        xspd=directory/"decam-fragment.xspd"
        marker=directory/"decam-start-prepared.json"
        evidence=dict(schema="BKL046_DECAM_START_PREPARED_V1",reservation=scope["reservation"],operation=OPERATION,
                      originalParentPid=scope["originalParentPid"],session=scope["session"],slot=221,
                      bindingSha256=render_report["bindingSha256"],entrySha256=render_report["startupSha256"],
                      entryBytes=len(payload),fragmentSha256=FRAGMENT,fragmentBytes=len(fragment))
        encoded=json.dumps(evidence,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
        # The marker is written last and is retained under the same read-lock custody.
        files=((startup,payload),(xspd,fragment),(marker,encoded))
        for path,data in files:
            write_once(path,data)
        self._locks=self._open_locks([dict(path=path.as_posix(),sha256=digest(data),byteLength=len(data))
                                      for path,data in files],guard=guard)
        guard()
        self._locks.verify()
        self._prepared=(directory,startup,evidence,guard)
        return dict(evidence)

    def start_prepared(self,permit,authenticate_start):
        require(self._prepared is not None and not self._start_attempted,"DECAM_NATIVE_START_CONSUMED")
        self._start_attempted=True
        directory,startup,evidence,guard=self._prepared
        wanted={key:evidence[key] for key in ("operation","reservation","session","slot","bindingSha256","entrySha256")}
        wanted["action"]="START_NATIVE"
        require(type(permit) is dict and set(permit)==set(wanted)|{"expiresMs"} and
                all(type(permit[key]) is type(value) and permit[key]==value for key,value in wanted.items()) and
                type(permit["expiresMs"]) is int,"DECAM_NATIVE_START_PERMIT")

        def ready():
            guard()
            require(not self._scan() and permit["expiresMs"]>time_ns()//1000000,"DECAM_NATIVE_START_LAST_FENCE")
            self._locks.verify()

        ready()
        require(self._check_image(PI,PI_HASH) is True,"DECAM_NATIVE_START_IMAGE")
        require(authenticate_start(dict(permit),dict(wanted)) is True,"DECAM_NATIVE_START_AUTHORITY")
        ready()
        argv=(str(PI),"--new=221","--automation-mode","--no-startup-check-updates","--startup-script="+str(startup))
        temp=directory/"tmp"
        temp.mkdir()
        with (directory/"native-stdout.log").open("xb") as output,(directory/"native-stderr.log").open("xb") as errors:
            ready()
            self._owner.launch(argv,cwd=directory,env=dict(environ,TEMP=str(temp),TMP=str(temp)),stdout=output,stderr=errors)
        return wanted

    def release_original(self,confirm_exit):
        require(callable(confirm_exit) and confirm_exit(self._owner) is True,"DECAM_NATIVE_START_EXIT_UNPROVEN")
        if self._locks is not None:
            self._locks.release()
            self._locks=None