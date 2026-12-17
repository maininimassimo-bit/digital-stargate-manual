
from hashlib import file_digest,sha256
from pathlib import Path
import json,sys,types
from zipfile import ZipFile
import numpy as np

raw_archive,capture,bilinear=map(Path,sys.argv[1:])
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

control=np.full((16,16),60000,dtype=np.int32)
control[8,8]=ceiling
check=measure(control)
assert check["R"]["rawContributor"]==9 and check["R"]["atOutputCeiling"]==0
assert check["B"]["rawContributor"]==0 and check["B"]["normalizationOnly"]==144
assert check["G"]["atOutputCeiling"]==0
result=[]
with ZipFile(raw_archive) as z:
    for row in rows:
        raw=z.read(row["member"])
        digest=sha256(raw).hexdigest()
        assert digest==row["sha256"]
        result_row=measure(fits(raw,row["dateObs"]))
        for band in scales:
            assert result_row[band]["rawContributor"]==expected[digest][band]["affected"]
            assert result_row[band]["baselineCeiling"]==expected[digest][band]["allContributorsClipped"]
        result.append(dict(frameSha256=digest,bands=result_row))
summary={band:{k:sum(r["bands"][band][k] for r in result) for k in fields} for band in scales}
print(json.dumps(dict(schema="BKL046_M8M20_RGB_NORMALIZATION_LINEAGE_V1",rawArchiveSha256=raw_pin,
    captureReceiptSha256=capture_pin,baselineArchiveSha256=baseline_pin,numpyVersion=np.__version__,
    controlledScaleNumerators=scales,controlledScaleDenominator=den,frames=len(result),
    summary=summary,perFrame=result,observedPixInsightBehavior=False,scientificClosures=0),
    sort_keys=True,separators=(",",":")))

