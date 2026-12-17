import copy
import json
from pathlib import Path
import sys
from hashlib import sha256
from io import BytesIO
from zipfile import ZIP_STORED,ZipFile,ZipInfo

deps,base,kit,compare,file,report=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
import postexit as p
raw=compare.read_bytes()
assert sha256(raw).hexdigest()=="d1aed544db6f49b767705d62718c4417eb3118b5a94b7c2845a1f7f363ebb61d"
sys.argv=[str(compare),str(deps)]
module={"__name__":"frozen_comparator"}
exec(compile(raw,str(compare),"exec"),module)
def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(x):
    return sha256(x).hexdigest()

assert sha(file.read_bytes())=="bf7ad74e278f6d1d125f4f4ffdc803020f4a02cea431caa27afa940d4a2fba04"
with ZipFile(file) as z:
    content={name:z.read(name) for name in z.namelist()
             if name in ("binding.json","numerical-seal.json") or name.startswith("numerical/")}
    active_record=next(z.read(n) for n in z.namelist() if n.endswith("-acquired.json"))
    original_record=next(z.read(n) for n in z.namelist() if n.endswith("-original.json"))
def bundle(values):
    raw=BytesIO()
    with ZipFile(raw,"w",ZIP_STORED) as z:
        for n,b in values.items():
            z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),b)
    return raw.getvalue()

staged=json.loads(content["binding.json"])
trusted={k:staged[k] for k in ("requestId","reservation","subjectSha256","admissionBindingSha256")}
trusted.update(schema="BKL046_IGAPS_POSTEXIT_CONTEXT_V1",operation=p.OPERATION,
    inputManifestSha256=p.INPUT_PIN,pixInsightSha256=p.PIXINSIGHT,activeSha256=sha(active_record),originalSha256=sha(original_record),
    process=dict(pid=3600,creationFiletime="134400000010000001",sessionId=1,windowId="0x1001"),
    originalParent=dict(pid=staged["pid"],creationFiletime=staged["creationFiletime"]),
    startedUtc="2026-11-29T20:00:00+00:00")
archive=bundle(content)
envelope={k:trusted[k] for k in p.LINK}
envelope.update(schema="BKL046_IGAPS_POSTEXIT_ENVELOPE_V1",
    exit=dict(trusted["process"],code=0,normalClose=True,sameHandle=True,
        closedUtc="2026-11-29T20:04:00+00:00",exitedUtc="2026-11-29T20:05:00+00:00"),
    activeSha256=trusted["activeSha256"],originalSha256=trusted["originalSha256"],
    originalParentStillOwned=True,reservationStillHeld=True,sealedUtc="2026-11-29T20:03:00+00:00",
    observedUtc="2026-11-29T20:05:05+00:00",archiveBytes=len(archive),archiveSha256=sha(archive),
    sealSha256=sha(content["numerical-seal.json"]))

def solve(receipt=envelope,payload=archive,fail=False,pin=None):
    a,b=encode(trusted),encode(receipt)
    return p.verify(a,sha(a),b,pin or sha(b),payload,kit,module["compare"],failure_present=fail)
good=solve()
assert good["numericAccepted"] and not good["releaseAuthorized"]
errors={}
def reject(name,reason,**opts):
    try:
        solve(**opts)
    except ValueError as e:
        assert str(e)==reason,(name,str(e))
        errors[name]=reason
    else:
        raise AssertionError(name)
reject("positiveAlongsideFailure","POSTEXIT_FAILURE_RECORD_PRESENT",fail=True)
reject("wrongExternalPin","POSTEXIT_ENVELOPE_PIN",pin="1"*64)
for label,key,value,reason in (
    ("wrongRequest","requestId","20000000-2000-4000-9000-000000000002","POSTEXIT_CONTEXT_BINDING"),
    ("lostLease","reservationStillHeld",False,"POSTEXIT_LEASE_BINDING"),
    ("wrongRegistryPin","activeSha256","f"*64,"POSTEXIT_LEASE_BINDING"),
    ("outOfOrder","sealedUtc","2026-11-29T20:06:00+00:00","POSTEXIT_TIME_ORDER"),
    ("wrongArchivePin","archiveSha256","9"*64,"POSTEXIT_ARCHIVE_PIN"),
    ("wrongSealPin","sealSha256","9"*64,"POSTEXIT_SEAL_PIN")):
    reject(label,reason,receipt=envelope|{key:value})
for label,key,value,reason in (
    ("samePidDifferentBirth","creationFiletime","134400000010000002","POSTEXIT_NATIVE_IDENTITY"),
    ("foreignWindow","windowId","0x1002","POSTEXIT_NATIVE_IDENTITY"),
    ("abnormalExit","code",37,"POSTEXIT_NATIVE_EXIT"),
    ("differentHandle","sameHandle",False,"POSTEXIT_NATIVE_EXIT")):
    altered=copy.deepcopy(envelope)
    altered["exit"][key]=value
    reject(label,reason,receipt=altered)
manifest=json.loads(content["numerical/uscite.json"])
entry=next(r for r in manifest["images"] if r["name"].endswith("-pointed-px8-py8.f32"))
changed=entry["name"]
source=changed.replace("-px8-py8","-px0-py0")
replacement=content["numerical/"+source]
entry["sha256"]=sha(replacement)
manifest_raw=encode(manifest)
seal=json.loads(content["numerical-seal.json"])
seal["manifestSha256"]=sha(manifest_raw)
seal_raw=encode(seal)
bad=bundle(content|{"numerical/"+changed:replacement,"numerical/uscite.json":manifest_raw,
                    "numerical-seal.json":seal_raw})
wrong=envelope|dict(archiveBytes=len(bad),archiveSha256=sha(bad),sealSha256=sha(seal_raw))
failed=solve(wrong,bad)
assert failed["failedPhases"]==1 and not failed["numericAccepted"] and not failed["releaseAuthorized"]
summary=dict(valid=good,negativeControls=errors,wrongPhaseWithAllHashesUpdated=failed,
             exitAndAdmissionSimulated=True,pixInsightStarted=False)
with report.open("xb") as f:
    f.write(encode(summary))
