from contextlib import ExitStack
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).parent
INVENTORY=runpy.run_path(str(HERE/"ispeziona-output.py"))
mod=INVENTORY["module"]("custodia_r4.py",INVENTORY["CUSTODY"])

seen={}
with tempfile.TemporaryDirectory(prefix="mars-scm-output-",dir="O:/") as folder:
    root=Path(folder)
    for count in range(3):
        if count:
            (root/INVENTORY["LEAVES"][count-1]).write_bytes(b"synthetic-private-non-json")
        with ExitStack() as stack:
            folder_id,records=INVENTORY["states"](root,mod,stack)
            assert all(value.isdecimal() for value in folder_id)
            seen[count]=sum(row["present"] for row in records.values())
            assert seen[count]==count
print(json.dumps({"fixtureCounts":seen,"payloadRead":False,"nativeWindowsHandles":True}))