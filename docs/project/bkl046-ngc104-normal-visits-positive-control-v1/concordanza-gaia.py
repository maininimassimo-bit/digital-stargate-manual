"""Verify Gaia/HST astrometric alignment for six archived ACS exposures."""
import hashlib
import io
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

base = Path(__file__).resolve().parent
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits,votable
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

def pinned(path,expected,raw=True):
    if raw:
        data=path.read_bytes()
        actual=hashlib.sha256(data).hexdigest()
    else:
        with path.open("rb") as f:
            actual=hashlib.file_digest(f,"sha256").hexdigest()
    if actual!=expected:
        raise ValueError(f"Changed input {path.name}")
    return data if raw else path


def gaia_sky(data,epoch,cfg):
    infos=[x.attrib.get("value") for x in ET.fromstring(data).iter()
           if x.tag.rsplit("}",1)[-1]=="INFO" and x.attrib.get("name")=="QUERY_STATUS"]
    if infos!=["OK"]:
        raise ValueError("Gaia catalogue incomplete")
    rows=votable.parse_single_table(io.BytesIO(data)).to_table()
    if len(rows)>cfg["gaiaSourceMax"] or len(set(rows["source_id"]))!=len(rows):
        raise ValueError("Gaia roster invalid")
    vals=[np.asarray(rows[k].filled(np.nan) if hasattr(rows[k],"filled") else rows[k],float)
          for k in ("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag","ruwe")]
    ra,dec,pmra,pmdec,ref,g,quality=vals
    keep=np.all(np.isfinite(vals),axis=0)
    ra=ra+(epoch-ref)*pmra/(3.6e6*np.cos(np.deg2rad(dec)))
    dec=dec+(epoch-ref)*pmdec/3.6e6
    return ra[keep],dec[keep],np.asarray(rows["source_id"])[keep],g[keep],quality[keep]


def design(points):
    return np.column_stack((np.ones(len(points)),points/4096.))


def centroid(sci,err,dq,guess,cfg):
    x,y=map(lambda v:int(round(v)),guess)
    cap=8
    if not (cap<=x<sci.shape[1]-cap and cap<=y<sci.shape[0]-cap):
        return None
    sl=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
    z,e,q=(np.asarray(p.section[sl]) for p in (sci,err,dq))
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    rel=xx*xx+yy*yy
    good=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    search=rel<=cfg["maximumAnchorSearchPx"]**2
    sky=(rel>=36)&good
    if not search.any() or sky.sum()<20:
        return None
    a,b=np.unravel_index(np.argmax(np.where(search&np.isfinite(z),z,-np.inf)),z.shape)
    inside=(np.abs(yy-yy[a,b])<=1)&(np.abs(xx-xx[a,b])<=1)
    if not np.all(good[inside]):
        return None
    signal=z[inside]-np.median(z[sky])
    if float(signal.sum())/float(np.linalg.norm(e[inside]))<cfg["minimumAnchorSNR"]:
        return None
    weights=np.maximum(signal,0)
    return np.array((x+np.average(xx[inside],weights=weights),y+np.average(yy[inside],weights=weights)))


def fit_anchors(pos,sci,err,dq,g,ruwe,cfg):
    gmin,gmax=cfg["anchorGmag"]
    fit=(g>=gmin)&(g<=gmax)&(ruwe<=cfg["maximumRuWe"])
    records=[]
    complete=pos[np.isfinite(pos).all(axis=1)]
    for i in np.flatnonzero(fit):
        p=pos[i]
        if not np.isfinite(p).all() or not (8<=p[0]<sci.shape[1]-8 and 8<=p[1]<sci.shape[0]-8):
            continue
        if np.count_nonzero(np.sum((complete-p)**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2)!=1:
            continue
        measured=centroid(sci,err,dq,p,cfg)
        if measured is not None:
            records.append((p,measured))
    if not records:
        return None,dict(status="INSUFFICIENT_ANCHORS",train=0,holdout=0)
    ref,meas=np.asarray(records).transpose(1,0,2)
    tile=(np.floor(ref/cfg["tilePx"]).astype(int).sum(axis=1)%2)==0
    train=tile.copy()
    if train.sum()<cfg["minTraining"] or (~tile).sum()<cfg["minHoldout"]:
        return None,dict(status="INSUFFICIENT_ANCHORS",train=int(train.sum()),holdout=int((~tile).sum()))
    design_all=design(ref)
    diff=meas-ref
    for _ in range(4):
        coef,_,rank,_=np.linalg.lstsq(design_all[train],diff[train],rcond=None)
        if rank!=3:
            raise ValueError("Anchor geometry degenerate")
        lengths=np.linalg.norm(meas-ref-design_all@coef,axis=1)
        typical=np.median(lengths[train])
        retained=train&(lengths<=max(.5,4*typical))
        if retained.sum()<cfg["minTraining"] or np.array_equal(train,retained):
            break
        train=retained
    coef,_,rank,_=np.linalg.lstsq(design_all[train],diff[train],rcond=None)
    if rank!=3:
        raise ValueError("Final anchor geometry degenerate")
    lengths=np.linalg.norm(meas-ref-design_all@coef,axis=1)
    p90=float(np.quantile(lengths[~tile],.9))
    report=dict(status="PASS" if p90<=cfg["maximumHoldoutP90Px"] else "HOLDOUT_OUTSIDE_THRESHOLD",
                train=int(train.sum()),holdout=int((~tile).sum()),holdoutP90Px=p90,
                affineDeltaCoefficients=coef.tolist())
    return (coef if report["status"]=="PASS" else None),report


def project(chip, h, catalogue, config):
    epoch = float(Time(h[0].header["EXPSTART"], format="mjd", scale="utc").tcb.jyear)
    ra, dec, ids, gmag, ruwe = gaia_sky(catalogue, epoch, config)
    sci = h["SCI", chip]
    err = h["ERR", chip]
    dq = h["DQ", chip]
    w = WCS(sci.header, fobj=h)
    predicted = np.array(w.all_world2pix(ra, dec, 0, quiet=True)).T
    _, quality = fit_anchors(predicted, sci, err, dq, gmag, ruwe, config)
    return dict(quality, chip=sci.header["CCDCHIP"], extver=chip, epochTcbJulianYear=epoch,
                catalogueWithMotion=len(ids))


def main():
    inventory = json.loads((base / "manifest-acquisizione.json").read_bytes())
    gaia_manifest = json.loads((base / "gaia/manifest-gaia.json").read_bytes())
    config = json.loads((base / "protocollo-astrometria.json").read_bytes())
    findings = {}
    for root, item in sorted(inventory["exposures"].items()):
        target = item["target"]
        catalog = gaia_manifest["fields"][target]
        if root not in catalog["roots"]:
            raise ValueError(f"Catalogue has no binding for {root}")
        xml = pinned(base / "gaia" / f"{target}.xml", catalog["sha256"])
        name = f"{root}_flt.fits"
        path = pinned(base / "flt" / name, inventory["files"][name]["sha256"], raw=False)
        with fits.open(path, memmap=False) as h:
            chips = {str(chip): project(chip, h, xml, config) for chip in (1, 2)}
        findings[root] = dict(target=target, chips=chips)
    report = dict(protocol=config["schema"], exposures=findings, fluxMeasured=False,
                  photometryQualified=False, scientificClosures=0)
    data = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    path = base / "riscontro-astrometria.json"
    if sys.argv[1:] == ["--verify"]:
        if json.loads(data) != json.loads(path.read_bytes()):
            raise ValueError("Astrometry verification mismatch")
    elif sys.argv[1:]:
        raise ValueError("Unknown arguments")
    else:
        with path.open("xb") as stream:
            stream.write(data)
    print(json.dumps({root: {k: [r["status"], r.get("holdoutP90Px")]
                            for k, r in row["chips"].items()}
                      for root, row in findings.items()}))


if __name__ == "__main__":
    main()
