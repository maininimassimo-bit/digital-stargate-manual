import json,sys,warnings
from collections import Counter
from hashlib import file_digest
from pathlib import Path
from runpy import run_path

PINS={
 "acquisizione.json":"ee3a363e54dea51fd29a71ce9961b86fe6b83a58c1c75d7149b807754ac75e45",
 "riscontro.json":"8915a2bd0a1e81b4026690096f4cfecb54ea65401cac0a501811e1b835d4fa78",
 "annulus":"6616dec484bc5665c2dddaFde23e96ed179d67a005b45e7d8a5f4c0566ba7b7b".lower(),
 "helper":"9ac931e6b84045db62f9f9d320161e49e06544f7a8c3e2d9e351208eed476c98",
 "rule":"0ac7c1984b73874028672a7b83d99e8a0b58960fa53cdb54b411615099d3074a",
}

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def verify(path, expected):
    if digest(path)!=expected:
        raise ValueError(f"Unexpected digest for {path.name}")
    return path

def freeze(path, value):
    content=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=content:
            raise ValueError(f"Replay differs for {path.name}")
        return
    with path.open("xb") as stream:
        stream.write(content)

def load(path,row,pin,np,fits,WCS):
    with fits.open(verify(path,pin),memmap=False) as hdus:
        h=hdus[0].header
        if (h["ROOTNAME"].lower()+"_flc.fits",h["PROPOSID"],h["FILTER"],h["EXPFLAG"],h["SCAN_TYP"])!=(
                row["file"],11450,row["band"],"NORMAL","N"):
            raise ValueError(f"Unexpected acquisition identity: {path.name}")
        if abs(float(h["EXPSTART"])-row["startMjd"])>1e-8 or float(h["EXPTIME"])!=row["exposureS"]:
            raise ValueError(f"Unexpected acquisition time: {path.name}")
        sci,= [item for item in hdus if item.name=="SCI" and item.header["CCDCHIP"]==row["chip"]]
        err,dq=[hdus[name,sci.header["EXTVER"]] for name in ("ERR","DQ")]
        if sci.header["BUNIT"]!="ELECTRONS" or sci.shape!=err.shape or sci.shape!=dq.shape:
            raise ValueError(f"Unexpected plane metadata: {path.name}")
        return sci.data,err.data,dq.data,WCS(sci.header,hdus).celestial, None

def main():
    root,archive,annulus,repeat,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import astropy,numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Unexpected runtime")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    rules=json.loads(verify(repeat/"protocollo.json",PINS["rule"]).read_bytes())
    helper=run_path(str(verify(repeat/"analizza.py",PINS["helper"])))
    classify=run_path(str(verify(annulus/"analizza.py",PINS["annulus"])))["classify_pixel"]
    captured,history=[json.loads(verify(archive/key,PINS[key]).read_bytes())
                      for key in ("acquisizione.json","riscontro.json")]
    scope=dict(schema="BKL046_WFC3_ANNULUS_GD153_TRANSFER_V1",pins=PINS,
               groups="Same archived visit, filter, detector chip and integration time",
               maxSpanDays=0.16,peers="Two nearest exposures by start time, tie broken by filename",
               center="Existing measured centres only. Identity, DQ and coverage vetoes remain in force.",
               annulusPx=[5,10],peakCount=3,science="Frozen absence diagnostic. No colour correction by incomplete groups.")
    freeze(root/"protocollo.json",scope)
    pins={item["file"]:item["sha256"] for row in captured["associations"] for item in row["rows"]}
    rows=history["rows"]
    if len(rows)!=len(pins) or set(pins)!={row["file"] for row in rows}:
        raise ValueError("Acquisition and report disagree")
    frames={row["file"]:load(archive/"source"/row["file"],row,pins[row["file"]],np,fits,WCS) for row in rows}
    eligible=[]
    counts=Counter()
    controls=Counter()
    for row in rows:
        key=lambda x:(x["visit"],x["band"],x["chip"],x["exposureS"])
        file=row["file"]
        peers=sorted((p for p in rows if p["file"]!=file and key(p)==key(row)),
                     key=lambda p:(abs(p["startMjd"]-row["startMjd"]),p["file"]))[:2]
        dt=[p["startMjd"] for p in peers]+[row["startMjd"]]
        if len(peers)!=2 or max(dt)-min(dt)>scope["maxSpanDays"]:
            counts["insufficientMatchedPeers"]+=1
            continue
        counts["twoMatchedPeers"]+=1
        anchor=frames[file]
        others=[frames[p["file"]] for p in peers]
        seed=np.asarray([row["wcsSeed"]],dtype=float)
        status,amplitude=helper["check"](np,anchor,seed,np.zeros(1),rules)
        if status[0]==helper["SUPPORT"] and amplitude[0]>=rules["minPeakSignalElectron"]:
            world=np.stack(anchor[3].pixel_to_world_values(*seed.T),axis=1)
            labels=[helper["check"](np,p,helper["coords_in"](np,p,world),amplitude,rules)[0][0] for p in others]
            controls[helper["classify"](labels)]+=1
        else:
            controls["anchorBelowThreshold"]+=1
        if row["state"]!="MEASURED":
            counts["priorApertureRejected"]+=1
            continue
        sci,_,dq,_,_=anchor
        cx,cy=row["center"]
        x,y=int(round(cx)),int(round(cy))
        dy,dx=np.mgrid[-10:11,-10:11]
        r2=dx**2+dy**2
        support=(r2>25)&(r2<=100)&(dq[y+dy,x+dx]==0)&np.isfinite(sci[y+dy,x+dx])
        if int(support.sum())<4:
            counts["annulusInsufficient"]+=1
            continue
        pixels=sorted(((float(sci[y+j,x+i]-row["medianSkyElectron"]),int(x+i),int(y+j))
                      for j,i in zip(dy[support],dx[support],strict=True)),key=lambda p:(-p[0],p[2],p[1]))[:3]
        tests=[dict(x=i,y=j,apertureNetElectron=height,
                    **classify(np,i,j,anchor,others,helper,rules,np.asarray(helper["SKY"]))) for height,i,j in pixels]
        eligible.append(dict(anchor=file,peers=[p["file"] for p in peers],pixels=tests))
    result=dict(protocolSha256=digest(root/"protocollo.json"),verifiedFrames=len(frames),counts=counts,
                earlierStates=history["stateCounts"],targetSeedControl=controls,annulus=eligible,
                completeThreeBandComparisons=0,scientificClosures=0)
    freeze(out,result)
    print(json.dumps({key:result[key] for key in ("verifiedFrames","counts","targetSeedControl","annulus")},
                     sort_keys=True),flush=True)
if __name__=="__main__":
    main()
