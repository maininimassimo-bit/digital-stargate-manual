from argparse import ArgumentParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


FEATURE = 6568.780
PROTOCOL = {
    "nominal": [[-2.50,-1.25],[-.625,.625],[1.25,2.50]],
    "sidebandsNearer": [[-2.25,-1.00],[-.625,.625],[1.00,2.25]],
    "sidebandsFarther": [[-3.00,-1.75],[-.625,.625],[1.75,3.00]],
    "narrowerCore": [[-2.50,-1.25],[-.45,.45],[1.25,2.50]],
    "widerCore": [[-2.50,-1.25],[-.825,.825],[1.25,2.50]],
}
BASE = "BKL046-30Dor-A826-OH-quattro-pose-20261205"
ROLLUP_PIN = "2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7"
SCIENCE = "BKL046-30Dor-A826-scibasic-quattro-pose-20261205"
STATIC_PIN = "6a6bcb4e6172b19ed0c140c88a839d7571ae31eedeb0c6aa93241fa9a09bd804"


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{path.name}: source digest differs")
    return json.loads(raw)


def collect(project, ifu, prior, np, fits):
    dataset = []
    observed = [prior["sky"], *(prior["results"][str(pose)]["science"] for pose in range(1,5))]
    for record in observed:
        path = project / record["filename"]
        size_time = (path.stat().st_size,path.stat().st_mtime_ns)
        with path.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest() != record["sha256"]:
                raise ValueError(f"{path.name}: archive digest differs")
        with fits.open(path,memmap=True) as hdus:
            header = hdus[0].header
            exptime = float(header["EXPTIME"])
            if (header["EXTNAME"] != f"CHAN{ifu:02}" or header["ARCFILE"] != record["raw"]+".fits"
                or exptime != record["exptimeSeconds"] or exptime <= 0
                or hdus["data"].header["BUNIT"] != "count" or hdus["lambda"].header["BUNIT"] != "Angstrom"):
                raise ValueError(f"{path.name}: archive identity differs")
            wave, flux, var, dq, origin = (hdus[key].data.reshape(-1)
                                          for key in ("lambda","data","stat","dq","origin"))
            indices = np.flatnonzero(np.isfinite(wave)&(abs(wave-FEATURE) <= 3.1))
            ids = origin[indices].astype(np.uint32)
            ordered = np.argsort(ids)
            ids = ids[ordered]
            if not len(ids) or np.any(ids[1:] == ids[:-1]):
                raise ValueError("Invalid detector identifiers")
            idx = indices[ordered]
            data = (wave[idx].astype(float),flux[idx].astype(float)/exptime,
                    var[idx].astype(float),dq[idx])
            dataset.append((ids,data))
        if (path.stat().st_size,path.stat().st_mtime_ns) != size_time:
            raise ValueError(f"{path.name}: input changed during read")
    shared = dataset[0][0]
    for ids,_ in dataset[1:]:
        shared = np.intersect1d(shared,ids,assume_unique=True)
    slc = shared&63
    if np.any(((shared>>6)&31) != ifu) or np.any((slc<1)|(slc>48)):
        raise ValueError("IFU or slice mapping differs")
    samples = [[column[np.searchsorted(ids,shared)] for column in columns] for ids,columns in dataset]
    wave,flux,var,dq = (np.array(group) for group in zip(*samples,strict=True))
    valid = (np.isfinite(wave)&np.isfinite(flux)&np.isfinite(var)&(var>=0)&(dq==0)).all(axis=0)
    return slc[valid], wave[:,valid], flux[:,valid]


def measure(slc,wave,flux,np):
    result = {}
    for key,bands in PROTOCOL.items():
        masks = [((wave>=FEATURE+low)&(wave<=FEATURE+high)).all(axis=0) for low,high in bands]
        rows = []
        for number in range(1,49):
            cells = [(slc==number)&mask for mask in masks]
            counts = [int(x.sum()) for x in cells]
            if min(counts) < 8:
                continue
            blue,core,red = (np.median(flux[:,selected],axis=1) for selected in cells)
            amplitudes = core-.5*(blue+red)
            rows.append({"slice":number, "bandCountsBlueCoreRed":counts,
                         "skyCountPerSecond":float(amplitudes[0]),
                         "posesCountPerSecond":amplitudes[1:].tolist(),
                         "posesMinusSky":(amplitudes[1:]-amplitudes[0]).tolist()})
        result[key] = rows
    return result


def main():
    parser = ArgumentParser()
    for name in ("project","runtime","output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--ifu", type=int, choices=range(1,25), required=True)
    args = parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    import numpy as np
    from astropy.io import fits

    rollup = checked_json(args.project/BASE/"rollup-24-a.json",ROLLUP_PIN)
    static = checked_json(args.project/SCIENCE/"ingressi-statici.json",STATIC_PIN)
    leaf = f"IFU-{args.ifu:02}.json"
    prior = checked_json(args.project/BASE/"ifu"/leaf,rollup["reportSha256"][leaf])
    if (prior["ifu"] != args.ifu or prior["featureCentreAirAngstrom"] != FEATURE
        or prior["common"]["orderedPoses"] != [1,2,3,4]
        or [prior["results"][str(pos)]["science"]["raw"] for pos in range(1,5)]
        != [row["identifier"] for row in static["orderedBranches"]]):
        raise ValueError("Historical association scope differs")
    slc,wave,flux = collect(args.project,args.ifu,prior,np,fits)
    rows = measure(slc,wave,flux,np)
    previous = prior["common"]["measurement"]["centreOffsetsA"]["0"]["slices"]
    if rows["nominal"] != previous:
        raise ValueError("Original central measurement was not reproduced")
    repeated = measure(slc[::-1],wave[:,::-1],flux[:,::-1],np)
    if repeated != rows:
        raise ValueError("Alternate row order gives different results")
    report = {"ifu":args.ifu,"fourPoseRollupSha256":ROLLUP_PIN,"featureAirAngstrom":FEATURE,
              "bands":PROTOCOL,"priorIfuSha256":rollup["reportSha256"][leaf],
              "baselineReproduced":True,"reverseDetectorOrderingIdentical":True,
              "variantSlices":rows,"physicalSkyModelVerified":False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
    print(json.dumps({"ifu":args.ifu,"sliceCounts":{key:len(value) for key,value in rows.items()}}))


if __name__ == "__main__":
    main()
