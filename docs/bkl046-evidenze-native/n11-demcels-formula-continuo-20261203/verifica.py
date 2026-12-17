from hashlib import sha256
import json
from pathlib import Path
import sys


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    prior=archive/"BKL046-N11-DeMCELS-trasferimento-20261203"
    loader=prior/"verifica.py"
    source=loader.read_bytes()
    if sha256(source).hexdigest()!="1be7b9c55168e4007573427edfe3e0c2b961092083483d0fc832a7186be78f7d":
        raise ValueError("Earlier N11 comparison changed")
    raw=source.decode()
    head,found,_=raw.partition("    result=dict(")
    if not found:
        raise ValueError("Unexpected N11 comparison boundary")
    prefix_code='    steps=[]'
    if head.count(prefix_code)!=1:
        raise ValueError("Unexpected initialization")
    head=head.replace(prefix_code,prefix_code+"\n    samples={}")
    marker="        for tile,modes in sorted(values.items()):"
    if head.count(marker)!=1:
        raise ValueError("Unexpected apertures")
    head=head.replace(marker,"        samples[field]=(sky,clear,values)\n"+marker)
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(prior),str(runtime),str(support),str(archive)]
        exec(compile(head+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args
    np,rad,ring,scales=(loaded[k] for k in ("np","radius","ring","scales"))
    ffile=prior/"riscontro.json"
    baseline=ffile.read_bytes()
    if sha256(baseline).hexdigest()!="8286a57df181ad0f64afe810cc150db49794af3c45c268ef3db1bfdec1d2c1a3":
        raise ValueError("Earlier results changed")
    if json.loads(baseline)["rows"]!=loaded["steps"]:
        raise ValueError("Earlier numerical report not reproduced")
    acquisition=(directory/"sii-acquisizione.json").read_bytes()
    assets=json.loads(acquisition)
    sii={}
    for item in assets:
        path=directory/item["file"]
        if sha256(path.read_bytes()).hexdigest()!=item["sha256"]:
            raise ValueError("Different N673 case")
        sky,_,_=loaded["samples"][item["field"]]
        with loaded["fits"].open(path,memmap=True) as hdus:
            im=hdus[0]
            if not im.header["FILTER"].startswith("N673"):
                raise ValueError("Unexpected sulfur band")
            xx,yy=loaded["WCS"](im.header).celestial.world_to_pixel(sky)
            finite=np.isfinite(xx)&np.isfinite(yy)
            ix=np.rint(np.where(finite,xx,-1)).astype(int)
            iy=np.rint(np.where(finite,yy,-1)).astype(int)
            found=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<im.shape[1])&(iy<im.shape[0]))
            data=np.full(len(sky),np.nan)
            data[found]=im.data[iy[found],ix[found]]
            sii[item["field"],item["tile"],item["exposure"]]=data
    records=[]
    for row in loaded["steps"]:
        if not row["passes"]:
            continue
        _,clear,regions=loaded["samples"][row["field"]]
        tile=row["tile"]
        modes=regions[tile]
        sulfur=[sii[row["field"],tile,e] for e in ("N673.t060","N673.t800")]
        aperture=rad<=row["radius"]
        valid=clear&np.logical_and.reduce([np.isfinite(p) for p in (*modes.values(),*sulfur)])
        on,off=valid&aperture,valid&ring
        covers=[float(on.sum()/aperture.sum()),float(off.sum()/ring.sum())]
        record=dict(field=row["field"],tile=tile,radius=row["radius"],support=covers,
                    sameSupport=covers==row["support"],passes=min(covers)>=.5)
        if record["passes"]:
            def score(v):
                return float(np.mean(v[on])-np.median(v[off]))
            ha=modes["N662.t030"]
            actual=score(modes["ha_sub_r"])
            out={}
            for r in ("r.t008","r.t060"):
                rmap=modes[r]
                slopes=np.median([abs(score(ha-v*rmap)-actual) for v in scales])
                models={"rawN662":score(ha),"rUnit":score(ha-rmap)}
                for s,t in zip(sulfur,("N673.t060","N673.t800"),strict=True):
                    continuum=(1480*rmap-160*ha-100*s)/(1480-160-100)
                    models["publishedEquation6_"+t]=score(ha-continuum)
                out[r]=dict(contrast=models,absError={key:abs(value-actual) for key,value in models.items()},
                            trainingMedianAbsError=float(slopes))
            record.update(published=actual,models=out)
        records.append(record)
    result=dict(schema="BKL046_N11_DEMCELS_CONTINUUM_EQ6_V1",acquisitionSha256=sha256(acquisition).hexdigest(),
                rows=records,nominalWidthsAngstrom={"r":1480,"N662":160,"N673":100},
                exposureMixQualified=False,psfMatchingPerformed=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    eligible=[r for r in records if r["passes"]]
    print("qualified",len(eligible),"sameSupport",sum(r["sameSupport"] for r in eligible))
    for variant in ("r.t008","r.t060"):
        print(variant,"transfer",np.median([r["models"][variant]["trainingMedianAbsError"] for r in eligible]))
        for key in ("rawN662","rUnit","publishedEquation6_N673.t060","publishedEquation6_N673.t800"):
            matches=sum(np.sign(r["models"][variant]["contrast"][key])==np.sign(r["published"]) for r in eligible)
            print(variant,key,matches,float(np.median([r["models"][variant]["absError"][key] for r in eligible])))


if __name__=="__main__":
    main()
