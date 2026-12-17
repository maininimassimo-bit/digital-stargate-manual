"""One reviewed execution budget and one guardian-owned Windows job."""
import threading

from anchor_budget import GuardianObserver, capture
import job_api
import revocation_event


class GuardianExecution:
    def __init__(self, *, operation, reservation, guardian, seconds, observer_factory=GuardianObserver):
        self.anchor = capture(operation=operation, reservation=reservation, guardian=guardian,
                              reviewed_seconds=seconds)
        self.observer = observer_factory(self.anchor)
        self.job = job_api.new_job()
        try:
            self.event = revocation_event.private_event()
        except BaseException as error:
            try:
                self._close_job()
            except BaseException as cleanup:
                error.add_note(repr(cleanup))
            raise
        self.signalled = False
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.expired = None
        self.thread = threading.Thread(target=self._watch, daemon=True)
        try:
            self.thread.start()
        except BaseException:
            try:
                self._close_job()
            finally:
                job_api.checked(job_api.close(self.event))
            raise

    def _close_job(self):
        if self.job is not None:
            job_api.checked(job_api.close(self.job))
            self.job = None

    def _remaining(self):
        if self.expired is None:
            try:
                return self.observer.remaining_ns()
            except BaseException as error:
                self.expired = error
        failure = RuntimeError("R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION")
        for cleanup in (self._signal_revocation,self._close_job):
            try:
                cleanup()
            except BaseException as error:
                failure.add_note(repr(error))
        raise failure from self.expired

    def _signal_revocation(self):
        if not self.signalled:
            revocation_event.signal(self.event)
            self.signalled = True

    def _watch(self):
        while not self.stop.is_set():
            try:
                with self.lock:
                    remaining = self._remaining()
            except RuntimeError:
                return
            self.stop.wait(min(remaining / 1000000000, 0.1))

    def transfer(self, api, parent, identity):
        with self.lock:
            self._remaining()
            if api.process_identity(parent) != identity or not api.alive(parent):
                raise RuntimeError("R4_JOB_EXECUTION_ORIGINAL_PARENT")
            handle = api.duplicate_into(self.job, parent, 5)
            waiting=api.duplicate_into(self.event,parent,0x100000)
            return dict(protocol="DSG_PI_TEMPORARY_JOB_HANDLE_V2", handle=str(handle),
                        revocation=str(waiting),budget=self.anchor.packet())

    def require_running(self):
        with self.lock:
            self._remaining()

    def close(self):
        self.stop.set()
        try:
            self.thread.join(timeout=3)
            if self.thread.is_alive():
                raise RuntimeError("R4_JOB_EXECUTION_WATCHER_UNCERTAIN")
        finally:
            with self.lock:
                try:
                    self._close_job()
                finally:
                    job_api.checked(job_api.close(self.event))
