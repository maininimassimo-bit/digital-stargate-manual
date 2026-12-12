"""Cross-check NGC 6888 archived DQ footprints against independent F656N exposures."""
from contextlib import ExitStack
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0,sys.argv[2])
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from scipy.ndimage import label
from scipy.stats import spearmanr

BASE=Path(__file__).parent.parent
REPLAY=BASE/"BKL046-F656N-NGC6888-replay-DrizzlePac-20261205"
TOP=BASE/"BKL046-F656N-NGC6888-topologia-DQ-20261206"
PINS={
    "archivedInputs":"40b17463ee792077fb1c140556a0ac4520f8e1b81a974b6f21cc779c51f87d22",
    "topology":"958f4f856a0894dc248d1b3a4539279fa269c0ee2e6e41030eed60a4de7145ea",
    "inventoryCode":"9024286d3d66dae06e6d46d38ee817f2d351648ab9f3ba73a8e39ffeb617d6f9",
}
TARGET="ifiv01leq"
BIT=4096
STEP=16


def checked(path,key):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=PINS[key]:
            raise ValueError(f"{path.name}: fingerprint differs")


def planes(file,expected):
    result=[]
    for version,chip in ((1,"2"),(2,"1")):
        sci=file["SCI",version]
        dq=file["DQ",version]
        assert str(sci.header["CCDCHIP"])==chip and sci.shape==dq.shape==(2051,4096)
        assert sha256(sci.header.tostring().encode("ascii")).hexdigest()==expected["chips"][chip]["scienceHeaderSha256"]
        unit=sci.header.get("BUNIT","").strip().upper()
        seconds=float(file[0].header["EXPTIME"])
        if unit!="ELECTRONS" or not seconds>0:
            raise ValueError(f"Unexpected calibrated units or duration: {unit}, {seconds}")
        wcs=WCS(sci.header,fobj=file)
        assert wcs.has_distortion and wcs.has_celestial
        result.append((chip,sci.data,dq.data,wcs,seconds))
    return result


def world_at(wcs,x,y):
    ra,dec=wcs.all_pix2world(x,y,0)
    return SkyCoord(ra,dec,unit="deg")


def project(plane,sky):
    _,sci,dq,wcs,seconds=plane
    x,y=wcs.all_world2pix(sky.ra.deg,sky.dec.deg,0,quiet=True)
    in_frame=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<sci.shape[1]-1)&(y<sci.shape[0]-1)
    idx=np.flatnonzero(in_frame)
    flux=np.full(len(sky),np.nan)
    if not len(idx):
        return flux,0
    check=world_at(wcs,x[idx],y[idx])
    converged=check.separation(sky[idx]).arcsec<=.005
    idx=idx[converged]
    sx,sy=x[idx],y[idx]
    ix,iy=np.floor(sx).astype(np.int32),np.floor(sy).astype(np.int32)
    dx,dy=sx-ix,sy-iy
    signal=np.zeros(len(idx))
    clean=np.ones(len(idx),dtype=bool)
    for ox,oy,weight in ((0,0,(1-dx)*(1-dy)),(1,0,dx*(1-dy)),(0,1,(1-dx)*dy),(1,1,dx*dy)):
        data=sci[iy+oy,ix+ox]
        valid=(dq[iy+oy,ix+ox]==0)&np.isfinite(data)
        clean&=valid
        signal+=np.where(valid,data,0)*weight
    flux[idx[clean]]=signal[clean]/seconds
    return flux,int((~converged).sum())


def measure(x,y):
    n=len(x)
    if n<20:
        return dict(n=n,summarySuppressed=True)
    corr=float(spearmanr(x,y).statistic)
    bias=x-y
    return dict(n=n,candidateMedian=float(np.median(x)),referenceMedian=float(np.median(y)),
                biasMedian=float(np.median(bias)),biasAbsoluteMedian=float(np.median(abs(bias))),
                referenceInterdecile=[float(t) for t in np.quantile(y,[.1,.9])],
                spearman=corr if np.isfinite(corr) else None)


def inspect(candidate,raw_flt,reference,topology):
    chip,sci,dq,wcs,seconds=candidate
    _,_,flt_dq,_,_=raw_flt
    left,right=(np.bitwise_and(source,BIT)!=0 for source in (flt_dq,dq))
    connected,n=label(left&right,structure=np.ones((3,3),dtype=bool))
    sizes=np.bincount(connected.ravel(),minlength=n+1)
    sizes[0]=0
    largest=int(np.argmax(sizes))
    assert sizes[largest]==topology["both"]["connected"]["8"]["largestSizes"][0]
    yy,xx=np.mgrid[8:sci.shape[0]:STEP,8:sci.shape[1]:STEP]
    y,x=yy.ravel(),xx.ravel()
    clean_other=(dq[y,x].astype(np.uint16)&(0xffff^BIT))==0
    candidate_flux=sci[y,x]/seconds
    clean_other&=np.isfinite(candidate_flux)
    group={
        "largestShared4096Component":clean_other&(connected[y,x]==largest),
        "neitherFlaggedAndOtherBitsClear":clean_other&(dq[y,x]==0)&(flt_dq[y,x]==0),
    }
    del connected,left,right
    sky=world_at(wcs,x,y)
    shared={}
    for exposure,(visit,detectors) in reference.items():
        by_chip=[project(plane,sky) for plane in detectors]
        values=np.stack([r[0] for r in by_chip])
        matches=np.isfinite(values).sum(axis=0)
        single=np.where(matches==1,np.nansum(values,axis=0),np.nan)
        shared[exposure]=(visit,single,dict(projectedClean=int(np.isfinite(single).sum()),
                            ambiguousChipChoices=int((matches>1).sum()),inverseRejected=sum(t[1] for t in by_chip)))
    visits=sorted({r[0] for r in shared.values()})
    assert len(visits)==2
    visit_data=[np.stack([v for visit,v,_ in shared.values() if visit==name]) for name in visits]
    both_visits=np.logical_and(*(np.isfinite(v).any(axis=0) for v in visit_data))
    reference_stack=np.stack([v for _,v,_ in shared.values()])
    found={}
    for key,selection in group.items():
        keep=selection&both_visits
        per_visit=np.stack([np.nanmedian(v[:,keep],axis=0) for v in visit_data])
        all_references=np.median(per_visit,axis=0)
        per_exposure={n:measure(candidate_flux[selection&np.isfinite(v)],v[selection&np.isfinite(v)])
                      for n,(_,v,_) in shared.items()}
        found[key]=dict(targetGridPoints=int(selection.sum()),
                        hasCleanReference=int((selection&np.isfinite(reference_stack).any(axis=0)).sum()),
                        twoVisits=dict(measure(candidate_flux[keep],all_references),
                            referencesComparedToEachOther=measure(per_visit[0],per_visit[1])),
                        perExposure=per_exposure)
    return dict(chip=chip,targetGridPoints=len(x),referenceDiagnostics={n:r[2] for n,r in shared.items()},
                groups=found)


def execute():
    source=REPLAY/"verifica-ingressi.py"
    checked(source,"inventoryCode")
    code=runpy.run_path(str(source))
    visits,flt,flc=code["inventory"](REPLAY)
    inp=REPLAY/"ingressi-replay-a.json"
    top=TOP/"riscontro.json"
    checked(inp,"archivedInputs")
    checked(top,"topology")
    inventory=json.loads(inp.read_bytes())["archiveInputs"]
    topology=json.loads(top.read_bytes())["rows"][TARGET]["byChip"]
    with ExitStack() as context:
        images={}
        def archive(exposure,visit,stage,identity):
            path,digest,size=identity
            expected=inventory[visit][exposure][stage]
            assert expected["bytes"]==size and expected["sha256"]==digest
            code["verify"](path,digest,size)
            file=context.enter_context(fits.open(path,memmap=True))
            assert file[0].header["ROOTNAME"].lower()==exposure and file[0].header["ASN_ID"].lower()==visit
            assert str(file[0].header["FILTER"]).strip().upper()=="F656N"
            return planes(file,expected)
        for visit,record in sorted(visits.items()):
            for exposure in sorted(record["members"]):
                images[exposure]=(visit,archive(exposure,visit,"flc",flc[exposure]))
        visit,targets=images.pop(TARGET)
        raw_flt=archive(TARGET,visit,"flt",flt[TARGET])
        results=[inspect(a,b,images,topology[a[0]]) for a,b in zip(targets,raw_flt,strict=True)]
    return dict(schema="BKL046_NGC6888_DQ4096_SKY_REFERENCE_V1",pins=PINS,targetExposure=TARGET,
                referenceExposures=list(images),detectorGridStep=STEP,gridOffset=8,fullDistortedWcs=True,
                referenceRequiresAllFourDqZero=True,visitBalancedMedian=True,
                matchedPsf=False,matchedBackground=False,truthOfIndividualFlagsEstablished=False,
                scientificClosure=False,results=results)


if __name__=="__main__":
    report=execute()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")
