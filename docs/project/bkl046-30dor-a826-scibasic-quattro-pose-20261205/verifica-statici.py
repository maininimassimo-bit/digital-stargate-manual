"""Read back the committed TAR and verify all shared and per-exposure input bytes."""
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tarfile

root,output=map(Path,sys.argv[1:])
report=json.loads((root/"ingressi-statici.json").read_bytes())
path=root/"ingressi-statici.tar"
if path.stat().st_size!=report["tarBytes"]:
    raise ValueError("TAR size differs")
expected={record["name"]: record["source"] for record in report["assets"].values()}
if len(expected)!=17:
    raise ValueError("Expected 17 unique files")
with path.open("rb") as file:
    if file_digest(file,"sha256").hexdigest()!=report["tarSha256"]:
        raise ValueError("TAR digest differs after reopening")
with tarfile.open(path,mode="r:") as tar:
    entries=tar.getmembers()
    if [m.name for m in entries]!=list(expected):
        # The report orders JSON keys lexically. Compare the explicit asset indices.
        if [m.name for m in entries]!=sorted(expected):
            raise ValueError("TAR members or order differ")
    for item in entries:
        pin=expected[item.name]
        if not item.isfile() or item.size!=pin["bytes"]:
            raise ValueError(f"TAR size differs: {item.name}")
        with tar.extractfile(item) as source:
            if file_digest(source,"sha256").hexdigest()!=pin["sha256"]:
                raise ValueError(f"TAR member digest differs: {item.name}")
        print(item.name,flush=True)
shared=[entry["asset"] for entry in report["orderedBranches"][0]["orderedSof"]
        if "asset" in entry and entry["role"]!="OBJECT"]
if len(shared)!=13 or any([entry["asset"] for entry in branch["orderedSof"]
         if "asset" in entry and entry["role"]!="OBJECT"]!=shared for branch in report["orderedBranches"]):
    raise ValueError("Shared calibration mapping differs")
saved=3*sum(expected[name]["bytes"] for name in shared)
with output.open("x",encoding="utf-8") as file:
    json.dump(dict(tarBytes=report["tarBytes"],tarSha256=report["tarSha256"],
                  fileCount=len(expected),sharedCalibrations=len(shared),
                  duplicatePayloadBytesAvoided=saved,
                  fullRecipesExecuted=False),file,indent=2,sort_keys=True)
print(saved)
