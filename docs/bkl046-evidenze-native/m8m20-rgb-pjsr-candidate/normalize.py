
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import io,json,struct,sys

source,target=map(Path,sys.argv[1:])
def pin(b):return sha256(b).hexdigest()
raw=(source/"fixture.json").read_bytes()
assert pin(raw)=="dbf391860818da9a2ff8d37aff814d3aa3c846865d9de22d554dda762f042d24"
fixture=json.loads(raw)
planes={}
expected=[]
for row in fixture["expectedTiles"]:
    plane=(source/row["member"]).read_bytes()
    assert pin(plane)==row["sha256"]
    code=struct.unpack("<4096f",plane)
    assert all(v.is_integer() and 0<=v<=65535 for v in code)
    encoded=struct.pack("<4096f",*(v/65535 for v in code))
    assert all(round(v*65535)==original for v,original in zip(struct.unpack("<4096f",encoded),code))
    planes[row["member"]]=encoded
    expected.append(dict(name=row["member"],sha256=pin(encoded),sourcePlaneSha256=pin(plane),
                         role=row["role"],expected=row["expected"]))
manifest=dict(schema="BKL046_M8M20_RGB_FLOAT32_NATIVE_V1",sourceManifestSha256=pin(raw),
              tiles=expected,width=64,height=64,maxStoredCode=65535,nativeExecuted=False)
manifest_bytes=(json.dumps(manifest,sort_keys=True,separators=(",",":"))+"\n").encode()
planes["manifest-scienza.json"]=manifest_bytes
target.mkdir()
for name,blob in planes.items():
    with (target/name).open("xb") as f:f.write(blob)
packed=io.BytesIO()
with ZipFile(packed,"w",compression=ZIP_DEFLATED) as z:
    for name,blob in sorted(planes.items()):
        member=ZipInfo(name,(1980,1,1,0,0,0))
        member.create_system=0
        member.compress_type=ZIP_DEFLATED
        z.writestr(member,blob)
with (target/"input.zip").open("xb") as f:f.write(packed.getvalue())
with ZipFile(target/"input.zip") as z:
    assert z.testzip() is None and all(z.read(name)==blob for name,blob in planes.items())
print(json.dumps(dict(manifestSha256=pin(manifest_bytes),archiveSha256=pin(packed.getvalue()),samples=len(expected)*4096),sort_keys=True))

