"""Reproduce the A8 aperture photometry on both CALACS products."""

from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys


ROOT=Path(__file__).resolve().parent
PLAN="b3226ab92d8646358eac604339aa44f181d56b40800e1688dc7d0e299d2338a4"
FIXED_PLAN="4dc04f05d737cb57388069c7f9df9aee3e0cb3504fa594b79d99f6a4ed9ee1f4"
PROGRAM="82004e0f8427cda9fdf2a7f0a348981424ffe62f3b2acedc5b4b910396c673f9"
FLT_REPORT="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
REGISTRATION="85267f3b793ac67c35330e8ff115cd30f94c4e4edd83692c985179ccd5560306"
GAIA="cebd80195ae550837c39a1b10be405863666a8d9413410ae0f63a1affb1f53ac"
HEADER_KEYS=("ROOTNAME","EXPTIME","FILTER1","FILTER2","CCDGAIN","CCDAMP","DATE-OBS","PCTECORR",
             "PCTETAB","CAL_VER","BIASFILE","DARKFILE","PFLTFILE")


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def verify(path,pin):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=pin:
            raise ValueError(f"{path.name} bytes differ")


def fixed_center(np,api,image,ext,point,pam,flt,gaia,h0,h1):
    a,d,e,p=[api["stamp"](plane,point) for plane in
             (*[image[key,ext].data for key in ("SCI","DQ","ERR")],pam)]
    if a is None:
        return {"status":"edge"}
    sky=api["sky"](a,d)
    if sky is None:
        return {"status":"background-refused"}
    rows={}
    for radius,short in flt["apertures"].items():
        if short["status"]!="measured":
            continue
        mask=api["rsq"]<=int(radius)**2
        if np.any(d[mask]) or not np.isfinite(a[mask]).all():
            rows[radius]={"status":"invalid-aperture"}
            continue
        flux=float(np.sum((a[mask].astype(float)-sky)*p[mask]))
        if flux<=0:
            rows[radius]={"status":"nonpositive-flux"}
            continue
        try:
            sigma,_,_=api["conditional_sigma"](a,d,e,p,mask)
            competing=[star for star in api["local_neighbours"](a,d,e,mask,sky) if star["relativeCoreFlux"]>=.05]
        except ValueError as error:
            rows[radius]={"status":"uncertainty-or-core-refused","reason":str(error)}
            continue
        ratio=flux/short["electrons"]
        row={"status":"contaminated" if competing else "measured","electrons":flux,
             "conditionalSigmaElectrons":sigma,"competingPeaks":competing}
        if not competing:
            row["flcToFlt"]=ratio
            if radius in gaia.get("apertures",{}):
                row["flcToGaiaRatio"]=gaia["apertures"][radius]["hstToGaiaRatio"]*ratio*h1["PHOTFLAM"]/h0["PHOTFLAM"]
        rows[radius]=row
    return {"status":"apertures-evaluated","peakXY":point,"apertures":rows}


if __name__=="__main__":
    archive,flt,flc,runtime,output=map(Path,sys.argv[1:])
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    checked(ROOT/"PROTOCOLLO-CENTRO-FISSO.md",FIXED_PLAN)
    photo=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210"
    checked(photo/"misura.py",PROGRAM)
    measure=runpy.run_path(str(photo/"misura.py"))["measure"]
    baseline={row["ordinal"]:row for row in json.loads(checked(photo/"riscontro-0.json",FLT_REPORT))["rows"]}
    reg=ROOT.parent/"BKL046-GO9433-A8-Registrazione-20261210/riscontro-0.json"
    regions=json.loads(checked(reg,REGISTRATION))["rows"]
    gaia=ROOT.parent/"BKL046-GO9433-A8-Gaia-F606W-20261210/riscontro-0.json"
    catalogue={ordinal:row for row in json.loads(checked(gaia,GAIA))["rows"] for ordinal in row["ordinals"]}
    pins=json.loads((ROOT/"impronte.json").read_bytes())
    verify(flt,pins[flt.name])
    verify(flc,pins[flc.name])
    source=archive/"bkl046-ngc104-go9433-aperture-v762/flux-aperture.py"
    code=checked(source,"823b4d65f2495b30b55ada5a48bc2f5e86de023abc869ac6be0f6a5d9e5e5783").decode()
    code=code.split("\none,reg1=visit(",1)[0]
    sys.argv=[str(source),str(archive/"bkl046-ngc104-go9433-fits-v756"),
              str(archive/"bkl046-ngc104-go9433-short-matches-v757/short-matches.json"),
              str(output),str(runtime),str(archive/"bkl046-ngc104-go9433-pam-v759")]
    api={"__name__":"pinned_aperture","__file__":str(source)}
    exec(compile(code,str(source),"exec"),api)
    np,fits,WCS=(api[name] for name in ("np","fits","WCS"))
    measure.__globals__["np"]=np
    with fits.open(flt,memmap=False) as first,fits.open(flc,memmap=False) as second:
        headers=[{key:image[0].header.get(key) for key in HEADER_KEYS} for image in (first,second)]
        for header in headers:
            if tuple(header[key] for key in HEADER_KEYS[:4])!=("j6mfa8v8q",1.0,"F606W","CLEAR2L"):
                raise ValueError("Unexpected FLC/FLT provenance")
        if headers[0]["PCTECORR"]=="COMPLETE" or headers[1]["PCTECORR"]!="COMPLETE":
            raise ValueError("Unexpected CTE switch")
        rows=[]
        for reg in regions:
            ordinal,chip,ext=(reg[key] for key in ("ordinal","ccdChip","a8Extension"))
            h0,h1=(image["SCI",ext].header for image in (first,second))
            if any(h["CCDCHIP"]!=chip or h["BUNIT"].strip().upper()!="ELECTRONS" for h in (h0,h1)):
                raise ValueError("FLC detector mapping changed")
            point=baseline[ordinal]["peakXY"]
            primary_wcs=WCS(h0,first)
            corrected_wcs=WCS(h1,second)
            sky=primary_wcs.all_pix2world([point],0)
            dx=float(np.linalg.norm(corrected_wcs.all_world2pix(sky,0,quiet=True)[0]-point))
            if not np.isfinite(dx) or dx>1:
                raise ValueError("Unqualified change in WCS")
            photos=[measure(reg,tuple(image[key,ext].data for key in ("SCI","DQ","ERR")),api["pams"][chip],api)
                    for image in (first,second)]
            if photos[0]!=baseline[ordinal]:
                raise ValueError("FLT aperture did not reproduce")
            corrected=photos[1]
            row={"ordinal":ordinal,"wcsDisplacementPixels":dx,"flt":photos[0],"flc":corrected,
                 "photflamFlt":h0["PHOTFLAM"],"photflamFlc":h1["PHOTFLAM"],"comparisons":{}}
            if corrected.get("peakXY")==point:
                for radius,short in photos[0]["apertures"].items():
                    long=corrected["apertures"][radius]
                    if short["status"]==long["status"]=="measured":
                        ratio=long["electrons"]/short["electrons"]
                        change={"flcToFlt":ratio}
                        gaia_row=catalogue[ordinal]
                        if radius in gaia_row.get("apertures",{}):
                            baseline_ratio=gaia_row["apertures"][radius]["hstToGaiaRatio"]
                            change["flcToGaiaRatio"]=baseline_ratio*ratio*h1["PHOTFLAM"]/h0["PHOTFLAM"]
                        row["comparisons"][radius]=change
            elif "peakXY" in corrected and np.linalg.norm(np.array(corrected["peakXY"])-point)<=1:
                row["fixedFltCenter"]=fixed_center(np,api,second,ext,point,api["pams"][chip],
                                                   photos[0],catalogue[ordinal],h0,h1)
            rows.append(row)
    differences={key:[headers[0][key],headers[1][key]] for key in HEADER_KEYS if headers[0][key]!=headers[1][key]}
    report={"schema":"BKL046_GO9433_A8_FLT_FLC_COMPARISON_V1","protocolSha256":PLAN,"fits":pins,
            "fixedCenterProtocolSha256":FIXED_PLAN,"headerDifferences":differences,"rows":rows,
            "longExposureLinearityValidated":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    print(differences)
    for row in rows:
        print(row["ordinal"],row["wcsDisplacementPixels"],row["comparisons"])
