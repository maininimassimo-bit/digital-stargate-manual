"""Run the R4 identity protocol for a newly created scientific parent."""
from contextlib import suppress
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from applicazione import observe_spawn
from conferma import OPERATION,require,wire
from fonte_r4 import ReadAuthority,identity
from rilascio import R4Release,guarded_bytes,read_reply

R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
PINS={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}
UUID4=re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")
PIN=re.compile(r"[a-f0-9]{64}")


def production_guardian(python):
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and Path(python).is_absolute(),
            "ZTF_R4_CONTROLLER_HOST")
    require(all(sha256((R4/leaf).read_bytes()).hexdigest()==digest for leaf,digest in PINS.items()),
            "ZTF_R4_CONTROLLER_INSTALLATION")
    return [str(python),"-I","-S","-B",str(R4/"coordinator.py"),"--milestone","BKL-046",
            "--operation",OPERATION,"--guardian","--identity-v2"]


def _send(process,value):
    raw=wire(value)+b"\n"
    require(0<len(raw)<=2048,"ZTF_R4_CONTROLLER_FRAME_SIZE")
    process.stdin.write(raw)
    process.stdin.flush()


def _close_input(process):
    if process is not None and process.stdin is not None and not process.stdin.closed:
        with suppress(OSError):
            process.stdin.close()


def run_bound_attempt(*, guardian_argv,parent_argv,state,work_base,authorize_acquire,bind_acquired_claim,preflight,seconds,dispatch_roles=None):
    """The guardian and the scientific parent are both direct children of the controller."""
    require(callable(bind_acquired_claim) and 0<seconds<=3600 and preflight() is True,"ZTF_R4_CONTROLLER_PREFLIGHT")
    state,work_base=Path(state),Path(work_base)
    require(state.is_absolute() and work_base.is_absolute() and work_base.drive=="O:" and
        state!=work_base and work_base.is_dir(),"ZTF_R4_CONTROLLER_PATHS")
    directory_id=identity(state,directory=True)
    acquired=authorize_acquire()
    require(type(acquired) is dict and set(acquired)=={"action","claimSha256","sessionNonce"} and
        acquired["action"]=="ACQUIRE" and PIN.fullmatch(acquired["claimSha256"]) and
        re.fullmatch(r"[a-f0-9]{32}",acquired["sessionNonce"]),"ZTF_R4_CONTROLLER_ACQUIRE_PERMIT")
    guardian=parent=guardian_witness=parent_witness=None
    try:
        guardian=subprocess.Popen(guardian_argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        guardian_witness=observe_spawn(guardian)
        ready=read_reply(guardian.stdout,45)
        require(set(ready)=={"status","reservation"} and ready["status"]=="LEASE_READY" and
            UUID4.fullmatch(ready["reservation"]),"ZTF_R4_CONTROLLER_READY")
        reservation=ready["reservation"]
        work=work_base/reservation
        work.mkdir()
        parent=subprocess.Popen(parent_argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        parent_witness=observe_spawn(parent)
        _send(guardian,dict(command="BIND_ORIGINAL",pid=parent_witness.pid,
                            creationFiletime=str(parent_witness.creation)))
        bound=read_reply(guardian.stdout,45)
        require(bound==dict(status="ORIGINAL_BOUND",pid=parent_witness.pid,
            creationFiletime=str(parent_witness.creation),callerPid=os.getpid()),"ZTF_R4_CONTROLLER_BIND")
        names=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
        pins={name:sha256(guarded_bytes(state/name)).hexdigest() for name in names}
        authority=ReadAuthority(state,directory_id=directory_id,reservation=reservation,original=parent_witness,
                                guardian=guardian_witness,caller_pid=os.getpid(),record_pins=pins)
        admitted=authority.read()
        require(bind_acquired_claim(authority.read,dict(acquired)) is True and authority.read()==admitted,
                "ZTF_R4_CONTROLLER_CLAIM_BIND")
        release=R4Release(state=state,authority=authority,guardian=guardian,parent=parent,witness=parent_witness,
                          claim_sha256=acquired["claimSha256"])
        request=dict(schema="ZTF_R4_PARENT_HANDOFF_V1",admission=admitted,guardianPid=guardian.pid,
            guardianCreationFiletime=str(guardian_witness.creation),guardianSession=guardian_witness.session,
            callerPid=os.getpid(),recordPins=pins,registryDirectoryIdentity=list(directory_id),
            workRoot=work.as_posix(),sessionNonce=acquired["sessionNonce"],claimSha256=acquired["claimSha256"])
        if dispatch_roles is not None:
            require(dispatch_roles(authority,dict(request)) is True and authority.read()==admitted,
                    "ZTF_R4_CONTROLLER_ROLE_DISPATCH")
        _send(parent,request)
        finished=read_reply(parent.stdout,seconds)
        require(set(finished)=={"evidenceSha256","originalExitVerified"} and PIN.fullmatch(finished["evidenceSha256"]) and
            finished["originalExitVerified"] is True,"ZTF_R4_CONTROLLER_EXIT_EVIDENCE")
        return release.commit(work/"exit-release-evidence.json",finished["evidenceSha256"])
    finally:
        _close_input(parent)
        _close_input(guardian)
        if parent_witness is not None:
            parent_witness.close()
        if guardian_witness is not None:
            guardian_witness.close()


def run_production(*,python,parent_argv,work_base,controller_claim,dispatch_roles,preflight,seconds,
                   configuration,layout_raw,layout_sha256,request,nonce):
    from capacita_avvio import prelaunch_capacity
    from consegna_piano import read_delivered_plan

    require(callable(dispatch_roles),"ZTF_R4_CONTROLLER_ROLE_CONFIG")

    def ready(authority,context):
        if dispatch_roles(authority,context) is not True:
            return False
        claim=dict(action="ACQUIRE",claimSha256=context["claimSha256"],sessionNonce=context["sessionNonce"])
        binding,verify,_=read_delivered_plan(work=context["workRoot"],authority=authority,claim=claim,
            configuration=configuration,layout_raw=layout_raw,layout_sha256=layout_sha256,request=request,nonce=nonce)
        return verify(binding) is True

    return run_bound_attempt(guardian_argv=production_guardian(python),parent_argv=parent_argv,
        state=R4/"state",work_base=work_base,authorize_acquire=controller_claim.acquire,
        bind_acquired_claim=controller_claim.bind,preflight=lambda:preflight() is True and prelaunch_capacity(work_base,R4/"state"),
        seconds=seconds,dispatch_roles=ready)

def run_production_claim_phase(*,python,parent_argv,work_base,dispatch_roles,preflight,seconds,
                               configuration,layout_raw,layout_sha256,request,nonce):
    from acquisizione_controllore import open_claim_controller

    # Verify the canonical installation before consuming the one-shot enrollment.
    production_guardian(python)
    with open_claim_controller(configuration) as claim:
        return run_production(python=python,parent_argv=parent_argv,work_base=work_base,
            controller_claim=claim,dispatch_roles=dispatch_roles,preflight=preflight,seconds=seconds,
            configuration=configuration,layout_raw=layout_raw,layout_sha256=layout_sha256,
            request=request,nonce=nonce)
