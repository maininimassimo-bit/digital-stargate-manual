import hashlib
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, expected):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==expected,path.name)
    return raw


def main(root,local,output):
    plan_raw=pinned(root/"piano.json","08ea1e86365aaf90f1c6d03cfb9708d18cf7291f311e9a6e2ad461ca6a52b7f0")
    plan=json.loads(plan_raw)
    require(len(plan["membership"])==1,"holdout scope")
    sampler=local/"misura.py"
    ns=dict(__name__="native_sampler")
    exec(compile(pinned(sampler,"57613c6192ce20015ba938f636f3d087ccded1c3a47e49395938692d20589a7e"),
                 str(sampler),"exec"),ns)
    cfg=json.loads(pinned(local/"protocollo.json","66a91edcb51e1b1e49d643ba62da80d649c5ac41ea2b28c48bd82c693478aad6"))
    np,u,SkyCoord=(ns[x] for x in ("np","u","SkyCoord"))
    roster=plan["membership"][0]
    archive_raw=(root/"acquisizione.json").read_bytes()
    rows=json.loads(archive_raw)
    index={(r["ref"],r["kind"]):r for r in rows}
    repair_raw=(root/"recupero.json").read_bytes()
    repair=json.loads(repair_raw)
    key=repair["ref"],repair["kind"]
    require(key in index and not index[key].get("sha256") and repair.get("sha256"),"recovery scope")
    index[key]=repair
    keys=("darkEarlier","darkLater","bright")
    require(len(rows)==len(index)==6 and set(index)=={(roster[k]["ref"],g) for k in keys
            for g in ("sciimg","mskimg")},"manifest roster")
    images,quality={},{}
    for k in keys:
        v=roster[k]
        ref=v["ref"]
        pair=[]
        for kind in ("sciimg","mskimg"):
            row=index[ref,kind]
            fname=f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
            require(row.get("file")==fname and row.get("sha256"),"file not acquired")
            pair.append(ns["read_image"](root/"fits"/fname,row["sha256"]))
        image,mask=pair
        h=image[1]
        require(h["INFOBITS"]==0 and abs(h["OBSJD"]-v["jd"])<1e-6 and
                h["EXPTIME"]==30,"header identity")
        quality[k]=dict(ref=ref,magzp=float(h["MAGZP"]),seeing=float(h["SEEING"]))
        images[k]=pair
    z=[quality[k]["magzp"] for k in keys]
    require(np.isfinite(z).all(),"finite zero points")
    span=max(z)-min(z)
    result=dict(schema="BKL046_M20_BRACKETED_TRIPLET_RESULT_V1",planSha256=hashlib.sha256(plan_raw).hexdigest(),
                archiveIndexSha256=hashlib.sha256(archive_raw).hexdigest(),recoverySha256=hashlib.sha256(repair_raw).hexdigest(),quality=quality,
                magnitudeZeroPointRange=span,criteria=dict(maximumMagzpRange=plan["maximumMagzpRange"],
                 sameSupport=True,timeBracket=True),nativeExecutions=0,scientificClosures=0)
    if span>plan["maximumMagzpRange"]:
        result["status"]="ZEROPOINT_CALIPER_REJECTED"
    else:
        inner,outer=cfg["radiiArcsec"]
        axis=np.arange(-outer,outer+1,cfg["gridArcsec"])
        east,north=[a.ravel() for a in np.meshgrid(axis,axis)]
        selected=(np.hypot(east,north)>=inner)&(np.hypot(east,north)<=outer)
        origin=SkyCoord(*cfg["target"],unit="deg",frame="icrs")
        sky=SkyCoord(east[selected]*u.arcsec,north[selected]*u.arcsec,
                     frame=origin.skyoffset_frame()).transform_to("icrs")
        sampled=[ns["sample"](*images[k],sky)[0] for k in keys]
        common=np.all(np.isfinite(sampled),axis=0)
        n,fraction=int(common.sum()),float(common.mean())
        result.update(nCommon=n,commonFraction=fraction)
        if n<cfg["minimumSamples"] or fraction<cfg["minimumCommonFraction"]:
            result["status"]="COMMON_SUPPORT_REJECTED"
        else:
            d0,d1,b=[a[common].astype(float) for a in sampled]
            result["status"]="BRACKETED_MEASUREMENT"
            a,z,t=(roster[key]["jd"] for key in keys)
            require(a<t<z,"bracketing")
            alpha=(t-a)/(z-a)
            result["laterDarkWeight"]=alpha
            result["contrastsDn"]=dict(brightMinusInterpolatedDark=float(np.median(b-((1-alpha)*d0+alpha*d1))),
                brightMinusMeanDark=float(np.median(b-(d0+d1)/2)),
                brightMinusEarlierDry=float(np.median(b-d0)),brightMinusLaterDry=float(np.median(b-d1)),
                laterMinusEarlierDark=float(np.median(d1-d0)))
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))