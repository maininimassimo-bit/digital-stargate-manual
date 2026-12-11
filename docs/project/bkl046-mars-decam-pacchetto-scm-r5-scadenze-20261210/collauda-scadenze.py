"""Check both lifetimes at their boundaries with the reviewed native budget."""
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
API=runpy.run_path(str(HERE/"controllo.py"))
budget=(HERE/"budget-nativo.json").read_bytes()
window=API["session_deadline"]
epoch=API["WINDOWS_TO_UNIX_MS"]
t0=1780000000000
lease={"originalParentFiletime":str((t0+epoch)*10_000)}
job={"notBeforeMs":t0+2500,"expiresAtMs":t0+62500,"authorityExpiresAtMs":t0+1300000}


def refusal(current,bound=job,source=budget,original=lease,label="DECAM_SCM_JOB_DISPATCH_WINDOW"):
    try:
        window(bound,original,source,now_ms=current)
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def expired_close_refused():
    from contextlib import contextmanager
    broker=runpy.run_path(str(HERE.parent/"BKL046-MARS-DECam-Broker-Operatore-V4-20261210/broker.py"))
    serve=broker["serve_bound"]
    hooks=serve.__globals__
    scope=dict(operation=broker["OPERATION"],reservation="00000000-0000-4000-8000-000000000022",
               session=2,slot=221,request="scope",nonce="0"*32,descriptorSha256="a"*64,
               originalParentPid=222,currentSha256="b"*64,r4ManifestSha256="c"*64)
    lease={**scope,"activeSha256":"d"*64,"originalSha256":"e"*64}
    limit=window(job,{"originalParentFiletime":str((t0+epoch)*10_000)},budget,now_ms=t0+3500)
    time=t0+3500
    ready=[]
    confirmed=[]

    @contextmanager
    def open_pipe(*args,**kwargs):
        yield 10

    def transact(handle,*,expected_client,respond,seconds,accept_seconds):
        nonlocal time
        assert handle==10 and expected_client(333)
        request={key:scope[key] for key in ("operation","session","reservation","slot")}
        request.update(action="START_NATIVE",bindingSha256="e"*64,entrySha256="f"*64)
        assert respond(broker["canonical"](request),333)==b"fixture-signature"
        time=limit-1

    def ended(action):
        nonlocal time
        confirmed.append(action)
        time=limit

    hooks["load"]=lambda *_:dict(address="fixture",serve=open_pipe,transact_server=transact)
    hooks["time_ns"]=lambda:time*1_000_000
    try:
        serve(enrollment_nonce=scope["nonce"],expires_ms=limit,service_sid="fixture",operator_sid="fixture",
              bridge_pid=333,scope=scope,verify_bridge=lambda pid:pid==333,verify_service=lambda:None,
              read_lease=lambda:lease,issue=lambda row:b"fixture-signature",ready=ready.append,
              confirmed=ended,fixture=True)
    except ValueError as error:
        assert str(error)=="DECAM_BROKER_CONTINUITY"
        assert ready==confirmed==["START_NATIVE"]
    else:
        raise AssertionError("CLOSE_NATURAL accepted at session deadline")

if __name__=="__main__":
    assert window(job,lease,budget,now_ms=t0+62500-1)==t0+1200000
    assert window({**job,"authorityExpiresAtMs":t0+120000},lease,budget,now_ms=t0+3500)==t0+120000
    refusal(t0+62500)
    refusal(t0+2499)
    refusal(t0+3500,{**job,"expiresAtMs":t0+62501})
    refusal(t0+3500,{**job,"authorityExpiresAtMs":t0+62000})
    refusal(t0+3500,source=budget+b" ",label="DECAM_SCM_JOB_NATIVE_BUDGET_PIN")
    refusal(t0+3500,original={"originalParentFiletime":"x"},label="DECAM_SCM_JOB_NATIVE_PARENT_TIME")
    old_parent={"originalParentFiletime":str((t0+epoch-1300000)*10_000)}
    refusal(t0+3500,original=old_parent,label="DECAM_SCM_JOB_NATIVE_SESSION_EXPIRED")
    dispatch=(HERE/"dispatcher.py").read_text(encoding="utf-8")
    assert 'expires_ms=scoped["sessionExpiresAtMs"]' in dispatch
    assert 'expires_ms=scoped["job"]["expiresAtMs"]' not in dispatch
    expired_close_refused()
    print(json.dumps({"expiredCloseRefusedByBroker":True,"expiredDispatchRefused":True,"overlongDispatchRefused":True,"futureDispatchRefused":True,
                      "authorityExpiryCapsSession":True,"originalParentCreationCapsSession":True,
                      "tamperedBudgetRefused":True,"windowsFiletimeChecked":True,
                      "alreadyExpiredScientificSessionRefused":True,"dispatcherUsesSessionDeadline":True,
                      "pixInsightStarted":False,"canonicalAdmissionRequested":False},indent=2))