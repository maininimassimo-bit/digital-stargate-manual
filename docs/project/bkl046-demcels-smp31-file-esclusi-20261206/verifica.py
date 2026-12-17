"""Verify the paired same-version DECam detectors for two recovered archive observations."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from astropy.io import fits


ROOT=Path(__file__).parent.parent
NATIVE=ROOT/"BKL046-DeMCELS-SMP31-pose-individuali-20261206"
SEARCH_SHA="9ae70b6a0b82c42ce4ff75144bffa8f37c43f35860699275e0ef1a37970636e1"
DETECTOR_SHA="3c6ce14c57b08e07cbc1b34a4c78cb66b4ac7457b1c15f9339886dc65ed85ccb"
ABI="https://astroarchive.noirlab.edu/api/retrieve"


def checked(path,digest):
    val=path.read_bytes()
    if sha256(val).hexdigest()!=digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return val


def product(row,name,version,role):
    if row["archive_filename"].rsplit("/",1)[-1]!=f"{name}_{role}_N662_{version}.fits.fz":
        return False
    if row["proc_type"]!="instcal" or row["prod_type"]!={"ooi":"image","ood":"dqmask"}[role]:
        raise ValueError("Unexpected product role")
    if row["proposal"]!="2018B-0908" or not re.fullmatch(r"[a-f0-9]{32}",row["md5sum"]):
        raise ValueError("Unexpected product identity")
    uri=urlsplit(row["url"])
    if (uri.scheme,uri.hostname,uri.path,uri.query)!=("https","astroarchive.noirlab.edu",f"/api/retrieve/{row['md5sum']}/",""):
        raise ValueError("Unexpected product URL")
    return True


def run(folder,download):
    verifier=NATIVE/"verifica-rivelatori.py"
    context={"__name__":"pinned_detector","__file__":str(verifier)}
    exec(compile(checked(verifier,DETECTOR_SHA),str(verifier),"exec"),context)
    metadata=json.loads(checked(folder/"ricerca.json",SEARCH_SHA))
    def retrieve(ent):
        name,v,rows=ent
        m,=[r for r in rows if product(r,name,v,"ood")]
        s,=[r for r in rows if product(r,name,v,"ooi")]
        md=m["md5sum"]
        mask=folder/f"{name}_ood_N662_{v}.fits.fz"
        if not download and not mask.is_file():
            raise ValueError("Replay lacks full verified mask")
        mask_sha=context["data"](mask,m["url"],md)
        detector,=context["locate"](mask)
        idx,ccd,chip,x,y=detector
        url=f"{ABI}/{s['md5sum']}/?hdus=0,{idx}"
        image=folder/f"{name}_ooi_N662_{v}-hdu{idx:02d}.fits"
        if not download and not image.is_file():
            raise ValueError("Replay lacks science CCD")
        image_sha=context["data"](image,url)
        result=context["inspect"](mask,idx,image,ccd,x,y)
        with fits.open(mask,memmap=False) as d, fits.open(image,memmap=False) as a:
            h1,h2=d[0].header,a[0].header
            assert h1["EXPTIME"]==h2["EXPTIME"] and h1["FILTER"]==h2["FILTER"]
            assert "N662" in h2["FILTER"]
            assert h1.get("PLVER")==h2.get("PLVER")
            exposure=float(h2["EXPTIME"])
        return dict(observation=name,version=v,exposureSeconds=exposure,actualHduIndex=idx,
                    fullMask=dict(name=mask.name,archiveMd5=md,sha256=mask_sha,url=m["url"]),
                    scienceSubset=dict(name=image.name,parentArchiveMd5=s["md5sum"],sha256=image_sha,url=url),
                    measurements=result)
    work=[(r["observation"],v,r["availableProducts"]) for r in metadata["results"] for v in ("req","vx")]
    with ThreadPoolExecutor(max_workers=4 if download else 2) as pool:
        observed=list(pool.map(retrieve,work))
    assert len(observed)==4
    return dict(schema="BKL046_SMP31_DECAM_RECOVERED_EXCLUDED_EXPOSURES_V1",metadataSha256=SEARCH_SHA,
                detectorCodeSha256=DETECTOR_SHA,sameVersionPairsOnly=True,exactMosaicMembershipVerified=False,
                scientificClosure=False,observations=observed)


if __name__=="__main__":
    folder,out=map(Path,sys.argv[1:3])
    data=run(folder,sys.argv[3]=="acquire")
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")

