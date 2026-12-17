"""Resolve and launch exactly the command approved for the active R4 attempt."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import Popen

from conferma import require, wire
from profilo_nativo import build_argv

EXECUTABLE = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
EXECUTABLE_SHA256 = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
DESCRIPTOR_SHA256 = "3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"


class NativeLaunch:
    def __init__(self, *, plan, custody, descriptor_bytes, lock_files, read_live, admitted):
        require(sha256(descriptor_bytes).hexdigest()==DESCRIPTOR_SHA256, "ZTF_LAUNCH_DESCRIPTOR")
        descriptor=json.loads(descriptor_bytes)
        scope=plan["scope"]
        require(descriptor["slot"]==1 and descriptor["pixInsightSha256"]==EXECUTABLE_SHA256 and
                descriptor["operation"]==scope["operation"]==admitted["operation"] and
                plan["launchDescriptorSha256"]==DESCRIPTOR_SHA256 and
                scope["reservation"]==admitted["reservation"]==custody.directory.name and
                scope["session"]==admitted["session"],"ZTF_LAUNCH_SCOPE")
        self._directory=custody.directory
        self._argv=build_argv(EXECUTABLE,self._directory/"avvio-native.js",plan["xspd"]["slot"])
        self._custody=custody
        self._read_live=read_live
        self._admitted=dict(admitted)
        pins=custody.verify_before_launch()
        require(pins["bindingSha256"]==plan["signedBindingSha256"] and
                pins["entrySha256"]==descriptor["pjsrSha256"] and
                pins["root"]==self._directory.as_posix(),"ZTF_LAUNCH_SCRIPT")
        self._pins=dict(pins)
        self._request=dict(action="START_NATIVE",operation=scope["operation"],reservation=scope["reservation"],
            session=scope["session"],slot=descriptor["slot"],profileSlot=plan["xspd"]["slot"],
            bindingSha256=pins["bindingSha256"],entrySha256=pins["entrySha256"],
            startupScriptSha256=pins["startupScriptSha256"],argvSha256=sha256(wire(self._argv)).hexdigest())
        self._binary=lock_files([dict(path=EXECUTABLE.as_posix(),sha256=EXECUTABLE_SHA256,
                                    byteLength=EXECUTABLE.stat().st_size)],guard=self._guard)
        self._state="PREPARED"
        self._process=None

    def _guard(self):
        require(self._read_live()==self._admitted,"ZTF_LAUNCH_ADMISSION_LOST")

    def read_prepared_start(self):
        require(self._state=="PREPARED","ZTF_LAUNCH_ORDER")
        self._guard()
        require(self._custody.verify_before_launch()==self._pins,"ZTF_LAUNCH_SCRIPT_DRIFT")
        self._binary.verify()
        self._guard()
        return dict(self._request)

    def start(self, application, *, authorize, consume):
        proof=None
        def approve(pins):
            nonlocal proof
            require(pins==self._pins,"ZTF_LAUNCH_SCRIPT_DRIFT")
            current=self.read_prepared_start()
            proof=authorize(current)
            return proof is not None

        def spawn(directory):
            require(directory==self._directory and proof is not None and
                    consume(proof,dict(self._request)) is True,"ZTF_LAUNCH_PERMIT")
            self._guard()
            self._state="DISPATCHING"
            self._process=Popen(self._argv,executable=str(EXECUTABLE),cwd=directory)
            self._state="RUNNING"
            return self._process

        return application.start(approve,spawn)

    def abandon_before_launch(self):
        require(self._state=="PREPARED","ZTF_LAUNCH_ABANDON_ORDER")
        self._binary.release()
        self._state="CLOSED"

    def release_after_exit(self, application):
        require(self._state=="RUNNING" and application.process is self._process,"ZTF_LAUNCH_EXIT_ORDER")
        exit_facts=application.verify_exit()
        require(exit_facts["pid"]==self._process.pid,"ZTF_LAUNCH_EXIT_IDENTITY")
        self._binary.release()
        self._state="CLOSED"
        return exit_facts
