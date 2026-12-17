"""Own the lifetime of an original process's pre-armed local supervisor pipes."""
from dataclasses import dataclass
from math import isfinite
import re
from threading import Event, Lock, Thread
from time import monotonic

from conferma import peer_pid, require
from pipe_locale import LocalPipe

PIPE = re.compile(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}")


@dataclass(frozen=True)
class Channel:
    name: str
    endpoint: str
    run: object


class GuardedPipe:
    """Check cancellation and scope before receiving or emitting each protocol frame."""
    def __init__(self, pipe, guard):
        self._pipe, self._guard = pipe, guard

    def fileno(self):
        return self._pipe.fileno()

    def poll(self, seconds):
        end = monotonic()+seconds
        while True:
            self._guard()
            left = end-monotonic()
            if left<0.001:
                return False
            ready = self._pipe.poll(min(left,0.2))
            self._guard()
            if ready:
                return True

    def recv_bytes(self, maximum):
        self._guard()
        return self._pipe.recv_bytes(maximum)

    def send_bytes(self, message):
        self._guard()
        self._pipe.send_bytes(message)


class SupervisorGroup:
    def __init__(self, channels, *, seconds):
        require(isfinite(seconds) and 0<seconds<=3600,"ZTF_GROUP_DEADLINE")
        self._seconds = seconds
        self._channels = tuple(channels)
        names = set()
        endpoints = set()
        for channel in self._channels:
            require(channel.name and channel.name not in names and
                    channel.endpoint not in endpoints and PIPE.fullmatch(channel.endpoint) and
                    callable(channel.run),"ZTF_GROUP_CHANNELS")
            names.add(channel.name)
            endpoints.add(channel.endpoint)
        require(bool(names),"ZTF_GROUP_CHANNELS")
        self._endpoints = endpoints
        self._stop = Event()
        self._bound = Event()
        self._complete = {name:Event() for name in names}
        self._read_lock = Lock()
        self._result_lock = Lock()
        self._results = {}
        self._fault = None
        self._pipe_threads = []
        self._deadline = None

    def __enter__(self):
        require(self._deadline is None,"ZTF_GROUP_REPLAY")
        self._deadline = monotonic()+self._seconds
        listeners = []
        try:
            for channel in self._channels:
                pipe = LocalPipe(channel.endpoint)
                listeners.append((channel,pipe))
                pipe.begin_accept()
            for channel,pipe in listeners:
                worker = Thread(target=self._serve,args=(channel,pipe),name="ztf-"+channel.name)
                worker.start()
                self._pipe_threads.append(worker)
        except BaseException:
            self._stop.set()
            for _,pipe in listeners[len(self._pipe_threads):]:
                pipe.close()
            self._join(3)
            raise
        return self

    def assert_waiting_application(self):
        self._require_active()
        require(not self._bound.is_set(),"ZTF_GROUP_APPLICATION_REBIND")

    def bind_application(self, *, application, registered_parent, read_live, admission):
        self.assert_waiting_application()
        registered_parent.check()
        application.check()
        require(read_live()==admission and admission["originalParentPid"]==registered_parent.pid and
                application.pid!=registered_parent.pid and
                admission["session"]==registered_parent.session==application.session,
                "ZTF_GROUP_APPLICATION_SCOPE")
        self._application,self._read_live,self._admission = application,read_live,dict(admission)
        self._bound.set()

    def _require_active(self):
        require(not self._stop.is_set(),"ZTF_GROUP_CANCELLED")
        require(self._deadline is not None and monotonic()<self._deadline,"ZTF_GROUP_TIMEOUT")

    def _check_peer(self, pipe):
        self._require_active()
        self._application.check()
        require(peer_pid(pipe)==self._application.pid,"ZTF_GROUP_FOREIGN_PROCESS")

    def _read_authority(self,pipe):
        with self._read_lock:
            self._check_peer(pipe)
            admission = self._read_live()
            require(admission==self._admission,"ZTF_GROUP_ADMISSION_CHANGED")
            return admission

    def _serve(self, channel, pipe):
        try:
            while not self._bound.wait(0.1):
                self._require_active()
            self._require_active()
            def before_accept():
                self._require_active()
                self._application.check()

            pipe.accept_until(self._deadline,before_accept)
            self._check_peer(pipe)
            self._read_authority(pipe)
            safe_pipe = GuardedPipe(pipe,lambda:self._check_peer(pipe))
            result = channel.run(safe_pipe,self._application,lambda:self._read_authority(pipe))
            with self._result_lock:
                self._require_active()
                self._results[channel.name] = result
                self._complete[channel.name].set()
        except BaseException as error:
            with self._result_lock:
                if not self._stop.is_set():
                    self._fault = (channel.name,error)
                    self._stop.set()
        finally:
            pipe.close()

    def _join(self, seconds):
        end = monotonic()+seconds
        for worker in self._pipe_threads:
            worker.join(max(0,end-monotonic()))
        require(not any(worker.is_alive() for worker in self._pipe_threads),"ZTF_GROUP_WORKER_STILL_ACTIVE")

    def finish(self, seconds=None):
        require(self._deadline is not None and self._bound.is_set(),"ZTF_GROUP_NOT_STARTED")
        remaining=max(0,self._deadline-monotonic())
        self._join(remaining if seconds is None else min(remaining,seconds))
        if self._fault is not None:
            name,error = self._fault
            raise ValueError(f"ZTF_GROUP_CHANNEL_FAILED:{name}") from error
        require(set(self._results)==set(self._complete),"ZTF_GROUP_INCOMPLETE")
        return dict(self._results)

    def __exit__(self, *_):
        self._stop.set()
        self._join(3)