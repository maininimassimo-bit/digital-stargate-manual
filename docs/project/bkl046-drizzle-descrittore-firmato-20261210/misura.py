"""Produce a deterministic candidate and inspect the extracted bytes without admission."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

root=Path(__file__).resolve().parent
dest=Path(sys.argv[1]); dest.mkdir()
spec=json.loads((root/"protocollo.json").read_bytes())
def h(raw): return sha256(raw).hexdigest()
def record(value): return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
members={}
for leaf,row in spec["members"].items():
    raw=Path(row["path"]).read_bytes()
    assert h(raw)==row["sha256"],leaf
    if leaf.endswith(".py"):
        compile(raw,leaf,"exec")
    members[leaf]=raw
for path,pin in spec["runtimePins"].items():
    assert h(Path(path).read_bytes())==pin
subject=dict(schema="BKL046_DRIZZLE_DEPLOYABLE_SUBJECT_V1",operation=spec["operation"],
             memberSha256={leaf:h(raw) for leaf,raw in members.items()},
             r4ManifestSha256=spec["r4ManifestSha256"],providerSha256=h(members["runtime/peer.cjs"]),
             python=spec["python"],node=spec["node"],helpers="runtime",runtimePins=spec["runtimePins"],
             sources={name:dict(path=leaf,sha256=h(members[leaf])) for name,leaf in spec["sources"].items()})
raw_subject=record(subject); members["subject.json"]=raw_subject
container=BytesIO()
with ZipFile(container,"w",ZIP_DEFLATED) as zip:
    for leaf,data in sorted(members.items()):
        entry=ZipInfo(leaf,(2020,1,1,0,0,0)); entry.compress_type=ZIP_DEFLATED
        zip.writestr(entry,data)
packet=container.getvalue()
candidate=dest/"candidate"; candidate.mkdir()
with ZipFile(BytesIO(packet)) as zip:
    assert zip.namelist()==sorted(members)
    for leaf,data in members.items():
        assert zip.read(leaf)==data
        target=candidate/leaf
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
launcher=candidate/"runtime/operatore.cjs"
for mode in ("--preflight","--launch"):
    result=subprocess.run([spec["node"],str(launcher),mode,str(candidate)],capture_output=True,timeout=5)
    assert result.returncode==3 and (b"operator policy missing" in result.stderr or b"operator-policy.json" in result.stderr)
summary=json.loads(subprocess.check_output([spec["python"],"-I","-B","-S",str(candidate/"runtime/bootstrap.py"),
                   "inspect-parent",str(candidate),h(raw_subject),"{}"],timeout=10))
assert summary["canonicalDescriptorVerified"] and not summary["canonicalRegistryOpened"]
assert summary["subjectSha256"]==h(raw_subject) and summary["components"] >= 24
subprocess.run([spec["node"],str(root/"misura-runtime.cjs"),str(launcher),str(candidate/"subject.json")],
               check=True,timeout=15)
for leaf in members:
    if leaf.endswith(".cjs"):
        subprocess.run([spec["node"],"--check",str(candidate/leaf)],check=True,timeout=5)
(dest/"subject.json").write_bytes(raw_subject)
(dest/"launcher-candidate.zip").write_bytes(packet)
report=dict(schema="BKL046_DRIZZLE_NATIVE_PACKAGE_AUDIT_READBACK_V1",subjectSha256=h(raw_subject),candidateSha256=h(packet),
            packageMembers=len(members),parentModulesImported=summary["components"],runtimeRefusals=3,archiveReopened=True,bootstrapReadOnly=True,policyMissingRefused=True,
            providerQualified=False,reviewApproved=False,nativeExecutions=0,
            scientificClosures=0,admissionRequested=False)
(dest/"riepilogo.json").write_bytes(record(report))
print(json.dumps(report,sort_keys=True))
