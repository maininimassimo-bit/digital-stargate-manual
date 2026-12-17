"""Compare spectral residuals on the frozen M8 common-sky block support."""
from hashlib import sha256
from itertools import combinations
import importlib.util
import json
from pathlib import Path
import sys

PIN = "209db0e7eea112b6f6d7f95ab58c35fa3faac3654626032de0d7eaf1beaf9c2f"


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return data


def metric_power(np, arr, mask):
    count = int(mask.sum())
    values = arr[:, mask]
    row_power = np.mean(values**2, axis=1)
    return dict(binCount=count,
                binsRms=float(np.sqrt(row_power.mean())),
                medianBlockPower=float(np.median(row_power)),
                powersPerBlock=row_power.tolist())


def compare_grid(np, x, y, a, b, observed, baseline_protocol, original, wave, policy, prefix):
    phase = observed["phaseArcsec"]
    reproduced = original.blocks(np,(x,y),a[:prefix],b[:prefix],phase,baseline_protocol)
    expected_rows, actual_rows = observed["rows"],reproduced["rows"]
    assert reproduced["commonPoints"] == observed["commonPoints"]
    assert reproduced["insufficientBlocks"] == observed["insufficientBlocks"] and len(expected_rows) == len(actual_rows)
    for expected, actual in zip(expected_rows,actual_rows,strict=True):
        assert tuple(expected["cell"]) == actual["cell"] and expected["commonPoints"] == actual["commonPoints"]
        for side in ("left","right"):
            u,v = np.array(expected[side]),np.array(actual[side])
            assert np.all(abs(u-v)<=1e-10*np.maximum(np.maximum(abs(u),abs(v)),1e9))
    scale = policy["surfaceBrightnessScale"]
    width = baseline_protocol["blockWidthArcsec"]
    valid = np.isfinite(a).all(axis=0) & np.isfinite(b).all(axis=0)
    key_x,key_y = np.floor_divide(x-phase,width),np.floor_divide(y-phase,width)
    residuals = []
    for row in expected_rows:
        cx,cy = row["cell"]
        select = valid & (key_x==cx) & (key_y==cy)
        assert select.sum() == row["commonPoints"]
        residuals.append(((b[prefix:,select]-a[prefix:,select]).mean(axis=1)/scale).tolist())
    raw = np.array(residuals)
    windows = [((wave>=lo)&(wave<=hi)) for lo,hi in policy["continuumWindowsAirAngstrom"]]
    continuum = windows[0] | windows[1]
    basis = np.column_stack((np.ones(len(wave)),(wave-6562.8)/50))
    continuum_fit = (raw[:,continuum] @ np.linalg.pinv(basis[continuum]).T) @ basis.T
    normal = raw-continuum_fit
    lines = []
    for label,center in zip(("Nii6548","Halpha","Nii6583"),policy["labLineCentersAirAngstrom"],strict=True):
        offset = abs(wave-center)
        core = offset <= policy["coreHalfWidthAirAngstrom"]
        wings = (offset > policy["coreHalfWidthAirAngstrom"]) & (offset <= policy["wingOuterHalfWidthAirAngstrom"])
        assert core.any() and wings.any() and not ((core|wings)&continuum).any()
        core_stats, wing_stats = metric_power(np,normal,core),metric_power(np,normal,wings)
        wing_rms = wing_stats["binsRms"]
        lines.append(dict(label=label, core=core_stats, wings=wing_stats,
                          coreWavelengths=wave[core].tolist(), wingWavelengths=wave[wings].tolist(),
                          rmsDensityCoreOverWings=core_stats["binsRms"]/wing_rms if wing_rms else None))
    return dict(phaseArcsec=phase, rows=len(raw), retainedCells=[r["cell"] for r in expected_rows],
                descriptiveMinimumMet=len(raw)>=policy["minimumDescriptiveRows"],
                commonSampleCount=observed["commonPoints"], referenceProjectionReproduced=True,
                rawContinuum=[metric_power(np,raw,item) for item in windows], rawResiduals=raw.tolist(),
                continuumSubtractedMeanSpectrum=normal.mean(axis=0).tolist(), lines=lines)


def main(runtime,cubes,baseline,output):
    policy = json.loads(verified(Path(__file__).with_name("protocollo-spettri.json"),PIN))
    for file,pin in policy["baselineInputs"].items():
        verified(baseline/file,pin)
    baseline_protocol = json.loads((baseline/"protocollo.json").read_bytes())
    existing = json.loads((baseline/"riscontro-finale.json").read_bytes())
    spec = importlib.util.spec_from_file_location("pinned_muse_common", baseline/"verifica.py")
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    curve = np.array(json.loads((baseline/"segmenti.json").read_bytes())["curves"]["B"]["points"])
    origin = SkyCoord(*baseline_protocol["originIcrsDegrees"],unit="deg")
    extent,step = baseline_protocol["extentArcsec"],baseline_protocol["sampleStepArcsec"]
    field = np.arange(-extent,extent,step)
    x,y = (v.ravel() for v in np.meshgrid(field,field))
    sky = SkyCoord(lon=x,lat=y,unit="arcsec",frame=origin.skyoffset_frame()).icrs
    first,last,delta = baseline_protocol["commonWavelengthGridAirAngstrom"]
    wave = np.arange(first,last+delta/2,delta)
    saved_names = original.METRICS
    saved_weighting = original.spectral_weights

    def extended_weights(np,wavelength,curve,base):
        assert np.array_equal(wave,wavelength)
        return np.vstack((saved_weighting(np,wavelength,curve,base),np.eye(len(wavelength))))

    original.spectral_weights = extended_weights
    original.METRICS = saved_names + tuple(map(float,wave))
    projections = [original.sample_cube(np,fits,WCS,cubes/f"MUSE-{i}-6500-6650.fits", item,
                                        sky,curve,baseline_protocol)
                   for i,item in enumerate(original.CUBES,1)]
    original.METRICS = saved_names
    pairs = []
    for ((a,am), (b,bm)), observed in zip(combinations(projections,2),existing["pairs"],strict=True):
        assert (am["arcfile"],bm["arcfile"]) == (observed["left"],observed["right"])
        grids=[compare_grid(np,x,y,a,b,g,baseline_protocol,original,wave,policy,len(saved_names))
               for g in observed["grids"]]
        pairs.append(dict(left=am["arcfile"],right=bm["arcfile"],grids=grids))
    report=dict(schema="BKL046_M8_MUSE_SPECTRAL_RESIDUAL_V1",pairs=pairs,policySha256=PIN,
                commonWavelengthsAirAngstrom=wave.tolist(),cubes=[meta for _,meta in projections],
                sourceSha256=policy["baselineInputs"]["riscontro-finale.json"],
                spatialSupportChanged=False, psfQualified=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))