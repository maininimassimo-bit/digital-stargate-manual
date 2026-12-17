"""Diagnose the short-centroid veto on the fixed GO-11677 F814W 10 s cohort."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
test = run_path(str(base / "verifica-carica-10s.py"))
prior = test["prior"]
np, fits, WCS, Time = (prior[k] for k in ("np", "fits", "WCS", "Time"))
source = base / "riscontro-carica-f814w-11677-10s.json"
limit = 1.5
yy, xx = np.mgrid[-8:9, -8:9]
radius2 = xx*xx + yy*yy


def classify(row, guess, cfg):
    x, y = np.rint(guess).astype(int)
    sl = np.s_[y-8:y+9, x-8:x+9]
    z, e, q = (np.asarray(row[k].section[sl]) for k in ("sci", "err", "dq"))
    good = np.isin(q, [0,64]) & np.isfinite(z) & np.isfinite(e) & (e>0)
    sky = (radius2>=36) & good
    if sky.sum()<20:
        return "SKY_SUPPORT", []
    search = radius2<=cfg["maximumAnchorSearchPx"]**2
    a, b = np.unravel_index(np.argmax(np.where(search&np.isfinite(z),z,-np.inf)), z.shape)
    inside = (np.abs(yy-yy[a,b])<=1)&(np.abs(xx-xx[a,b])<=1)
    if not np.all(good[inside]):
        return "PEAK_SUPPORT", sorted(np.unique(q[inside & ~good]).astype(int).tolist())
    signal = z[inside]-np.median(z[sky])
    if float(signal.sum())/float(np.linalg.norm(e[inside]))<cfg["minimumAnchorSNR"]:
        return "SNR", []
    weights=np.maximum(signal,0)
    measured=np.array((x+np.average(xx[inside],weights=weights),y+np.average(yy[inside],weights=weights)))
    if np.linalg.norm(measured-guess)>limit:
        return "OFFSET", []
    return "PASS", []


def short_table(h, catalog, cfg, expected):
    epoch = float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
    ra,dec,_,_ = prior["ast"]["sky"](catalog,epoch)
    table={}
    for ext in (1,2):
        sci,err,dq=(h[v,ext] for v in ("SCI","ERR","DQ"))
        chip=sci.header["CCDCHIP"]
        status=expected[str(chip)]
        pos=np.array(WCS(sci.header,fobj=h).all_world2pix(ra,dec,0,quiet=True)).T
        good=np.isfinite(pos).all(axis=1)
        pos[good]+=prior["astro"]["design"](pos[good])@np.array(status["affineDeltaCoefficients"])
        table[ext]=dict(sci=sci,err=err,dq=dq,stats=status,coords=pos,chip=chip)
    return table


def main():
    verify = sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    original=json.loads(source.read_bytes())
    cfg=original["effectiveProtocol"]
    cat=test["historical"]/"gaia-47tuc.csv"
    ids,values=prior["ast"]["catalogue"](cat,cfg)
    mag=values[:,5]
    index={str(v):i for i,v in enumerate(ids)}
    rejected=[r for r in original["trials"] if r["status"]=="SHORT_CENTRE_NOT_VERIFIED"]
    outcomes={}
    with ExitStack() as stack:
        tables={}
        for root in sorted(test["shorts"]):
            meta=test["files"][root]
            path=test["load"](base/"flc"/meta["file"],meta["sha256"])
            h=stack.enter_context(fits.open(path,memmap=False))
            tables[root]=short_table(h,values,cfg,original["astrometry"][root])
        for trial in rejected:
            sid=trial["gaiaDR3"]
            i=index[sid]
            pair=[]
            for root in trial["shorts"]:
                key=(sid,root)
                if key not in outcomes:
                    mapping=prior["position"](tables[root],i,mag,mag[i])
                    ext,guess,_=mapping
                    row=tables[root][ext]
                    reason,flags=classify(row,guess,cfg)
                    actual=prior["astro"]["centroid"](row["sci"],row["err"],row["dq"],guess,cfg)
                    actual_pass=actual is not None and np.linalg.norm(actual-guess)<=limit
                    assert actual_pass==(reason=="PASS"),key
                    outcomes[key]=dict(reason=reason,dqValues=flags)
                pair.append(outcomes[key]["reason"])
            assert pair!=["PASS","PASS"],trial
    categories=Counter(row["reason"] for row in outcomes.values())
    flags=Counter(str(flag) for row in outcomes.values() for flag in row["dqValues"])
    saturated=sum(any(flag & (256|2048) for flag in row["dqValues"]) for row in outcomes.values())
    cosmic=sum(any(flag & 4096 for flag in row["dqValues"]) for row in outcomes.values())
    report=dict(sourceSha256=test["digest"](source),trialPairs=len(rejected),uniqueShortSourceExposures=len(outcomes),
                reasonCounts=categories,peakDQValueCounts=flags,affectedByFullWellOrADC=saturated,
                affectedByDQ4096=cosmic,photometryMeasured=False,scientificClosures=0)
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/"diagnosi-centroidi-10s.json"
    if verify:
        assert path.read_bytes()==payload
    else:
        with path.open("xb") as f:f.write(payload)
    print(payload.decode())


if __name__=="__main__":
    main()
