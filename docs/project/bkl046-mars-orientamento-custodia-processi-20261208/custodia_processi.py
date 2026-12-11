"""Hold the three source process DACL changes for one admitted attempt."""
from contextlib import contextmanager, ExitStack
from ctypes import wintypes as w

from conferma import require
from fonte_r4 import kernel
from permessi_processo_sonda import permit_process_observation
from sicurezza_canale_sonda import SERVICE_SID

get_pid = kernel.GetProcessId
get_pid.argtypes = [w.HANDLE]
get_pid.restype = w.DWORD


def _check(process, witness):
    require(process.pid == witness.pid and process.poll() is None and
            get_pid(int(process._handle)) == witness.pid, "ZTF_PROCESS_CUSTODY_HANDLE")
    witness.check()


@contextmanager
def grant_issuer_observation(*, parent, guardian, observer, authority, observer_witness, service_sid):
    require(isinstance(service_sid, str) and SERVICE_SID.fullmatch(service_sid), "ZTF_PROCESS_CUSTODY_SID")
    admitted = authority.read()
    parent_witness, guardian_witness = authority.original, authority.guardian
    peers = ((parent, parent_witness), (guardian, guardian_witness), (observer, observer_witness))
    require(len({witness.pid for _, witness in peers}) == 3 and
            parent_witness.session == observer_witness.session == admitted["session"] and
            admitted["originalParentPid"] == parent_witness.pid, "ZTF_PROCESS_CUSTODY_PEERS")
    with ExitStack() as stack:
        for process, witness in peers:
            _check(process, witness)
            stack.enter_context(permit_process_observation(int(process._handle), service_sid))
            _check(process, witness)
        require(authority.read() == admitted, "ZTF_PROCESS_CUSTODY_DRIFT")
        yield
