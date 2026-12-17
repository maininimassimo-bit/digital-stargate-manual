from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

mapped, unc = (Path(arg) for arg in sys.argv[1:])
def identity(path):
    item=path.stat()
    return item.st_dev,item.st_ino
root_identity=identity(mapped)
if root_identity!=identity(unc):
    raise ValueError("MAPPING_NOT_PHYSICAL_SHARE")
content=("BKL046 DSG-SHARED storage qualification v614\n").encode()
first=mapped/"storage-witness.txt"
with first.open("xb") as stream:
    stream.write(content)
    stream.flush()
    os.fsync(stream.fileno())
second=unc/first.name
if identity(first)!=identity(second) or second.read_bytes()!=content:
    raise IOError("STORAGE_WITNESS_MISMATCH")
print(json.dumps({"sameRoot":True,"sameNewFile":True,"writeReadVerified":True,
                 "bytes":len(content),"sha256":sha256(content).hexdigest(),
                 "availableBytes":shutil.disk_usage(unc).free},indent=2))
