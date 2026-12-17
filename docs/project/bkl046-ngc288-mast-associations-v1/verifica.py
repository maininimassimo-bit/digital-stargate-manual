from hashlib import file_digest
from pathlib import Path
import json
import warnings
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning
import numpy as np

base = Path(__file__).resolve().parent
manifest = json.loads((base/"manifest.json").read_bytes())
controls = json.loads((base/"posizioni.json").read_bytes())
visits = dict(j9l9ab010="j9l9abyoq", j9l9ad010="j9l9ada9q")
radius = 3.0
satmask = 256 | 2048

def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def members(asn):
    with fits.open(base/f"{asn}_asn.fits") as hdus:
        hdus.verify("exception")
        require(hdus[0].header["ROOTNAME"].lower() == asn, asn)
        rows = hdus[1].data
        require(all(row["MEMPRSNT"] for row in rows), asn)
        exp = [row["MEMNAME"].lower() for row in rows if row["MEMTYPE"]=="EXP-DTH"]
        prod = [row["MEMNAME"].lower() for row in rows if row["MEMTYPE"]=="PROD-DTH"]
        require(prod == [asn] and len(exp)==len(set(exp))==5 and len(rows)==6, asn)
        return exp


def from_short(root):
    coords = []
    with fits.open(base/f"{root}_flc.fits", memmap=False) as hdus:
        require(hdus[0].header["EXPTIME"]==10, root)
        for sci in (h for h in hdus if h.name=="SCI"):
            wcs = WCS(sci.header, hdus).celestial
            chip = sci.header["CCDCHIP"]
            for control in controls:
                sample, = [r for r in control["short"] if r["root"] == root]
                if sample["chip"] != chip:
                    continue
                x,y = sample["peakXY"]
                flag=int(hdus["DQ",sci.ver].data[y,x])
                require(flag==sample["peakFlag"]==4096, (root,x,y))
                ra,dec = wcs.all_pix2world(x,y,0)
                coords.append((control["gaiaDR3"],float(ra),float(dec)))
    require(len(coords)==len({p[0] for p in coords})==12, root)
    return sorted(coords)


def apertures(root, short, coords):
    results={oid:[] for oid,_,_ in coords}
    with fits.open(base/f"{root}_flc.fits",memmap=False) as hdus:
        hdr=hdus[0].header
        hdus.verify("exception")
        require(hdr["ROOTNAME"].lower()==root and hdr["PROPOSID"]==10775 and hdr["DETECTOR"]=="WFC", root)
        exp=float(hdr["EXPTIME"])
        require(exp==10.0 if root==short else exp>10.0, (root, exp))
        chips=[]
        for sci in (h for h in hdus if h.name=="SCI"):
            chip = sci.header["CCDCHIP"]
            wcs = WCS(sci.header,hdus).celestial
            values=sci.data
            dq=hdus["DQ",sci.ver].data
            require(values.shape==dq.shape==(2048,4096), (root,chip))
            chips.append(dict(chip=chip,wcsname=sci.header.get("WCSNAME"),
                              dq4096Pixels=int(np.sum((dq & 4096)!=0)),
                              saturationPixels=int(np.sum((dq & satmask)!=0))))
            if root==short:
                continue
            for oid,ra,dec in coords:
                x,y=map(float,wcs.all_world2pix(ra,dec,0,quiet=True))
                ny,nx=values.shape
                if not np.isfinite([x,y]).all() or not (radius<=x<nx-radius and radius<=y<ny-radius):
                    continue
                xx=np.arange(int(np.ceil(x-radius)),int(np.floor(x+radius))+1)
                yy=np.arange(int(np.ceil(y-radius)),int(np.floor(y+radius))+1)
                dist=np.hypot(xx[None,:]-x,yy[:,None]-y)
                core=dist<=radius
                window=values[np.ix_(yy,xx)]
                flags=dq[np.ix_(yy,xx)]
                obs=np.where(core & np.isfinite(window),window,-np.inf)
                iy,ix=np.unravel_index(np.argmax(obs),obs.shape)
                require(np.isfinite(obs[iy,ix]), (root,chip,oid))
                results[oid].append(dict(chip=chip,projectedXY=[round(x,5),round(y,5)],
                                         peakXY=[int(xx[ix]),int(yy[iy])],peakSeparation=round(float(dist[iy,ix]),5),
                                         saturatedPixels=int(np.sum(core & ((flags & satmask)!=0))),
                                         flagged4096Pixels=int(np.sum(core & ((flags & 4096)!=0))),
                                         peakFlag=int(flags[iy,ix])))
        require(len(chips)==2, root)
    return dict(root=root,seconds=exp,filter=[hdr["FILTER1"],hdr["FILTER2"]],chips=chips,
                controls={oid:{"matches":m,"unambiguous":len(m)==1} for oid,m in results.items()} if root!=short else {})


def main():
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    for item in manifest:
        p=base/item["name"]
        require(p.stat().st_size==item["bytes"] and digest(p)==item["sha256"], p.name)
    result={}
    for asn,short in visits.items():
        roots=members(asn)
        require(short in roots, asn)
        coords=from_short(short)
        summary=[apertures(root,short,coords) for root in roots]
        require(len({tuple(s["filter"]) for s in summary})==1, asn)
        longs=[s for s in summary if s["root"]!=short]
        available=[]
        for oid,_,_ in coords:
            obs=[s["controls"][oid] for s in longs]
            available.append(dict(gaiaDR3=oid, projectedUnambiguously=sum(o["unambiguous"] for o in obs),
                                  longCoreWithoutSaturation=sum(o["unambiguous"] and
                                      o["matches"][0]["saturatedPixels"]==0 for o in obs)))
        result[asn]=dict(short=short,exposures=summary,longExposureSupport=available)
    print(json.dumps(dict(verifiedFits=len(manifest), controlsSHA256=digest(base/"posizioni.json"),
                          associationResults=result, coreRadiusPixels=radius,
                          historicalDrizzleReproduced=False, shortPhotometryQualified=False),
                     sort_keys=True, indent=2))

if __name__=="__main__":
    main()
