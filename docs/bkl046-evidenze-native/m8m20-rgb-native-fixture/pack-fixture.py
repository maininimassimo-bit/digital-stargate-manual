
from hashlib import file_digest,sha256
from pathlib import Path
import json,sys,types
from zipfile import ZipFile
import numpy as np

raw_archive,capture,bilinear=map(Path,sys.argv[1:4])
def pin(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()
raw_pin=pin(raw_archive)
capture_pin=pin(capture)
baseline_pin=pin(bilinear)
assert raw_pin=="daa8ba4ee748f7616f3db0371b60d95752ff98d00ceaef280fe8f6e8ab937c76"
assert capture_pin=="28262b15dc125a0b34600ff56adca5ae327e42f83d7012cf34fa703f01de3f59"
assert baseline_pin=="7153ce40f2a6dc2960240017481adc9a779d1f0e83a03dc6266b01be296ed429"
with ZipFile(bilinear) as z:
    model=types.ModuleType("frozen_bilinear")
    source=z.read("misura.py")
    exec(compile(source,"frozen-bilinear.py","exec"),model.__dict__)
    expected={row["frameSha256"]:row["bands"] for row in json.loads(z.read("riscontro.json"))["frames"]}
rows=json.loads(capture.read_bytes())["rows"]
assert len(rows)==len(expected)==15
ceiling=65535
scales={"R":7,"G":9,"B":11}
den=10
fields=("cfaOnly","both","normalizationOnly","newOutputCeiling","atOutputCeiling","newlyHiddenByScale","rawContributor","baselineCeiling")

def fits(raw,expected_date):
    h={}
    for offset in range(0,min(len(raw),65536),80):
        card=raw[offset:offset+80]
        key=card[:8].decode("ascii").strip()
        if key=="END":
            start=((offset+80+2879)//2880)*2880
            break
        if key in {"BITPIX","BSCALE","BZERO","NAXIS","NAXIS1","NAXIS2","BAYERPAT","DATE-OBS"} and card[8:10]==b"= ":
            assert key not in h
            value=card[10:].decode("ascii").strip()
            h[key]=value.split("'",2)[1] if value.startswith("'") else value.split("/",1)[0].strip()
    else:
        raise AssertionError("FITS header")
    assert h["BAYERPAT"].strip()=="RGGB" and h["DATE-OBS"].strip()==expected_date
    assert (int(h["BITPIX"]),int(float(h["BSCALE"])),int(float(h["BZERO"])),int(h["NAXIS"]))==(16,1,32768,2)
    height,width=int(h["NAXIS2"]),int(h["NAXIS1"])
    assert height%2==width%2==0 and start+height*width*2<=len(raw)
    return np.frombuffer(raw,dtype=">i2",count=height*width,offset=start).astype(np.int32).reshape(height,width)+32768

def measure(data):
    height,width=data.shape
    totals={band:dict.fromkeys(fields,0) for band in scales}
    for band,num in scales.items():
        stats=totals[band]
        for y,x in model.PARITIES.values():
            offsets=model.offsets(band,y,x)
            n=len(offsets)
            views=[data[2+y+dy:height-2+dy:2,2+x+dx:width-2+dx:2] for dy,dx in offsets]
            numerator=views[0].copy()
            ancestor=views[0]==ceiling
            for view in views[1:]:
                numerator+=view
                ancestor|=(view==ceiling)
            baseline=numerator==ceiling*n
            output=numerator*num>=ceiling*n*den
            clips={
                "cfaOnly":ancestor&~output,"both":ancestor&output,
                "normalizationOnly":~ancestor&output,"atOutputCeiling":output,
                "newOutputCeiling":~baseline&output,"newlyHiddenByScale":baseline&~output,
                "rawContributor":ancestor,"baselineCeiling":baseline,
            }
            for key,mask in clips.items():
                stats[key]+=int(np.count_nonzero(mask))
        assert stats["cfaOnly"]+stats["both"]==stats["rawContributor"]
        assert stats["both"]+stats["normalizationOnly"]==stats["atOutputCeiling"]
    return totals


import io,struct
from zipfile import ZIP_DEFLATED, ZipInfo

target=Path(sys.argv[4])
expected_version="BKL046_M8M20_RGB_CFA_FIXTURE_V1"
tile_size=64

def candidate_origins(data):
    h,w=data.shape
    candidates=set()
    for y,x in model.PARITIES.values():
        moves=model.offsets("B",y,x)
        v=[data[2+y+dy:h-2+dy:2,2+x+dx:w-2+dx:2] for dy,dx in moves]
        ancestor=np.logical_or.reduce([piece==ceiling for piece in v])
        numerator=sum(v)
        iy,ix=np.where((numerator*11>=ceiling*len(moves)*10)&~ancestor)
        for cy,cx in zip(2+y+2*iy,2+x+2*ix):
            row=min(max(2,(int(cy)-tile_size//2)//2*2),h-tile_size-2)
            col=min(max(2,(int(cx)-tile_size//2)//2*2),w-tile_size-2)
            candidates.add((row,col))
    return sorted(candidates)

tiles=[]
members={}
with ZipFile(raw_archive) as z:
    for index in (0,7,14):
        row=rows[index]
        raw=z.read(row["member"])
        digest=sha256(raw).hexdigest()
        assert digest==row["sha256"]
        data=fits(raw,row["dateObs"])
        assert data.shape[0]>tile_size and data.shape[1]>tile_size
        def tile_at(y,x):
            return data[y:y+tile_size,x:x+tile_size]
        ranked=[]
        for y,x in candidate_origins(data):
            counts=measure(tile_at(y,x))
            if counts["B"]["normalizationOnly"] and all(counts[band]["cfaOnly"] for band in "RG"):
                ranked.append((counts["B"]["normalizationOnly"],counts["R"]["cfaOnly"]+counts["G"]["cfaOnly"],y,x,counts))
        assert ranked
        _,_,y,x,counts=max(ranked,key=lambda entry:(entry[0],entry[1],-entry[2],-entry[3]))
        for role,oy,ox,metrics in (("positive",y,x,counts),("fixedCorner",2,2,measure(tile_at(2,2)))):
            tile=tile_at(oy,ox)
            assert tile.shape==(tile_size,tile_size)
            member=f"frame-{index:02d}-{role}.f32"
            plane=tile.astype("<f4").tobytes()
            members[member]=plane
            tiles.append(dict(member=member,sha256=sha256(plane).hexdigest(),sourceFrameSha256=digest,role=role,
                              exposureOrdinal=index,originYX=[oy,ox],expected=metrics))
spec=dict(schema=expected_version,fixtureScope="CALIBRATION_AND_REGRESSION",sourceArchiveSha256=raw_pin,
          sourceReceiptSha256=capture_pin,window=[tile_size,tile_size],edgeTrimPixels=2,packing="float32-le-raw-integer-codes",
          controlledScaleNumerators=scales,controlledScaleDenominator=den,expectedTiles=tiles,
          nativeExecuted=False,scientificClosures=0)
fixture=(json.dumps(spec,sort_keys=True,separators=(",",":"))+"\n").encode()
members["fixture.json"]=fixture
def pack():
    output=io.BytesIO()
    with ZipFile(output,"w",compression=ZIP_DEFLATED) as z:
        for name,raw in sorted(members.items()):
            entry=ZipInfo(name,(1980,1,1,0,0,0))
            entry.create_system=0
            entry.compress_type=ZIP_DEFLATED
            z.writestr(entry,raw)
    return output.getvalue()
archive=pack()
assert archive==pack()
with target.open("xb") as f:
    f.write(archive)
with ZipFile(target) as z:
    assert z.testzip() is None and all(z.read(name)==raw for name,raw in members.items())
print(json.dumps(dict(fixtureSha256=sha256(fixture).hexdigest(),archiveSha256=sha256(archive).hexdigest(),tiles=len(tiles),
    positiveBlueWithoutRawAncestor=sum(t["expected"]["B"]["normalizationOnly"] for t in tiles if t["role"]=="positive"),
    fixedCornerBlueWithoutRawAncestor=sum(t["expected"]["B"]["normalizationOnly"] for t in tiles if t["role"]=="fixedCorner"),nativeExecuted=False),
    sort_keys=True))

