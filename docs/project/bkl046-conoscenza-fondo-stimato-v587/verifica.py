"""Replay both estimated-background campaigns and prepare a portable dossier."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path,PureWindowsPath
import re
import sys
from zipfile import ZipFile

CAPSULE = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
EXPECTED_REPLACEMENTS = {292:1,293:1,296:3,299:3,300:1,303:2}
ABSOLUTE_WINDOWS_PATH = re.compile(r"^(?:[A-Za-z]:[\\/]|\\\\)")


def encode(data):
    return (json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def keep(path,data):
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    if path.read_bytes()!=data:
        raise ValueError(f"Readback differs: {path.name}")


def portable(value):
    count = 0

    def replace(node):
        nonlocal count
        if isinstance(node,str) and ABSOLUTE_WINDOWS_PATH.match(node):
            count += 1
            return PureWindowsPath(node).name
        if isinstance(node,dict):
            return {k:replace(v) for k,v in node.items()}
        if isinstance(node,list):
            return [replace(v) for v in node]
        return node

    return replace(value),count


def acquire(root,capsule):
    with capsule.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=CAPSULE:
            raise ValueError("Pinned archive differs")
    originals = root/"originali"
    originals.mkdir(exist_ok=True)
    records = []
    with ZipFile(capsule) as z:
        rows = {r["ordinal"]:r for r in json.loads(z.read("manifest.json"))["reports"]}
        for number in range(292,305):
            row = rows[number]
            filename,pin = row["filename"],row["sha256"]
            if Path(filename).name!=filename or not filename.endswith(".json"):
                raise ValueError("Unsafe member path")
            raw = z.read(f"objects/{pin}.json")
            if sha256(raw).hexdigest()!=pin:
                raise ValueError("Archive member differs")
            keep(originals/filename,raw)
            document,count = portable(json.loads(raw))
            if count!=EXPECTED_REPLACEMENTS.get(number,0):
                raise ValueError(f"Absolute path footprint differs for report {number}")
            data = encode(document) if count else raw
            leaf = f"{number}-portable-{filename}" if count else filename
            keep(root/leaf,data)
            records.append({"ordinal":number,"file":leaf,"sha256":sha256(data).hexdigest(),
                            "originalSha256":pin,"localPathsReplaced":count})
    keep(root/"manifest.json",encode({"archiveSha256":CAPSULE,"ordinalBase":0,"reports":records}))


def load(root):
    raw = (root/"manifest.json").read_bytes()
    manifest = json.loads(raw)
    if manifest["archiveSha256"]!=CAPSULE or manifest["ordinalBase"]!=0:
        raise ValueError("Archive context differs")
    if [r["ordinal"] for r in manifest["reports"]]!=list(range(292,305)):
        raise ValueError("Manifest coverage differs")
    records, pins = {}, {}
    for entry in manifest["reports"]:
        n,leaf = entry["ordinal"],entry["file"]
        if Path(leaf).name!=leaf:
            raise ValueError("Invalid manifest filename")
        data = (root/leaf).read_bytes()
        count = entry["localPathsReplaced"]
        if (sha256(data).hexdigest()!=entry["sha256"] or count!=EXPECTED_REPLACEMENTS.get(n,0)
                or (not count and entry["sha256"]!=entry["originalSha256"])):
            raise ValueError("Published report digest or scope differs")
        records[n] = json.loads(data)
        if portable(records[n])[1]:
            raise ValueError("Portable report retains an absolute path")
        pins[n] = entry["originalSha256"]
    return records,pins,sha256(raw).hexdigest()


def replay(np,plan,reference):
    y,x = np.indices(plan["geometry"])
    pos = plan["aperture"]
    ap = ((x>=pos["x0"])&(x<pos["x0"]+pos["width"])
          &(y>=pos["y0"])&(y<pos["y0"]+pos["height"]))
    symmetric = (x>=4)&(x<12)&(y>=4)&(y<12)&~ap
    asymmetric = (x<4)&(y>=6)&(y<10)
    n_ap = int(ap.sum())
    if (n_ap,int(symmetric.sum()),int(asymmetric.sum()))!=(16,48,16):
        raise ValueError("Aperture geometry differs")
    target = plan["knownTargetFluxElectrons"]
    base = plan["backgroundBaseElectrons"]+target/n_ap*ap
    n,count = plan["independentFramesPerDataset"],plan["datasetsPerRegime"]
    q = plan["intervals"]["criticalT7"]
    history = iter(reference["datasetMetrics"])
    hashes,summary = set(),{}
    worst = max_identity = 0.0
    for i,reg in enumerate(plan["regimes"]):
        expected = reg["expectedFluxOperatorMean"]
        sky = symmetric if reg["sky"]=="symmetric" else asymmetric
        scene = base+reg.get("gradientElectronsPerPixelX",0)*x
        if "contaminatedSkyPixels" in reg:
            scene.ravel()[np.flatnonzero(sky)[:reg["contaminatedSkyPixels"]]] += reg["contaminatingSignalElectrons"]
        if abs(scene[ap].sum()-n_ap*scene[sky].mean()-expected)>1e-10:
            raise ValueError("Noiseless operator expectation differs")
        flags = {"jointTargetCovered":0,"jointOperatorCovered":0,"separateTargetCovered":0,"separateOperatorCovered":0}
        for d in range(count):
            frames = []
            for f in range(n):
                seed = np.random.SeedSequence(plan["baseSeed"],spawn_key=(i,d,f))
                rng = np.random.Generator(np.random.PCG64DXSM(seed))
                if "readVariance" in reg:
                    image = rng.poisson(scene).astype(float)+rng.normal(0,np.sqrt(reg["readVariance"]),scene.shape)
                else:
                    image = scene+rng.normal(0,np.sqrt(reg["whiteVariance"]),scene.shape)
                    if "commonModeVariance" in reg:
                        image += rng.normal(0,np.sqrt(reg["commonModeVariance"]))
                hashes.add(sha256(image.astype("<f8",copy=False).tobytes()).hexdigest())
                frames.append(image)
            data = np.asarray(frames)
            ap_sum,sky_mean = data[:,ap].sum(axis=1),data[:,sky].mean(axis=1)
            flux = ap_sum-n_ap*sky_mean
            mean = float(flux.mean())
            joint = float(flux.var(ddof=1)/n)
            cov = float(np.cov(ap_sum,sky_mean,ddof=1)[0,1])
            separate = float((ap_sum.var(ddof=1)+n_ap**2*sky_mean.var(ddof=1))/n)
            max_identity = max(max_identity,abs(joint-(separate-2*n_ap*cov/n)))
            actual = next(history)
            if actual["regime"]!=reg["id"] or actual["dataset"]!=d:
                raise ValueError("Dataset order differs")
            for key,metric in (("meanFlux",mean),("jointVariance",joint),("separateVariance",separate),
                               ("apertureSkyCovariance",cov)):
                worst = max(worst,abs(metric-actual[key]))
            for name,var in (("joint",joint),("separate",separate)):
                for role,candidate in (("Target",target),("Operator",expected)):
                    key = f"{name}{role}Covered"
                    passed = bool(abs(mean-candidate)<=q*np.sqrt(var))
                    if passed!=actual[key]:
                        raise ValueError(f"Coverage differs for {reg['id']}, {d}, {key}")
                    flags[key] += passed
        expected_summary, = (r for r in reference["summaries"] if r["regime"]==reg["id"])
        if any(total!=expected_summary[key.removesuffix("Covered")+"Coverage"] for key,total in flags.items()):
            raise ValueError("Archived coverage count differs")
        summary[reg["id"]] = flags
    if next(history,None) is not None or worst>1e-8 or max_identity>1e-8 or len(hashes)!=plan["plannedIndependentFields"]:
        raise ValueError(f"Replay scope or precision differs: {worst}")
    return {"fieldCount":len(hashes),"datasetCount":len(plan["regimes"])*count,"coverage":summary,
            "worstMetricAbsoluteDifference":worst,"worstJointVarianceIdentityError":max_identity},hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--capsule",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.capsule:
        acquire(root,args.capsule)
    records,pins,manifest_pin = load(root)
    a,b = records[292],records[299]
    if (a["baseSeed"]==b["baseSeed"] or a["regimes"]!=b["regimes"]
            or records[293]["protocolSha256"]!=pins[292] or records[300]["protocolSha256"]!=pins[299]
            or b["parentDevelopmentProtocol"]["sha256"]!=pins[292]
            or b["parentDevelopmentReport"]["sha256"]!=pins[293]):
        raise ValueError("Campaign provenance differs")
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    Path(np.__file__).resolve().relative_to(args.site.resolve())
    dev,da = replay(np,a,records[293])
    val,db = replay(np,b,records[300])
    if da&db or len(da|db)!=records[303]["combinedUniqueDevelopmentAndVerificationFrameHashes"]:
        raise ValueError("The two campaigns are not disjoint")
    result = {"schema":"BKL046-historical-estimated-background-replay-v1","manifestSha256":manifest_pin,
              "development":dev,"separateVerification":val,"distinctRegeneratedFields":len(da|db),
              "originalReportsAvailableLocally":len(pins),"exactReportsPrepared":len(pins)-len(EXPECTED_REPLACEMENTS),
              "portableReportsPrepared":len(EXPECTED_REPLACEMENTS),"newIndependentFields":0,
              "nativeCalls":0,"scientificClosures":0}
    out = encode(result)
    keep(root/"riscontro-v587.json",out)
    print(json.dumps({"sha256":sha256(out).hexdigest(),"result":result}))


if __name__ == "__main__":
    main()
