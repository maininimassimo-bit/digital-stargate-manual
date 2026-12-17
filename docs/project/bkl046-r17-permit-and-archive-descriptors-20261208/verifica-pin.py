import hashlib,json,sys
from pathlib import Path
root,report=map(Path,sys.argv[1:3])
digest=lambda raw:hashlib.sha256(raw).hexdigest()
raw=(root/"SOURCES-MANIFEST.json").read_bytes()
modules=json.loads(raw)["modules"]
descriptors=[json.loads(path.read_bytes()) for path in root.glob("candidate-descriptor-*.json")]
assert len(modules)==30 and len(descriptors)==2
expected=set(sys.argv[3:])
seen={}
for row in modules:
    leaf=Path(row["path"]).name
    if leaf in expected:
        value=(root/"project"/row["path"]).read_bytes()
        assert digest(value)==row["sha256"] and len(value)==row["byteLength"]
        seen[leaf]=row["sha256"]
assert set(seen)==expected
assert not any(row["name"].endswith(".pubblica") for row in modules)
assert all(desc["scope"]["implementationSha256"]==digest(raw) for desc in descriptors)
assert descriptors[0]["plan"]==descriptors[1]["plan"]
p=root/"probe_common_owner_r3.cjs"
owner=digest(p.read_bytes())
for doc in descriptors:
    assert [row["sha256"] for row in doc["rows"] if row["path"]==p.as_posix()]==[owner]
payload=dict(schema="BKL046_R17_ARCHIVE_DESCRIPTOR_STATIC_PINS_V1",
             pythonModules=len(modules),descriptors=len(descriptors),overlayPins=seen,nodeOwnerSha256=owner,
             scientificPlanSha256=descriptors[0]["plan"]["sha256"])
with report.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(payload,out,sort_keys=True,indent=2)
    out.write("\n")
