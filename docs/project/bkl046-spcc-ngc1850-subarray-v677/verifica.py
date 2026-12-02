"""Validate the custom-window hst1pass path with archived FITS and a full-frame control."""
import hashlib
import json
from pathlib import Path
import sys
import types
import warnings

HELPER = "73037c69449ef84f5084d7b26b4d4f0dbac70f0f37381b8164f3f248ba2864bb"
PLAN = "b93bfa5587f8d1db3f3b2685d803d9b4f3d8c84d75d67073b97dcefc6b10bbc4"
V670 = "0473cfd894748cb34585e5956d703a496b2248f97e6ad6b3c4c693da2adb4ea7"
CONTROL = "6b668ebd8b2c236f682a1b3346b6674361c9c31776ba94dc4b01aed26ddd5fa9"


def checked(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def rows(path):
    data = np.asarray([[float(x) for x in line.split()] for line in path.read_text(
        encoding="ascii").splitlines() if line.strip() and not line.startswith("#")])
    if data.ndim != 2 or data.shape[1] != 7 or not np.isfinite(data).all():
        raise ValueError("Invalid catalogue")
    return data


def matches(table, targets):
    tree = cKDTree(table[:,:2])
    ids = tree.query_ball_point(targets, 1)
    result = []
    for xy, indexes in zip(targets,ids,strict=True):
        if len(indexes) != 1:
            result.append(dict(matches=len(indexes)))
            continue
        row = table[indexes[0]]
        x,y,m,calibrated,q,s,S = row
        result.append(dict(matches=1,xy=[float(x),float(y)],
                           offsetPixels=float(np.linalg.norm(xy-row[:2])),
                           m=float(m),M=float(calibrated),q=float(q),
                           background=float(s),tableBackground=float(S),
                           tableMagnitudeChange=float(m-calibrated)))
    return result


def control_stats(full, crop, origin):
    lo = np.asarray(origin)+1+32
    hi = np.asarray(origin)+1024-32
    inner = crop[np.all((crop[:,:2]>=lo)&(crop[:,:2]<=hi),axis=1)]
    dist, match = cKDTree(full[:,:2]).query(inner[:,:2],k=1)
    selected = dist<=1
    if not selected.any():
        raise ValueError("No matching control samples")
    compare = full[match[selected]]
    diff = np.abs(compare[:,2:4]-inner[selected,2:4])
    return dict(borderExcludedPixels=32, interiorCropRows=len(inner), uniqueFullMatches=len(set(match[selected])),
                matchedWithinOnePixel=int(selected.sum()), p95PositionDifferencePixels=float(np.quantile(dist[selected],.95)),
                p95MagnitudeDifference=np.quantile(diff,.95,axis=0).tolist(),
                identicalPositions=int((dist[selected]==0).sum()),
                identicalMagnitudeRows=int(np.all(diff==0,axis=1).sum()))


def main(root, work):
    pins = json.loads((work/"ingressi.json").read_text(encoding="utf-8"))
    origin = pins["placementZeroBased"]
    if origin != [1019,1027]:
        raise ValueError("Unreviewed aperture origin")
    checked(work/"hst1pass-subarray.patch",pins["patchSha"])
    prior = root/"BKL046-SPCC-NGC1850-eseguibile-cte-v676"
    baseline = root/"BKL046-SPCC-WFC3-conteggi-v667"
    cte = root/"BKL046-SPCC-NGC1850-CTE-v670"
    incoming = json.loads(checked(cte/"riscontro.json",V670).read_text(encoding="utf-8"))
    data = {}
    diagnostics = {}
    for case, info in pins["cases"].items():
        checked(prior/info["psf"],info["psfSha"])
        path = checked(work/f"{case}.log",info["logSha"])
        log = path.read_text(encoding="ascii")
        if "DSG_UVIS2_WINDOW_1024" not in log or "NLISTs:" not in log:
            raise ValueError(f"Unverified path: {case}")
        data[case] = rows(checked(work/f"{case}.xymMqsS",info["tableSha"]))
        diagnostics[case] = dict(rows=len(data[case]), floatingPointFlags="floating-point exceptions" in log)
    crop_path = checked(work/"control_flt.fits",pins["cases"]["crop"]["imageSha"])
    full_image = checked(root/"BKL046-SPCC-NGC1850-coppie-cte-v673/icza01bbq-flt.fits",CONTROL)
    x,y = origin
    with fits.open(crop_path,memmap=False) as crop, fits.open(full_image,memmap=False) as full:
        for i in (1,2,3):
            if not np.array_equal(crop[i].data,full[i].data[y:y+1024,x:x+1024]):
                raise ValueError("Control pixel slices differ")
    full = rows(checked(prior/"icza01bbq_flt.xymMqsS",pins["fullCatalogSha"]))
    control = control_stats(full,data["crop"],origin)
    config = json.loads(checked(baseline/"protocollo.json",PLAN).read_text(encoding="utf-8"))["gaia"]["ngc1850"]
    helper = types.ModuleType("frozen_measurement")
    exec(compile(checked(baseline/"verifica.py",HELPER).read_bytes(),"v667","exec"),helper.__dict__)
    helper.np,helper.SkyCoord,helper.u,helper.cKDTree = np,SkyCoord,u,cKDTree
    cat,*_ = helper.parse_catalog(checked(baseline/"ngc1850-gaia-asu.tsv",config["catalogSha256"]).read_bytes(),config)
    candidates = [s for s in cat if s[0] in incoming["measurements"]]
    if len(candidates)!=3:
        raise ValueError("Unexpected Gaia matches")
    science = {}
    for case, info in pins["cases"].items():
        if case=="crop":
            continue
        with fits.open(checked(baseline/info["image"],info["imageSha"]),memmap=False) as image:
            h=image[1].header
            if (h["CCDCHIP"],h["LTV1"],h["LTV2"],h["NAXIS1"],h["NAXIS2"])!=(2,-x,-y,1024,1024):
                raise ValueError("Unexpected science geometry")
            dt=Time(image[0].header["EXPSTART"],format="mjd",scale="utc").jyear-2016
            wcs=WCS(h,fobj=image)
            pos=wcs.all_world2pix([[ra+pmra*dt/(3_600_000*np.cos(np.deg2rad(dec))),dec+pmdec*dt/3_600_000]
                                  for _,ra,dec,pmra,pmdec,*_ in candidates],0,tolerance=1e-6,quiet=True)
        science[case] = dict(psf=info["psf"],matches={s[0]: found for s,found in zip(
            candidates,matches(data[case],pos+np.asarray(origin)+1),strict=True)})
    ratios = []
    for row in incoming["necessaryDifferentialLosses"]:
        sid = row["sourceId"]
        values = {}
        for tag in ("","-alt"):
            num = science[row["numerator"].lower()+tag]["matches"][sid]
            den = science["f656n"+tag]["matches"][sid]
            if num["matches"]==den["matches"]==1:
                values[tag or "first"] = den["tableMagnitudeChange"]-num["tableMagnitudeChange"]
        ratios.append(dict(sourceId=sid, numerator=row["numerator"], tableDifferentialMag=values,
                           requiredDifferentialMag=row["requiredDifferentialLossMag"]))
    print(json.dumps(dict(schema="BKL046-NGC1850-hst1pass-subarray-v677",cropComparison=control,
                          diagnostics=diagnostics,science= science,comparisons=ratios,
                          pixelCteApplied=False,scientificClosures=0),indent=2,allow_nan=False))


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
