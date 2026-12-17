"""Decode the packed receipt and classify with the pinned numeric verifier."""
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

module_path, oracle_path, packed_path, output=map(Path,sys.argv[1:])
raw=packed_path.read_bytes()
assert 172812<=len(raw)<=262144 and raw[:8]==b"DSGCFA01"
header_size,=struct.unpack_from("<I",raw,8)
assert 0<header_size<=65536 and len(raw)==12+header_size+72*100*3*8
meta=json.loads(raw[12:12+header_size].decode("ascii"))
assert meta["schema"]=="BKL046_CFA_PACKED_V1" and meta["build"]==1719
assert meta["bindingSha256"]=="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec"
assert len(meta["coordinates"])==100 and len(meta["cases"])==72
pairs=struct.iter_unpack("<ff",raw[12+header_size:])
for case in meta["cases"]:
    pin=case["parametersSha256"]
    assert isinstance(pin,str) and len(pin)==64 and all(c in "0123456789abcdef" for c in pin)
    case["state"]="OBSERVED"
    case["samples"]=[]
    for i in range(100):
        pixel=[]
        for c in range(3):
            w,v=next(pairs)
            assert math.isfinite(w) and w>=0 and math.isfinite(v)
            assert w>1e-7 or v==0
            pixel.append([w,v if w>1e-7 else None])
        case["samples"].append(pixel)
assert next(pairs,None) is None
program=module_path.read_bytes()
assert sha256(program).hexdigest()=="99909d49dd191a2c5c7e1294dd479f237d924c4120a72206e0641552663f05d3"
scope={"__name__":"sealed_numeric_verifier"}
exec(compile(program,str(module_path),"exec"),scope)
receipt=dict(meta,schema="BKL046_CFA_SAMPLED_OUTPUTS_V1")
result=scope["evaluate"](receipt,scope["oracle"](oracle_path))
result["packedReceiptSha256"]=sha256(raw).hexdigest()
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(result,stream,sort_keys=True,allow_nan=False)
    stream.write("\n")
