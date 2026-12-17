"""Measure native F656N WFPC2 core widths and audit their coverage use."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from hashlib import file_digest, sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
sys.path[:0] = [str(runtime), str(scipy)]
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import NoConvergence, WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from scipy.optimize import least_squares

pins = {
    "protocol": "3118460c9086f4f380ca5abdaf745c1dbf26c5feb8f894e68afb06529f426334",
    "loader": "a0470962e1616767530d61e43911bf5f664dd815904d4fb7121207df9a5ba6a2",
    "coverage": "3a118d3b0bf3952d0151ecbfb07695a9b29f5c8d6e496ff30c8084806fd71a72",
    "cores": "245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055",
    "measurer": "c1b4613f59326d85d09e8e26d272cb4eea7814573b17a0db4cecd6605ef2593d",
    "gaia": "84ffb8a8f4b6ecc67a5c11d1408805eb71e2d5818d0f10f0bd434a4f822acb2d",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


protocol = json.loads(pinned(root / "protocollo.json", "protocol"))
bank = archive / "BKL046-30Dor-WFPC2-FITS-20261203"
prior = pinned(bank/"copertura-fits.json","coverage")
source_file = bank/"copertura.py"
source = pinned(source_file,"loader").decode("utf-8-sig")
chips = {}
anchor = "                values[obs].append(counts)"
if source.count(anchor)!=1:
    raise ValueError("Geometry hook boundary differs")
injection = ('                chips.setdefault(obs, []).append('
             'np.where(valid & _, np.argmax(np.isfinite(matches), axis=0)+1, 0))\n')
scope = {"__file__":str(source_file),"chips":chips}
saved = sys.argv
with TemporaryDirectory(dir=root,prefix="geometry-replay-") as work, redirect_stdout(StringIO()):
    try:
        # The input directory also holds the published output, so redirect only the output open.
        def redirected(path,*args,**kwargs):
            return Path(work,"copertura-fits.json").open(*args,**kwargs)
        modified = source.replace(anchor,injection+anchor)
        marker = '(directory/"copertura-fits.json").open('
        if modified.count(marker)!=1:
            raise ValueError("Output hook boundary differs")
        scope["redirected"] = redirected
        exec(compile(modified.replace(marker,'redirected(directory/"copertura-fits.json",'),str(source_file),"exec"),scope)
        sys.argv = [str(source_file),str(bank),str(runtime),str(scipy),str(archive)]
        scope["main"]()
    finally:
        sys.argv = saved
    if Path(work,"copertura-fits.json").read_bytes() != prior:
        raise ValueError("Coverage replay differs")
geometry_parameters = json.loads((archive/"BKL046-30Dor-aperture-diffuse-HST-DeMCELS-20261203"/"protocollo.json").read_bytes())
prior = json.loads(prior)
ordered_centers = list(dict.fromkeys(tuple(row["pixel"]) for row in prior["rows"]))
focus_index = ordered_centers.index((224,288))
low,high = geometry_parameters["skyAnnulusArcsec"]
step = geometry_parameters["gridArcsec"]
axis = np.arange(-high,high+step/2,step)
radius = np.hypot(*np.meshgrid(axis,axis))
rad = radius[radius<=high]
common = np.logical_and.reduce([stack[focus_index]>0 for stack in chips.values()])
sampling = {}
for visit, stack in chips.items():
    c = stack[focus_index]
    sampling[visit] = {area:dict(Counter(map(int,c[common&mask]))) for area,mask in
                       (("r3",rad<=3),("r5",rad<=5),("ring",(rad>=low)&(rad<=high)))}

psf = archive / "BKL046-30Dor-PSF-stelle-comuni-20261203"
cores = json.loads(pinned(psf/"riscontro.json","cores"))
fit_file = psf/"verifica.py"
nodes = [node for node in ast.parse(pinned(fit_file,"measurer")).body
         if isinstance(node,ast.FunctionDef) and node.name=="fit_core"]
if len(nodes)!=1:
    raise ValueError("Core fit missing")
fit_env = {"np":np,"least_squares":least_squares}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(fit_file),"exec"),fit_env)
fit_core = fit_env["fit_core"]
catalog = json.loads(pinned(archive/"BKL046-F656N-verifica-visite-30Dor-v702"/"gaia-mast-response.json","gaia"))["data"]
lookup = {str(row["source_id"]):row for row in catalog}
stars = [lookup[row["gaiaId"]] for row in cores["candidates"]]
if len(stars)!=362 or len({row["source_id"] for row in stars})!=362:
    raise ValueError("Frozen cohort differs")
center_row = next(row for row in json.loads((archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"riscontro.json").read_bytes())["rows"]
                  if row["musePixel"]==[224,288])
from astropy import units as u
sky = SkyCoord(ra=[row["ra"] for row in stars],dec=[row["dec"] for row in stars],unit="deg")
center = SkyCoord(center_row["ra"],center_row["dec"],unit="deg")
pm = np.asarray([[row["pmra"],row["pmdec"]] for row in stars],dtype=float)
epoch = np.asarray([row["ref_epoch"] for row in stars],dtype=float)
ok_pm = np.isfinite(pm).all(axis=1)&np.isfinite(epoch)
models = {}
values = {}


def summary(fwhm):
    return None if len(fwhm)==0 else dict(median=float(np.median(fwhm)),p90=float(np.quantile(fwhm,.9)))


for name, expected in prior["fitsSha256"].items():
    path = bank/(name+"_flt.fits")
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError("Native FITS differs")
    models[name] = {}
    with fits.open(path,memmap=False) as image:
        current = Time(image[0].header["EXPSTART"],format="mjd").jyear
        displacement = (current-epoch[ok_pm])[:,None]*pm[ok_pm]
        moved = sky[ok_pm].spherical_offsets_by(displacement[:,0]*u.mas,displacement[:,1]*u.mas)
        for chip in range(1,5):
            sci = image["SCI",chip]
            dq = image["DQ",chip].data
            err = image["ERR",chip].data
            masked = np.where(np.isfinite(err)&(err>0),dq,np.int32(-1))
            wcs = WCS(sci.header,image).celestial
            scales = proj_plane_pixel_scales(wcs)*3600
            if max(scales)/min(scales)>=1.12:
                raise ValueError("Pixel limits exceeded")
            scale = float(np.sqrt(np.prod(scales)))
            chip_label = str(chip)
            modes = {}
            for mode, coords, ids in (("GaiaCatalog", sky, np.arange(len(stars))),
                                      ("GaiaProperMotion", moved, np.flatnonzero(ok_pm))):
                divergent = set()
                try:
                    xx,yy = wcs.all_world2pix(coords.ra.deg,coords.dec.deg,0,ra_dec_order=True)
                except NoConvergence as exc:
                    xx,yy = exc.best_solution.T
                    for rejected in (exc.divergent,exc.slow_conv):
                        if rejected is not None:
                            divergent.update(map(int,rejected))
                states = Counter()
                widths = {}
                local = []
                for j,(index,x,y,dist) in enumerate(zip(ids,xx,yy,coords.separation(center).arcsec,strict=True)):
                    if j in divergent:
                        result = {"state":"WCS_DID_NOT_CONVERGE"}
                    else:
                        result = fit_core(sci.data,masked,x,y,scale,True) if np.isfinite(x+y) else {"state":"OUTSIDE"}
                    states[result["state"]]+=1
                    if result["state"]=="MEASURED":
                        width = result["fwhmArcsec"]
                        widths[int(index)] = width
                        if dist<=30:
                            local.append(width)
                values[(name,chip_label,mode)] = widths
                modes[mode] = dict(statusCounts=dict(states),accepted=len(widths),
                                   widthsArcsec=summary(list(widths.values())),
                                   acceptedWithin30Arcsec=len(local),localWidthsArcsec=summary(local))
            models[name][chip_label] = dict(pixelScaleArcsec=scale,modes=modes)
a,b = tuple(models)
matched = {}
for chip in map(str,range(1,5)):
    matched[chip] = {}
    for mode in ("GaiaCatalog","GaiaProperMotion"):
        first,second = values[(a,chip,mode)],values[(b,chip,mode)]
        shared = sorted(first.keys()&second.keys())
        deltas = [second[key]-first[key] for key in shared]
        matched[chip][mode] = dict(stars=len(shared),medianSecondMinusFirstArcsec=(
            float(np.median(deltas)) if shared else None),p90AbsoluteDifferenceArcsec=(
            float(np.quantile(np.abs(deltas),.9)) if shared else None))
result = dict(schema="BKL046_30DOR_WFPC2_NATIVE_CORE_WIDTH_RESULT_V1", pins=pins,
              entirePreviousCoverageReportReplayed=True, candidates=len(stars),
              candidatesWithProperMotion=int(ok_pm.sum()), byVisitChip=models, matched=matched,
              pairOrder=[a,b], jointWfpc2SupportChipCountsAt224288=sampling,
              fullPsfQualified=False, nativePixInsightExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")