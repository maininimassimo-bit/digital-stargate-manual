import ctypes as ct
from ctypes import wintypes as w
import json
from os import environ,getpid
from pathlib import Path
from subprocess import Popen,PIPE
import sys
from tempfile import mkdtemp
from time import monotonic,sleep
from uuid import uuid4

root=Path('O:/BKL046-MARS-DECam-Gaia-chiusura-v1')
fixture_root=Path(environ['DSG_MARS_WITNESS_FIXTURE_ROOT'])
base=root.parent
sys.path.insert(0,str(root))
import chiusura_gaia as g
sys.path.insert(0,str(fixture_root))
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


def parent(work):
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
                result=dict(schema='BKL046_DECAM_GAIA_RESULT_V1',slot=221,gaiaReadbackVerified=True,reservation=scope['reservation'],
                            nonce=nonce,bindingSha256=binding,descriptorSha256='87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32')
                raw=g.raw(result); (work/'gaia-result.json').write_bytes(raw)
                handle=int(child._handle)
                def inspect_child():
                    b,finished,code=witness_facts(child)
                    return dict(state='ORIGINAL_HANDLE_RUNNING' if child.poll() is None else 'ORIGINAL_HANDLE_EXIT_OBSERVED',
                        sameOriginalPopenAndHandle=int(child._handle)==handle,pid=child.pid,creationFiletime=b,imageSha256=img,
                        originalHandleExitFiletime=finished,originalHandleExitCode=code,popenExitAfter=child.poll())
                def finish():
                    child.wait(timeout=8)
                    return inspect_child()
                def test_allow(close):
                    permit=dict(close,expiresMs=g.time_ms()+15000)
                    (work/'test-permit.json').write_bytes(g.raw(permit))
                    return permit
                out=g.GaiaClose().run(directory=work,receipt=dict(observed=result,receiptSha256=g.digest(raw)),
                    target=target,observe_original=inspect_child,authorize=test_allow,
                    check_custody=lambda:live(scope),wait_original_exit=finish,check_settings_after_exit=lambda:live(scope))
                (work/'close-observed.json').write_bytes(g.raw(out))
            finally:
                if child.poll() is None:
                    (work/'stop').touch()
                    child.wait(timeout=10)


def main():
    work=Path(mkdtemp(prefix='tmp-',dir=fixture_root))
    with isolated_guardian(work) as guardian:
        with Popen([sys.executable,'-I','-S','-B',str(Path(__file__)),str(work)],stdin=PIPE) as child:
            watchers=ProcessObservers(r4.toolhelp)
            with watchers.open(child.pid) as handle:
                birth=str(watchers.sample({child.pid:handle})[child.pid]['creationFiletime'])
            grant=guardian.bind(dict(pid=child.pid,creationFiletime=birth))
            grant.update(activeSha256=grant['acquiredSha256'],guardianPid=guardian.process.pid,milestone='BKL-046')
            ack=dict(status='ORIGINAL_BOUND',pid=child.pid,creationFiletime=birth,callerPid=getpid())
            scope=dict(operation=OPERATION,reservation=guardian.reservation,session=2,originalParentPid=child.pid,originalParentFiletime=birth)
            child.communicate(g.raw(dict(scope=scope,ack=ack,grant=grant,state=str(guardian.registry),guardianPid=guardian.process.pid))+b'\n',timeout=40)
        assert child.returncode==0
        release=guardian.release(child.returncode,work)
    observed=json.loads((work/'close-observed.json').read_bytes())
    report=dict(QtWindowClosed=True,originalHandleExitCode=observed['originalExit']['originalHandleExitCode'],
                installedR4Isolated=True,isolatedReleaseSha256=release,folder=work.name,
                gaiaReceiptAndCloseAuthorizationSimulated=True,pixInsightStarted=False,admissionRequested=False)
    (fixture_root/'witness-summary.json').write_bytes(g.raw(report));print(json.dumps(report))

if len(sys.argv)>1:parent(Path(sys.argv[1]))
else:main()