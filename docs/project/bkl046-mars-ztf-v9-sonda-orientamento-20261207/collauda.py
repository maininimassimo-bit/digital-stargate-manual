"""Use real FITS pixels and WCSLIB coordinates to test the observation-only probe."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import WCS
from verifica import FIELDS,MODES,OFFSETS,OPERATION,frames,pixels,separation,verify_observations

NODE=sys.argv[1]
FIELDS_DATA=frames()
reservation=str(uuid4())
scope=dict(operation=OPERATION,reservation=reservation,session=2,subjectSha256="a"*64)
plan=dict(reservation=reservation,subjectSha256=scope["subjectSha256"],fields={
    name:dict(field=name,path=item["inputFits"],reference=item["reference"])
    for name,item in FIELDS_DATA.items()})
opened={}
for field in FIELDS:
    item=FIELDS_DATA[field]
    raw=Path(item["inputFits"]).read_bytes()
    assert len(raw)==item["reference"]["input"]["byteLength"] and sha256(raw).hexdigest()==item["inputFitsSha256"]
    hdus=fits.open(BytesIO(raw),memmap=False)
    opened[field]=hdus

def simulated_view(mode,offset):
    output={}
    for field in FIELDS:
        ref=FIELDS_DATA[field]["reference"]
        image=opened[field][0]
        wcs=WCS(image.header)
        width,height=ref["width"],ref["height"]
        pixel={}
        world={}
        for sentinel in ref["sentinels"]:
            for candidate in MODES:
                x,y=pixels(*sentinel[:2],width,height,candidate)
                sx,sy=pixels(x,y,width,height,mode)
                pixel[f"{x},{y}"]=float(image.data[sy,sx])
                for center in OFFSETS:
                    u,v=pixels(x+center-offset,y+center-offset,width,height,mode)
                    a,d=wcs.all_pix2world([[u,v]],0)[0]
                    xx=int(x+center) if center==0 else x+center
                    yy=int(y+center) if center==0 else y+center
                    world[f"{xx},{yy}"]=[float(a)%360,float(d)]
        output[field]=dict(pixel=pixel,world=world)
    return output


def run(samples,fail_at=None,native=False):
    raw=json.dumps(dict(scope=scope,plan=plan,samples=samples,failAt=fail_at,useNativeAdapter=native)).encode("ascii")
    task=subprocess.run([NODE,str(HERE/"fixture.cjs")],input=raw,capture_output=True,check=True,timeout=10)
    assert not task.stderr
    return json.loads(task.stdout)


cases=[]
min_wrong={name:float("inf") for name in FIELDS}
max_valid={name:0 for name in FIELDS}
for mode in MODES:
    for offset in OFFSETS:
        simulated=simulated_view(mode,offset)
        result=run(simulated)
        assert result["reason"] is None and result["openings"]==result["closures"]==2
        report=result["report"]
        observations=verify_observations(report,expected_scope=scope,expected_pid=1234,max_arcsec=.05)
        for field in FIELDS:
            row=observations[field]
            assert row["transform"]==mode and row["pixelCenterOffset"]==offset
            samples=report["fields"][field]["modes"][mode]
            refs=FIELDS_DATA[field]["reference"]["sentinels"]
            wrong=max(separation(s["world"][1-OFFSETS.index(offset)],ref[3:5])
                for s,ref in zip(samples,refs,strict=True))
            min_wrong[field]=min(min_wrong[field],wrong)
            max_valid[field]=max(max_valid[field],row["observedMaxArcsec"])
        cases.append(dict(transform=mode,pixelCenterOffset=offset,fields=observations))

adapter=run(simulated,native=True)
assert adapter["reason"] is None and adapter["openings"]==adapter["closures"]==2
assert adapter["report"]==report
report=deepcopy(report)
for row in report["fields"]["Orion"]["modes"][mode]:
    row["world"][0]=row["world"][1]
try:
    verify_observations(report,expected_scope=scope,expected_pid=1234,max_arcsec=.05)
except ValueError as exc:
    assert str(exc)=="ZTF_ORIENTATION_OBSERVATION_NONUNIQUE"
else:
    raise AssertionError("Ambiguous convention accepted")
interrupted=run(simulated,fail_at=4)
assert interrupted["reason"]=="ZTF_ORIENTATION_PROBE_ADMISSION"
assert interrupted["openings"]==interrupted["closures"]==1 and interrupted["report"] is None
for hdus in opened.values():
    hdus.close()
print(json.dumps(dict(cases=cases,fieldSeparation={name:dict(
    maximumMatchingArcsec=max_valid[name],minimumWrongOffsetMaxArcsec=min_wrong[name]) for name in FIELDS},
    actualFitsWcsVerified=True,adapterRehashedActualInputs=True,ambiguityRejected=True,admissionLossClosedViews=True,
    nativeObservation=False,pixInsightStarted=False,nativeAdmission=False,scientificClosures=0)))
