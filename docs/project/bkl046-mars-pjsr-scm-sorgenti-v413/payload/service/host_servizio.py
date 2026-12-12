"""Bind the broker workload to the Windows service token and a protected source snapshot."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
from socket import gethostname
import stat
import sys
import types

CONTROL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
HOST=CONTROL/"service"
HERE=Path(__file__).parent
KEY_RELATIVE="../BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py"
KEY_PIN="eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f"
HEX=re.compile("[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def pinned_module(path,wanted,name):
    raw=path.read_bytes()
    need(HEX.fullmatch(wanted) and sha256(raw).hexdigest()==wanted,"PJSR_SERVICE_SOURCE_PIN")
    module=types.ModuleType(name)
    module.__file__=str(path)
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module


def windows_session():
    kernel=ct.WinDLL("kernel32",use_last_error=True)
    kernel.GetCurrentProcessId.argtypes=[]
    kernel.GetCurrentProcessId.restype=w.DWORD
    kernel.ProcessIdToSessionId.argtypes=[w.DWORD,ct.POINTER(w.DWORD)]
    kernel.ProcessIdToSessionId.restype=w.BOOL
    session=w.DWORD()
    if not kernel.ProcessIdToSessionId(kernel.GetCurrentProcessId(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    return session.value


def assert_identity(expected,*,sid,session,host):
    need(host.upper()=="DSG-SHARED" and session==0 and
         re.fullmatch(r"S-1-5-80-(\d+-){4}\d+",expected) and sid==expected,
         "PJSR_SERVICE_TOKEN")


def file_guard(path):
    item=path.lstat()
    need(stat.S_ISREG(item.st_mode) and item.st_nlink==1 and path.resolve(strict=True)==path and
         not item.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"PJSR_SERVICE_FILE_TYPE")
    return item.st_dev,item.st_ino,item.st_birthtime_ns,item.st_size,item.st_mtime_ns


def configuration(expected):
    need(HERE.resolve()==HOST and gethostname().upper()=="DSG-SHARED","PJSR_SERVICE_HOST_SCOPE")
    file=HOST/"service-config.json"
    before=file_guard(file)
    need(1<=before[3]<=8192,"PJSR_SERVICE_CONFIG_SIZE")
    raw=file.read_bytes()
    need(file_guard(file)==before and sha256(raw).hexdigest()==expected,"PJSR_SERVICE_CONFIG_PIN")
    row=json.loads(raw)
    need(set(row)=={"schema","serviceSid","python","pythonSha256","workloadSha256","workerPolicySha256"} and
         row["schema"]=="BKL046_MARS_PJSR_WINDOWS_SERVICE_V1" and
         all(isinstance(row[k],str) and HEX.fullmatch(row[k]) for k in ("pythonSha256","workloadSha256","workerPolicySha256")),
         "PJSR_SERVICE_CONFIG_SCOPE")
    return row


def verify_runtime(config):
    actual=Path(sys.executable)
    need(actual.is_absolute() and actual==Path(config["python"]) and
         actual.parent.is_relative_to(CONTROL) and not actual.is_symlink(),
         "PJSR_SERVICE_RUNTIME_LOCATION")
    before=file_guard(actual)
    with actual.open("rb") as file:
        need(file_digest(file,"sha256").hexdigest()==config["pythonSha256"],"PJSR_SERVICE_RUNTIME_PIN")
    need(file_guard(actual)==before,"PJSR_SERVICE_RUNTIME_DRIFT")


def production_workload(config_pin):
    if windows_session()!=0:
        raise ValueError("PJSR_SERVICE_TOKEN")
    config=configuration(config_pin)
    identity=pinned_module(HERE/KEY_RELATIVE,KEY_PIN,"pjsr_service_identity")
    assert_identity(config["serviceSid"],sid=identity.current_sid(),session=windows_session(),host=gethostname())
    verify_runtime(config)
    provider=pinned_module(HOST/"workload.py",config["workloadSha256"],"pjsr_service_workload")
    return provider.prepare(CONTROL,config["serviceSid"],config["workerPolicySha256"])


def main():
    if len(sys.argv)!=2 or not HEX.fullmatch(sys.argv[1]):
        raise ValueError("PJSR_SERVICE_COMMAND_SCOPE")
    if windows_session()!=0:
        raise ValueError("PJSR_SERVICE_TOKEN")
    # StartServiceCtrlDispatcher accepts this process only when launched by SCM.
    source=HERE/"service_scm.py"
    scm=pinned_module(source,"853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332","pjsr_service_scm")
    return scm.dispatch(lambda:production_workload(sys.argv[1]))


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,OSError) as exc:
        print(str(exc) if isinstance(exc,ValueError) else "PJSR_SERVICE_WINDOWS_ERROR",file=sys.stderr)
        raise SystemExit(13) from None
