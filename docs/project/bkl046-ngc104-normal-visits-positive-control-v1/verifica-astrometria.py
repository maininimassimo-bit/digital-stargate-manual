"""Validate Gaia registration across the two successful NGC104 epochs."""
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys

base = Path(__file__).resolve().parent
astro = runpy.run_path(str(base / "concordanza-gaia.py"))
np, fits, WCS, Time = (astro[k] for k in ("np","fits","WCS","Time"))
geometry = json.loads((base/"riscontro-controlli-positivi.json").read_bytes())
prior = Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1")
first = Path(r"O:\BKL046-GO14949-nuovo-puntamento-v1")


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def catalogue(path,cfg):
    need(sha(path)==cfg["catalogueSha256"],path)
    with path.open(newline="",encoding="utf-8-sig") as stream:
        rows=list(csv.DictReader(stream))
    columns=("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag","ruwe")
    values=np.array([[float(row[k]) if row[k] else np.nan for k in columns] for row in rows])
    valid=np.all(np.isfinite(values),axis=1)
    ids=np.array([int(row["source_id"]) for row in rows],dtype=np.int64)
    need(len(set(ids))==len(rows) and len(rows)<=cfg["gaiaSourceMax"],"Catalogue inventory")
    return ids[valid],values[valid]


def sky(values,epoch):
    ra,dec,pmra,pmdec,ref,g,quality=values.T
    return (ra+(epoch-ref)*pmra/(3.6e6*np.cos(np.deg2rad(dec))),
            dec+(epoch-ref)*pmdec/3.6e6,g,quality)


def exposure(path,declared,ids,values,cfg):
    expected=declared["sha256"]
    need(sha(path)==expected,path)
    targets={}
    chips={}
    with fits.open(path,memmap=False) as h:
        hdr=h[0].header
        need(hdr["ROOTNAME"].lower()==declared["root"] and hdr["EXPTIME"]==40 and
             hdr["PROPOSID"]==declared["program"] and hdr["EXPFLAG"]=="NORMAL" and
             hdr["CCDGAIN"]==2 and hdr["FILTER1"]=="F606W",path)
        epoch=float(Time(hdr["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,g,ruwe=sky(values,epoch)
        for ext in (1,2):
            sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
            detector=sci.header["CCDCHIP"]
            w=WCS(sci.header,fobj=h)
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            coef,status=astro["fit_anchors"](pos,sci,err,dq,g,ruwe,cfg)
            chips[str(detector)]=dict(status,extver=ext)
            if coef is None:
                continue
            mask=np.isfinite(pos).all(axis=1)
            mask&=(pos[:,0]>=8)&(pos[:,0]<sci.shape[1]-8)&(pos[:,1]>=8)&(pos[:,1]<sci.shape[0]-8)
            mask&=(g>=cfg["anchorGmag"][0])&(g<=cfg["anchorGmag"][1])&(ruwe<=cfg["maximumRuWe"])
            finite_pos=pos[np.isfinite(pos).all(axis=1)]
            for i in np.flatnonzero(mask):
                point=pos[i]
                if int(np.floor(point/cfg["tilePx"]).sum())%2!=1:
                    continue
                if np.count_nonzero(np.sum((finite_pos-point)**2,axis=1) <
                                    cfg["minimumNeighborSeparationPx"]**2)!=1:
                    continue
                sid=int(ids[i])
                guess=point+astro["design"](point.reshape(1,2))[0]@coef
                c=astro["centroid"](sci,err,dq,guess,cfg)
                if c is None or np.linalg.norm(c-guess)>cfg["centreMaxResidualPx"]:
                    continue
                need(sid not in targets,sid)
                targets[sid]=dict(chip=detector,extver=ext,xy=c.tolist(),
                                  residualPx=float(np.linalg.norm(c-guess)))
    return dict(chips=chips,sha256=expected,epochTcbJyear=epoch),targets


def main():
    protocol=(base/"protocollo-astrometria-ngc104.json").read_bytes()
    cfg=json.loads(protocol)
    ids,values=catalogue(prior/"gaia-dr3.csv",cfg)
    inputs={row["root"]:row for rows in geometry["inputs"].values() for row in rows}
    existing={x["file"]:x for x in json.loads((prior/"protocollo.json").read_bytes())["inputs"]}
    bindings={}
    candidates={}
    for pair in geometry["pairs"]:
        if not pair["eligibleForAstrometricTest"]:
            continue
        for root in pair["roots"]:
            if root in bindings:
                continue
            row=inputs[root]
            path=first/row["fits"]
            if row["program"]==17656:
                name=f"{root}_flc.fits"
                path=prior/name
                row=dict(row,sha256=existing[name]["sha256"])
            bindings[root],candidates[root]=exposure(path,row,ids,values,cfg)
    pairs=[]
    for pair in geometry["pairs"]:
        if pair["eligibleForAstrometricTest"]:
            left,right=pair["roots"]
            a,b=candidates[left],candidates[right]
            matches=[dict(gaiaDR3=str(sid),left=a[sid],right=b[sid]) for sid in sorted(a.keys()&b.keys())]
            pairs.append(dict(roots=[left,right],matches=matches,stars=len(matches)))
    result=dict(protocolSha256=sha256(protocol).hexdigest(),
                exposures=bindings,pairedHoldout=pairs,photometryMeasured=False,scientificClosures=0)
    body=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro-astrometria-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(out.read_bytes()==body,"Replay differs")
    else:
        need(not sys.argv[1:],"Invalid argument")
        with out.open("xb") as stream:
            stream.write(body)
    print(json.dumps(dict(chips={r:{c:[v["status"],v.get("holdoutP90Px")] for c,v in a["chips"].items()}
                      for r,a in bindings.items()},pairs=[(p["roots"],p["stars"]) for p in pairs])))


if __name__=="__main__":
    main()
