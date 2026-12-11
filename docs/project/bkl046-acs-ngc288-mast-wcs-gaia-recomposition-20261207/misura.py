"""Use verified MAST WCS on unchanged CALACS science samples, retaining local DQ."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/"BKL046-NGC288-Ricomposizione-Ancore-Gaia-20261207"
METHOD="03a126db538d1725e14c49da3d1760f1a492ee823f245f6d70d5b854588a47db"
FAILED="75c4a68e2a4520204303a4de18b351e2c01662af0ca75bba220d943e891a550a"
ROOTS=("j9l9abyoq","j9l9ada9q")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def verify(path,sha):
    value=path.read_bytes()
    need(sha256(value).hexdigest()==sha,f"Input changed: {path.name}")
    return value


def prep_short(transfer,short,plan,positions,photometry,source_ids,pam,fitting,cfg,gaia,method,fits,WCS,Time,np):
    loc={(r["gaiaDR3"],r["root"]):r for r in positions["samples"]}
    summary={r["gaiaDR3"]:r for r in photometry["comparisons"] if r["gaiaDR3"] in source_ids}
    products={}
    fit_rows=[]
    for index,root in enumerate(ROOTS):
        relative=f"inputs/{root}.fits"
        mast_relative=f"inputs/{root}-mast.fits"
        path=short/relative
        mast_path=short/mast_relative
        transfer["file_pin"](path,plan["files"][relative])
        transfer["file_pin"](mast_path,plan["files"][mast_relative])
        with fits.open(path,memmap=False) as ff, fits.open(mast_path,memmap=False) as archive:
            need(ff[0].header["EXPSTART"]==archive[0].header["EXPSTART"],"Archive exposure time differs")
            epoch=float(Time(ff[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            ra,dec,labels,g,quality=fitting["gaia_sky"](gaia,epoch,cfg)
            mag=np.where(np.isin(labels.astype(str),source_ids),np.inf,g)
            chips={}
            for chip in (1,2):
                info=dict(root=root,chip=chip,exptime=10)
                sci,dq,err=transfer["load"](ff,info)
                previous,_,archive_err=transfer["load"](archive,info)
                old_wcs=WCS(sci.header,ff).celestial
                wcs=WCS(previous.header,archive).celestial
                name=previous.header["WCSNAME"]
                need("GAIA" in name and previous.header["D2IMDIS1"]=="LOOKUP"
                     and previous.header["CPDIS1"]=="LOOKUP","Unexpected archive WCS")
                array_size=int(np.prod(sci.shape))
                historical=photometry["arrayReadback"][root][str(chip)]
                need(all(historical[type_]["equal"]==array_size and historical[type_]["nonFiniteMismatch"]==0
                         and historical[type_]["maxAbsFinite"]==0 for type_ in ("SCI","ERR")),
                     "Archived detector-array equality is unverified")
                xy_old=np.column_stack(old_wcs.all_world2pix(ra,dec,0,quiet=True))
                xy=np.column_stack(wcs.all_world2pix(ra,dec,0,quiet=True))
                finite=np.isfinite(xy).all(axis=1)&np.isfinite(xy_old).all(axis=1)
                on=finite&(xy[:,0]>=0)&(xy[:,0]<sci.shape[1])&(xy[:,1]>=0)&(xy[:,1]<sci.shape[0])
                need(int(on.sum())>0,"No projected Gaia objects")
                default_delta=np.linalg.norm(xy[on]-xy_old[on],axis=1)
                coeff,fit=fitting["fit_anchors"](xy,sci,err,dq,mag,quality,cfg)
                samples=[]
                for source in source_ids:
                    ref=loc[source,root]
                    if ref["chip"]!=chip:
                        continue
                    cx,cy=ref["flcXY"]
                    sl=np.s_[cy-30:cy+31,cx-30:cx+31]
                    need(np.array_equal(sci.section[sl],previous.section[sl],equal_nan=True)
                         and np.array_equal(err.section[sl],archive_err.section[sl],equal_nan=True),
                         "Target-stamp SCI or ERR pixel content differs")
                    sample_id=np.flatnonzero(labels.astype(str)==source)
                    need(len(sample_id)==1,"Target Gaia ID is not unique")
                    i=sample_id[0]
                    exact=np.array(ref["flcXY"])
                    if coeff is not None:
                        p=xy[i]+fitting["design"](xy[i:i+1])@coeff
                        corrected=float(np.linalg.norm(p-exact))
                    else:
                        corrected=None
                    samples.append(dict(source=source,archivePixelOffsetToSavedPeak=float(np.linalg.norm(xy[i]-exact)),
                                        localPixelOffsetToSavedPeak=float(np.linalg.norm(xy_old[i]-exact)),
                                        correctedOffsetToSavedPeak=corrected))
                fit_rows.append(dict(root=root,chip=chip,mastSha256=plan["files"][mast_relative],
                                     localSha256=plan["files"][relative],archiveWcsName=name,
                                     rawProjectionDifferenceP10P50P90Px=np.percentile(default_delta,[10,50,90]).tolist(),
                                     fit=fit,excludedTargetChecks=samples))
                if coeff is not None and fit["status"]=="PASS":
                    chips[chip]=wcs,coeff
            for source,row in summary.items():
                reference=loc[source,root]
                chip=reference["chip"]
                if chip not in chips:
                    continue
                center=np.asarray(reference["flcXY"])+np.asarray(row["localPeakOffsets"][index])
                stamp=method["stamp"](ff,center,dict(root=root,chip=chip,exptime=10),
                                      transfer["load"],pam[chip],np)
                wcs,coeff=chips[chip]
                products[source,index]=dict(stamp=stamp,center=center,wcs=wcs,coeff=coeff)
    return products,fit_rows


def main(output,fits,Time,WCS,np):
    verify(PARENT/"misura.py",METHOD)
    failed=json.loads(verify(PARENT/"riscontro.json",FAILED))
    need(failed["parentCaseStatuses"]["INDEPENDENT_SHORT_ANCHORS_UNAVAILABLE"]==41,
         "Parent failed scope differs")
    api=runpy.run_path(str(PARENT/"misura.py"))
    api["main"].__globals__["prep_short"]=prep_short
    with tempfile.TemporaryDirectory(dir=HERE,prefix="stage-") as directory:
        temporary=Path(directory)/"riscontro.json"
        api["main"](temporary,False,fits,Time,WCS,np)
        result=json.loads(temporary.read_bytes())
    result.update(schema="BKL046_ACS_NGC288_MAST_WCS_INDEPENDENT_ANCHORS_V1",
                  earlierLocalWcsFailureSha256=FAILED,priorAnalysisSha256=METHOD,
                  shortWcsSource="MAST_same_exposure_detector_geometry",
                  shortScienceAndDqSource="local_CALACS_products",
                  usesPriorWcsThresholds=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),fits,Time,WCS,np)
