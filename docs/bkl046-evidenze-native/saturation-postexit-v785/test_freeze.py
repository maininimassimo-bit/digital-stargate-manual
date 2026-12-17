from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from freeze_outputs import freeze

run, out=map(Path,sys.argv[1:])
state=run/"state-replica"
request="10000000-1000-4000-9000-000000000001"
source=run/"requests"/request
records=list(state.glob("*-original.json"))
if len(records)!=1:
    raise ValueError("Replica original not unique")
reservation=records[0].name.removesuffix("-original.json")
if not (state/f"{reservation}-released.json").is_file() or (state/"active.json").exists():
    raise ValueError("Replica did not end")
original=json.loads(records[0].read_bytes())
expected=dict(requestId=request,reservation=reservation,
    subjectSha256="d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c",
    admissionBindingSha256="b"*64,pid=original["pid"],creationFiletime=str(original["creationFiletime"]),
    inputManifestSha256="5f84d7d057dc8b731e2239a64b5eea8cee86594531372f2aa9fccf803ebd3dd3")
for name in ("first","second","bad"):
    (out/name).mkdir()
target=out/"first"/"numerical.zip"
report=freeze(source,target,expected)
assert freeze(source,out/"second"/"numerical.zip",expected)==report
assert target.read_bytes()==(out/"second"/"numerical.zip").read_bytes()
assert report["inventorySha256"]=="feb6a3517256de479188175d51228710489abbdcd1d7b0de9914a79c6445e383"
rejected={}
def refuse(name, function, code):
    try:
        function()
    except (ValueError,FileExistsError) as error:
        assert code in str(error),str(error)
        rejected[name]=True
    else:
        raise AssertionError(f"Accepted {name}")
bad=out/"bad"/"numerical.zip"
refuse("foreignReservation",lambda:freeze(source,bad,expected|{"reservation":"wrong"}),"SATURATION_FREEZE_BINDING")
refuse("existingArchive",lambda:freeze(source,target,expected),"File exists")
for name in ("missingSeal","changedInventory","unexpectedOutput"):
    replica=out/name
    shutil.copytree(source,replica)
    if name=="missingSeal":
        (replica/"numerical-seal.json").unlink()
    if name=="changedInventory":
        with (replica/"numerical"/"uscite.json").open("ab") as f: f.write(b"\n")
    if name=="unexpectedOutput":
        (replica/"numerical"/"item.txt").write_text("extra",encoding="utf-8")
    code={"missingSeal":"SATURATION_FREEZE_ROOT_CONTENTS","changedInventory":"SATURATION_FREEZE_SEAL",
          "unexpectedOutput":"SATURATION_FREEZE_OUTPUT_SET"}[name]
    refuse(name,lambda:freeze(replica,bad,expected),code)
assert not bad.exists()
with ZipFile(target) as z:
    assert z.namelist()==["binding.json","numerical-seal.json","numerical/uscite.json"]
    assert sha256(z.read("numerical/uscite.json")).hexdigest()==report["inventorySha256"]
print(json.dumps({"archiveFromRealReplica":True,"replicasByteIdentical":True,"negativeControls":rejected,
                  "archive":report,"canonicalStateUsed":False,"pixInsightStarted":False},sort_keys=True))