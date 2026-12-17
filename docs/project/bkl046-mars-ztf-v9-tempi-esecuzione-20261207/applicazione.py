"""Start the authorized application only after reserving its supervised pipe endpoints."""
import ctypes as ct
from ctypes import wintypes as w
import os

from fonte_r4 import ProcessWitness,kernel
from conferma import require


def observe_spawn(process):
    require(process.poll() is None,"ZTF_APP_PROCESS_EXITED")
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    handle=int(process._handle)
    if not kernel.GetProcessTimes(handle,*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    witness=ProcessWitness(process.pid,creation,session.value)
    if process.poll() is not None:
        witness.close()
        raise ValueError("ZTF_APP_PROCESS_EXITED")
    return witness


def validate_registered_parent(parent,admission,read_live):
    parent.check()
    require(admission["originalParentPid"]==parent.pid==os.getpid() and
            admission["session"]==parent.session and read_live()==admission,
            "ZTF_APP_R4_REGISTERED_PARENT")


class ApplicationSupervisor:
    def __init__(self, *, group, custody, registered_parent, admission, read_live, bind_inputs=None, profile):
        self._group=group
        self._custody=custody
        self._parent=registered_parent
        self._admission=dict(admission)
        self._read_live=read_live
        self._bind_inputs=bind_inputs
        self._profile=profile
        self._started=False
        self.process=None
        self._witness=None

    def __enter__(self):
        validate_registered_parent(self._parent,self._admission,self._read_live)
        self._group.__enter__()
        return self

    def start(self,authorize_launch,spawn_original):
        require(not self._started,"ZTF_APP_START_REPLAY")
        self._group.assert_waiting_application()
        self._started=True
        validate_registered_parent(self._parent,self._admission,self._read_live)

        def authorize(pins):
            validate_registered_parent(self._parent,self._admission,self._read_live)
            return authorize_launch(pins) is True

        self.process=self._custody.create_original(authorize,spawn_original,
            preflight=self._profile.assert_before_launch)
        self._custody.verify_original(self.process)
        self._witness=observe_spawn(self.process)
        if self._bind_inputs is not None:
            self._bind_inputs(self._witness)
        self._group.bind_application(application=self._witness,
            registered_parent=self._parent,read_live=self._read_live,admission=self._admission)
        return self.process

    def finish_channels(self,seconds=None):
        require(self._witness is not None,"ZTF_APP_PROCESS_NOT_BOUND")
        return self._group.finish(seconds)

    def observe(self):
        require(self._witness is not None and self.process.pid==self._witness.pid,
                "ZTF_APP_PROCESS_NOT_BOUND")
        self._witness.check()
        return dict(pid=self._witness.pid,creationFiletime=str(self._witness.creation),
                    session=self._witness.session)

    def verify_exit(self):
        require(self.process is not None and self._witness is not None and self._witness.handle is not None,
                "ZTF_APP_EXIT_NOT_BOUND")
        exit_code=self.process.poll()
        require(exit_code is not None and kernel.WaitForSingleObject(self._witness.handle,0)==0,
                "ZTF_APP_EXIT_UNPROVEN")
        return dict(pid=self._witness.pid,creationFiletime=self._witness.creation,
                    session=self._witness.session,exitCode=exit_code)

    def release_inputs(self,inputs,actual):
        require(self.verify_exit()==actual,"ZTF_APP_INPUT_RELEASE_EXIT")
        inputs.release_after_exit(self._witness,lambda candidate:
            candidate is self._witness and self.verify_exit()==actual)

    def __exit__(self,exc_type,error,traceback):
        try:
            self._group.__exit__(exc_type,error,traceback)
        finally:
            if self._witness is not None:
                self._witness.close()