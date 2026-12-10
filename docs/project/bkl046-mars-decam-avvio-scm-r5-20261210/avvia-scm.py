"""Start the published DECam request at most once and retain uncertain outcomes."""

from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import socket
import subprocess
import sys
from time import monotonic, sleep, time_ns


ROOT = Path(__file__).resolve().parent
INSTALLER = ROOT.parent / "BKL046-MARS-DECam-Installazione-SCM-R5-20261210/installa-inattivo.py"
INSTALLER_PIN = "e2ab0e1d821c78859426884b71314957d1123163d83b9c122a2fc0a98ca7b366"
INSTALL = Path("C:/ProgramData/DSG-DECam-V4/operativo-r5")
HASH = re.compile("[0-9a-f]{64}")
NO_CHANGE = 0xffffffff


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "DECAM_SCM_ACTIVATION_DEPENDENCY")
    return raw


def durable(folder, stage, row):
    body = (json.dumps(row, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    file = folder / (stage+".json")
    with file.open("xb") as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    need(file.read_bytes() == body, "DECAM_SCM_ACTIVATION_JOURNAL")


def activate(folder, context, *, observe, read_image, set_image, start, verify, verify_running, clock=monotonic, delay=sleep):
    """The journal permanently fences that receipt before any change or start attempt."""
    approved = context["command"]
    image_pin = digest(approved.encode("utf-8"))
    before = observe()
    prior = read_image()
    need(before["state"] == 1 and before["pid"] == 0 and
         before["imagePathSha256"] == digest(prior.encode("utf-8")) == context["commissioningPin"],
         "DECAM_SCM_ACTIVATION_BASELINE")
    stage = {**before, "imagePathSha256":image_pin}
    verify()
    folder.mkdir()
    durable(folder, "01-intent", {**context, "previousImagePath":prior, "previousSnapshot":before,
                                  "expectedImagePathSha256":image_pin})
    start_entered = False
    try:
        verify()
        need(observe() == before and read_image() == prior, "DECAM_SCM_ACTIVATION_CONFIG_DRIFT")
        set_image(approved)
        need(observe() == stage and read_image() == approved, "DECAM_SCM_ACTIVATION_CONFIG_READBACK")
        durable(folder, "02-configured", stage)
        verify()
        need(observe() == stage and read_image() == approved, "DECAM_SCM_ACTIVATION_CONFIG_DRIFT")
        durable(folder, "03-entering-start", {"imagePathSha256":image_pin, "requestSha256":context["jobSha256"]})
        start_entered = True
        start()
        deadline = clock()+8
        while True:
            verify()
            row = observe()
            need(row["imagePathSha256"] == image_pin, "DECAM_SCM_ACTIVATION_RUNNING_CONFIG")
            if row["state"] == 4:
                verify_running(row, image_pin, row["pid"])
                need(read_image() == approved, "DECAM_SCM_ACTIVATION_RUNNING_CONFIG")
                receipt = {key:context[key] for key in ("dispatcherSha256","jobSha256","handoffSha256")}
                receipt.update(pid=row["pid"], scmImagePathSha256=image_pin, serviceStarted=True)
                durable(folder, "04-running", receipt)
                return receipt
            need(row["state"] == 2 and row["serviceError"] == 0 and clock() < deadline,
                 "DECAM_SCM_ACTIVATION_RUNNING_NOT_CONFIRMED")
            delay(.05)
    except Exception as error:
        restored = False
        rollback_error = None
        if not start_entered:
            try:
                if observe() == stage and read_image() == approved:
                    set_image(prior)
                    need(observe() == before and read_image() == prior, "DECAM_SCM_ACTIVATION_ROLLBACK_READBACK")
                    restored = True
            except Exception as failure:
                rollback_error = type(failure).__name__
        durable(folder, "90-retained", {"startCallEntered":start_entered, "commissioningRestored":restored,
                                        "inspectBeforeRetry":True, "failure":type(error).__name__,
                                        "winError":getattr(error,"winerror",None), "rollbackError":rollback_error})
        raise


@contextmanager
def control_handle(scm):
    manager = scm["manager"](None, None, 1)
    if not manager:
        raise ct.WinError(ct.get_last_error())
    with ExitStack() as stack:
        stack.callback(scm["close"], manager)
        handle = scm["service"](manager, scm["NAME"], 0x17)
        if not handle:
            raise ct.WinError(ct.get_last_error())
        stack.callback(scm["close"], handle)

        def image():
            size = w.DWORD()
            query = scm["configuration"]
            need(not query(handle, None, 0, ct.byref(size)) and ct.get_last_error() == 122
                 and 0 < size.value <= 65536, "DECAM_SCM_ACTIVATION_QUERY")
            buffer = ct.create_string_buffer(size.value)
            if not query(handle, buffer, size.value, ct.byref(size)):
                raise ct.WinError(ct.get_last_error())
            return ct.cast(buffer,ct.POINTER(scm["Configuration"])).contents.image

        change = scm["signature"]("ChangeServiceConfigW", [w.HANDLE,w.DWORD,w.DWORD,w.DWORD,
                    w.LPCWSTR,w.LPCWSTR,ct.c_void_p,w.LPCWSTR,w.LPCWSTR,w.LPCWSTR,w.LPCWSTR],w.BOOL)
        start = scm["signature"]("StartServiceW", [w.HANDLE,w.DWORD,ct.c_void_p],w.BOOL)

        def set_image(value):
            if not change(handle,NO_CHANGE,NO_CHANGE,NO_CHANGE,value,None,None,None,None,None,None):
                raise ct.WinError(ct.get_last_error())

        def begin():
            if not start(handle,0,None):
                raise ct.WinError(ct.get_last_error())

        yield handle, image, set_image, begin


def main(job_pin, handoff_pin, gh):
    need(os.name == "nt" and socket.gethostname().casefold()=="dsg-shared" and ct.windll.shell32.IsUserAnAdmin(),
         "DECAM_SCM_ACTIVATION_ADMIN_CONTEXT")
    need(HASH.fullmatch(job_pin) and HASH.fullmatch(handoff_pin), "DECAM_SCM_ACTIVATION_PINS")
    read(INSTALLER, INSTALLER_PIN)
    installer = runpy.run_path(str(INSTALLER))
    read(installer["DELIVERY"],installer["DELIVERY_PIN"])
    delivery = runpy.run_path(str(installer["DELIVERY"]))
    python = delivery["PYTHON"]
    need(Path(sys.executable) == python, "DECAM_SCM_ACTIVATION_RUNTIME")
    read(python, delivery["PYTHON_PIN"])
    read(gh, delivery["GH_PIN"])
    read(delivery["ATTEST"], delivery["ATTEST_PIN"])
    read(ROOT.parent / "BKL046-MARS-DECam-Identita-V4-20261210/verifica.cjs", "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7")
    environment = {key:value for key,value in os.environ.items()
                   if not key.upper().startswith("NODE_") and key.upper() != "GH_HOST"}
    environment["GH_HOST"] = "github.com"
    observed = subprocess.run([python,"-I","-S","-B",delivery["ATTEST"],gh],
                              capture_output=True,timeout=35,env=environment)
    need(observed.returncode==0, "DECAM_SCM_ACTIVATION_ATTESTATION_SOURCE")
    attested = json.loads(observed.stdout)
    need(attested["status"]=="ATTESTED", "DECAM_SCM_ACTIVATION_ATTESTATION_PENDING")
    read(installer["SCM"], installer["SCM_PIN"])
    scm = runpy.run_path(str(installer["SCM"]))

    with ExitStack() as stack:
        root_handle,fence = stack.enter_context(delivery["retained"](INSTALL))
        _,request_fence = stack.enter_context(delivery["retained"](INSTALL/"requests"))
        manifest = json.loads(read(INSTALL/"manifest-installazione.json", installer["PACKAGE_PIN"]))
        pins = {row["file"]:row["sha256"] for row in manifest["files"]}
        for name in ("dispatcher.py","controllo.py","verifica-richiesta.cjs","accesso.py","reciproco.py"):
            read(INSTALL/name,pins[name])
        api = runpy.run_path(str(INSTALL/"accesso.py"))
        delivery["check_acl"](api,root_handle)
        check = runpy.run_path(str(INSTALL/"controllo.py"))
        dispatcher = runpy.run_path(str(INSTALL/"dispatcher.py"))
        runtime = INSTALL/"runtime"
        check["load_manifest"](runtime)
        job_path,handoff_path = (INSTALL/"requests"/name for name in ("job.json","handoff.json"))
        job,handoff = check["stable"](job_path,98304),check["stable"](handoff_path,32768)
        need(digest(job[0])==job_pin and digest(handoff[0])==handoff_pin, "DECAM_SCM_ACTIVATION_REQUEST_PINS")
        envelope = json.loads(job[0],object_pairs_hook=check["unique"])
        need(envelope["trustObservation"]==attested, "DECAM_SCM_ACTIVATION_ATTESTATION_DRIFT")
        live = dispatcher["check_handoff"](json.loads(handoff[0],object_pairs_hook=check["unique"]))
        lease_module = dispatcher["load"](runtime/dispatcher["LEASE"],dispatcher["LEASE_PIN"])
        observe_lease = stack.enter_context(lease_module["canonical_lease"](scope=live["scope"],fd3=live["fd3"],
                        caller_pid=live["callerPid"],caller_filetime=live["callerFiletime"]))
        before_lease = observe_lease()
        signed = check["verify"](runtime,job_path,job_pin,read_lease=observe_lease,acquisition_sha256=live["acquisitionSha256"],
                                 handoff_sha256=handoff_pin,dispatcher_sha256=pins["dispatcher.py"])["job"]
        service,read_image,set_image,start = stack.enter_context(control_handle(scm))
        installer["commissioning"](scm,service)

        def verify():
            fence()
            request_fence()
            now_ms = time_ns()//1_000_000
            need(signed["notBeforeMs"]<=now_ms<signed["expiresAtMs"] and observe_lease()==before_lease
                 and check["stable"](job_path,98304)==job and check["stable"](handoff_path,32768)==handoff,
                 "DECAM_SCM_ACTIVATION_LIVE_DRIFT")

        command = dispatcher["image_path"](job_pin,handoff_pin)
        context = {"command":command,"commissioningPin":scm["COMMISSIONING"],"jobSha256":job_pin,
                   "handoffSha256":handoff_pin,"dispatcherSha256":pins["dispatcher.py"]}
        result = activate(INSTALL/"activation-r5",context,observe=lambda:scm["snapshot"](service),read_image=read_image,
                          set_image=set_image,start=start,verify=verify,verify_running=scm["verify"])
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__":
    need(len(sys.argv)==4,"DECAM_SCM_ACTIVATION_ARGUMENTS")
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
