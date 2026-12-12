"""Connect the first bootstrap start to protected Windows and R4 custody."""
from contextlib import ExitStack, redirect_stdout
import ctypes
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from socket import gethostname
import stat
import subprocess
from zipfile import ZipFile

HERE = Path(__file__).parent
DEPOT = HERE.parent
TRANSITION = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
SC = Path("C:/Windows/System32/sc.exe")
SERVICE = "DSGMarsPjsrIssuer"
OUTPUT = CONTROL/"bootstrap-output"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
ROOT_ID = (9688543307937791995,1970324837324118,1796194153042380300)
LOCK_ID = (9688543307937791995,1125899907192163,1796194153178949500)
INSTALLED_ID = (9688543307937791995,1125899907196095,1796203251526430600)
V478 = DEPOT/"BKL046-MARS-ripresa-portatile-v478"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "BOOTSTRAP_V506_SOURCE")
    return raw


def load(path, pin, location=None):
    raw = checked(path, pin)
    scope = {"__file__":str(location or path),"__name__":"mars_bootstrap_bound"}
    exec(compile(raw,str(path),"exec"),scope)
    return scope


def run(plan_sha256, *, inspect_only=False):
    """Call only from an independently approved and pinned entry point."""
    need(gethostname().upper() == "DSG-SHARED" and ctypes.WinDLL("shell32").IsUserAnAdmin(),
         "BOOTSTRAP_V506_HOST")
    transaction = load(DEPOT/"BKL046-MARS-bootstrap-avvio-v505/avvio.py",
                       "a7b9fefc354309a837c6927cb83a64285ad7e6408361460f0efba42e4b985094")
    pre = load(DEPOT/"BKL046-MARS-preflight-v498/preflight.py",
               "6ea170c5993b62411c49c9a41698b72d04f0ed94c7bc3489b5ceee992ed6ab65")
    requested = checked(HERE/"piano.json",plan_sha256)
    need(requested == transaction["encode"]({
        "schema":"BKL046_MARS_BOOTSTRAP_START_PLAN_V1","host":"DSG-SHARED","bootId":24,
        "attempt":transaction["ATTEMPT"],"workerPolicySha256":transaction["POLICY"],
        "configurationSha256":transaction["CONFIG"],"deploymentReadbackSha256":transaction["DEPLOYMENT"],
        "adapterSha256":digest(Path(__file__).read_bytes()),"r4ActiveSha256":ACTIVE,
        "canonicallyAdmitted":False,"pixInsight":False,
    }),"BOOTSTRAP_V506_PLAN")
    readback = DEPOT/"BKL046-MARS-deployment-riscontro-v504"
    expected_report = json.loads(checked(readback/"rilettura.json",transaction["DEPLOYMENT"]))
    with redirect_stdout(StringIO()) as buffer:
        load(readback/"rileggi.py","254b8d1cbdfd0c02010cb74f9701ca0987b201bdec340fc58b9ab6fc229d9dac")
    need(json.loads(buffer.getvalue()) == expected_report, "BOOTSTRAP_V506_DEPLOYMENT_READBACK")

    libs = {name:pre["load"](TRANSITION/f"{name}.py",pin) for name,pin in pre["COMPONENTS"].items()}
    files, acl, access, intent = (libs[name] for name in ("custodia_r4","acl_bootstrap","r4_access","intento"))
    watch = load(V478/"osservatore_scm.py","b38a5c8a3f43115a5c1eac649c51b8f88dbc85017e874db137f8e39b5f955ef9",
                 TRANSITION/"osservatore_scm.py")
    watch["PROBE"] = transaction["CONFIG"]
    guard = load(V478/"confine.py","2f05b27387a0580017ef54416f4c420848b41c9ad4fafeabc4601ff00fef4254")
    status = pre["load"](TRANSITION/"osserva-servizio.py",watch["PINS"]["osserva-servizio.py"])
    now = pre["load"](TRANSITION/"preosservazione.py",watch["PINS"]["preosservazione.py"])["now_filetime"]
    proof = pre["load"](CONTROL/"service/ricevuta.py","6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5")
    receipt_leaf = proof["NAME"]
    bundle_leaf = "bootstrap.dpapi.json"
    cfg = CONTROL/"service/service-config.json"
    policy = CONTROL/"worker-config.json"
    marker, terminal = (TRANSITION/transaction[key] for key in ("MARKER","TERMINAL"))
    checks = {}

    def owner_acl(handle, flags, protected):
        intent["acl_required"](acl["descriptor"](handle,access["sid_text"]),flags,protected)

    def verify_scm():
        row = status["service_status"](SERVICE)
        expected_status = {"state":1,"pid":0,"serviceType":16,"winError":0,"serviceError":0}
        need(row is not None and all(row[name] == value for name,value in expected_status.items()),
             "BOOTSTRAP_V506_SCM_STATUS")
        expected = {"ImagePath":f'"{CONTROL / "runtime/python/python.exe"}" -I -S -B "{CONTROL / "service/host_servizio.py"}" {transaction["CONFIG"]}',
                    "ObjectName":"NT SERVICE\\"+SERVICE,"Type":16,"ServiceSidType":3,
                    "RequiredPrivileges":["SeChangeNotifyPrivilege"]}
        need(status["configuration"]()==expected,"BOOTSTRAP_V506_SCM_CONFIGURATION")
        with pre["winreg"].OpenKey(pre["winreg"].HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Services"+chr(92)+SERVICE) as key:
            need(all(pre["winreg"].QueryValueEx(key,name)[0]==value for name,value in (("Start",3),("ErrorControl",1))),
                 "BOOTSTRAP_V506_SCM_CONFIGURATION")
            for name in ("DependOnService","DependOnGroup"):
                try:
                    value,_=pre["winreg"].QueryValueEx(key,name)
                except FileNotFoundError:
                    continue
                need(not value,"BOOTSTRAP_V506_SCM_DEPENDENCY")
        for verb,pin in pre["SD_PINS"].items():
            answer=subprocess.run([str(SC),verb,SERVICE],capture_output=True,check=True,timeout=5)
            need(not answer.stderr and digest(answer.stdout)==pin,"BOOTSTRAP_V506_SCM_DESCRIPTOR")

    def snapshot(r4):
        need(r4()==ACTIVE,"BOOTSTRAP_V506_R4")
        pins = files["PINS"]
        identities = {name:list(access["record_identity"]((files["STATE"]/name).lstat())) for name in pins}
        need(r4()==ACTIVE,"BOOTSTRAP_V506_R4")
        return {"reservation":transaction["RESERVATION"],"verifiedSha256":pins,"releaseAbsent":True,
                "writeRightsDenied":60,"recordIdentities":identities}

    def read_record(path):
        with files["hold"](path,False,0x80020000,1) as (handle,_):
            owner_acl(handle,16,False)
            raw = path.read_bytes()
            need(0<len(raw)<=16384,"BOOTSTRAP_V506_RECORD_SIZE")
            return raw

    with ExitStack() as stack:
        def hold(path,directory,rights=0x20001,sharing=3):
            return stack.enter_context(files["hold"](path,directory,rights,sharing))
        hold(TRANSITION.parent,True)
        root, root_id = hold(TRANSITION,True)
        lock, lock_id = hold(TRANSITION/"transition.lock",False,0x80020000,0)
        control, control_id = hold(CONTROL,True)
        output, output_id = hold(OUTPUT,True)
        for leaf in (cfg,policy,CONTROL/"service/ricevuta.py"):
            hold(leaf,False,0x80020000,1)
        need((root_id,lock_id,control_id)==(ROOT_ID,LOCK_ID,INSTALLED_ID),"BOOTSTRAP_V506_IDENTITIES")
        need(files["record_digest"](lock)==pre["LOCK_PIN"],"BOOTSTRAP_V506_LOCK")
        r4_before = None
        terminal_r4 = None

        def stable():
            need(pre["boot_id"]()==24,"BOOTSTRAP_V506_BOOT")
            files["verify_identity"](TRANSITION,True,root_id,root)
            files["verify_identity"](CONTROL,True,control_id,control)
            files["verify_identity"](OUTPUT,True,output_id,output)
            owner_acl(root,3,True)
            owner_acl(lock,0,True)
            checked(cfg,transaction["CONFIG"])
            checked(policy,transaction["POLICY"])

        def state_before_start():
            stable()
            verify_scm()
            pre["absence"](terminal)
            need(not list(OUTPUT.iterdir()),"BOOTSTRAP_V506_OUTPUT_PRESENT")
            with files["production_scope"]() as r4:
                sample = snapshot(r4)
            need(r4_before is None or sample==r4_before,"BOOTSTRAP_V506_R4_DRIFT")
            return sample

        def before():
            pre["absence"](marker)
            state_before_start()
            return {"bootId":24,"attempt":transaction["ATTEMPT"],"workerPolicySha256":transaction["POLICY"]}

        def bind(before_marker,before_start):
            checks.update(marker=before_marker,start=before_start)

        def observe(dispatch):
            return guard["run_guarded"](watch["protected_watch"],dispatch,validate=before,
                                        bind_boundaries=bind,filetime=now)

        def start():
            checks["start"]()
            subprocess.run([str(SC),"start",SERVICE],capture_output=True,check=True,timeout=15)

        def read_outputs():
            stable()
            verify_scm()
            need({entry.name for entry in OUTPUT.iterdir()}=={receipt_leaf,bundle_leaf},"BOOTSTRAP_V506_OUTPUT_SET")
            def read(leaf,limit):
                path = OUTPUT/leaf
                hold(path,False,0x80020000,1)
                before = path.lstat()
                need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
                    not before.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
                    and 0<before.st_size<=limit,"BOOTSTRAP_V506_OUTPUT_FILE")
                raw = path.read_bytes()
                after = path.lstat()
                need(len(raw)==before.st_size and (before.st_mtime_ns,before.st_birthtime_ns)==
                     (after.st_mtime_ns,after.st_birthtime_ns),"BOOTSTRAP_V506_OUTPUT_DRIFT")
                base = 116444736000000000
                return raw,(base+before.st_birthtime_ns//100,base+before.st_mtime_ns//100)
            receipt, receipt_times = read(receipt_leaf,8192)
            bundle, bundle_times = read(bundle_leaf,50000)
            return receipt,bundle,receipt_times,bundle_times

        def prove_r4():
            nonlocal terminal_r4
            terminal_r4 = stack.enter_context(files["production_scope"]())
            final = snapshot(terminal_r4)
            need(final == r4_before,"BOOTSTRAP_V506_R4_DRIFT")
            return final

        def publish(path,raw):
            need(path in (marker,terminal),"BOOTSTRAP_V506_RECORD_SCOPE")
            if path==terminal:
                stable()
                need(terminal_r4 is not None and snapshot(terminal_r4)==r4_before,"BOOTSTRAP_V506_TERMINAL_R4")
                verify_scm()
            with path.open("xb") as file:
                file.write(raw)
                file.flush()
                os.fsync(file.fileno())
            return digest(read_record(path))

        r4_before = state_before_start()
        with watch["debug_scope"]():
            pass
        if inspect_only:
            class ReadinessConfirmed(Exception):
                pass
            def ready():
                raise ReadinessConfirmed()
            try:
                watch["protected_watch"](ready)
            except ReadinessConfirmed:
                return {"schema":"BKL046_MARS_BOOTSTRAP_START_INSPECTION_ONLY_V1","bootId":24,
                        "observerReady":True,"installedFilesVerified":expected_report["filesVerified"],
                        "securityDescriptorsVerified":expected_report["securityDescriptorsVerified"],
                        "r4ActiveSha256":ACTIVE,"outputsAbsent":True,"serviceStarted":False,
                        "pixInsightStarted":False,"canonicallyAdmitted":False}
            raise ValueError("BOOTSTRAP_V506_OBSERVER_NOT_READY")
        result = transaction["run"](TRANSITION,plan_sha256,before=before,guard_marker=lambda:checks["marker"](),
            guard_start=state_before_start,observe=observe,start_service=start,read_outputs=read_outputs,
            verify_receipt=proof["verify"],prove_r4=prove_r4,publish=publish,read=read_record)
        need(snapshot(terminal_r4)==r4_before,"BOOTSTRAP_V506_FINAL_R4")
        return result