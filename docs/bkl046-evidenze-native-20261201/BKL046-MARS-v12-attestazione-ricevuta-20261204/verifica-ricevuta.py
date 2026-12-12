"""Validate the MARS bootstrap receipt independently of the signer."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

FROZEN_MANIFEST="85d24cdb6ae122e5dc9c040ca7a9c8c57dc59d1214eb5e3037363829c71f6b79"
SID="S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
SERVICE="DSGMarsPjsrIssuer"
HOST="DSG-SHARED"
ACTIVE="dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"
ORIGINAL="628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4"
RESERVATION="fe07f35f-ab77-430a-87b7-a529f2187768"
PIN=re.compile(r"[a-f0-9]{64}")
DECIMAL=re.compile(r"(?:0|[1-9]\d{0,19})")
MAX_U64=(1<<64)-1
RECOVERY_DOMAIN="DSG_MARS_V12_ISSUER_KEY_POSSESSION_V1"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def unique(items):
    result={}
    for key,value in items:
        need(key not in result,"DUPLICATE_KEY")
        result[key]=value
    return result


def decode(raw):
    need(type(raw) is bytes and 0<len(raw)<=16384,"RECEIPT_LENGTH")
    row=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda token:reject_constant())
    need(type(row) is dict,"RECEIPT_OBJECT")
    return row


def reject_constant():
    raise ValueError("NONFINITE")


def shape(row,fields):
    need(type(row) is dict and set(row)==set(fields.split()),"RECEIPT_FIELDS")


def decimal(value):
    need(type(value) is str and DECIMAL.fullmatch(value) and int(value)<=MAX_U64,"UINT64_DECIMAL")
    return int(value)


def integer(value,minimum,maximum):
    return type(value) is int and minimum<=value<=maximum


def time_ticks(now):
    epoch=datetime(1601,1,1,tzinfo=timezone.utc)
    elapsed=now-epoch
    return (elapsed.days*86400+elapsed.seconds)*10_000_000+elapsed.microseconds*10


def verify(manifest_raw, receipt_raw, witness_raw, trusted_witness_pin, now_ticks):
    need(digest(manifest_raw)==FROZEN_MANIFEST,"CANDIDATE_PIN")
    need(type(trusted_witness_pin) is str and PIN.fullmatch(trusted_witness_pin)
         and digest(witness_raw)==trusted_witness_pin,"AUTHENTICATED_WITNESS_PIN")
    need(integer(now_ticks,1,MAX_U64),"VERIFIER_CLOCK")
    manifest,receipt,witness=map(decode,(manifest_raw,receipt_raw,witness_raw))
    need(encode(receipt)==receipt_raw and encode(witness)==witness_raw,"NONCANONICAL")
    shape(receipt,"schema host service serviceSid attempt workerPolicySha256 process bundleSha256 publicSha256 registry finalChecksCompleted")
    shape(witness,"schema host service serviceSid attempt candidateSha256 configSha256 receiptSha256 bundleSha256 process startFiletime stopFiletime observedAtFiletime state win32ExitCode serviceExitCode recordIdentities")
    need((receipt["schema"],witness["schema"])==
         ("BKL046_MARS_PJSR_BOOTSTRAP_COMPLETED_V1","BKL046_MARS_V12_SCM_WITNESS_V1")
         and all((row["host"],row["service"],row["serviceSid"],row["attempt"])==
                 (HOST,SERVICE,SID,manifest["attempt"]) for row in (receipt,witness)),"BOOTSTRAP_SCOPE")
    need(witness["candidateSha256"]==FROZEN_MANIFEST
         and witness["configSha256"]==manifest["candidateServiceConfigSha256"]
         and receipt["workerPolicySha256"]==manifest["stagedFiles"]["worker-config.json"]
         and witness["receiptSha256"]==digest(receipt_raw)
         and witness["bundleSha256"]==receipt["bundleSha256"]
         and all(type(receipt[k]) is str and PIN.fullmatch(receipt[k]) for k in ("bundleSha256","publicSha256")),
         "CONFIG_OR_RECEIPT_PIN")
    for row in (receipt["process"],witness["process"]):
        shape(row,"pid session bootId sequence createdFiletime")
        need(integer(row["pid"],1,(1<<32)-1) and integer(row["session"],0,0)
             and integer(row["bootId"],manifest["bootId"],manifest["bootId"])
             and decimal(row["sequence"])>0 and decimal(row["createdFiletime"])>0,"PROCESS_SCOPE")
    process=receipt["process"]
    started,stopped,observed=map(decimal,(witness["startFiletime"],witness["stopFiletime"],witness["observedAtFiletime"]))
    need(process==witness["process"] and 0<started<=decimal(process["createdFiletime"])<=stopped<=observed<=now_ticks
         and stopped-started<=600_000_000 and now_ticks-observed<=3_000_000_000
         and witness["state"]=="Stopped"
         and integer(witness["win32ExitCode"],0,0) and integer(witness["serviceExitCode"],0,0)
         and receipt["finalChecksCompleted"] is True,"SCM_PROCESS_OR_TIME")
    originals={"active.json":ACTIVE,f"{RESERVATION}-acquired.json":ACTIVE,f"{RESERVATION}-original.json":ORIGINAL}
    registry=receipt["registry"]
    shape(registry,"reservation verifiedSha256 releaseAbsent writeRightsDenied recordIdentities")
    need(registry["reservation"]==RESERVATION and registry["verifiedSha256"]==originals
         and registry["releaseAbsent"] is True and integer(registry["writeRightsDenied"],60,60),"R4_SCOPE")
    need(set(registry["recordIdentities"])==set(witness["recordIdentities"])==set(originals),"REGISTRY_IDENTITY_SET")
    for name in originals:
        live=witness["recordIdentities"][name]
        original=registry["recordIdentities"][name]
        need(type(live) is list and type(original) is list and len(live)==len(original)==5
             and all(integer(v,0,MAX_U64) for v in original)
             and list(map(decimal,live))==original,"REGISTRY_UINT64_MISMATCH")
    return {"schema":RECOVERY_DOMAIN,"host":HOST,"service":SERVICE,"reservation":RESERVATION,
            "configurationSha256":witness["configSha256"],"candidateSha256":FROZEN_MANIFEST,
            "receiptSha256":digest(receipt_raw),"witnessSha256":trusted_witness_pin,
            "bundleSha256":receipt["bundleSha256"],"publicSha256":receipt["publicSha256"],
            "process":process,"observedAtFiletime":witness["observedAtFiletime"]}


def main():
    if len(sys.argv)!=5:
        raise ValueError("USAGE: verify manifest receipt witness trustedWitnessSha256")
    manifest,receipt,witness=(Path(name).read_bytes() for name in sys.argv[1:4])
    result=verify(manifest,receipt,witness,sys.argv[4],time_ticks(datetime.now(timezone.utc)))
    sys.stdout.buffer.write(encode(result))


if __name__=="__main__":
    main()