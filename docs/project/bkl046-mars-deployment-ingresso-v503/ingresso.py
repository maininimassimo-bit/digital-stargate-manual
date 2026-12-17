"""Accept only independently reviewed bytes for the stopped-only MARS deployment."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import winreg

HERE = Path(__file__).parent
DEPLOY = HERE.parent / "BKL046-MARS-deployment-v502"
ADAPTER = "821a62471223a00cc5942af6b985dabab628f42640840652b6b587d416585f32"
PLAN = "dfa8428cf255bd93b3d1a382349375e46bdf60c73aef691b1b6d6af9b6057f99"
RUNTIME = Path(r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe")
RUNTIME_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
SCOPE = "DSG-SHARED_MARS_BOOTSTRAP_DEPLOY_STOPPED_ONLY"
REVIEWERS = {"ARB":"/root/arb_sonda_v462", "RQ":"/root/rq_custodia_v462"}
PIN = re.compile(r"[a-f0-9]{64}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin, maximum=16384):
    need(PIN.fullmatch(pin), "MARS_DEPLOY_ENTRY_PIN_FORMAT")
    with path.open("rb") as file:
        raw = file.read(maximum + 1)
    need(0 < len(raw) <= maximum and digest(raw) == pin, "MARS_DEPLOY_ENTRY_PIN")
    return raw


def decode(raw):
    row = json.loads(raw)
    need(isinstance(row, dict) and raw == encode(row), "MARS_DEPLOY_ENTRY_FORMAT")
    return row


def encode(row):
    return (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def expected_bundle():
    return {"schema":"BKL046_MARS_DEPLOYMENT_REVIEW_BUNDLE_V1","scope":SCOPE,"bootId":24,"planSha256":PLAN,
            "adapterSha256":ADAPTER,"entrySha256":digest(Path(__file__).read_bytes()),
            "wrapperSha256":digest((HERE/"Applica-Deployment-MARS.ps1").read_bytes()),
            "runtimeExeSha256":RUNTIME_SHA,"startService":False,"pixInsight":False,"nativeAdmission":False}


def verify_reviews(bundle_sha, arb_sha, rq_sha, *, directory=HERE):
    bundle = decode(read(directory/"attivazione.json", bundle_sha))
    need(encode(bundle) == encode(expected_bundle()), "MARS_DEPLOY_ENTRY_BUNDLE")
    need(arb_sha != rq_sha, "MARS_DEPLOY_ENTRY_DISTINCT")
    for role, pin in (("ARB",arb_sha),("RQ",rq_sha)):
        expected = {"schema":"BKL046_MARS_DEPLOYMENT_REVIEW_RECEIPT_V1","decision":"APPROVED",
                    "role":role,"reviewer":REVIEWERS[role],"scope":SCOPE,"bundleSha256":bundle_sha,"planSha256":PLAN}
        if role == "RQ":
            expected["arbReceiptSha256"] = arb_sha
        need(read(directory/(role.lower()+".json"), pin) == encode(expected), "MARS_DEPLOY_ENTRY_" + role)
    return bundle


def main(bundle_sha, arb_sha, rq_sha):
    verify_reviews(bundle_sha, arb_sha, rq_sha)
    need(Path(sys.executable).resolve(strict=True) == RUNTIME
         and digest(RUNTIME.read_bytes()) == RUNTIME_SHA, "MARS_DEPLOY_ENTRY_RUNTIME")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters") as key:
        boot, _ = winreg.QueryValueEx(key,"BootId")
    need(type(boot) is int and boot == 24,"MARS_DEPLOY_ENTRY_BOOT")
    read(DEPLOY/"piano.json",PLAN)
    path = DEPLOY/"deployment.py"
    raw = read(path, ADAPTER, 32768)
    env = {"__file__":str(path),"__name__":"mars_deploy_reviewed"}
    exec(compile(raw,str(path),"exec"),env)
    return env["execute"](PLAN)


if __name__ == "__main__":
    need(len(sys.argv) == 4, "MARS_DEPLOY_ENTRY_USAGE")
    result = main(*sys.argv[1:])
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["outcome"]["outcome"] == "BOOTSTRAP_DEMAND_STOPPED" else 3)