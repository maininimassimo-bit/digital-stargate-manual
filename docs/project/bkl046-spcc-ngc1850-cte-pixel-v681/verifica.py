"""Run Y-CTE scenarios on the three measured 2010 subarrays without rewriting FITS."""
from collections import defaultdict
import ctypes
import hashlib
import json
from pathlib import Path
import sys
import types
import warnings

FOLDERS = {
    "base": "BKL046-SPCC-WFC3-conteggi-v667",
    "phot": "BKL046-SPCC-NGC1850-fotometria-v669",
    "cal": "BKL046-SPCC-NGC1850-CTE-v670",
    "raw": "BKL046-SPCC-NGC1850-ibrido-cte-v674",
    "core": "BKL046-SPCC-NGC1850-nucleo-cte-v678",
    "control": "BKL046-SPCC-NGC1850-controllo-cte-v679",
    "bounds": "BKL046-SPCC-NGC1850-limiti-colonna-v680",
}
PINS = {
    "base": {
        "verifica.py": "73037c69449ef84f5084d7b26b4d4f0dbac70f0f37381b8164f3f248ba2864bb",
        "protocollo.json": "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4",
        "acquisizione-fits.json": "df0fa293abbd1f63c9d1f3c1b3854f02ec129620350e900764a107be8c9702c9",
        "riscontro.json": "2f1d3530cdb745aaea3554b26b4235b2543c02ee6dec77c98626d9fe7c880bcd",
    },
    "phot": {"riscontro.json": "3fefffb50057c97444ceb8398f2193653dbfc57f1414feacc437226b973b2d41"},
    "cal": {"protocollo.json":"8b40d8bbd63711aac90f41933e00522e698f0c04469676d6267e973341e40a78"},
    "raw": {"ingressi.json":"11147a1c0857531601531e843d3606b5037024b25123856ec9ac8929f7369295"},
    "core": {"verifica.py":"3b5cc6cedf7fce021d532a63c64df0bd892df3f2e4c9c697d1000855e6eea597"},
    "control": {"verifica.py":"bc49f1ffdbfe9f0cffb9ed8742d21925262997fbe594ca1b1a4f622dd96adb87",
                "zcv2057ni_bic.fits":"15e18961fb9de29467c74592da5317230df0828c0ea22c5daad3adfa1f58a566"},
    "bounds": {"ingressi.json":"c06074f5807efc3931685f9b9f90d2738542b33435a569d6c9b68da06a9215a0",
               "riscontro.json":"f08ccdcf7d5b69b00384836446788037662cc7c54b449e27bf27e66057caad21"},
}
BIAS_ROOTS = ("ib91jak3q","ib91j8d2q")
PAD_ROWS = slice(1027,2051)
RAW_X_OFFSET = 1044
PHYSICAL_X_OFFSET = 1019
SCALE_READNOISE = (3.08,3.25,7.0141349)


def check(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def load_module(path, **bindings):
    mod=types.ModuleType(path.stem)
    mod.__dict__.update(bindings)
    exec(compile(path.read_bytes(),str(path),"exec"),mod.__dict__)
    return mod


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def coordinates(header, hdus, stars):
    dt=Time(hdus[0].header["EXPSTART"],format="mjd",scale="utc").jyear-2016
    world=[[ra+pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))),dec+pmdec*dt/3_600_000]
           for _,ra,dec,pmra,pmdec,*_ in stars]
    return WCS(header,fobj=hdus).all_world2pix(world,0,tolerance=1e-6,quiet=True)


def aperture_fields(positions, selected, sci, dq, plan):
    index={x:i for i,x in enumerate(selected)}
    result={}
    n=plan["annulusPixels"][-1]
    sr=plan["annulusPixels"][0]
    for sid,(x,y) in positions.items():
        xr=np.arange(round(x)-n,round(x)+n+1)
        yr=np.arange(round(y)-n,round(y)+n+1)
        distances=(xr[None,:]-x)**2+(yr[:,None]-y)**2
        sky=(distances>=sr**2)&(distances<=n**2)
        xy=np.ix_(yr,[index[x0] for x0 in xr])
        core={r:distances<=r**2 for r in (plan["aperturePixels"],plan["largerAperturePixels"])}
        if not (dq[xy][sky|core[plan["largerAperturePixels"]]]==0).all():
            raise ValueError("Selected aperture no longer matches the original mask")
        result[sid]=(xy,sky,core)
    return result


def signals(full, spec):
    xy,sky,core=spec
    block=full[xy]
    return {r:float(np.sum(block[m]-np.median(block[sky]),dtype=np.float64)) for r,m in core.items()}


def measurement(paths, model, prior, ctl, record, stars, plan, args):
    raw_inputs, flt_pins, cal_inputs, selectors, offsets, bias_arrays, biac, dark, dkc = args
    rawname=record["root"]+"-raw.fits"
    fltname=record["root"]+"_flt.fits"
    with fits.open(check(paths["raw"]/rawname,raw_inputs[rawname]),memmap=False) as raw, fits.open(
            check(paths["base"]/fltname,flt_pins[fltname]),memmap=False) as flt:
        h1,h2=raw[0].header,flt[0].header
        assert h1["ROOTNAME"]==h2["ROOTNAME"]==record["root"]
        assert h1["PCTECORR"]==h2["PCTECORR"]=="OMIT" and h1["BIACFILE"]=="N/A" and h1["FLASHDUR"]==0
        assert h1["CCDAMP"]=="C" and h1["CCDGAIN"]==1.5
        assert h2["DARKFILE"].endswith("55515589i_drk.fits")
        band=h2["FILTER"]
        f=ctl.sci(flt,1024,1024,(-1019,-1027))
        r=ctl.sci(raw,1024,1024,(-1019,-1027))
        centers=dict(zip((s[0] for s in stars),coordinates(f.header,flt,stars),strict=True))
        n=plan["annulusPixels"][-1]
        selected=sorted({x for p in centers.values() for x in range(round(p[0])-n,round(p[0])+n+1)})
        whole=np.asarray(selected)+RAW_X_OFFSET
        physical=np.asarray(selected)+PHYSICAL_X_OFFSET
        assert 25<=min(whole) and max(whole)<=2072
        raw_data=r.data[:,selected].astype(np.float32)
        original=f.data[:,selected].astype(np.float64)
        dq=flt["DQ",f.header["EXTVER"]].data[:,selected]
        flatname=h2["PFLTFILE"].split("$")[-1]
        with fits.open(check(paths["cal"]/flatname,cal_inputs[flatname]),memmap=False) as flat_file:
            flat=ctl.sci(flat_file,2051,4096,(0,0)).data[PAD_ROWS,physical].astype(np.float64)
        apertures=aperture_fields(centers,selected,original,dq,plan)
        base={sid:signals(original,spec) for sid,spec in apertures.items()}
        for sid, val in base.items():
            previous=prior[sid][band]
            for radius, field in ((3,"rateElectronsPerSecond"),(5,"largeApertureElectronsPerSecond")):
                if not np.isclose(val[radius]/h2["EXPTIME"],previous[field],rtol=2e-6):
                    raise ValueError("Original FLT aperture replay failed")
        delta_dark=(dkc[PAD_ROWS,physical].astype(np.float64)-dark[PAD_ROWS,physical])*h2["EXPTIME"]
        dark_only=original-delta_dark*h2["PHTRATIO"]/flat
        dark_ratios={sid:{rad:signal/base[sid][rad]-1 for rad,signal in signals(dark_only,spec).items()}
                     for sid,spec in apertures.items()}
        scale=model.scale(h1["EXPSTART"])
        cases=[]
        for pad in (*BIAS_ROOTS,"constant-0","constant-12"):
            bias_key=pad if pad in BIAS_ROOTS else BIAS_ROOTS[0]
            electronic_offset=np.float32(offsets[bias_key][0])
            native_observed=(raw_data-biac[PAD_ROWS,whole]-electronic_offset)*np.float32(h1["CCDGAIN"])
            supplied=(bias_arrays[bias_key][:,whole]-biac[:,whole]-electronic_offset)*np.float32(h1["CCDGAIN"])
            if pad.startswith("constant"):
                supplied.fill(float(pad.split("-")[1]))
            supplied[PAD_ROWS,:]=native_observed
            for readnoise in SCALE_READNOISE:
                corrected=model.restore(supplied,scale,readnoise)
                delta_dn=(corrected[PAD_ROWS,:]-native_observed).astype(np.float64)/h1["CCDGAIN"]
                output=dark_only + delta_dn*h2["ATODGNC"]*h2["PHTRATIO"]/flat
                correction={sid:{rad:signal/base[sid][rad]-1 for rad,signal in signals(output,spec).items()}
                            for sid,spec in apertures.items()}
                cases.append(dict(padding=pad,noise=readnoise,signalCorrection=correction))
        return dict(root=h1["ROOTNAME"],filter=band,selectedColumns=len(selected),
                    archivePCTECORR=h1["PCTECORR"],darkReference=selectors["drkcfile"]["file"],
                    baseApertureElectrons=base,darkOnlyCorrection=dark_ratios,scenarios=cases)


def main(root, dll):
    paths={k:root/v for k,v in FOLDERS.items()}
    for key, group in PINS.items():
        for name,value in group.items():
            check(paths[key]/name,value)
    ctl=load_module(paths["control"]/"verifica.py",np=np,fits=fits)
    calc=load_module(paths["core"]/"verifica.py",np=np,fits=fits)
    model=calc.Model(dll/"cte_core.dll",calc.tables(paths["core"]/"54l1347ei_cte.fits"))
    res=ctypes.CDLL(str(check(dll/"resistmean-v679.dll",ctl.FILES["resistmean-v679.dll"])))
    canon_plan=read_json(paths["base"]/"protocollo.json")
    plan=canon_plan["gaia"]["ngc1850"]
    helper=load_module(paths["base"]/"verifica.py",np=np,SkyCoord=SkyCoord,u=u,cKDTree=cKDTree)
    cat,*_=helper.parse_catalog(check(paths["base"]/"ngc1850-gaia-asu.tsv",plan["catalogSha256"]).read_bytes(),plan)
    prior=next(x["measurements"] for x in read_json(paths["base"]/"riscontro.json")["fields"] if x["field"]=="ngc1850")
    selected=[s for s in cat if s[0] in prior]
    if len(selected)!=3:
        raise ValueError("The study expects three matched Gaia stars")
    phot=read_json(paths["phot"]/"riscontro.json")["results"]
    raw_inputs=read_json(paths["raw"]/"ingressi.json")["sha256"]
    flt_pins={x["name"]:x["sha256"] for x in read_json(paths["base"]/"acquisizione-fits.json")}
    cal_inputs=read_json(paths["cal"]/"protocollo.json")["files"]
    bounds=read_json(paths["bounds"]/"riscontro.json")
    selectors=bounds["selectors"][0]["hypotheticalPerformReferences"]
    assert all(x["hypotheticalPerformReferences"]==selectors for x in bounds["selectors"])
    assert [selectors[k]["file"] for k in ("biacfile","pctetab","drkcfile")]==[
        "zcv2057ni_bic.fits","54l1347ei_cte.fits","5551543ci_dkc.fits"]
    biacname=selectors["biacfile"]["file"]
    with fits.open(paths["control"]/biacname,memmap=False) as f:
        biac=ctl.sci(f,2070,4206,(25,0),reference_imset=True).data.astype(np.float32)
    offsets={}
    exposures={}
    for name in BIAS_ROOTS:
        file=f"{name}-raw.fits"
        with fits.open(check(paths["raw"]/file,raw_inputs[file]),memmap=False) as f:
            exposures[name]=ctl.sci(f,2070,4206,(25,0)).data.astype(np.float32)
        offsets[name]=ctl.resistant_mean(res,exposures[name]-biac)
    darkname="55515589i_drk.fits"
    dkcname=selectors["drkcfile"]["file"]
    bounds_pins=read_json(paths["bounds"]/"ingressi.json")
    with fits.open(check(paths["cal"]/darkname,cal_inputs[darkname]),memmap=False) as f:
        dark=ctl.sci(f,2051,4096,(0,0)).data.astype(np.float32)
    with fits.open(check(paths["bounds"]/dkcname,bounds_pins["correctedDarkSha"]),memmap=False) as f:
        dkc=ctl.sci(f,2051,4096,(0,0)).data.astype(np.float32)
    results={}
    for item in bounds["selectors"]:
        row=measurement(paths,model,prior,ctl,item,selected,canon_plan,
                        (raw_inputs,flt_pins,cal_inputs,selectors,offsets,exposures,biac,dark,dkc))
        results[row["filter"]]=row
    ratios=defaultdict(list)
    for star in phot:
        sid=star["sourceId"]
        for ratio in star["ratios"]:
            rad=ratio["radiusPixels"]
            for a,b in zip(results[ratio["numerator"]]["scenarios"],results["F656N"]["scenarios"],strict=True):
                assert (a["padding"],a["noise"])==(b["padding"],b["noise"])
                effect=(1+a["signalCorrection"][sid][rad])/(1+b["signalCorrection"][sid][rad])
                ratios[sid].append(dict(numerator=ratio["numerator"],radiusPixels=rad,padding=a["padding"],
                                        noise=a["noise"],ratioFactor=effect,
                                        residualBefore=ratio["correctedResidual"],
                                        residualAfter=(1+ratio["correctedResidual"])*effect-1))
    print(json.dumps(dict(schema="BKL046-NGC1850-real-RAW-YCTE-v681",
                          references=selectors,biasOverscanMeanSigmaDN=offsets,
                          exposureResults=results,ratioScenarios=ratios,
                          archivedFITSWritten=False,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
