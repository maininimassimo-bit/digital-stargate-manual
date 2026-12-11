"""Measure and test VPHAS+ inter-band kernels on disjoint halves of M8 CCDs."""
import ast
from collections import Counter
from contextlib import ExitStack
import csv
from hashlib import file_digest, sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys

ROOT = Path("O:/")
PINS = {
    "BKL046-M20-VPHAS-PSF-20261207/misura.py": "bd0ecae401c716dda80485e9d93e2cd74f75c41da6f7e66cd2a24ea167819e3b",
    "BKL046-M20-VPHAS-PSF-20261207/protocollo.json": "da4c6e5effb73e7393a318a5249e4579c0694097a2c8801f795d366cdb2383dd",
    "BKL046-M8-Pesi-Pixel-20261207/ingressi.json": "33fe0c6306ddfc94faf564d6f8db33697b8a75ea3a8580b5f9d9bc6194073389",
    "BKL046-M8-Pesi-Pixel-20261207/riscontro.json": "326deb0ab29425637768d66d67ff8b7a81f3c6165c8b06784122f2e2fce8f161",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv": "c64fd3d3552d63fc43790b55756e857a6318aea737f44211fb59c84ff5d1bd93",
}
sys.path.insert(0,str(ROOT / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy import units
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales

BANDS = {"ha":"NB_659", "r":"r_SDSS", "i":"i_SDSS"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw = (ROOT / name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def load_estimator(protocol):
    name = "BKL046-M20-VPHAS-PSF-20261207/misura.py"
    tree = ast.parse(pinned(name))
    pick = {"shift","moments","gaussian","growth","extraction"}
    functions = [node for node in ast.walk(tree) if isinstance(node,ast.FunctionDef) and node.name in pick]
    need({f.name for f in functions}==pick and len(functions)==5,"PSF_ROUTINES")
    half = protocol["trimmedStampHalfWidth"]
    p = np.arange(-half,half+1,dtype=float)
    px,py = np.meshgrid(p,p)
    rad = np.hypot(px,py)
    a0,a1 = protocol["backgroundAnnulusNativePixels"]
    context = dict(np=np,need=need,protocol=protocol,half=half,px=px,py=py,rad=rad,
                   ann=(rad>=a0)&(rad<=a1),
                   radial_moment=rad<=protocol["momentRadiusNativePixels"],
                   center_mask=rad<=protocol["centroidRadiusNativePixels"],
                   aperture_norm=rad<=protocol["normalizationRadiusNativePixels"],
                   aperture_masks=[rad<=r for r in protocol["aperturesNativePixels"]])
    exec(compile(ast.Module(body=functions,type_ignores=[]),name,"exec"),context)
    return context


def catalogue():
    name = "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv"
    rows = list(csv.DictReader(StringIO(pinned(name).decode("ascii"))))
    sky = SkyCoord([float(r["ra"]) for r in rows],[float(r["dec"]) for r in rows],unit="deg")
    center = SkyCoord(270.9041666667,-24.3866666667,unit="deg")
    selected = []
    for i,(r,q) in enumerate(zip(rows,sky,strict=True)):
        if not (11.5<=float(r["phot_g_mean_mag"])<17.25 and r["pmra"] and r["pmdec"]):
            continue
        if q.separation(center).deg>=.30 or np.count_nonzero(q.separation(sky).arcsec<10)!=1:
            continue
        need(float(r["ref_epoch"])==2016.,"GAIA_EPOCH")
        selected.append(i)
    order = sorted(selected,key=lambda k:(sky[k].dec.deg,int(rows[k]["source_id"])))
    return ([rows[i] for i in order],sky[order])


def fold_measure(samples, protocol, estimator):
    folds=[]
    south=np.arange(len(samples))<len(samples)//2
    for fold,training in (("trainSouth",south),("trainNorth",~south)):
        fit=[star for star,row in zip(samples,training,strict=True) if row]
        hold=[star for star,row in zip(samples,training,strict=True) if not row]
        widths={b:float(np.median([s[b][1] for s in fit])) for b in BANDS}
        target=max(widths.values())
        kernels={b:float(np.sqrt(max(0.,target**2-width**2))) for b,width in widths.items()}
        before,after,raw_width,matched_width=[],[],[],[]
        for star in hold:
            orig=[star[b][0] for b in BANDS]
            blurred=[estimator["gaussian"](star[b][0],kernels[b]) for b in BANDS]
            before.append(np.ptp([estimator["growth"](q) for q in orig],axis=0))
            after.append(np.ptp([estimator["growth"](q) for q in blurred],axis=0))
            raw_width.append([star[b][1] for b in BANDS])
            matched_width.append([estimator["moments"](q)[0] for q in blurred])
        folds.append(dict(fold=fold,trainStars=len(fit),testStars=len(hold),targetSigmaPixels=target,
                          byBandTrainingSigmaPixels=widths,byBandKernelSigmaPixels=kernels,
                          byBandHeldNativeSigmaPixels=dict(zip(BANDS,np.median(raw_width,axis=0).tolist(),strict=True)),
                          byBandHeldMatchedSigmaPixels=dict(zip(BANDS,np.median(matched_width,axis=0).tolist(),strict=True)),
                          medianNativeGrowthSpread=np.median(before,axis=0).tolist(),
                          medianMatchedGrowthSpread=np.median(after,axis=0).tolist(),
                          p90NativeGrowthSpread=np.percentile(before,90,axis=0).tolist(),
                          p90MatchedGrowthSpread=np.percentile(after,90,axis=0).tolist()))
    return folds


def main(raw_dir, output):
    protocol=json.loads(pinned("BKL046-M20-VPHAS-PSF-20261207/protocollo.json"))
    manifest=json.loads(pinned("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    prev=json.loads(pinned("BKL046-M8-Pesi-Pixel-20261207/riscontro.json"))
    ccds=sorted(set.intersection(*(set(prev["result"]["detectors"][band]) for band in BANDS.values())))
    need(len(ccds)==6,"CCD_ROSTER")
    for name,pin in manifest.items():
        path=raw_dir/name
        with path.open("rb") as stream:
            need(path.stat().st_size==pin["bytes"] and file_digest(stream,"sha256").hexdigest()==pin["sha256"],
                 "VPHAS_BYTES:"+name)
    rows,reference=catalogue()
    estimator=load_estimator(protocol)
    pmra=np.array([float(r["pmra"]) for r in rows])
    pmdec=np.array([float(r["pmdec"]) for r in rows])
    by_ccd={}
    with ExitStack() as stack:
        sci={b:stack.enter_context(fits.open(raw_dir/f"{b}-sci.fz")) for b in BANDS}
        conf={b:stack.enter_context(fits.open(raw_dir/f"{b}-conf.fz")) for b in BANDS}
        sky={}
        for b,band in BANDS.items():
            need(sci[b][0].header["FILTER"]==band,"FILTER")
            date=Time(sci[b][0].header["DATE-OBS"])
            dt=(date.jd-2457388.5)/365.25
            sky[b]=reference.spherical_offsets_by(pmra*dt/3600000*units.deg,pmdec*dt/3600000*units.deg)
        for ccd in ccds:
            loc,scales={},{}
            available=np.ones(len(rows),dtype=bool)
            ext={b:sci[b][ccd] for b in BANDS}
            weight={b:conf[b][ccd] for b in BANDS}
            for b in BANDS:
                wcs=WCS(ext[b].header).celestial
                x,y=wcs.world_to_pixel(sky[b])
                loc[b]=np.column_stack((x,y))
                scales[b]=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
                height,width=ext[b].shape
                need(weight[b].shape==(height,width),"CONFIDENCE_SHAPE")
                h=protocol["trimmedStampHalfWidth"]
                available &= (x>=h+1)&(y>=h+1)&(x<width-h-1)&(y<height-h-1)
            candidates=np.flatnonzero(available)
            maximum=protocol["maximumCandidatesPerCcd"]
            if len(candidates)>maximum:
                candidates=candidates[np.rint(np.linspace(0,len(candidates)-1,maximum)).astype(int)]
            report=dict(magnitudeMatchedCandidates=int(len(available.nonzero()[0])),
                        examined=int(len(candidates)), nativeArcsecPerPixel=scales)
            by_ccd[ccd]=report
            if len(candidates)<2*protocol["minimumStarsPerHalf"]:
                report["status"]="INSUFFICIENT_CANDIDATES"
                continue
            images={b:ext[b].data for b in BANDS}
            weights={b:weight[b].data for b in BANDS}
            accepted,ids,rejections=[],[],Counter()
            for k in candidates:
                matched={}
                for b in BANDS:
                    saturation=ext[b].header.get("SATURATE",ext[b].header.get("SATLEVEL",50000.0))
                    measurement,reason=estimator["extraction"](images[b],weights[b],loc[b][k],saturation)
                    if reason:
                        rejections[b+"/"+reason]+=1
                    else:
                        matched[b]=measurement
                if len(matched)==len(BANDS):
                    accepted.append(matched)
                    ids.append(rows[k]["source_id"])
            del images,weights
            for b in BANDS:
                del ext[b].data
                del weight[b].data
            report.update(acceptedMatchedStars=len(accepted), acceptedGaiaSourceIds=ids,
                          rejectionsByBand=dict(rejections))
            if len(accepted)//2<protocol["minimumStarsPerHalf"]:
                report["status"]="INSUFFICIENT_HELD_STARS"
                continue
            report.update(status="MEASURED",folds=fold_measure(accepted,protocol,estimator))
    folds=[fold for row in by_ccd.values() for fold in row.get("folds",[])]
    result=dict(schema="BKL046_M8_VPHAS_HELD_STELLAR_PSF_V1", pins=PINS, ccds=by_ccd,
                catalogueCandidates=len(rows), minimumStarsEachHalf=protocol["minimumStarsPerHalf"],
                heldFolds=len(folds), aperturesNativePixels=protocol["aperturesNativePixels"],
                numberOfImprovedFoldsByAperture=[
                    sum(f["medianMatchedGrowthSpread"][i]<f["medianNativeGrowthSpread"][i] for f in folds)
                    for i in range(len(protocol["aperturesNativePixels"]))],
                absoluteFourArcsecResponseQualified=False, diffuseTransferQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
