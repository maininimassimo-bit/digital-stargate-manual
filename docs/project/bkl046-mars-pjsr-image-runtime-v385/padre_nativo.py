"""Native PJSR parent entry for an already bound canonical R4 reservation."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import os
import re
import subprocess
from socket import gethostname
from time import monotonic, sleep, time_ns

HERE=Path(__file__).parent
ROOT=HERE.parent
PLAN="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84"
OPERATION="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001"
PROFILE=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control/profile.json")
MODULES={
    "runtime":("BKL046-MARS-PJSR-image-runtime-v385/image_runtime.py","b39a696ac3f014fb0a4593b39ff764993a0344d85fa1249f37c35e8e3be939fd"),
    "uia":("BKL046-MARS-PJSR-UIA-runtime-v384/uia_adapter.py","0a9abd44888172dca578723aa35ca21e29e88262b79a4106c265830cf21a57fa"),
    "terminal":("BKL046-MARS-PJSR-launcher-terminale-v377/terminale_binding.py","b716a40de48ea4bea4c2a98d754647c1e847fc0d7fa0ef5fa93bd867ab2d25e4"),
    "parent":("BKL046-MARS-PJSR-ARB-v364/original_parent.py",
              "a051376b7677bd5422206973c29a6acd0c126053662234cde8981bb0754f4b87"),
    "entry":("BKL046-MARS-PJSR-image-runtime-v385/ingresso.py","6fc2015a45f02da95bf7e80557af8e13c6a03a0b67193141a4dd04c567e2f72b"),
    "pipe":("BKL046-MARS-PJSR-padre-nativo-v359/pipe_avvio.py",
            "5866569f58d5149babfe5bced2c9e0f6786171b18c102c875bf788c9a1d7f98e"),
    "peer":("BKL046-MARS-PJSR-testimone-v351/attesta_testimone.py",
            "044bef69585517d8a66f1450b04dcd020fc316a886189330cd37d960f12db3f6"),
    "identity":("BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"),
    "window":("BKL046-MARS-PJSR-identita-finestra-v356/finestra_nativa.py",
              "6cd3906cd8e75267db8061e368cdf497dd7f8ce03da73356639f840e4336c3fc"),
    "close":("BKL046-MARS-PJSR-preflight-budget-v382/chiusura_terminale.py","d67972d0aaa0311f8344d09585cf1fd48df305e0c46dac5a267df19dc34348f6"),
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


def verified_profile(profile_sha256, entry):
    need(type(profile_sha256) is str and re.fullmatch("[a-f0-9]{64}",profile_sha256),
         "PJSR_NATIVE_UI_PROFILE_REQUIRED")
    try:
        with entry["file_hold"](PROFILE,profile_sha256):
            row=json.loads(PROFILE.read_bytes())
    except FileNotFoundError as error:
        raise ValueError("PJSR_NATIVE_UI_PROFILE_REQUIRED") from error
    need(type(row) is dict and set(row)=={"schema","imageSha256","windowClass","selectors"} and
         row["schema"]=="BKL046_PJSR_NATIVE_UI_PROFILE_V1" and
         row["imageSha256"]==entry["RUNTIME_PINS"][entry["IMAGE"]] and
         type(row["windowClass"]) is str and 0<len(row["windowClass"])<255 and
         type(row["selectors"]) is dict,"PJSR_NATIVE_UI_PROFILE_SCOPE")
    selectors=row["selectors"]
    need(set(selectors)=={"console","command","emptyWorkspace"},"PJSR_NATIVE_UI_SELECTOR_SET")
    ids=set()
    for selector in selectors.values():
        need(type(selector) is dict and set(selector)=={"automationId","name","className"} and
             all(type(value) is str and len(value)<=200 and "\x00" not in value for value in selector.values()) and
             selector["automationId"] and selector["className"] and selector["automationId"] not in ids,
             "PJSR_NATIVE_UI_SELECTOR_SCOPE")
        ids.add(selector["automationId"])
    return row


def verify_prerequisites(profile_sha256, modules=None):
    if modules is None:
        modules={role:load(role) for role in MODULES}
    entry=modules["entry"]
    profile=verified_profile(profile_sha256,entry)
    observe=modules["uia"]["bind_provider"](profile["selectors"])
    with ExitStack() as held:
        for path,pin in entry["RUNTIME_PINS"].items():
            held.enter_context(entry["file_hold"](path,pin))
    modules["runtime"]["check_pins"](entry["file_hold"])
    return profile,observe


def close_action_deadline(expires):
    remaining=(expires-time_ns()//1000000)/1000
    need(14<=remaining<=60,"PJSR_PARENT_CLOSE_PERMIT_BUDGET")
    return monotonic()+min(18,remaining-1)


def wait_terminal(observe, revalidate, marker, seconds=8):
    prefix=marker.split(" ",1)[0]
    deadline=monotonic()+seconds
    def capture(window):
        while monotonic()<deadline:
            need(revalidate()==window,"PJSR_PARENT_WINDOW_CHANGED")
            row=observe(window)
            text=row.get("transcript")
            need(type(text) is str and len(text)<=65536,"PJSR_PARENT_TERMINAL_TRANSCRIPT")
            if prefix in text:
                return row
            sleep(.08)
        raise ValueError("PJSR_PARENT_TERMINAL_MARKER_TIMEOUT")
    return capture


def run_admitted(*, parent_scope, grant, acknowledge, guardian_pid, request, nonce,
                 authorize_start, authorize_close, profile_sha256):
    """The operator must authenticate and consume per-action permits before returning them.

    Failures propagate so the outer operator withholds release. This function
    never requests admission, adopts or terminates a process, or issues RELEASE.
    """
    need(gethostname().upper()=="DSG-SHARED","PJSR_PARENT_HOST")
    scope=parent_scope_values(parent_scope,grant,request,nonce)
    modules={role:load(role) for role in MODULES}
    parent=modules["parent"]
    entry=modules["entry"]
    profile,observe_ui=verify_prerequisites(profile_sha256,modules)
    with parent["canonical_original_parent"](scope=parent_scope,ack=acknowledge,grant=grant,
                                              guardian_pid=guardian_pid) as observe:
        check=lambda s,g:s==scope and g==grant and observe(parent_scope)
        with entry["prepare"](scope,grant,verified_admission=check) as (take,prepared):
            pipe=modules["pipe"]["LocalPipe"]
            with pipe(prepared["endpoint"]) as listener:
                argv,cwd=take()
                folder=Path(cwd)
                start=dict(action="START_NATIVE",**scope,profileSha256=profile_sha256,
                           sourceSha256=prepared["scriptSha256"],
                           activeSha256=grant["activeSha256"],originalSha256=grant["originalSha256"],
                           argv=list(argv))
                start_expiry=permit(authorize_start,start)
                start_pin=persist(folder/"start-intent.json",start)
                preflight=modules["preflight"]
                need(not preflight["memory"]()["budgetReasons"],"PJSR_PARENT_MEMORY_RESERVES")
                runtime=modules["runtime"]
                child_context=runtime["child_context"]()
                child=start_boundary(lambda:check(scope,grant),parent["r4"].scan_pixinsight,start_expiry,
                    lambda:subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL,shell=False,**child_context))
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
                    observed_modules=runtime["verify_loaded"](hold,image,
                        image_pin=entry["RUNTIME_PINS"][entry["IMAGE"]],
                        qt_core_pin=entry["RUNTIME_PINS"][entry["IMAGE"].with_name("Qt6Core.dll")])
                    persist(folder/"loaded-module-observation.json",{"scope":scope,"count":observed_modules})
                    window_module=modules["window"]
                    window,revalidate=window_module["bind_window"](
                        hold,image,scope=scope,title="PixInsight",expected_class=profile["windowClass"],
                        check_admission=lambda s:check(s,grant))
                    terminal,final_check=modules["terminal"]["bind_terminal"](
                        folder,scope,frame_pin,window,revalidate=revalidate,
                        observe=wait_terminal(observe_ui,revalidate,prepared["terminalMarker"]),
                        observe_again=observe_ui)
                    closing=dict(action="CLOSE_NATURAL",**scope,frameSha256=frame_pin,window=window,
                                 terminalEvidenceSha256=terminal["terminalEvidenceSha256"],
                                 startIntentSha256=start_pin,originalSha256=grant["originalSha256"])
                    close_expiry=permit(authorize_close,closing)
                    close_deadline=close_action_deadline(close_expiry)
                    close_path=folder/"close-intent.json"
                    close=modules["close"]["close_once"](
                        close_path,scope=scope,grant=grant,
                        frame_sha256=frame_pin,expected_frame_sha256=prepared["frameSha256"],
                        observed=window,terminal_evidence=terminal,revalidate=final_check,deadline=close_deadline)
                    need(child.wait(timeout=20)==0 and hold.api.WaitForSingleObject(hold.handle,0)==0 and
                         not window_module["user"].IsWindow(window["hwnd"]) and check(scope,grant),
                         "PJSR_PARENT_ORIGINAL_EXIT")
                    close_raw=close_path.read_bytes()
                    need(close_raw==encoded(close)+b"\n","PJSR_PARENT_CLOSE_READBACK")
                    result=dict(scope=scope,exit=dict(pid=image["pid"],creationFiletime=image["creationFiletime"],
                                                     exitCode=0,windowGone=True),
                                frameSha256=frame_pin,sourceSha256=prepared["scriptSha256"],
                                startIntentSha256=start_pin,terminalEvidenceSha256=terminal["terminalEvidenceSha256"],
                                closeIntentSha256=sha256(close_raw).hexdigest())
                    result_pin=persist(folder/"native-exit.json",result)
                    return {**result,"nativeExitSha256":result_pin}
