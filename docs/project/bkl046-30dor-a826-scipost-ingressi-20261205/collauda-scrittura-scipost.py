"""Exercise bounded durable result writes and the large-file TAR header format."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile

root=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location("writer", root/"scrivi-risultato-scipost.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
buf=bytes(range(256))*32
with tempfile.TemporaryDirectory() as temp:
    disk=Path(temp)/"output.raw"
    disk.write_bytes(bytes(16384))
    with disk.open("r+b", buffering=0) as stream:
        measured=module.transfer(io.BytesIO(buf),stream,16384)
    if measured!=(len(buf),hashlib.sha256(buf).hexdigest()) or disk.read_bytes()!=buf+bytes(8192):
        raise ValueError("Durable transfer differs")
    for data, capacity, wanted in ((buf,4096,"exceed"),(b"",16384,"misaligned"),(b'x',16384,"misaligned")):
        try:
            with disk.open("r+b",buffering=0) as stream:
                module.transfer(io.BytesIO(data),stream,capacity)
        except (ValueError,OSError) as exc:
            if wanted not in str(exc):
                raise
        else:
            raise ValueError("Unexpected successful transfer")
large=tarfile.TarInfo("PIXTABLE_REDUCED_0001.fits")
large.size=9_356_215_000
header=large.tobuf(format=tarfile.PAX_FORMAT)
if f"size={large.size}\n".encode() not in header:
    raise ValueError("Big member size missing from PAX metadata")
result={"boundedWriteReadbackBytes":len(buf),"payloadSha256":measured[1],
        "oversizedEmptyMisalignedRefused":True,"paxHeaderMemberBytes":large.size,
        "guestExecutionVerified":False,"recipeExecuted":False}
with (root/"scrittura-scipost-collaudo.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result))