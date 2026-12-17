
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
import json,sys

source,target=map(Path,sys.argv[1:])
def pin(raw):
    return sha256(raw).hexdigest()
raw=(source/"fixture.json").read_bytes()
assert pin(raw)=="dbf391860818da9a2ff8d37aff814d3aa3c846865d9de22d554dda762f042d24"
fixture=json.loads(raw)
def card(key,value):
    return (f"{key:<8}= {value:>20}").ljust(80).encode("ascii")
def fits(pixels):
    header=b"".join([card("SIMPLE","T"),card("BITPIX","16"),card("NAXIS","2"),card("NAXIS1","64"),
                    card("NAXIS2","64"),card("BSCALE","1"),card("BZERO","32768"),card("BAYERPAT","'RGGB'"),
                    card("XBAYROFF","0"),card("YBAYROFF","0"),b"END".ljust(80)])
    header=header.ljust((len(header)+2879)//2880*2880,b" ")
    body=pack(">4096h",*(int(v)-32768 for v in pixels))
    converted=header+body.ljust((len(body)+2879)//2880*2880,b"\x00")
    assert unpack(">4096h",converted[2880:2880+8192])==tuple(v-32768 for v in pixels)
    return converted
target.mkdir()
result=[]
for row in fixture["expectedTiles"]:
    path=row["member"]
    plane=(source/path).read_bytes()
    assert pin(plane)==row["sha256"]
    pixels=unpack("<4096f",plane)
    assert all(v.is_integer() and 0<=v<=65535 for v in pixels)
    name=Path(path).with_suffix(".fits").name
    data=fits(pixels)
    with (target/name).open("xb") as f:f.write(data)
    result.append(dict(fits=name,sha256=pin(data),sourcePlaneSha256=pin(plane),expectedXisf=Path(name).stem+"_d.xisf"))
with (target/"inputs.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(schema="BKL046_M8M20_RGB_DEBAYER_INPUTS_V1",sourceManifestSha256=pin(raw),inputs=result),f,
              sort_keys=True,separators=(",",":"))
    f.write("\n")

