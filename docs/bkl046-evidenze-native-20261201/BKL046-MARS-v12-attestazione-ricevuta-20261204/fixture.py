from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
VERIFY=runpy.run_path(str(HERE/"verifica-ricevuta.py"))
manifest=(HERE.parent/"BKL046-MARS-v12-attestazione-SCM-candidata-20261204/candidata/manifest.json").read_bytes()
m=json.loads(manifest)
now=134407799000000000
reservation=VERIFY["RESERVATION"]
names={"active.json":VERIFY["ACTIVE"],f"{reservation}-acquired.json":VERIFY["ACTIVE"],
       f"{reservation}-original.json":VERIFY["ORIGINAL"]}
ids={key:[14048064587316610943,562949953421365+i,271,1796345089611721600+i,1795438225280111700+i]
     for i,key in enumerate(names)}
for key in ids:
    assert ids[key][0] > 2**53 and ids[key][3] > 2**53
process={"pid":2414,"session":0,"bootId":24,"sequence":"1234005","createdFiletime":str(now-20_000_000)}
common={"host":VERIFY["HOST"],"service":VERIFY["SERVICE"],"serviceSid":VERIFY["SID"],
        "attempt":m["attempt"],"process":process,"bundleSha256":"a"*64}
receipt={**common,"schema":"BKL046_MARS_PJSR_BOOTSTRAP_COMPLETED_V1","publicSha256":sys.argv[1],
         "workerPolicySha256":m["stagedFiles"]["worker-config.json"],"finalChecksCompleted":True,
         "registry":{"reservation":reservation,"verifiedSha256":names,
                     "writeRightsDenied":60,"recordIdentities":ids,"releaseAbsent":True}}
witness={**common,"schema":"BKL046_MARS_V12_SCM_WITNESS_V1",
         "candidateSha256":VERIFY["FROZEN_MANIFEST"],"configSha256":m["candidateServiceConfigSha256"],
         "startFiletime":str(now-25_000_000),"stopFiletime":str(now-10_000_000),"observedAtFiletime":str(now-5_000_000),
         "state":"Stopped","win32ExitCode":0,"serviceExitCode":0,
         "recordIdentities":{k:list(map(str,v)) for k,v in ids.items()}}
encode=VERIFY["encode"]
digest=VERIFY["digest"]
verify=VERIFY["verify"]


def test(rec,obs,now_ticks=now, trusted=True, manifest_raw=manifest):
    raw=encode(rec)
    obs=deepcopy(obs)
    obs["receiptSha256"]=digest(raw)
    witness_raw=encode(obs)
    return verify(manifest_raw,raw,witness_raw,digest(witness_raw) if trusted else "1"*64, now_ticks)


scope=test(receipt,witness)
refusals={}
for name,modify in (
    ("foreignConfig",lambda rec,obs:obs.update(configSha256="b"*64)),
    ("differentBoot",lambda rec,obs:obs.update(process={**obs["process"],"bootId":23})),
    ("processSession",lambda rec,obs:rec.update(process={**rec["process"],"session":2})),
    ("otherPid",lambda rec,obs:obs.update(process={**obs["process"],"pid":2215})),
    ("exitNotZero",lambda rec,obs:obs.update(win32ExitCode=5)),
    ("processTimeline",lambda rec,obs:obs.update(stopFiletime=str(now-30_000_000))),
    ("releasePresent",lambda rec,obs:rec["registry"].update(releaseAbsent=False)),
    ("alteredHash",lambda rec,obs:rec["registry"]["verifiedSha256"].update({"active.json":"0"*64})),
    ("oneTickIdentityMismatch",lambda rec,obs:rec["registry"]["recordIdentities"]["active.json"].__setitem__(3,ids["active.json"][3]+1)),
    ("roundedIdentityNumber",lambda rec,obs:obs["recordIdentities"]["active.json"].__setitem__(0,ids["active.json"][0])),
):
    rec,obs=deepcopy(receipt),deepcopy(witness)
    modify(rec,obs)
    try:
        test(rec,obs)
    except ValueError as exc:
        refusals[name]=str(exc)
    else:
        raise AssertionError(name)
for name,overrides in (
    ("unattestedPin",{"trusted":False}),("oldWitness",{"now_ticks":now+4_000_000_000}),
    ("alteredManifest",{"manifest_raw":manifest+b" "})
):
    try:
        test(receipt,witness,**overrides)
    except ValueError as exc:
        refusals[name]=str(exc)
    else:
        raise AssertionError(name)
print(json.dumps({"scope":scope,"nowFiletime":str(now),"receiptRefusals":refusals},sort_keys=True))