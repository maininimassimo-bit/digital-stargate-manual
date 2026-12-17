from collections import Counter
from hashlib import sha256
import json
from itertools import product
from pathlib import Path
from runpy import run_path
import sys

DQ_STATES={"CORE_DQ","APERTURE_DQ_OR_ERR"}
NEIGHBOR="NEIGHBOR_IN_ISOLATION_RADIUS"
PINS={
    "parentCode":"c64d11e1dfd4e635f75d2d8a4c647ec21f442da3aba9f2264eb12f86e1619575",
    "parentProtocol":"802e9c010ffc6ded00ec87203260b1414a707012cacccefe6ae1f8aa3691ee63",
    "parentReport":"169ee1918739c47f1413670df060c2d717889e45aa53d9ddc3a84937fa7e1a7d",
    "photoCode":"f3cc24ddb65cb634e0d4b76e7a0745e043185e0d30e420a956b318897a95e264",
}

def sha(b):
    return sha256(b).hexdigest()
def pin(path,expected):
    raw=path.read_bytes()
    if sha(raw)!=expected:
        raise ValueError("Pin differs: "+path.name)
    return raw

def audit_bits(np,flags,valid_sci,valid_err=None):
    ints=[int(n) & 0xFFFF for n in flags.flat if int(n)!=0]
    bit_counts=Counter(bit for n in ints for bit in (1<<i for i in range(16)) if bit&n)
    return dict(dqPixels=len(ints),codeCounts=Counter(ints),bitCounts=bit_counts,
                pixels=int(flags.size),scienceNonfinite=int((~valid_sci).sum()),
                invalidOrNonpositiveERR=int((~valid_err).sum()) if valid_err is not None else None)

def instrument(raw,skip_neighbors):
    s=raw.decode()
    tail=s[s.index("def measure("):s.index("\n\ndef main(")]
    changes=[
        ("seed,p):","seed,p,audit):"),
        ('    if flags.any() or not np.isfinite(core).all():\n        return None,"CORE_DQ"',
         '''    if flags.any() or not np.isfinite(core).all():
        audit.update(region="7x7_core",**audit_bits(np,flags,np.isfinite(core)))
        return None,"CORE_DQ"'''),
        ('        if not valid[geometry].all():\n            return None,"APERTURE_DQ_OR_ERR"',
         '''        if not valid[geometry].all():
            region_err=sig[geometry]
            audit.update(region="circular_aperture",radius=r,**audit_bits(
                np,quality[geometry],np.isfinite(data[geometry]),np.isfinite(region_err)&(region_err>0)))
            return None,"APERTURE_DQ_OR_ERR"'''),
    ]
    if skip_neighbors:
        changes.append(('    if (values[local]-sky>neighbor).any():\n        return None,"NEIGHBOR_IN_ISOLATION_RADIUS"',
                       '''    if not (values[local]-sky>neighbor).any():
        raise ValueError("Counterfactual neighbor stage must reproduce the original veto")'''))
    for old,new in changes:
        if tail.count(old)!=1:
            raise ValueError("Pinned implementation changed: "+old)
        tail=tail.replace(old,new)
    environment={"product":product,"audit_bits":audit_bits}
    exec(compile(tail,"dq-audit","exec"),environment)
    return environment["measure"]

def pivot(old,photo,probes):
    def observe(np, exposure, target_list, epoch_year, full_pam, previous, photometer):
        from astropy.time import Time
        start,images=exposure
        epoch=float(Time(start,format="mjd",scale="utc").jyear)
        reference=old(np,exposure,target_list,epoch_year,full_pam,previous,photometer)
        for chip, g in target_list:
            sid=str(g["source_id"])
            expected=reference[sid]
            sci,err,dq,wcs,(ox,oy)=images[chip]
            y,x=sci.shape
            pam=full_pam[chip][oy:oy+y,ox:ox+x]
            xx=wcs.world_to_pixel_values(*previous["project"](g,epoch))
            params=(np,sci,err,dq,pam,xx,photometer["original"])
            first={}
            second={}
            _, status=photo["strict"](*params,first)
            if status!=expected["strict"]:
                raise ValueError("Strict diagnostic changed")
            replay=status
            if status==NEIGHBOR:
                _, replay=photo["continued"](*params,second)
            if replay!=expected["diagnostic"]:
                raise ValueError("Continuation diagnostic changed")
            probes.append((sid,chip,status,replay))
            if replay in DQ_STATES:
                info=second if status==NEIGHBOR else first
                if not info:
                    raise ValueError("DQ branch failed to report pixels")
                expected["dqDetail"]=info
        return reference
    return observe

def main():
    root,parent,base,repeat,tri,earlier,runtime,out=map(Path,sys.argv[1:])
    source=parent/"misura.py"
    pin(source,PINS["parentCode"])
    pin(parent/"protocollo.json",PINS["parentProtocol"])
    original=pin(parent/"riscontro.json",PINS["parentReport"])
    source_raw=pin(base/"misura.py",PINS["photoCode"])
    p=run_path(str(source))
    execute=p["main"]
    ns=execute.__globals__
    audit={"strict":instrument(source_raw,False),"continued":instrument(source_raw,True)}
    probes=[]
    ns["measurements"]=pivot(ns["measurements"],audit,probes)
    inline=root/(out.stem+"-dettaglio.json")
    old=sys.argv
    try:
        sys.argv=[str(source),str(parent),str(base),str(repeat),str(tri),str(earlier),str(runtime),str(inline)]
        execute()
    finally:
        sys.argv=old
    enriched=json.loads(inline.read_bytes())
    statistics={}
    count=0
    for field in enriched["groups"]:
        for epoch,data in field["epochs"].items():
            for row in data["rows"]:
                for band,item in row["bands"].items():
                    count+=1
                    if "dqDetail" not in item:
                        continue
                    info=item.pop("dqDetail")
                    key=epoch+"/"+band
                    block=statistics.setdefault(key,dict(failures=0,byRegion=Counter(),pixelFlags=Counter(),records=[]))
                    block["failures"]+=1
                    block["byRegion"][info["region"]+str(info.get("radius",""))]+=1
                    block["pixelFlags"].update(info["bitCounts"])
                    block["records"].append(dict(target=field["target"],chip=row["chip"],source=row["source"],
                        reason=item["diagnostic"],**info))
    assert count==len(probes)==72 and enriched==json.loads(original)
    result=dict(parentReportSha256=sha(original),comparedMeasurements=count,verification="all original photometric records replayed",
                statistics=statistics,scientificClosures=0,thresholdsChanged=False)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
if __name__=="__main__":
    main()

