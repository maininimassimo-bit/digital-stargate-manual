"""Read NASA TV4 dark pairs and compare cross-pair diagnostics to LDN1320."""
import hashlib
import json
import math
import statistics
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

CAPTURE="b03bcd363514e38ae36120becd6a065545f27fbbebb12f42c5b922f511764957"
LDN="d6d427463199de50a1b9295c7311ed7d435bdc29558fc48ff57a5673ceb4af8c"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def fits(raw):
    header={}
    for offset in range(0,min(len(raw),2880*32),80):
        card=raw[offset:offset+80].decode("ascii")
        key=card[:8].strip()
        if key=="END":
            begin=((offset+80+2879)//2880)*2880
            break
        if card[8:10]=="= ":
            header[key]=card[10:].split("/",1)[0].strip().strip("'").strip()
    else:
        raise ValueError("Missing FITS END")
    expected={"SIMPLE":"T","BITPIX":"16","NAXIS":"2","NAXIS1":"1024","NAXIS2":"1024",
              "BZERO":"0","BSCALE":"1","INSTRUME":"MRIVIS"}
    require(all(header[k]==v for k,v in expected.items()),"Unsupported FITS primary image")
    require(len(raw)==begin+((1024*1024*2+2879)//2880)*2880,"Unexpected FITS extensions")
    require("BLANK" not in header,"Unexpected BLANK marker")
    return memoryview(raw)[begin:begin+1024*1024*2]


def meta(label, key):
    stem=[line.partition("=")[2].strip().strip('"') for line in label.splitlines()
          if line.partition("=")[0].strip()==key]
    require(len(stem)==1,"Missing or duplicate label field "+key)
    return stem[0]


def subtract(a,b):
    return [x-y for x,y in zip(a,b,strict=True)]


def rho(a,b):
    aa,bb=statistics.mean(a),statistics.mean(b)
    left,right=([v-m for v in s] for s,m in ((a,aa),(b,bb)))
    variance=math.fsum(u*u for u in left)*math.fsum(v*v for v in right)
    require(variance>0,"Missing spatial signal")
    return math.fsum(x*y for x,y in zip(left,right,strict=True))/math.sqrt(variance)


def summary(items):
    return [min(items),statistics.median(items),max(items)]


def stack_ratio(va,vb,correlation):
    return 1+2*correlation*math.sqrt(va*vb)/(va+vb)


def read_nasa(path,design):
    obs=[]
    with ZipFile(path) as z:
        capture=z.read("capture.json")
        require(digest(capture)==CAPTURE,"Capture changed")
        records=json.loads(capture)
        entries={e["file"]:e for e in records}
        require(len(entries)==len(records)==16 and
                set(z.namelist())=={"capture.json"}|set(entries),"Unexpected ZIP file set")
        for name in sorted(p for p in entries if p.endswith(".fit")):
            label=name[:-4]+".lbl"
            raw, text=z.read(name),z.read(label)
            for filename,data in ((name,raw),(label,text)):
                pin=entries[filename]
                require(len(data)==pin["bytes"] and digest(data)==pin["sha256"],"PDS input pin changed")
            pds=text.decode("ascii")
            expected={"INSTRUMENT_ID":"MRI","INSTRUMENT_MODE_ID":"1",
                      "DEEPIMPACT:COMMANDED_EXPOSURE_DURATION":"0.000 <ms>",
                      "DEEPIMPACT:MINIMUM_EXPOSURE_DURATION":"3.500 <ms>"}
            require(all(meta(pds,k)==v for k,v in expected.items()),"PDS acquisition settings changed")
            pix=fits(raw)
            q={}
            for mid,(x0,y0,x1,y1) in design["nasaRegions"].items():
                step=design["nasaStep"]
                q[mid]=[struct.unpack_from(">h",pix,2*(y*1024+x))[0] for y in range(y0,y1,step)
                        for x in range(x0,x1,step)]
            obs.append(dict(file=name,time=meta(pds,"START_TIME"),sha256=digest(raw),samples=q))
    obs.sort(key=lambda r:r["time"])
    require(len(obs)==8 and len({r["time"] for r in obs})==8,"Unexpected PDS sequence")
    details=[]
    for region in design["nasaRegions"]:
        raw=[r["samples"][region] for r in obs]
        contrast=[subtract(raw[i],raw[i+1]) for i in range(0,8,2)]
        raw_corr=[rho(a,b) for j,b in enumerate(raw) for a in raw[:j]]
        corr=[dict(i=i,j=j,value=rho(a,b)) for j,b in enumerate(contrast) for i,a in enumerate(contrast[:j])]
        var=list(map(statistics.variance,contrast))
        ratios=[stack_ratio(var[c["i"]],var[c["j"]],c["value"]) for c in corr]
        independently_measured=[2*statistics.variance([(x+y)/math.sqrt(2) for x,y in
                                 zip(contrast[c["i"]],contrast[c["j"]],strict=True)])/
                                 (var[c["i"]]+var[c["j"]]) for c in corr]
        require(all(abs(a-b)<1e-12 for a,b in zip(ratios,independently_measured)),
                "Variance propagation mismatch")
        details.append(dict(region=region,samples=len(raw[0]),raw=raw_corr,contrasts=corr,
                            contrastVariances=var,varianceRatios=ratios))
    return dict(metadata=dict(instrument="MRI",mode=1,commandedExposureMs=0,minimumExposureMs=3.5),
                frames=[{k:v for k,v in r.items() if k!="samples"} for r in obs],
                regions=details,raw=summary([v for r in details for v in r["raw"]]),
                contrast=summary([c["value"] for r in details for c in r["contrasts"]]),
                varianceRatio=summary([v for r in details for v in r["varianceRatios"]]))


def read_ldn(path):
    data=path.read_bytes()
    require(digest(data)==LDN,"LDN1320 report changed")
    result={}
    for group in json.loads(data)["groups"]:
        ratios=[]
        for row in group["observations"]:
            v=row["pairVariance"]
            require(len(v)==5,"Unexpected LDN1320 contrast count")
            ratios.extend(stack_ratio(v[c["i"]],v[c["j"]],c["value"]) for c in row["differences"])
        result[group["group"]]=dict(contrast=group["differenceSummary"],varianceRatio=summary(ratios))
    return result


def main(archive,ldn,protocol,out):
    freeze=protocol.read_bytes()
    design=json.loads(freeze)
    require(digest(Path(__file__).read_bytes())==design["scriptSha256"],"Script changed")
    b=archive.read_bytes()
    require(digest(b)==design["inputBundleSha256"],"Bundle changed")
    nasa=read_nasa(archive,design)
    study=dict(schema="BKL046_REAL_DARK_CROSSPAIR_VARIANCE_V1",protocolSha256=digest(freeze),
               nasa=nasa,ldn1320=read_ldn(ldn),commonStackComponentIdentified=False,
               scientificClosures=0,newNativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(study,f,sort_keys=True,indent=2)
        f.write("\n")
    print(json.dumps({"nasa":{k:nasa[k] for k in ("raw","contrast","varianceRatio")},
                      "ldn1320":study["ldn1320"]}))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
