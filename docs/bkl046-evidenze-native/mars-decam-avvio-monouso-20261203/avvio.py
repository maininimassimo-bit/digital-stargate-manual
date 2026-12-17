"""Start the DECam candidate only from a reviewed, currently admitted scope."""
from hashlib import sha256
from os import environ, fsync, getpid
from pathlib import Path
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
    """Owns the pre-launch handles. Do not release them before proving original exit."""
    def __init__(self,owner,*,check_image,open_locks,scan_pixinsight):
        self._owner=owner
        self._check_image=check_image
        self._open_locks=open_locks
        self._scan=scan_pixinsight
        self._attempted=False
        self._locks=None

    def start(self,*,scope,directory,payload,fragment,render_report,permit,authenticate_start,
              observe,check_custody,check_capacity):
        require(not self._attempted,"DECAM_NATIVE_START_CONSUMED")
        self._attempted=True
        require(scope["operation"]==OPERATION and scope["originalParentPid"]==getpid() and
                type(scope["session"]) is int and scope["session"]>0,"DECAM_NATIVE_START_SCOPE")
        directory=Path(directory)
        require(directory.is_absolute() and directory.drive.upper()=="O:" and
                directory.name==scope["reservation"] and directory.resolve(strict=True)==directory and
                not tuple(directory.iterdir()),"DECAM_NATIVE_START_DIRECTORY")
        require(type(payload) is bytes and payload.startswith(b"#engine v8\n") and
                digest(payload)==render_report["startupSha256"] and type(fragment) is bytes and
                digest(fragment)==FRAGMENT and isinstance(render_report["bindingSha256"],str) and
                HEX.fullmatch(render_report["bindingSha256"]),"DECAM_NATIVE_START_MATERIAL")
        wanted=dict(action="START_NATIVE",operation=OPERATION,reservation=scope["reservation"],
                    session=scope["session"],slot=221,bindingSha256=render_report["bindingSha256"],
                    entrySha256=render_report["startupSha256"])
        require(type(permit) is dict and set(permit)==set(wanted)|{"expiresMs"} and
                all(type(permit[key]) is type(value) and permit[key]==value for key,value in wanted.items()) and
                type(permit["expiresMs"]) is int,"DECAM_NATIVE_START_PERMIT")

        def guard():
            require(observe(scope) is True and check_custody() is True and check_capacity(directory) is True,
                    "DECAM_NATIVE_START_GUARD")
        def check_ready():
            guard()
            require(not self._scan() and permit["expiresMs"]>time_ns()//1000000,"DECAM_NATIVE_START_LAST_FENCE")

        check_ready()
        require(self._check_image(PI,PI_HASH) is True,"DECAM_NATIVE_START_IMAGE")
        require(authenticate_start(dict(permit),dict(wanted)) is True,"DECAM_NATIVE_START_AUTHORITY")
        check_ready()
        startup=directory/"decam-startup.js"
        xspd=directory/"decam-fragment.xspd"
        write_once(startup,payload)
        write_once(xspd,fragment)
        self._locks=self._open_locks([
            dict(path=startup.as_posix(),sha256=digest(payload),byteLength=len(payload)),
            dict(path=xspd.as_posix(),sha256=FRAGMENT,byteLength=len(fragment)),
        ],guard=guard)
        argv=(str(PI),"--new=221","--automation-mode","--no-startup-check-updates","--startup-script="+str(startup))
        temp=directory/"tmp"
        temp.mkdir()
        with (directory/"native-stdout.log").open("xb") as output,(directory/"native-stderr.log").open("xb") as errors:
            check_ready()
            self._locks.verify()
            self._owner.launch(argv,cwd=directory,env=dict(environ,TEMP=str(temp),TMP=str(temp)),stdout=output,stderr=errors)
        return wanted

    def release_original(self,confirm_exit):
        require(callable(confirm_exit) and confirm_exit(self._owner) is True,"DECAM_NATIVE_START_EXIT_UNPROVEN")
        if self._locks is not None:
            self._locks.release()
            self._locks=None