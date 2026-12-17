"""Acquire and release the distinct orientation lease through the installed R4 guardian."""
from contextlib import nullcontext,suppress
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from uuid import UUID

from applicazione import observe_spawn
from dispatch_padre import dispatch_frame
from chiudi_sonda import EXIT
from conferma import PIN,require,wire
from fonte_r4 import ReadAuthority,identity
from rilascio import OrientationRelease,guarded_bytes,read_reply
from verifica import OPERATION

R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
PINS={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}


def installation(python):
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and Path(python).is_absolute() and
        all(sha256((R4/name).read_bytes()).hexdigest()==digest for name,digest in PINS.items()),
        "ZTF_ORIENTATION_CONTROLLER_INSTALLATION")
    return [str(python),"-I","-S","-B",str(R4/"coordinator.py"),"--milestone","BKL-046",
            "--operation",OPERATION,"--guardian","--identity-v2"]


def _send(process,value):
    raw=wire(value)+bytes([10])
    require(len(raw)<=2048,"ZTF_ORIENTATION_CONTROLLER_FRAME")
    process.stdin.write(raw)
    process.stdin.flush()


def _run(*,guardian_argv,parent_argv,state,work_base,controller_claim,dispatch,preflight,seconds,require_permit=False,process_custody=None):
    require(0<seconds<=120 and preflight() is True,"ZTF_ORIENTATION_CONTROLLER_PREFLIGHT")
    root=Path(work_base)
    require(root.is_absolute() and root.drive=="O:" and root.resolve(strict=True)==root,
            "ZTF_ORIENTATION_CONTROLLER_DIRECTORY")
    directory=identity(state,directory=True)
    acquired=controller_claim.acquire()
    require(type(acquired) is dict and set(acquired)=={"action","claimSha256","sessionNonce"} and
        acquired["action"]=="ACQUIRE" and PIN.fullmatch(acquired["claimSha256"]),
        "ZTF_ORIENTATION_CONTROLLER_CLAIM")
    guard=parent=guard_witness=parent_witness=None
    try:
        guard=subprocess.Popen(guardian_argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        guard_witness=observe_spawn(guard)
        ready=read_reply(guard.stdout,15)
        require(set(ready)=={"status","reservation"} and ready["status"]=="LEASE_READY",
                "ZTF_ORIENTATION_CONTROLLER_READY")
        reservation=ready["reservation"]
        uuid=UUID(reservation)
        require(uuid.version==4 and str(uuid)==reservation,"ZTF_ORIENTATION_CONTROLLER_READY")
        work=root/reservation
        work.mkdir()
        parent=subprocess.Popen(parent_argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        parent_witness=observe_spawn(parent)
        _send(guard,dict(command="BIND_ORIGINAL",pid=parent.pid,creationFiletime=str(parent_witness.creation)))
        require(read_reply(guard.stdout,15)==dict(status="ORIGINAL_BOUND",pid=parent.pid,callerPid=os.getpid(),
            creationFiletime=str(parent_witness.creation)),"ZTF_ORIENTATION_CONTROLLER_PARENT")
        names=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
        pins={name:sha256(guarded_bytes(state/name)).hexdigest() for name in names}
        authority=ReadAuthority(state,directory_id=directory,reservation=reservation,original=parent_witness,
            guardian=guard_witness,caller_pid=os.getpid(),record_pins=pins,operation=OPERATION)
        admitted=authority.read()
        require(controller_claim.bind(authority,acquired) is True and authority.read()==admitted,
                "ZTF_ORIENTATION_CONTROLLER_CLAIM_BIND")
        release=OrientationRelease(state=state,authority=authority,guardian=guard,parent=parent,witness=parent_witness,
            claim_sha256=acquired["claimSha256"],require_permit=require_permit)
        handoff=dict(schema="ZTF_R4_PARENT_HANDOFF_V1",admission=admitted,guardianPid=guard.pid,
            guardianCreationFiletime=str(guard_witness.creation),guardianSession=guard_witness.session,
            callerPid=os.getpid(),recordPins=pins,registryDirectoryIdentity=list(directory),workRoot=work.as_posix(),
            sessionNonce=acquired["sessionNonce"],claimSha256=acquired["claimSha256"])
        context=process_custody(parent,guard,authority) if process_custody is not None else nullcontext()
        with context:
            dispatched=dispatch(authority,handoff)
            require(authority.read()==admitted,"ZTF_ORIENTATION_CONTROLLER_DISPATCH")
            if require_permit:
                frame=dispatch_frame(handoff,dispatched)
                _send(parent,handoff)
                _send(parent,frame)
            else:
                require(dispatched is True,"ZTF_ORIENTATION_CONTROLLER_DISPATCH")
                _send(parent,handoff)
            result=read_reply(parent.stdout,seconds)
            require(set(result)=={"evidenceSha256","originalExitVerified"} and result["originalExitVerified"] is True and
                    PIN.fullmatch(result["evidenceSha256"]),"ZTF_ORIENTATION_CONTROLLER_EXIT")
            return release.commit(work/EXIT,result["evidenceSha256"])
    finally:
        for proc in (parent,guard):
            if proc is not None and proc.stdin and not proc.stdin.closed:
                with suppress(OSError):
                    proc.stdin.close()
        for witness in (parent_witness,guard_witness):
            if witness is not None:
                witness.close()


def run_orientation(*,python,parent_argv,work_base,controller_claim,dispatch,preflight,seconds,process_custody):
    require(callable(process_custody),"ZTF_ORIENTATION_PROCESS_CUSTODY")
    return _run(guardian_argv=installation(python),parent_argv=parent_argv,state=R4/"state",work_base=work_base,
        controller_claim=controller_claim,dispatch=dispatch,preflight=preflight,seconds=seconds,require_permit=True,process_custody=process_custody)
