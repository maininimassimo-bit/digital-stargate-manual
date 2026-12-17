
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root,target=map(Path,sys.argv[1:])
def pin(raw):
    return sha256(raw).hexdigest()
def canonical(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def read_dir(folder,names):
    return {f"{folder}/{name}":(root/folder/name).read_bytes() for name in names}

renderer="bkl046-saturation-renderer-v783"
renderer_raw=(root/renderer/"subject.json").read_bytes()
assert pin(renderer_raw)=="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c"
subject=json.loads(renderer_raw)
records=read_dir(renderer,["subject.json",*subject["memberSha256"]])
for name,expected in subject["memberSha256"].items():
    assert pin(records[f"{renderer}/{name}"])==expected,name

window="bkl046-saturation-window-v782"
window_pins=json.loads((root/window/"pins.json").read_bytes())["inputs"]
records.update(read_dir(window,["pins.json",*(x["name"] for x in window_pins)]))
for row in window_pins:
    assert pin(records[f"{window}/{row['name']}"])==row["sha256"],row["name"]

groups={
 "bkl046-cal9560-startup-arguments":("startup-check.cjs","README.md","report.json","test-tail.cjs"),
 "bkl046-cal9560-ticket-issuer-candidate":("ticket-issuer.cjs","README.md","report.json","test-tail.cjs"),
 "bkl046-cal9560-ticket-live-replica":("observe.py","bridge-harness.cjs","issuer-harness.cjs","replay.py","README.md","report.json"),
 "bkl046-cal9560-startup-supervisor-candidate":("native_parent.py","owned_console.py","testimone.ps1","replay.py","README.md","report.json"),
 "bkl046-cal9560-startup-guard-full-replica":("replay.py","consumer-tail.cjs","testimone.ps1","README.md","report.json"),
 "bkl046-cal9560-deployment-trust-candidate":("deployment.cjs","README.md","report.json","test-tail.cjs"),
 "bkl046-cal9560-qt-provider-observation":("observe-qt.ps1","README.md","report.json"),
 "bkl046-saturation-release-readback-replica":("exit_receipt.cjs","README.md","report.json"),
 "bkl046-saturation-postexit-v785":("freeze_outputs.py","numerical.zip","report.json"),
}
for name,files in groups.items():
    records.update(read_dir(name,files))
assert pin(records["bkl046-cal9560-startup-guard-full-replica/report.json"])=="711e36071e122ceb87cce3f7a722a30611866a13f137393ad6bd54c391dba33e"
assert pin(records["bkl046-saturation-postexit-v785/numerical.zip"])=="bf3e44ac365f5e49eaf537bcaf006cc3ec86587ef10424ce025cb6f71f517020"

manifest={
 "schema":"BKL046_CAL9560_REPLICA_REVIEW_SUBJECT_V1",
 "operation":subject["operation"],
 "rendererSubjectSha256":pin(renderer_raw),
 "canonicalCoordinatorSha256":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
 "scope":"REPLICA_LAUNCHER_INTEGRATION",
 "files":[{"path":name,"length":len(raw),"sha256":pin(raw)} for name,raw in sorted(records.items())],
 "reviewDecision":None,"productionDeployment":False,
 "nativeAdmission":False,"pixInsightStarted":False,"scientificAcceptance":False,
}
data=canonical(manifest)
records["review-subject.json"]=data

def build():
    buffer=BytesIO()
    with ZipFile(buffer,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(records.items()):
            entry=ZipInfo(name,(1980,1,1,0,0,0))
            entry.create_system=0
            entry.compress_type=ZIP_DEFLATED
            z.writestr(entry,raw)
    return buffer.getvalue()

archive=build()
assert build()==archive
with target.open("xb") as f:
    f.write(archive)
reopened=target.read_bytes()
assert reopened==archive
with ZipFile(BytesIO(reopened)) as z:
    assert z.testzip() is None
    assert z.namelist()==sorted(records)
    assert all(z.read(name)==raw for name,raw in records.items())
print(json.dumps({"archiveSha256":pin(archive),"subjectSha256":pin(data),"filesVerified":len(records),
                  "reviewDecision":None,"nativeAdmission":False},sort_keys=True))

