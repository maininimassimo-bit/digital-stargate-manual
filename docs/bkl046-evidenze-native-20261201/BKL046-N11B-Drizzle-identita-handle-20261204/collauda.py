from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import subprocess as sp
import sys
from types import SimpleNamespace


HERE=Path(__file__).resolve().parent
PY=Path(sys.executable)
PY_SHA="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
CHILD="import sys; print('READY',flush=True); sys.exit(int(sys.stdin.readline() or '47'))"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    report=Path(sys.argv[1])
    module=runpy.run_path(str(HERE/"identita.py"))
    identity=module["checked_module"](*module["HELPERS"][0])
    k=identity["_api"]()
    k.CloseHandle.argtypes=[module["w"].HANDLE]
    k.CloseHandle.restype=module["w"].BOOL
    session=module["token_session"](k,k.GetCurrentProcess())
    need(session>0,"The test must run in a nonzero Windows session")
    cases=[]
    with ExitStack() as stack:
        def spawn():
            p=stack.enter_context(sp.Popen([str(PY),"-I","-S","-B","-u","-c",CHILD],
                            stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,close_fds=True))
            def cleanup():
                if p.poll() is None:
                    p.stdin.close()
                    p.wait(timeout=5)
            stack.callback(cleanup)
            need(p.stdout.readline().strip()==b"READY","witness not ready")
            return p

        def reject(label,fn,reason):
            try:
                with fn():
                    pass
            except ValueError as exc:
                need(str(exc)==reason,str(exc))
            else:
                raise ValueError(f"{label} accepted")
            cases.append(label)

        def replica(owner,pin=PY_SHA,expected_session=session):
            return module["_bind"](owner,PY,pin,expected_session,native=False)

        original,decoy=spawn(),spawn()
        owner=SimpleNamespace(child=original)
        with replica(owner) as observe:
            start=observe()
            need(start["pid"]==original.pid and start["session"]==session and
                 start["nativeProfileIdentityObserved"] is False and start["originalHandleExitCode"]==259,
                 "running facts")
            owner.child=decoy
            try:
                observe()
            except ValueError as exc:
                need(str(exc)=="original process handle changed",str(exc))
                cases.append("otherPopenRejected")
            else:
                raise ValueError("different Popen accepted")
            owner.child=original
            original.stdin.write(b"0\n")
            original.stdin.flush()
            need(original.wait(timeout=5)==0,"normal witness exit")
            end=observe()
            need(end["pid"]==start["pid"] and end["creationFiletime"]==start["creationFiletime"] and
                 end["session"]==session and end["originalHandleExitCode"]==0 and
                 int(end["originalHandleExitFiletime"])>=int(start["creationFiletime"]),"same handle exit")
        cases.append("sameHandleExitZero")
        try:
            observe()
        except ValueError as exc:
            need(str(exc)=="N11B_IDENTITY_CUSTODY_ENDED",str(exc))
            cases.append("collectorAfterCustodyRejected")
        else:
            raise ValueError("observer survived image custody")
        reference=module["checked_module"](
            HERE.parent/"DSG-Shared-BKL046-Drizzle-R4-evidence-0bf67a31294a"/"r4_drizzle.py",
            "7d03d89cd0c2f3198f562a129cc230cb2a76e3191a8a6cff7fb44630eb057f3f",
        )
        try:
            reference["handle"](start,"ORIGINAL_HANDLE_RUNNING")
        except ValueError as exc:
            need(str(exc)=="UNTRUSTED_NATIVE_HANDLE",str(exc))
            cases.append("replicaEvidenceRejectedByAdapter")
        else:
            raise ValueError("replica evidence reached native adapter")
        other=SimpleNamespace(child=decoy)
        reject("wrongSession",lambda:replica(other,expected_session=session+1),"N11B_IDENTITY_SESSION")
        reject("wrongBinaryPin",lambda:replica(other,pin="a"*64),"N11B_IDENTITY_IMAGE_PIN")
        reject("replicaAsNative",lambda:module["native_binding"](other,session),"N11B_IDENTITY_IMAGE")
        reject("terminatedAdoption",lambda:replica(owner),"original process was not live at binding")
        need(decoy.poll() is None,"test changed decoy unexpectedly")
    result=dict(schema="BKL046_N11B_ORIGINAL_WIN32_IDENTITY_REPLICA_V1",cases=cases,
                sessionFromOriginalProcessToken=True,imageFromOriginalProcessHandle=True,
                binaryHeldReadOnlyThroughObservation=True,pidReopened=False,
                realPixInsightHandleVerified=False,nativeExecutions=0,canonicalAdmission=False,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()