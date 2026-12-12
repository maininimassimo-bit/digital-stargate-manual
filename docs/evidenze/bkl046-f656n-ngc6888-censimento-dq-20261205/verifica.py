import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import warnings

parser = argparse.ArgumentParser()
for name in ("root", "runtime", "scipy", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
here = args.output.parent
parent = args.root / "BKL046-F656N-HH24-M76-NGC6888-20261205"
pins = {"geo": ("BKL046-F656N-geometria-trasferimento-v711/geometria.py","e71625077d68c11e5b01d69dbfa1ec88a83384da00a2352fa5358b9be80d5598"),
        "selector": ("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py","2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"),
        "profile": ("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py","5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"),
        "dq": ("BKL046-F656N-NGC6440-DQ-selezione-20261204/seleziona.py","869507c34581557505b879c4c3cd052c7402a18d9ec0916876e89f1e49b06e4e")}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def verified(path, pin):
    raw = path.read_bytes()
    assert sha(raw) == pin, path.name
    return raw

def support(mask, groups):
    return [int(np.count_nonzero(mask & (groups==i))) for i in range(3)]

plan_raw = (here / "protocollo.json").read_bytes()
inputs_raw = (here / "ingressi.json").read_bytes()
plan, inputs = json.loads(plan_raw), json.loads(inputs_raw)
assert inputs["selectionSha256"] == sha(plan_raw)
assert plan["requiredPerGroup"] == 20 and plan["dqMustEqual"] == 0
assert len(plan["pairs"]) == 6 and len(inputs["files"]) == len(plan["roots"]) == 5
assert set(plan["roots"]) == {row["root"] for row in inputs["files"]} == {key for row in plan["pairs"] for key in row["exposures"]}
geom1 = json.loads(verified(parent/"UVIS1-a.json", plan["geometry1Sha256"]))
geom2 = json.loads(verified(parent/"UVIS2-a.json", plan["geometry2Sha256"]))
g2 = next(g for g in geom2["pointings"] if g["datasets"] == ["IFIV01040","IFIV02020"])
g2_index = {tuple(p["exposures"]):p for p in g2["pairs"]}
selected = {}
for row in geom1["pointings"]["IFIV01040/IFIV02020"]:
    names = tuple(row["exposures"])
    totals = [x+y for x,y in zip(row["groups"],g2_index[names]["groups"],strict=True)]
    if min(totals)>=20:
        selected[names] = totals
assert selected == {tuple(row["exposures"]):row["geometricGroups"] for row in plan["pairs"]}

sys.path[:0] = [str(args.runtime),str(args.scipy)]
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning

sys.argv = [sys.argv[0],str(args.root),str(args.runtime)]
modules = {}
for name in ("geo","selector","profile"):
    path, pin = pins[name]
    verified(args.root/path,pin)
    modules[name] = runpy.run_path(str(args.root/path))
dq_file,dq_pin=pins["dq"]
text = verified(args.root/dq_file,dq_pin).decode()
node, = (n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=="mask_support")
yy,xx = np.mgrid[-7:8,-7:8]
ring = tuple(map(float,plan["radiiPx"]))
def require(ok, label):
    if not ok:
        raise ValueError(label)
scope = dict(np=np,xx=xx,yy=yy,RING=ring,require=require)
exec(compile(ast.get_source_segment(text,node),dq_file,"exec"),scope)
mask_support = scope["mask_support"]
projection = modules["geo"]["project"]
ids, stars, _ = modules["selector"]["catalogue"](parent/"ifiv01040-gaia.json",plan["gaiaSha256"])
calibration = verified(args.root/"BKL046-F656N-verifica-visite-30Dor-v702/gaia-mast-response.json",geom2["calibrationGaiaSha256"])
assert not (set(ids) & {str(row["source_id"]) for row in json.loads(calibration)["data"]})
split=modules["profile"]["split"]
data={}
with warnings.catch_warnings():
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    for spec in inputs["files"]:
        key=spec["root"]
        reference=geom2["exposures"][key]
        path={"seed":parent,"additional":here}[spec["storage"]]/f"{key}-flc.fits"
        assert path.stat().st_size==reference["size"]==spec["bytes"]
        with path.open("rb") as stream:
            assert sha(stream.read(57600))==reference["sha256"]==spec["prefixSha256"]
            stream.seek(0)
            assert hashlib.file_digest(stream,"sha256").hexdigest()==spec["sha256"]
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd:
            h=hd[0].header
            assert h["ROOTNAME"].lower()==key and int(h["PROPOSID"])==17882 and h["FILTER"]=="F656N"
            assert h["DATE-OBS"]==reference["date"] and h["EXPTIME"]==reference["exptime"]
            data[key]={}
            for version in (1,2):
                sci,dq=hd["SCI",version],hd["DQ",version]
                chip=sci.header["CCDCHIP"]
                assert dq.shape==sci.shape and chip in (1,2) and sci.shape[1]==4096
                assert dq.header["BITPIX"]==16 and dq.header.get("BSCALE",1)==1
                wcs=WCS(sci.header,hd).celestial
                xy,inside=projection(stars,(wcs,tuple(reversed(sci.shape)),{"mjd":h["EXPSTART"]}))
                values=np.asarray(dq.data,dtype=np.int32)+dq.header.get("BZERO",0)
                data[key][chip]=(xy,inside,mask_support(values,xy,inside),mask_support(values & ~4096,xy,inside)[3.0])
pairs=[]
for row in plan["pairs"]:
    a,b=row["exposures"]
    by_chip={}
    seen=set()
    for chip in (1,2):
        _,first,fmask,fignore=data[a][chip]
        coords,second,smask,signore=data[b][chip]
        common=first & second
        these=set(np.flatnonzero(common))
        assert not these & seen
        seen.update(these)
        groups=np.full(len(ids),-1)
        for i in these:
            groups[i]=split(coords[i])
        strict={str(r):support(common & fmask[r] & smask[r], groups) for r in ring}
        by_chip[str(chip)]={"geometry":support(common, groups),"strict":strict,
                           "diagnosticIgnore4096At3Px":support(common & fignore & signore, groups)}
    combined={flag:[sum(chip["strict"][flag][i] for chip in by_chip.values()) for i in range(3)]
              for flag in map(str,ring)}
    pairs.append({"exposures":[a,b],"byChip":by_chip,"pooledStrict":combined,
                  "geometryCountsFromFullWcs":[sum(chip["geometry"][i] for chip in by_chip.values()) for i in range(3)]})
seed = json.loads(verified(parent/"NGC6888-DQ-a.json","759968b82d622b8d3f9efca37ebb89bbf2dd559348abd1a2c204f002ffef2d14"))
first, = (row for row in pairs if row["exposures"]==seed["pair"])
assert first["geometryCountsFromFullWcs"]==seed["pooledCountsDiagnostic"]["projected"]["groups"]
assert all(first["pooledStrict"][r]==seed["pooledCountsDiagnostic"][r]["groups"] for r in map(str,ring))
report={"schema":"BKL046_F656N_NGC6888_COMPLETE_SELECTED_DQ_V1","planSha256":sha(plan_raw),
        "inputsSha256":sha(inputs_raw),"pairs":pairs,"numberOfFLCs":len(data),"originalPairReproduced":True,
        "crossChipCalibrationQualified":False,"maskPolicyChanged":False,"scientificClosures":0}
with args.output.open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)