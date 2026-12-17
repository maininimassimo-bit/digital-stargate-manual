"""Re-identify ACS DQ 4096 on two comparable-time UVIS FLC pairs."""
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import os
from shutil import copyfileobj, copyfile
import sys

from astropy.io import fits
from drizzlepac import astrodrizzle
from stwcs.wcsutil import HSTWCS
import numpy as np


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def measure(path, originals):
    with fits.open(path,memmap=False) as h:
        metrics={}
        for ext in (1,2):
            dq=np.asarray(h["DQ",ext].data,dtype=np.uint16)
            old=originals[ext]
            before=(old&4096)!=0
            after=(dq&4096)!=0
            changed=int(np.count_nonzero((old^dq)&0xEFFF))
            if changed:
                raise ValueError(f"DQ bits other than 4096 changed: {path.name}/{ext}/{changed}")
            metrics[ext]=dict(original=int(before.sum()),new=int(after.sum()),
                              retained=int(np.count_nonzero(before&after)),
                              cleared=int(np.count_nonzero(before&~after)),
                              added=int(np.count_nonzero(~before&after)),
                              otherBitsChanged=changed,chip=int(h["SCI",ext].header["CCDCHIP"]))
    return metrics


def main():
    seed, work, output = (Path(p).resolve(strict=True) for p in sys.argv[1:4])
    group=sys.argv[4]
    assert group == "injected"
    bits=256
    data=json.loads((seed/"inputs.json").read_bytes())
    roots={k:v for k,v in data["frames"].items() if v["durationClass"]=="long"}
    assert sys.platform=="linux" and sys.version_info[:3]==(3,12,13)
    assert version("drizzlepac")=="3.11.0" and len(roots)==2
    originals={}
    for root, entry in roots.items():
        name=entry["file"]
        assert name==root+"_flc.fits"
        path=seed/name
        assert digest(path)==entry["sha256"]
        with path.open("rb") as src,(work/name).open("xb") as dst:
            copyfileobj(src,dst,1024**2)
        with fits.open(work/name,memmap=False) as h:
            hdr=h[0].header
            assert hdr["EXPTIME"]==entry["seconds"] and hdr["PROPOSID"]==11665 and hdr["ROOTNAME"].lower()==root
            assert hdr["FILTER"]=="F814W" and hdr["DETECTOR"]=="UVIS"
            originals[name]={ext:np.array(h["DQ",ext].data,dtype=np.uint16) for ext in (1,2)}
            assert all("GAIAeDR3" in h["SCI",ext].header["WCSNAME"] for ext in (1,2))
    plan = json.loads((seed / "iniezioni.json").read_bytes())
    assert 32 <= len(plan) <= 128 and len({row["id"] for row in plan}) == len(plan)
    applied = []
    for name in originals:
        root = name.split("_")[0]
        with fits.open(work / name, mode="update", memmap=False) as image:
            for row in plan:
                if root == row["frame"]:
                    ext, (x, y) = row["extension"], row["xy"]
                    assert float(image["ERR", ext].data[y,x]) == row["sigma"]
                elif root == row["peer"] and row["label"] == "persistent":
                    ext, (x, y) = row["peerExtension"], row["peerXY"]
                else:
                    continue
                scene = image["SCI", ext].data
                patch = []
                for dx, dy, factor in row["samples"]:
                    before = float(scene[y+dy, x+dx])
                    delta = row["amplitude"] * row["sigma"] * factor
                    if root == row["peer"]:
                        delta *= row["peerScale"]
                    scene[y+dy, x+dx] += delta
                    after = float(scene[y+dy, x+dx])
                    assert np.isfinite(after) and np.isclose(after-before,delta,rtol=1e-4,atol=0.01)
                    patch.append([int(dx), int(dy), before, after])
                applied.append(dict(id=row["id"], root=root, ext=ext, xy=[x,y], patch=patch))
            for ext in (1,2):
                assert np.array_equal(image["DQ",ext].data,originals[name][ext])
    assert len(applied) == len(plan) + sum(row["label"]=="persistent" for row in plan)
    (output / "applied.json").write_text(json.dumps(applied,sort_keys=True,allow_nan=False)+"\n",encoding="utf8")
    def active_wcs(path):
        result={}
        for ext in (1,2):
            w=HSTWCS(str(path),ext=("SCI",ext))
            assert "GAIAeDR3" in w.wcs.name and w.has_distortion
            result[str(ext)]=dict(name=w.wcs.name,crval=w.wcs.crval.tolist(),cd=w.wcs.cd.tolist())
        return result
    active={name:active_wcs(work/name) for name in originals}
    os.chdir(work)
    seen=sorted(originals)
    settings=dict(mdriztab=False, resetbits=4096, crbit=4096, updatewcs=False, preserve=False,
                  clean=False, in_memory=False, num_cores=2, proc_unit="native", stepsize=10, driz_sep_bits=bits,
                  combine_type="minmed", combine_nhigh=0, combine_nlow=0, driz_cr=True,
                  driz_cr_snr="3.5 3.0", driz_cr_scale="1.5 1.2", driz_cr_grow=1,
                  driz_cr_ctegrow=0, driz_cr_corr=False, driz_combine=False)
    astrodrizzle.AstroDrizzle(input=seen,output=f"uvis-{group}",runfile=f"uvis-{group}",**settings)
    assert active=={name:active_wcs(work/name) for name in originals}
    results={name:measure(work/name,originals[name]) for name in seen}
    masks=sorted(work.glob("*_crmask.fits"))
    assert len(masks)==4
    report=dict(group=group,linuxGuestActiveWcs=active,settings=settings,inputFiles=data,maskSha256={p.name:digest(p) for p in masks},
                dq=results, runtime=dict(python=list(sys.version_info[:3]),drizzlepac=version("drizzlepac")),
                photometryMeasured=False, scientificClosures=0)
    for mask in masks:
        copyfile(mask,output/f"{group}-{mask.name}")
    (output/f"replay-{group}.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
