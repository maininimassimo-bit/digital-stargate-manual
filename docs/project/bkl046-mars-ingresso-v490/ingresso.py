"""Validate the exact reviewed plan before calling the protected SCM adapter."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import winreg

HERE = Path(__file__).parent
ADAPTER = HERE.parent / "BKL046-MARS-adattatore-v492/adattatore.py"
ADAPTER_PIN = "f7c77697470dcecb9e0c349d7eb307119c81be7c216625bde7b1a446a7ce43d5"
HEX = re.compile(r"[a-f0-9]{64}")
SCOPE = "DSG-SHARED_MARS_SERVICE_COMMISSIONING_ONLY"
REVIEWERS = {"ARB": "/root/arb_sonda_v462", "RQ": "/root/rq_custodia_v462"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_pinned(path, pin, limit):
    need(HEX.fullmatch(pin), "MARS_ENTRY_PIN_FORMAT")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    need(0 < len(raw) <= limit and digest(raw) == pin, "MARS_ENTRY_PIN_MISMATCH")
    return raw


def canonical(raw):
    row = json.loads(raw)
    need(isinstance(row, dict), "MARS_ENTRY_OBJECT")
    encoded = (json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    need(raw == encoded, "MARS_ENTRY_JSON")
    return row


def verify_reviews(plan_sha, arb_sha, rq_sha, *, directory=HERE):
    plan = canonical(read_pinned(directory / "piano.json", plan_sha, 4096))
    need(set(plan) == {"schema", "scope", "bootId", "attempt", "designSha256", "inspectionSha256",
                       "historicalAuditSha256", "adapterSha256", "entrySha256", "wrapperSha256", "nativeAdmission", "pixInsight"}
         and plan["schema"] == "BKL046_MARS_COMMISSIONING_PLAN_V1" and plan["scope"] == SCOPE
         and plan["bootId"] == 24 and plan["adapterSha256"] == ADAPTER_PIN
         and plan["entrySha256"] == digest(Path(__file__).read_bytes())
         and plan["wrapperSha256"] == digest((HERE / "Avvia-Prova-MARS.ps1").read_bytes())
         and plan["nativeAdmission"] is False and plan["pixInsight"] is False,
         "MARS_ENTRY_PLAN")
    need(arb_sha != rq_sha, "MARS_ENTRY_DISTINCT_REVIEWS")
    for role, pin in (("ARB", arb_sha), ("RQ", rq_sha)):
        review = canonical(read_pinned(directory / (role.lower() + ".json"), pin, 4096))
        expected = {"schema": "BKL046_MARS_REVIEW_RECEIPT_V1", "role": role, "reviewer": REVIEWERS[role],
                    "decision": "APPROVED", "scope": SCOPE, "planSha256": plan_sha}
        if role == "RQ":
            expected["arbReceiptSha256"] = arb_sha
        need(review == expected, "MARS_ENTRY_REVIEW_" + role)
    return plan


def main(plan_sha, arb_sha, rq_sha):
    plan = verify_reviews(plan_sha, arb_sha, rq_sha)
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters") as key:
        boot, _ = winreg.QueryValueEx(key, "BootId")
    need(boot == plan["bootId"], "MARS_ENTRY_BOOT_CHANGED")
    inspection = read_pinned(HERE / "ispezione.json", plan["inspectionSha256"], 8192)
    audit = read_pinned(HERE / "storico.json", plan["historicalAuditSha256"], 8192)
    raw = read_pinned(ADAPTER, ADAPTER_PIN, 32768)
    env = {"__file__": str(ADAPTER), "__name__": "pjsr_reviewed_adapter"}
    exec(compile(raw, str(ADAPTER), "exec"), env)
    return env["run"](plan["designSha256"], plan["attempt"], inspection, audit)


if __name__ == "__main__":
    need(len(sys.argv) == 4, "MARS_ENTRY_USAGE")
    print(json.dumps(main(*sys.argv[1:]), sort_keys=True))