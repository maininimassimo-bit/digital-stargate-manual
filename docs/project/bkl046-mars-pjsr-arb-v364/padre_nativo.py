"""Native PJSR parent entry for an already bound canonical R4 reservation."""
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
from socket import gethostname
from time import monotonic, sleep, time_ns

HERE=Path(__file__).parent
ROOT=HERE.parent
PLAN="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84"
OPERATION="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
MODULES={
    "parent":("BKL046-MARS-PJSR-ARB-v364/original_parent.py",
              "a051376b7677bd5422206973c29a6acd0c126053662234cde8981bb0754f4b87"),
    "entry":("BKL046-MARS-PJSR-ingresso-nativo-v354/ingresso.py",
             "1bc44eecf52cab40fc201c4d319c90c0eab701051150cf0e3bd9e34384bafa25"),
    "pipe":("BKL046-MARS-PJSR-padre-nativo-v359/pipe_avvio.py",
            "5866569f58d5149babfe5bced2c9e0f6786171b18c102c875bf788c9a1d7f98e"),
    "peer":("BKL046-MARS-PJSR-testimone-v351/attesta_testimone.py",
            "044bef69585517d8a66f1450b04dcd020fc316a886189330cd37d960f12db3f6"),
    "identity":("BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"),
    "window":("BKL046-MARS-PJSR-identita-finestra-v356/finestra_nativa.py",
              "6cd3906cd8e75267db8061e368cdf497dd7f8ce03da73356639f840e4336c3fc"),
    "close":("BKL046-MARS-PJSR-chiusura-vincolata-v357/chiusura.py",
             "5268e0c21cf159b9e792f456c5a671fd5604ef511af7cd8ae354629871e8102e"),
    "preflight":("BKL046-MARS-PJSR-ARB-v364/preflight.py",
                 "79bf69f3c00e7c692481e111e84a24f77c4802e894d08bbb8d25c0273cc4ea0c"),
}


def need(ok,error):
    if not ok:
        raise ValueError(error)


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def load(role):
    rel,pin=MODULES[role]
    path=ROOT/rel
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"PJSR_PARENT_DEPENDENCY:"+role)
    module={"__file__":str(path),"__name__":"witness_"+role}
    exec(compile(raw,str(path),"exec"),module)
    return module


def persist(path,row):
    raw=encoded(row)
    with path.open("xb") as file:
        need(file.write(raw)==len(raw),"PJSR_PARENT_RECEIPT_WRITE")
        file.flush()
        os.fsync(file.fileno())
    need(path.read_bytes()==raw,"PJSR_PARENT_RECEIPT_READBACK")
    return sha256(raw).hexdigest()


def permit(authorize,proposal):
    result=authorize(json.loads(encoded(proposal)))
    need(type(result) is dict and set(result)=={"request","expiresUtcMs"} and
         encoded(result["request"])==encoded(proposal) and type(result["expiresUtcMs"]) is int,
         "PJSR_PARENT_PERMIT_SCOPE")
    expires=result["expiresUtcMs"]
    check_expiry(expires)
    return expires


def check_expiry(expires):
    need(0<expires-time_ns()//1000000<=60000,"PJSR_PARENT_PERMIT_EXPIRED")


def start_boundary(check_scope,scan,expiry,create):
    need(check_scope(),"PJSR_PARENT_START_FENCED")
    need(scan()==[],"PJSR_PARENT_OTHER_PIXINSIGHT_PRESENT")
    need(check_scope(),"PJSR_PARENT_START_FENCED")
    check_expiry(expiry)
    return create()


def parent_scope_values(scope, grant, request, nonce):
    need(scope["operation"]==OPERATION and grant["operation"]==OPERATION and
         scope["reservation"]==grant["reservation"] and int(scope["session"])>0,
         "PJSR_PARENT_SCOPE")
    return {**{k:scope[k] for k in ("operation","reservation","session")},
            "request":request,"nonce":nonce,"descriptorSha256":PLAN}


def run_admitted(*, parent_scope, grant, acknowledge, guardian_pid, request, nonce,
                 authorize_start, authorize_close):
    """The operator must authenticate and consume per-action permits before returning them.

    Failures propagate so the outer operator withholds release. This function
    never requests admission, adopts or terminates a process, or issues RELEASE.
    """
    need(gethostname().upper()=="DSG-SHARED","PJSR_PARENT_HOST")
    scope=parent_scope_values(parent_scope,grant,request,nonce)
    modules={role:load(role) for role in MODULES}
    parent=modules["parent"]
    entry=modules["entry"]
    with parent["canonical_original_parent"](scope=parent_scope,ack=acknowledge,grant=grant,
                                              guardian_pid=guardian_pid) as observe:
        check=lambda s,g:s==scope and g==grant and observe(parent_scope)
        with entry["prepare"](scope,grant,verified_admission=check) as (take,prepared):
            pipe=modules["pipe"]["LocalPipe"]
            with pipe(prepared["endpoint"]) as listener:
                argv,cwd=take()
                folder=Path(cwd)
                start=dict(action="START_NATIVE",**scope,sourceSha256=prepared["scriptSha256"],
                           activeSha256=grant["activeSha256"],originalSha256=grant["originalSha256"],
                           argv=list(argv))
                start_expiry=permit(authorize_start,start)
                start_pin=persist(folder/"start-intent.json",start)
                preflight=modules["preflight"]
                need(not preflight["memory"]()["budgetReasons"],"PJSR_PARENT_MEMORY_RESERVES")
                child=start_boundary(lambda:check(scope,grant),parent["r4"].scan_pixinsight,start_expiry,
                    lambda:subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL,shell=False))
                identity=modules["identity"]
                with identity["LiveProcess"](child.pid) as hold:
                    image=hold.observe()
                    need(Path(image["exe"])==entry["IMAGE"] and image["session"]==scope["session"] and
                         int(image["creationFiletime"])>int(parent_scope["originalParentFiletime"]),
                         "PJSR_PARENT_NATIVE_IDENTITY")
                    proof=modules["peer"]["OriginalPeer"](hold,launch_facts=image,scope=scope,
                                                      assert_admitted=lambda s:check(dict(s),grant))
                    frame_pin=proof.authenticate(listener.accept(40),field="Witness",
                                                  invocation="pipe-witness-v351",
                                                  reply_sha256=prepared["intentSha256"],seconds=3)
                    need(frame_pin==prepared["frameSha256"],"PJSR_PARENT_FRAME")
                    # The witness template closes its pipe 1.5 seconds after flushing the frame.
                    settled=monotonic()+1.6
                    while monotonic()<settled:
                        need(hold.observe()==image and check(scope,grant),"PJSR_PARENT_FRAME_FENCED")
                        sleep(.08)
                    window_module=modules["window"]
                    window,revalidate=window_module["bind_window"](
                        hold,image,scope=scope,title="PixInsight",check_admission=lambda s:check(s,grant))
                    closing=dict(action="CLOSE_NATURAL",**scope,frameSha256=frame_pin,window=window,
                                 startIntentSha256=start_pin,originalSha256=grant["originalSha256"])
                    close_expiry=permit(authorize_close,closing)
                    close_deadline=monotonic()+min(5,(close_expiry-time_ns()//1000000)/1000)
                    close_path=folder/"close-intent.json"
                    close=modules["close"]["close_once"](
                        close_path,scope=scope,grant=grant,
                        frame_sha256=frame_pin,expected_frame_sha256=prepared["frameSha256"],
                        observed=window,revalidate=revalidate,deadline=close_deadline)
                    need(child.wait(timeout=20)==0 and hold.api.WaitForSingleObject(hold.handle,0)==0 and
                         not window_module["user"].IsWindow(window["hwnd"]) and check(scope,grant),
                         "PJSR_PARENT_ORIGINAL_EXIT")
                    close_raw=close_path.read_bytes()
                    need(close_raw==encoded(close)+b"\n","PJSR_PARENT_CLOSE_READBACK")
                    result=dict(scope=scope,exit=dict(pid=image["pid"],creationFiletime=image["creationFiletime"],
                                                     exitCode=0,windowGone=True),
                                frameSha256=frame_pin,sourceSha256=prepared["scriptSha256"],
                                startIntentSha256=start_pin,closeIntentSha256=sha256(close_raw).hexdigest())
                    result_pin=persist(folder/"native-exit.json",result)
                    return {**result,"nativeExitSha256":result_pin}
