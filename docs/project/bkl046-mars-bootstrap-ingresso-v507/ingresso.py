"""Accept only independently reviewed bytes for the first observed MARS bootstrap start."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import winreg

HERE = Path(__file__).parent
DEPLOY = HERE.parent / "BKL046-MARS-bootstrap-adattatore-v506"
ADAPTER = "e36b5a787488e9fdd8ee24286fc3d80e0b04ead211c27dea3b31b321ca906996"
PLAN = "91e0bd90e43ed8fd51f71ef906bb26680370e3004cfbbb3314623d4a95c6c513"
RUNTIME = Path(r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe")
INSPECTION = "d42118659a01ff9f99b55edea3643f160589343b327f4e2c1d2da6860a09e25f"
RUNTIME_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
SCOPE = "DSG-SHARED_MARS_BOOTSTRAP_START_ONCE_ONLY"
REVIEWERS = {"ARB":"/root/arb_sonda_v462", "RQ":"/root/rq_custodia_v462"}
PIN = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin, maximum=16384):
    need(PIN.fullmatch(pin), "MARS_BOOTSTRAP_ENTRY_PIN_FORMAT")
    with path.open("rb") as file:
        raw = file.read(maximum + 1)
    need(0 < len(raw) <= maximum and digest(raw) == pin, "MARS_BOOTSTRAP_ENTRY_PIN")
    return raw


def decode(raw):
    row = json.loads(raw)
    need(isinstance(row, dict) and raw == encode(row), "MARS_BOOTSTRAP_ENTRY_FORMAT")
    return row


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def expected_bundle():
    return {"schema":"BKL046_MARS_BOOTSTRAP_START_REVIEW_BUNDLE_V1","scope":SCOPE,"bootId":24,"planSha256":PLAN,
            "adapterSha256":ADAPTER,"entrySha256":digest(Path(__file__).read_bytes()),
            "wrapperSha256":digest((HERE/"Avvia-Bootstrap-MARS.ps1").read_bytes()),
            "runtimeExeSha256":RUNTIME_SHA,"inspectionSha256":INSPECTION,"startServiceOnce":True,"pixInsight":False,"nativeAdmission":False}


def verify_reviews(bundle_sha, arb_sha, rq_sha, *, directory=HERE):
    bundle = decode(read(directory/"attivazione.json", bundle_sha))
    need(encode(bundle) == encode(expected_bundle()), "MARS_BOOTSTRAP_ENTRY_BUNDLE")
    need(arb_sha != rq_sha, "MARS_BOOTSTRAP_ENTRY_DISTINCT")
    for role, pin in (("ARB",arb_sha),("RQ",rq_sha)):
        expected = {"schema":"BKL046_MARS_BOOTSTRAP_START_REVIEW_RECEIPT_V1","decision":"APPROVED",
                    "role":role,"reviewer":REVIEWERS[role],"scope":SCOPE,"bundleSha256":bundle_sha,"planSha256":PLAN}
        if role == "RQ":
            expected["arbReceiptSha256"] = arb_sha
        need(read(directory/(role.lower()+".json"), pin) == encode(expected), "MARS_BOOTSTRAP_ENTRY_" + role)
    return bundle


def main(bundle_sha, arb_sha, rq_sha):
    verify_reviews(bundle_sha, arb_sha, rq_sha)
    need(Path(sys.executable).resolve(strict=True) == RUNTIME
         and digest(RUNTIME.read_bytes()) == RUNTIME_SHA, "MARS_BOOTSTRAP_ENTRY_RUNTIME")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters") as key:
        boot, _ = winreg.QueryValueEx(key,"BootId")
    need(type(boot) is int and boot == 24,"MARS_BOOTSTRAP_ENTRY_BOOT")
    read(DEPLOY/"piano.json",PLAN)
    inspection = json.loads(read(DEPLOY/"ispezione.json", INSPECTION))
    need(inspection["bootId"] == 24 and inspection["observerReady"] is True
         and inspection["outputsAbsent"] is True and inspection["serviceStarted"] is False,
         "MARS_BOOTSTRAP_ENTRY_INSPECTION")
    path = DEPLOY/"adattatore.py"
    raw = read(path, ADAPTER, 32768)
    env = {"__file__":str(path),"__name__":"mars_deploy_reviewed"}
    exec(compile(raw,str(path),"exec"),env)
    return env["run"](PLAN)


if __name__ == "__main__":
    need(len(sys.argv) == 4, "MARS_BOOTSTRAP_ENTRY_USAGE")
    result = main(*sys.argv[1:])
    need(PIN.fullmatch(result["terminalSha256"]) and PIN.fullmatch(result["receiptSha256"])
         and result["canonicallyAdmitted"] is False and result["pixInsightStarted"] is False,
         "MARS_BOOTSTRAP_ENTRY_RESULT")
    print(json.dumps(result, sort_keys=True))
