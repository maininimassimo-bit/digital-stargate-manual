"""Run a diagnostic transfer of the M20 held-quadrant model on M8."""
import ast
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path("O:/")
PINS = {
    "BKL046-M20-Fotometria-Blocchi-20261207/valuta.py": "c93c5f6dcda8aacf8b45f748a83b2563a03b3556498160ecd5ed40693804aa16",
    "BKL046-M20-Fotometria-Interepoca-20261207/confronta.py": "e361e9b9215502551c69f3cc957f33702d351e6fda379af9b9fb9523fd83646c",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json": "fcce656354ea804e7a5f731f0827cf74f358b0b6440f45465ed5e4959f1b72dd",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/flussi.npz": "6d0fd03c55a8a3855689ccea40a898333a083a66004aa10fe001af10d8c91f9f",
    "BKL046-M8-Pesi-Pixel-20261207/campioni.npz": "4af0e7d20184abe7222348433f625e755804aef00008a137f0c374546a609e90",
    "BKL046-M8-M20-SHASSA-riferimento-v1/119.sm.fits.gz": "eab13658077e233337c4ddb2f973a124503ec460205fc7cb49d2df7dbd01114a",
    "BKL046-M8-M20-SHASSA-riferimento-v1/153.sm.fits.gz": "8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f",
}
sys.path.insert(0,str(ROOT / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw = (ROOT / name).read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], name)
    return raw


def unique_replace(source, old, new):
    need(source.count(old) == 1, "METRIC_INTERFACE")
    return source.replace(old,new)


def load_m20_blocks():
    name = "BKL046-M20-Fotometria-Blocchi-20261207/valuta.py"
    source = pinned(name).decode("utf-8-sig")
    source = unique_replace(source,"values.shape==(250,4) and pixels.shape==(250,2)",
                            "values.shape==(len(pixels),4) and pixels.shape==(len(values),2)")
    scope = dict(__name__="m8_blocks")
    exec(compile(source,name,"exec"),scope)
    return scope["verify_blocks"]


def load_m20_metrics(record_blocks):
    name = "BKL046-M20-Fotometria-Interepoca-20261207/confronta.py"
    source = pinned(name).decode("utf-8-sig")
    source = unique_replace(source, '    need(len(pixels)>=250,"FROZEN_THRESHOLD")',
                            '    need(len(pixels)>=4,"DIAGNOSTIC_QUADRANTS")')
    source = unique_replace(source, '    need(first.sum()==11 and (~first).sum()==11,"YEAR_ROSTER")',
                            '    need(first.sum()==3 and (~first).sum()==3,"M8_YEAR_ROSTER")')
    source = unique_replace(
        source,
        "        report[mode]=dict(folds=folds,models=scores)",
        "        if mode=='MAGZP_relative_background':\n"
        "            record_blocks(np,residuals['plane+r+i'],pixels,groups)\n"
        "        report[mode]=dict(folds=folds,models=scores)",
    )
    tree = ast.parse(source)
    parts = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == "metrics"]
    need(len(parts)==1,"METRICS_SOURCE")
    scope = dict(need=need, combinations=combinations, record_blocks=record_blocks)
    exec(compile(ast.Module(body=parts,type_ignores=[]),name,"exec"),scope)
    return scope["metrics"]


def shassa_reference(field, sky):
    leaf = f"BKL046-M8-M20-SHASSA-riferimento-v1/{field}.sm.fits.gz"
    with fits.open(BytesIO(gzip.decompress(pinned(leaf)))) as hdul:
        data, header = hdul[0].data.copy(), hdul[0].header
        need(header["BUNIT"]=="dR","SHASSA_UNIT")
        x,y = WCS(header,fix=False).celestial.world_to_pixel(sky[:,12])
    valid = np.isfinite(x) & np.isfinite(y)
    u,v = (np.rint(np.where(valid,w,0)).astype(int) for w in (x,y))
    valid &= (u>=0) & (v>=0) & (u<data.shape[1]) & (v<data.shape[0])
    slots = {i: (u[i],v[i]) for i in np.flatnonzero(valid) if np.isfinite(data[v[i],u[i]])}
    return data, slots


def main(raw_dir, output):
    coverage = json.loads(pinned("BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json"))
    packed = pinned("BKL046-M8-ZTF-Gaia-Copertura-20261207/flussi.npz")
    need(sha256(packed).hexdigest()==coverage["convolvedFluxSha256"],"FLUX_REPORT")
    visits = {row["reference"]:row for row in coverage["pairs"] if row["qualified"]}
    names = sorted(visits)
    need(len(names)==6 and len({n[:8] for n in names})==6,"NIGHT_BINDING")
    with np.load(BytesIO(packed)) as archive:
        need(set(archive.files)==set(names),"ROSTER")
        images = np.stack([archive[k] for k in names])
    zp = {}
    for name in names:
        product = (raw_dir / f"{name}-sciimg.fits").read_bytes()
        need(sha256(product).hexdigest()==visits[name]["sha256"]["sciimg"],"MAGZP_FITS_PIN:"+name)
        with fits.open(BytesIO(product),memmap=False) as ff:
            zp[name]=float(ff[0].header["MAGZP"])
        need(np.isfinite(zp[name]),"INVALID_ZERO_POINT")
    images *= np.array([10**((zp[names[0]]-zp[name])/2.5) for name in names])[:,None,None]
    with np.load(BytesIO(pinned("BKL046-M8-Pesi-Pixel-20261207/campioni.npz"))) as archive:
        sky=SkyCoord(archive["ra"],archive["dec"],unit="deg")
        bands=[archive[k+"_flux"] for k in ("ha","r","i")]
        support=np.logical_and.reduce([np.isfinite(b)&(archive[k+"_quality"]>=90)
                                      for b,k in zip(bands,("ha","r","i"),strict=True)])
    need(images.shape[1:]==support.shape==sky.shape,"GRID_BINDING")
    first=np.array([k.startswith("2018") for k in names])
    before=np.isfinite(images[first]).sum(axis=0)
    after=np.isfinite(images[~first]).sum(axis=0)
    evaluate_blocks=load_m20_blocks()
    bootstraps={}
    def record_blocks(np, values, pixels, groups):
        result={}
        evaluate_blocks(np, values, pixels, groups, result)
        result.pop("heldResiduals")
        bootstraps[len(pixels)]=result

    metrics=load_m20_metrics(record_blocks)
    panels={}
    for field in ("119","153"):
        data,slots=shassa_reference(field,sky)
        panels[field]={}
        for minimum in (1,2):
            selected=support&(before>=minimum)&(after>=minimum)
            keys={slots[cell] for cell in np.flatnonzero(selected.sum(axis=1)>=20) if cell in slots}
            expected=coverage["coverage"]["twoEpochs"][str(minimum)]["shassaPixels"][field]
            need(len(keys)==expected,"COVERAGE_REPLAY")
            result=metrics(np,sky,slots,data,bands,selected,images,names)
            need(result["pixels"]==expected,"METRICS_SUPPORT")
            summary=bootstraps.pop(expected)
            annual="ZTF2018/ZTF2019"
            point=result["results"]["MAGZP_relative_background"]["models"]["plane+r+i"]["rank"][annual]["all"]
            need(abs(summary["baseline"][annual]-point) <= 1e-14,"BLOCK_BASELINE")
            result["pairedSpatialBlocks"]=summary
            panels[field][str(minimum)]=result
    report={
        "schema":"BKL046_M8_4ARCSEC_INTEREPOCH_DIAGNOSTIC_V1",
        "qualification":{"m20ReferenceMinShassaPixels":250,"m8Qualified":False,
                         "independentFields":False,"vphasPsfHomogenizationApplied":False,
                         "absoluteCalibration":False,"nativeExecutions":0,"scientificClosures":0},
        "bootstrap":{"drawsPerOrigin":1024,"minimumBlocks":6,"widthsShassaPixels":[4,8,12],"refittedModels":False},
        "pins":PINS,
        "zeropoints":zp,
        "zeropointReferenceVisit": names[0],
        "shassaFields":panels,
    }
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(argument) for argument in sys.argv[1:]))
