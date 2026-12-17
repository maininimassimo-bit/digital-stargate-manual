"""Freeze exact observed G191B2B stamps into normalized PJSR-compatible planes."""
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import sys
import zipfile


SOURCE = "01b28fba2abba95817bd8f046af1eacfaa8f6453a86afd993950096d8f32c6fe"
PROTOCOL = "52e04c742e9311ffce6518183b6c3f6921e7140ac48295b6cab207b9d3f1f43e"
PRIOR = "29763457d0e3bb8f89e78fe4a42caa5f62525d97cb391ddbb123477be35a401e"
CAL = "56c7ec35427e6da1d7e688a6ef836b68822f2d538cf48ee647b006fee6b2dfbe"
MAX_DRIFT = 0.0001


def require(condition, label):
    if not condition:
        raise ValueError(label)


def pinned(path, digest):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, f"Input {path.name}")
    return data


def main(packages, observations, recovery, calspec, out):
    sys.path.insert(0, str(packages))
    import astropy
    import numpy as np
    from astropy.io import fits
    require((np.__version__, astropy.__version__) == ("2.3.5", "7.2.0"), "dependency versions")
    source = recovery / "verifica.py"
    scope = {"__name__": "pinned_recovery", "__file__": str(source)}
    exec(compile(pinned(source, SOURCE), str(source), "exec"), scope)
    cfg = json.loads(pinned(recovery/"protocollo.json", PROTOCOL))
    prev = json.loads(pinned(recovery/"riscontro.json", PRIOR))
    cal = json.loads(pinned(calspec, CAL))
    checked = scope["checked"]
    refs = json.loads(checked(observations/"riscontro.json", cfg["referenceReport"]).read_bytes())["images"]
    rows = {r["obs"]: r for r in refs if r["identityMatched"]}
    short, long = [scope["load_image"](checked(observations/(item["id"]+"_flt.fits"), item["sha256"]),
                                       rows[item["id"]]) for item in cfg["files"]]
    center, registration = scope["register"](short, long, cfg)
    require(json.loads(json.dumps(registration)) == prev["registration"], "registration changed")
    pam = fits.getdata(checked(recovery/"wfc1_newpam.fits", cfg["pam"]))
    ss, _, sd = scope["load_stamp"](short, short["peak"], 55, pam)
    ls, _, ld = scope["load_stamp"](long, center, 55, pam)
    require(not (sd & (256|2048)).any() and not (ld & 2048).any(), "unexpected ADC/saturation")
    require(np.count_nonzero(ld&256) == prev["fullWellPixels"] == 14, "trail identity")
    rr = np.hypot(*np.mgrid[-55:56, -55:56])
    circle = rr <= 20
    strict = np.isin(sd, [0,64]) & np.isin(ld, [0,64])
    admits = np.isin(sd, [0,64]) & np.isin(ld, [0,64,256,320])
    skies = [strict & (rr >= inner) & (rr <= outer) for inner, outer in cfg["skyAnnuli"]]
    max_signal = max(float(np.max(np.abs(ss))), float(np.max(np.abs(ls))))
    scale = 2 ** (math.ceil(math.log2(max_signal))+1)
    es = (ss/scale + .5).astype("<f4")
    el = (ls/scale + .5).astype("<f4")
    dm = ((circle&admits).astype(int) + 2*(circle&strict) + 4*skies[0] + 8*skies[1]).astype("<f4")/16
    require(all(np.isfinite(p).all() and p.min() >= 0 and p.max() <= 1 for p in (es,el,dm)), "plane range")
    ds, dl = [(plane.astype(float)-.5)*scale for plane in (es,el)]
    cases = []
    for (inner, outer), sky in zip(cfg["skyAnnuli"], skies, strict=True):
        for name, long_mask in (("circleIncludesRecordedDQ256", circle&admits),
                                ("excludeOnlyLongDQ256", circle&strict)):
            m = next(row for row in prev["settings"]
                     if row["radiusPx"] == 20 and row["skyPx"] == [inner,outer] and row["mode"] == name)
            short_mask = circle&admits
            short_rate = float((ds[short_mask]-np.median(ds[sky])).sum())/short["exptime"]
            long_rate = float((dl[long_mask]-np.median(dl[sky])).sum())/long["exptime"]
            require(int(short_mask.sum()) == m["shortPixels"] and int(long_mask.sum()) == m["longPixels"],
                    "pixel counts drift")
            drift = max(abs(short_rate/m["shortEPerSecond"]-1),abs(long_rate/m["longEPerSecond"]-1))
            require(drift <= MAX_DRIFT, "quantization drift")
            cases.append({"skyPixels": [inner,outer], "mode": name, "skyCount": int(sky.sum()),
                          "shortCount": m["shortPixels"], "longCount": m["longPixels"],
                          "shortRate": short_rate, "longRate": long_rate,
                          "ratioMinusOne": long_rate/short_rate-1, "sourceRelativeDrift": drift})

    def encode(value):
        return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

    files = {}
    channels = {}
    for title, plane in (("short",es),("long",el),("masks",dm)):
        flattened = np.zeros(4*4096,dtype="<f4")
        flattened[:plane.size] = plane.ravel()
        channels[title] = []
        for block in range(4):
            name = f"g191b2b-{title}-{block}.f32"
            files[name] = flattened[block*4096:(block+1)*4096].tobytes()
            channels[title].append({"name": name, "sha256": sha256(files[name]).hexdigest()})
    manifest = {
        "schema": "BKL046_G191B2B_9661_PJSR_APERTURE_FIXTURE_V1",
        "tileSide": 64, "blocksPerPlane": 4, "stampSide": 111,
        "channelFields": channels, "signalScale": scale,
        "packing": "111x111 rows flattened then zero padded; little-endian float32",
        "maskCodes": {"retainedAperture":1,"strictAperture":2,"sky35to48":4,"sky42to55":8,"divisor":16},
        "exposureSeconds": prev["exposureTimes"], "photflam": prev["photflam"],
        "fullWellPixels": 14, "encircledEnergy": cal["encircledEnergy"],
        "calspecPhotonWeightedMeanFlam": cal["calspecPhotonWeightedMeanFlam"],
        "cases": cases, "maxRelativeSourceDrift": MAX_DRIFT,
        "publishedSourceSha256": [SOURCE, PROTOCOL, PRIOR, CAL],
        "fitsFiles": cfg["files"], "pamSha256": cfg["pam"],
        "pixInsightExecution": False, "scientificClosures": 0,
    }
    files["manifest-scienza.json"] = encode(manifest)
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with zipfile.ZipFile(out) as z:
        require(sorted(z.namelist()) == sorted(files) and all(z.read(n) == v for n,v in files.items()),
                "archive byte readback")
    with out.open("rb") as stream:
        print(json.dumps({"zipSha256": file_digest(stream,"sha256").hexdigest(),
                          "manifestSha256": sha256(files["manifest-scienza.json"]).hexdigest(),
                          "planes": len(files)-1,"cases": cases},sort_keys=True))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
