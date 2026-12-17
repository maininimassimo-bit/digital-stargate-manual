import ctypes as ct
from ctypes import wintypes as w
import json
from os import getpid
from pathlib import Path
from subprocess import Popen,PIPE
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from uuid import uuid4

base=Path("O:/")
root=base/"BKL046-MARS-DECam-Gaia-chiusura-v1"
local=Path(__file__).parent
sys.path.insert(0,str(root))
import chiusura_gaia as g
assert g.digest(Path(g.__file__).read_bytes())=="ac768b12adf54a5655de8ba362e8ccddcfd85733a15e7f8133f13939c4019afe"
sys.path.insert(0,str(local))
from chiusura import DecamClose
from guardian import isolated_guardian,OPERATION
observer=base/'BKL046-MARS-DECam-Gaia-parent-R4-v1'/'original_parent.py'
assert g.digest(observer.read_bytes())=='762988040211010a3a6f9794a0123d734fe67d2d4d8207da28720b90566bc7bf'
sys.path.insert(0,str(observer.parent))
from original_parent import _original_parent,ProcessObservers,r4
helper=base/'BKL046-MARS-roundtrip-padre-figlio-v1'/'identita.py'
assert g.digest(helper.read_bytes())=='3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca'
sys.path.insert(0,str(helper.parent))
from identita import LiveProcess,image_digest


def clock(t):return str((t.dwHighDateTime<<32)|t.dwLowDateTime)


def witness_facts(child):
    api=ct.WinDLL('kernel32',use_last_error=True)
    api.GetProcessTimes.argtypes=[w.HANDLE,*([ct.POINTER(w.FILETIME)]*4)]
    api.GetProcessTimes.restype=w.BOOL
    api.GetExitCodeProcess.argtypes=[w.HANDLE,ct.POINTER(w.DWORD)]
    api.GetExitCodeProcess.restype=w.BOOL
    clocks=[w.FILETIME() for _ in range(4)]; code=w.DWORD(); handle=int(child._handle)
    assert api.GetProcessTimes(handle,*(ct.byref(f) for f in clocks))
    assert api.GetExitCodeProcess(handle,ct.byref(code))
    return clock(clocks[0]),clock(clocks[1]),code.value


def parent(work,mode):
    lease=json.loads(sys.stdin.buffer.readline())
    scope=lease['scope']; grant=lease['grant']
    script=base/'BKL046-MARS-roundtrip-rilascio-v4'/'finestra-test.py'
    assert g.digest(script.read_bytes())=='8c2712f3484f41bdbd6089ff92dd892ceedda fefdecb0a396e34ce8cb92b8a10'.replace(' ','')
    qt=base/'BKL046-MARS-roundtrip-console-Qt-v1'/'qt-runtime'
    with _original_parent(Path(lease['state']),scope,lease['ack'],grant,lease['guardianPid']) as live:
        nonce=uuid4().hex; binding=g.digest(g.raw(scope))
        marker=work/'fixture-marker.txt';marker.write_text('GAIA FIXTURE',encoding='ascii')
        with Popen([sys.executable,'-I','-S','-B',str(script),str(qt),str(work),'normal',str(marker)]) as child:
            try:
                end=monotonic()+8; announcement=work/'announced.json'
                while not announcement.exists():
                    if child.poll() is not None or monotonic()>=end:raise RuntimeError('No witness window')
                    sleep(.04)
                window=json.loads(announcement.read_bytes()); birth,_,_=witness_facts(child)
                with LiveProcess(child.pid) as query:
                    facts=query.observe()
                assert window['pid']==child.pid and facts['creationFiletime']==birth
                img=image_digest(Path(facts['exe'])); hwnd=window['hwnd']; session=facts['session']
                target=dict(operation=OPERATION,reservation=scope['reservation'],request=nonce,claimSha256=binding,
                      pid=child.pid,hwnd=hwnd,session=session,title='DSG finestra scientifica già verificata',creationFiletime=birth,
                      imageSha256=img,registry=lease['state'],acquiredSha256=grant['activeSha256'],originalSha256=grant['originalSha256'],
                      callerPid=lease['ack']['callerPid'],parentPid=scope['originalParentPid'],parentCreationFiletime=scope['originalParentFiletime'])
                target.update(scientificRequest="decam-case",descriptorSha256="b"*64)
                result=dict(schema="BKL046_DECAM_TERMINAL_V1",slot=221,nonce=nonce,descriptorSha256="b"*64,
                            scope=dict(reservation=scope["reservation"],session=session,operation=OPERATION,
                                       request=target["scientificRequest"]),
                            outcome="NEGATIVE_CAUSE_UNPROVEN",
                            stages=[dict(field=field,requestSha256="c"*64,replySha256="d"*64) for field in ("Orion","M20")])
                raw=g.raw(result)
                receipt_file=work/"decam-terminal.json"
                receipt_file.write_bytes(raw)
                receipt=dict(observed=result,receiptSha256=g.digest(raw))
                handle=int(child._handle)
                def inspect_child():
                    b,finished,code=witness_facts(child)
                    return dict(state='ORIGINAL_HANDLE_RUNNING' if child.poll() is None else 'ORIGINAL_HANDLE_EXIT_OBSERVED',
                        sameOriginalPopenAndHandle=int(child._handle)==handle,pid=child.pid,creationFiletime=b,imageSha256=img,
                        originalHandleExitFiletime=finished,originalHandleExitCode=code,popenExitAfter=child.poll())
                def finish():
                    child.wait(timeout=8)
                    return inspect_child()
                consumed=[]
                def authorize(claim):
                    assert claim["terminalSha256"]==receipt["receiptSha256"] and claim["nonce"]==nonce
                    if mode=="altered":
                        receipt_file.write_bytes(raw+b" ")
                    return dict(claim,expiresMs=g.time_ms()+(-100 if mode=="expired" else 15000))
                def consume(permit,claim):
                    consumed.append(permit["terminalSha256"])
                    return len(consumed)==1 and all(permit[key]==value for key,value in claim.items())
                closer=DecamClose(window_call=g.window_call,wait_window_gone=g.wait_window_gone)
                def close():
                    return closer.run(directory=work,read_terminal=lambda:receipt,target=target,
                            observe_original=inspect_child,authorize=authorize,consume=consume,
                            check_custody=lambda:live(scope),wait_original_exit=finish,
                            check_settings_after_exit=lambda:live(scope))
                try:
                    out=close()
                except ValueError as exc:
                    expected={"expired":"DECAM_CLOSE_AUTHORITY","altered":"DECAM_CLOSE_TERMINAL_DRIFT"}
                    assert str(exc)==expected.get(mode),(mode,exc)
                    assert child.poll() is None and not g.wait_window_gone(hwnd,.05)
                    assert not consumed and not (work/"window-close-intent.json").exists()
                    out=dict(rejected=str(exc),originalStillLive=True)
                else:
                    assert mode=="valid" and consumed==[receipt["receiptSha256"]]
                    assert out["originalExit"]["originalHandleExitCode"]==0 and out["windowGone"]
                    assert (work/"decam-terminal-frame.png").stat().st_size>100
                    assert (work/"window-close-intent.json").is_file()
                try:
                    close()
                except ValueError as exc:
                    assert str(exc)=="DECAM_CLOSE_NO_RETRY"
                else:
                    raise AssertionError("Close retry accepted")
                (work/"close-observed.json").write_bytes(g.raw(out))
            finally:
                if child.poll() is None:
                    (work/'stop').touch()
                    child.wait(timeout=10)


def run_case(mode):
    with TemporaryDirectory(prefix="tmp-decam-close-",dir=root) as folder:
        work=Path(folder)
        with isolated_guardian(work) as guardian:
            with Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),str(work),mode],stdin=PIPE) as child:
                with LiveProcess(child.pid) as query:
                    facts=query.observe()
                birth=facts["creationFiletime"]
                grant=guardian.bind(dict(pid=child.pid,creationFiletime=birth))
                grant.update(activeSha256=grant["acquiredSha256"],guardianPid=guardian.process.pid,milestone="BKL-046")
                ack=dict(status="ORIGINAL_BOUND",pid=child.pid,creationFiletime=birth,callerPid=getpid())
                scope=dict(operation=OPERATION,reservation=guardian.reservation,session=facts["session"],
                           originalParentPid=child.pid,originalParentFiletime=birth)
                child.communicate(g.raw(dict(scope=scope,ack=ack,grant=grant,state=str(guardian.registry),
                                           guardianPid=guardian.process.pid))+b"\n",timeout=40)
            assert child.returncode==0
            guardian.guard()
            release=guardian.release(child.returncode,work) if mode=="valid" else None
        observed=json.loads((work/"close-observed.json").read_bytes())
        if mode!="valid":
            assert (guardian.registry/"active.json").read_bytes()==guardian.acquired
            assert not (guardian.registry/f"{guardian.reservation}-released.json").exists()
            return dict(case=mode,isolatedReservationRetained=True,**observed)
        return dict(case=mode,closed=True,originalExitCode=observed["originalExit"]["originalHandleExitCode"],
                    isolatedReleaseSha256=release)

if len(sys.argv)>1:
    parent(Path(sys.argv[1]),sys.argv[2])
else:
    state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    before=state.read_bytes()
    cases=[run_case(mode) for mode in ("valid","expired","altered")]
    assert state.read_bytes()==before
    print(json.dumps(dict(cases=cases,canonicalActiveSha256=g.digest(before),installedR4Isolated=True,
                          realQtWindowAndOrdinaryClose=True,terminalAndAuthorityFixture=True,
                          nativePixInsight=False,canonicalAdmissionRequested=False),sort_keys=True))