"""Rebuild the exact orientation START request from pinned inputs and a live R4 admission."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

from assembla import assemble
from avvia_sonda import EXECUTABLE,EXECUTABLE_SHA256,EXECUTABLE_SIZE,NONCE,SCRIPT_LEAF,ProbeFiles
from conferma import PIN,require,wire
from custodia_profilo import ProfileCustody
from fonte_r4 import identity
from profilo_nativo import build_argv
from verifica import FIELDS,OPERATION,STATIC_SHA256,frames


@contextmanager
def observe_preparation(*,work,read_live,admitted,claim,scope,nonce,profile_directory,profile_slot,
                        configuration,seconds,live_pin):
    root=Path(work)
    require(root.is_absolute() and root.drive=="O:" and root.resolve(strict=True)==root and
            root.name==admitted["reservation"] and scope["operation"]==admitted["operation"]==OPERATION and
            all(scope[key]==admitted[key] for key in ("reservation","session")) and
            scope["subjectSha256"]==configuration["subjectSha256"] and NONCE.fullmatch(nonce) and
            claim["action"]=="ACQUIRE" and PIN.fullmatch(claim["claimSha256"]) and
            configuration["installed"]["pixInsightSha256"]==EXECUTABLE_SHA256 and
            configuration["installed"]["frozenInputsSha256"]==STATIC_SHA256 and 0<seconds<=30 and
            set(live_pin)=={"endpoint","tokenSha256"} and PIN.fullmatch(live_pin["tokenSha256"]),
            "ZTF_PROBE_PREPARATION_SCOPE")
    root_pin=identity(root,directory=True)

    def guard():
        require(read_live()==admitted and identity(root,directory=True)==root_pin,
                "ZTF_PROBE_PREPARATION_DRIFT")

    guard()
    profile=ProfileCustody(profile_directory,scope,profile_slot)
    script,script_pin=assemble(scope=scope,nonce=nonce,live_pin=live_pin,native_profile=profile.startup_pin())
    target=root/SCRIPT_LEAF
    argv=build_argv(EXECUTABLE,target,profile_slot)
    start=dict(admitted,action="START_ORIENTATION_PROBE",scriptSha256=script_pin,
        argvSha256=sha256(wire(argv)).hexdigest(),profileSlot=profile_slot,claimSha256=claim["claimSha256"])
    with ProbeFiles(root,guard) as held:
        held.hold(EXECUTABLE,EXECUTABLE_SIZE,EXECUTABLE_SHA256)
        inputs=frames()
        for field in FIELDS:
            row=inputs[field]
            held.hold(Path(row["inputFits"]),row["reference"]["input"]["byteLength"],row["inputFitsSha256"])
        opened=False

        def read_start():
            nonlocal opened
            profile.assert_before_launch()
            if not opened:
                held.hold(target,len(script),script_pin)
                opened=True
            held.verify()
            profile.assert_before_launch()
            return dict(start)

        yield read_start
