"""Use the same matched sources to test PSF estimates at QC and H-alpha continuum wavelengths."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

out, archive, runtime, support=map(Path,sys.argv[1:])
qc=archive/"BKL046-30Dor-MUSE-PSF-QC-provenienza-20261204"
side=archive/"BKL046-30Dor-MUSE-PSF-continuo-appaiata-20261204"
pins={
    "continuumCode":"6812fafd36405db3a961a1e6f5a6bc441a6bccf24e7aeca66e8a0091effaa18f",
    "continuumManifest":"a0ab1c2474105059e1b89c01e6c5ab68365bfa0c2ebcf71a52494a280cc958ec",
    "qcReport":"8c781ef8b773ef9c245a344589c9027a89ab6127ddc1eddc13724c650c08c87f",
    "qcPairs":"38f3cd809541d89d7f587edc206f8a0375901b937f7e4c86e54208e2f80ef430",
    "qcManifest":"93d7521145f94730c37eba31a64a0cb88fe5ae913e236c044c4959b8aea4d651",
}

def read(path,key):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return content

runner=side/"verifica.py"
code,mark,_=read(runner,"continuumCode").decode("utf-8-sig").partition("\nfor label in (key for pair in pairs for key in pair):")
if not mark:
    raise ValueError("Pinned fit changes")
scope={"__file__":str(runner),"__name__":"muse_wavelength_fit"}
exec(compile(code,str(runner),"exec"),scope)
np, fits, WCS, estimate, local, pin, continuum=(scope[name] for name in
    ("np","fits","WCS","estimate","local","pin","continuum"))
from astropy.coordinates import SkyCoord
pairs=json.loads(read(qc/"riscontro-appaiato.json","qcPairs"))["observations"]
qc_sources=json.loads(read(qc/"riscontro.json","qcReport"))["cubes"]
manifest=json.loads(read(qc/"piano-qc"/"acquisizione.json","qcManifest"))
expanded=json.loads(read(side/"campo-esteso"/"acquisizione.json","continuumManifest"))
scope.update(series=side/"campo-esteso",muse_rows={row["label"]:row for row in expanded})
context={}
for row in manifest:
    label=row["label"]
    path=qc/"piano-qc"/row["leaf"]
    if len(pin(path,row["sha256"]))!=row["bytes"]:
        raise ValueError("Pinned FITS size differs")
    with fits.open(path,memmap=True) as hdus:
        h=hdus["DATA"].header
        step=h.get("CD3_3",h.get("CDELT3"))
        wave=h["CRVAL3"]+(np.arange(h["NAXIS3"])+1-h["CRPIX3"])*step
        qc_wave=qc_sources[label]["header"]["ESO QC EXPCOMB LAMBDA"]
        plane_idx=int(np.argmin(np.abs(wave-qc_wave)))
        if np.abs(wave[plane_idx]-qc_wave)>.02:
            raise ValueError("QC plane does not match the stored wavelength")
        adu=hdus["DATA"].data[plane_idx]
        var=hdus["STAT"].data[plane_idx]
        valid=np.isfinite(adu)&np.isfinite(var)&(var>0)
        images=continuum(label)
        images["qc"]=local(label,WCS(h,naxis=2),np.where(valid,adu,np.nan))
        context[label]=images

def usable(m):
    return m["status"]=="accepted" and m["peakOverOuterMAD"]>=8

results=[]
for pair in pairs:
    labels=pair["labels"]
    pairs_out=[]
    for row in pair["rows"]:
        rec=dict(indices=row["sourceQcIndex"],focusDistanceArcsec=row["focusDistanceArcsec"],
                 originalQcFwhmArcsec=row["geometricFwhmArcsec"],estimates={})
        for label,index in zip(labels,row["sourceQcIndex"],strict=True):
            point=qc_sources[label]["sources"][index-1]
            if point["index"]!=index or not point["valid"]:
                raise ValueError("Source index changed")
            xy=np.array([[point["x"],point["y"]]])
            axis=context[label]["qc"][1]
            fit={}
            for origin in (0,1):
                ra,dec=axis.all_pix2world(xy,origin)[0]
                sky=SkyCoord(ra,dec,unit="deg")
                fit[str(origin)]={k:estimate(image,sky) for k,image in context[label].items()}
            rec["estimates"][label]=fit
        pairs_out.append(rec)
    totals=[]
    for radius in (13,30,120):
        candidates=[r for r in pairs_out if r["focusDistanceArcsec"]<=radius]
        accepted={key:[r for r in candidates if all(usable(r["estimates"][label][origin][key])
                   for label in labels for origin in ("0","1"))] for key in ("qc","blue","red","mean")}
        cross=[r for r in accepted["mean"] if r in accepted["qc"]]
        differences=[r["estimates"][labels[1]]["0"]["mean"]["coreFwhmArcsec"]-
                     r["estimates"][labels[0]]["0"]["mean"]["coreFwhmArcsec"] for r in cross]
        totals.append(dict(radiusArcsec=radius,matched=len(candidates),
            acceptedBothOrigins={k:len(v) for k,v in accepted.items()},
            commonQcAndContinuum=len(cross),
            continuumDifferenceMedianArcsec=median(differences) if differences else None))
    results.append(dict(labels=labels,totals=totals,measurements=pairs_out))
report=dict(schema="BKL046_30DOR_MUSE_QC_TO_HALPHA_CONTINUUM_V1",pins=pins,observations=results,
            classificationThreshold=8,requiresBothCoordinateOrigins=True,linePSFQualified=False,
            commonKernelQualified=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
