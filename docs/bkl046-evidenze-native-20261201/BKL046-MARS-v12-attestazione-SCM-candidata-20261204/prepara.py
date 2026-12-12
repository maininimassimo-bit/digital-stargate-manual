from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
import winreg

HERE=Path(__file__).parent
ROOT=HERE.parent
INSTALL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
OLD="4cbfc473-7bd6-4314-a58c-92728127a9e8"
CURRENT="fe07f35f-ab77-430a-87b7-a529f2187768"
ACTIVE="dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9"
ORIGINAL="628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4"
SUBJECT="3032fe8ef24187e615529fa93a34b18a51eea333d3497b0a3c313b2eb169497c"
HISTORY="36d26007ee6ba91e0b4a751a4d895f1bff3a355d78547918b74649913fac2a96"
OBSERVER="1362e5d3cdf86e91223f0c465235daede984478e496964403e978d22ed43d939"
INSTALLED={
    "worker-config.json":"c5828b4f89f4139a407005380847bccf5a48770e8f3e40938b76403d3ac4ecaa",
    "service/service-config.json":"1c0352cd2fe2d500d7c7be06f90852a7bfaa61b4598b92aaf06cddbeb08c62bd",
    "service/host_servizio.py":"428da7aa972aa7ee5412e87b0fd447f6b4f94a4e109bc81c9e1018e11ee361a1",
    "service/workload.py":"9456159f58f8983400074cab6ed22ab8c1e72b740336a9b21784fa4f731ff315",
    "service/r4_originals.py":"d533ff794a6bd0e41b66ad0f05842c5c32923a168aa4598d734401c1b6fe486d",
    "service/r4_access.py":"541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124",
    "service/ricevuta.py":"6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5",
    "service/bootstrap.cjs":"b5502e9b3506488ed86812df6700b33265a2ff57b42b28365e0895be5860cd05",
    "service/service_scm.py":"853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332",
    "runtime/python/python.exe":"c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d",
    "runtime/node/node.exe":"b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484",
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def read(path,expected):
    before=path.lstat()
    need(not getattr(before,"st_file_attributes",0)&1024,"REPARSE")
    data=path.read_bytes()
    after=path.lstat()
    need(digest(data)==expected and
         (before.st_dev,before.st_ino,before.st_mtime_ns,before.st_size)==
         (after.st_dev,after.st_ino,after.st_mtime_ns,after.st_size),"PIN:"+path.name)
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def once(data,old,new):
    need(data.count(old)==1,"EDIT_ANCHOR")
    return data.replace(old,new,1)


def save(path,data):
    if path.exists():
        need(path.read_bytes()==data,"STAGING_DIFFERS:"+path.name)
    else:
        with path.open("xb") as file:
            file.write(data)
    return digest(data)


def assemble(old_worker,old_config,old_originals,old_workload,attempt,registry_identity):
    worker=json.loads(old_worker)
    need(worker["reservation"]==OLD and worker["bootId"]==24,"HISTORICAL_WORKER")
    worker.update(reservation=CURRENT,attempt=attempt,registryDirectoryIdentity=registry_identity,
                  activeSha256=ACTIVE,acquiredSha256=ACTIVE,originalSha256=ORIGINAL)
    originals=once(old_originals,OLD.encode(),CURRENT.encode())
    workload=once(old_workload,INSTALLED["service/r4_originals.py"].encode(),digest(originals).encode())
    worker_raw=encode(worker)
    config=json.loads(old_config)
    config.update(workerPolicySha256=digest(worker_raw),workloadSha256=digest(workload))
    return {"worker-config.json":worker_raw,"service/service-config.json":encode(config),
            "service/workload.py":workload,"service/r4_originals.py":originals}


def main():
    out=Path(sys.argv[1])
    need(out.resolve()!=INSTALL and not out.resolve().is_relative_to(INSTALL),"STAGING_PATH")
    attempt=sys.argv[2]
    import re
    need(re.fullmatch(r"[a-f0-9]{32}",attempt) is not None,"ATTEMPT_ID")
    observer=ROOT/"BKL046-MARS-SCM-riconciliazione-intento-20261204/verifica.py"
    source=read(observer,OBSERVER)
    scope={"__name__":"read_only_scm","__file__":str(observer)}
    exec(compile(source,str(observer),"exec"),scope)
    live=scope["gather"]()
    need(live["canonical"]["reservation"]==CURRENT and live["canonical"]["bootId"]==24
         and live["canonical"]["activeSha256"]==ACTIVE and live["canonical"]["originalSha256"]==ORIGINAL
         and live["serviceState"]["state"]==1 and live["serviceState"]["pid"]==0
         and live["workerHistoricalDisposition"]["reservation"]==OLD,"LIVE_SCOPE")
    read(ROOT/"BKL046-MARS-SCM-catena-storica-verificata-20261204/riscontro.json",HISTORY)
    read(ROOT/"BKL046-MARS-v12-oggetto-recupero-20261203/oggetto.json",SUBJECT)
    before=STATE.lstat()
    need(not before.st_file_attributes&1024 and STATE.resolve(strict=True)==STATE,"REGISTRY_PATH")
    registry_identity=":".join(map(str,(before.st_dev,before.st_ino,before.st_birthtime_ns)))
    parts={name:read(INSTALL/name,pin) for name,pin in INSTALLED.items()}
    snapshot=assemble(*(parts[name] for name in (
        "worker-config.json","service/service-config.json","service/r4_originals.py","service/workload.py")),
        attempt,registry_identity)
    need(scope["gather"]()==live,"POST_READ_DRIFT")
    for path in (out,out/"service"):
        path.mkdir(exist_ok=True)
    records={name:save(out/name,data) for name,data in snapshot.items()}
    manifest={"schema":"BKL046_MARS_V12_SCM_REVIEW_CANDIDATE_V1","reservation":CURRENT,"bootId":24,
              "attempt":attempt,"scopeSha256":SUBJECT,"historicalReceiptAuditSha256":HISTORY,
              "installedDependencies":INSTALLED,"stagedFiles":records,"registryDirectoryIdentity":registry_identity,
              "candidateServiceConfigSha256":records["service/service-config.json"],
              "bootstrapOutputVerifiedEmpty":False,"serviceTokenFreshProofPresent":False,
              "requiresExclusiveTransitionAndR4Locks":True,"retainHistoricalDispatchAndTerminal":True,
              "requiresArbAndRqBeforeDeployment":True,"authorizesAnyAction":False}
    print(save(out/"manifest.json",encode(manifest)))


if __name__=="__main__":
    main()