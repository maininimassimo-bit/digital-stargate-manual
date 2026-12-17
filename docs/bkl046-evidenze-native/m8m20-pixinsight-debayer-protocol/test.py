
from pathlib import Path
import json,runpy,struct,sys
raw,staged,dst,verifier=map(Path,sys.argv[1:])
m=runpy.run_path(str(verifier))
planar,verify,offsets=m["planar"],m["verify"],m["offsets"]
dst.mkdir()
fixture=json.loads((raw/"fixture.json").read_bytes())
for row in fixture["expectedTiles"]:
    values=struct.unpack("<4096f",(raw/row["member"]).read_bytes())
    def evaluate(c,y,x):
        if not (1<=y<63 and 1<=x<63): return 0
        parents=offsets(c,y,x)
        return sum(values[(y+dy)*64+x+dx] for dy,dx in parents)/(65535*len(parents))
    all_samples=[evaluate(c,y,x) for c in range(3) for y in range(64) for x in range(64)]
    data=struct.pack("<12288f",*all_samples)
    h=b'<xisf><Image geometry="64:64:3" sampleFormat="Float32" colorSpace="RGB" location="attachment:4096:49152"/></xisf>'
    image=(struct.pack("<8sII",b"XISF0100",len(h),0)+h).ljust(4096,b"\x00")+data
    (dst/(Path(row["member"]).stem+"_d.xisf")).write_bytes(image)

report=verify(raw,staged,dst)
assert len(report["rows"])==6 and not report["attestsNativeExecution"]
assert max(x["maxAbsDifference"] for row in report["rows"] for x in row["bands"].values())<3e-8
first=next(iter(dst.iterdir()))
image=first.read_bytes()
payload=image[:4096]+image[4096+2*16384:]+image[4096+16384:4096+2*16384]+image[4096:4096+16384]
first.write_bytes(payload)
try:
    verify(raw,staged,dst)
except AssertionError as e:
    assert str(e)=="DEBAYER_INTERIOR_ORACLE"
else:
    raise AssertionError("RGB swap accepted")
print(json.dumps(dict(oracleProductsChecked=6,channels=18,samples=64800,swappedChannelsRefused=True,
                      nativeExecution=False),sort_keys=True))

