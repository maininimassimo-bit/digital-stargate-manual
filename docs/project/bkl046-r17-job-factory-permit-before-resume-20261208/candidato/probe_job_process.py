"""Original, one-shot job-backed process handle for the verified probe."""
import threading

from . import job_api


def require(condition, reason):
    if not condition:
        raise RuntimeError("ORIGINAL_JOB_" + reason)


class OriginalJobProcess:
    def __init__(self, temporary_job, verify_execution):
        require(type(temporary_job) is int and temporary_job > 0 and callable(verify_execution),
                "CUSTODY_REQUIRED")
        self.__job = temporary_job
        self.__surrender_attempted = False
        self.__verify = verify_execution
        self.__actor = threading.get_ident()
        self.__information = None
        self.__attempted = False
        self.__resume_attempted = False
        self.__resumed = False
        self.first_error = None

    @property
    def pid(self):
        return None if self.__information is None else self.__information.pid

    @property
    def _handle(self):
        return self.__handle if self.__information is not None else None

    def _guard(self):
        require(threading.get_ident() == self.__actor and self.first_error is None,"ACTOR_OR_STICKY_FAILURE")
        self.__verify()

    def _surrender(self):
        require(not self.__surrender_attempted and self.__job is not None,"JOB_SURRENDER_CONSUMED")
        self.__surrender_attempted = True
        job_api.checked(job_api.close(self.__job))
        self.__job = None

    def create_suspended_once(self, argv, cwd):
        try:
            self._guard()
            require(not self.__attempted and self.__job is not None,"START_CONSUMED")
            self.__attempted = True
            self.__information = job_api.spawn_suspended(self.__job,argv,cwd,visible=True)
            self.__handle = self.__information.process
            require(job_api.member_is_bound(self.__handle,self.__job),"JOB_MEMBERSHIP")
            self._surrender()
            self._guard()
            return self
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            if self.__job is not None and not self.__surrender_attempted:
                try:
                    self._surrender()
                except BaseException as cleanup:
                    error.add_note(f"ORIGINAL_JOB_SURRENDER: {cleanup!r}")
            raise

    def resume_once(self, held):
        try:
            self._guard()
            require(not self.__resume_attempted and self.__job is None and self.__information is not None and
                    held._process is self and held._handle is self.__handle,"ORIGINAL_SUSPENSION_REQUIRED")
            held.verify()
            require(held.observe()["processObservation"]=="HELD_RUNNING","ORIGINAL_SUSPENDED_PROCESS_EXITED")
            self._guard()
            self.__resume_attempted = True
            require(job_api.resume(self.__information.thread)==1,"SUSPENSION_COUNT")
            self.__resumed = True
            self._guard()
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            raise

    def require_normal_exit_eligible(self):
        self._guard()
        require(self.__resumed and self.__job is None,"NOT_RESUMED_OR_REVOKED")
