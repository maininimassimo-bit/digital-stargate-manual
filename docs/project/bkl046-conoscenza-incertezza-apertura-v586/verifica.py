"""Replay both frozen aperture-uncertainty campaigns from their historical reports."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

CAPSULE = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
REPORTS = (
 (277,"Protocollo-incertezza-apertura-da-frame-v1.json","4677b4fa3b3727e53110103bc9ab25026c6cb369dc7471b303600580b350c9fa"),
 (278,"Protocollo-controlli-numerici-incertezza-v1.json","78307315c3347438293182bb868db51b656c054d01fec5bdca5bd6e448bc655c"),
 (279,"Studio-incertezza-apertura-da-frame-v1.json","5b4e7068740b2c83dffa9912f631d121f4043eea4db87c45464a237d7744bc57"),
 (280,"Verifica-incertezza-apertura-da-frame-v1.json","a326bd06f07d591feef67dd39aa6b44f45fc54c15f0e4126a975fd2f995464ce"),
 (281,"Verifica-riproduzione-incertezza-apertura-v1.json","6c5b968344293d429df18ab0fa24d93e2f7ac77393bbf80045392c114bc8e50c"),
 (282,"Interpretazione-comparatore-diagonale-v1.json","69d50482ff7f3496db7e7544b55a3437dd32adb829e53fe098465c52cfa4b4cd"),
 (283,"Registro-campi-incertezza-apertura-v1.json","e5333c2964ec80c97eba80538c21bd3a8b19e19802db42e56b3158e189a95ce2"),
 (284,"Protocollo-verifica-separata-incertezza-apertura-v1.json","15b6e6ddcdeb3fafbd9634df03878bddcb7263c43982806d4211fc386685314d"),
 (285,"Studio-verifica-separata-incertezza-apertura-v1.json","3952e2929e6556a7da9aae41c6a25ddb5a33dcac998a74f509c2f6db91c61ca5"),
 (286,"Verifica-verifica-separata-incertezza-apertura-v1.json","4ceeddd5142ff8392ff6d71bb2c81da0733f3e5062bd12ba58933094c9cdc370"),
 (287,"Verifica-riproduzione-verifica-separata-incertezza-v1.json","45c063e038471fdfce23f75b6846e19871e6ed85c3cb27413ece1fc54eaa0222"),
 (288,"Registro-campi-incertezza-apertura-v2.json","ca2daf8b89bce7604d8f9cc0d071672a32da15abe922477a1518006f0195551c"),
)


def keep(file,data):
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(data)
    if file.read_bytes()!=data:
        raise ValueError(f"Readback differs: {file.name}")


def load(root,capsule):
    if capsule:
        with capsule.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=CAPSULE:
                raise ValueError("Historical archive pin differs")
        with ZipFile(capsule) as z:
            index = {x["ordinal"]:x for x in json.loads(z.read("manifest.json"))["reports"]}
            for n,leaf,pin in REPORTS:
                if index[n]["filename"]!=leaf or index[n]["sha256"]!=pin:
                    raise ValueError("Ordinal mapping differs")
                data = z.read(f"objects/{pin}.json")
                if sha256(data).hexdigest()!=pin:
                    raise ValueError("Historical archive member differs")
                keep(root/leaf,data)
    result = {}
    for n,leaf,pin in REPORTS:
        raw = (root/leaf).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"Original bytes differ: {leaf}")
        result[n] = json.loads(raw)
    return result


def generate(np,plan,regime_index,dataset,frame,checker):
    settings = plan["regimes"][regime_index]
    seed = np.random.SeedSequence(plan["baseSeed"],spawn_key=(regime_index,dataset,frame))
    rng = np.random.Generator(np.random.PCG64DXSM(seed))
    shape = tuple(plan["geometry"])
    if "poissonMean" in settings:
        out = rng.poisson(settings["poissonMean"],shape).astype(float)
        if "readVariance" in settings:
            out += rng.normal(0,np.sqrt(settings["readVariance"]),shape)
        return out
    out = rng.normal(settings["mean"],np.sqrt(settings["whiteVariance"]),shape)
    if "commonModeVariance" in settings:
        out += rng.normal(0,np.sqrt(settings["commonModeVariance"]))
    if "checkerboardModeVariance" in settings:
        out += rng.normal(0,np.sqrt(settings["checkerboardModeVariance"]))*checker
    return out


def replay(np,plan,reference):
    truth = plan["signalElectronsPerPixel"]*np.prod(plan["geometry"])
    checker = np.fromfunction(lambda y,x:(-1.)**(x+y),plan["geometry"])
    n = plan["independentFramesPerDataset"]
    count = plan["datasetsPerRegime"]
    q = reference["studentQuantile"]
    worst, hashes, summaries = 0.0,set(),[]
    items = iter(reference["datasetMetrics"])
    for i,regime in enumerate(plan["regimes"]):
        ap_pass = diag_pass = 0
        for dataset in range(count):
            frames = np.asarray([generate(np,plan,i,dataset,k,checker) for k in range(n)])
            for field in frames:
                hashes.add(sha256(field.astype("<f8",copy=False).tobytes()).hexdigest())
            totals = (frames-plan["knownBackgroundElectrons"]).sum(axis=(1,2))
            value = float(np.mean(totals))
            ap = float(np.var(totals,ddof=1)/n)
            diag = float(np.var(frames,axis=0,ddof=1).sum()/n)
            covered = bool(abs(value-truth)<=q*np.sqrt(ap))
            diag_covered = bool(abs(value-truth)<=q*np.sqrt(diag))
            expected = next(items)
            if (expected["regime"]!=regime["id"] or expected["dataset"]!=dataset
                    or expected["apertureCovered"]!=covered or expected["diagonalCovered"]!=diag_covered):
                raise ValueError(f"Saved outcome differs in {regime['id']} dataset {dataset}")
            worst = max(worst,abs(value-expected["meanFlux"]),abs(ap-expected["apertureVarianceOfMean"]),
                        abs(diag-expected["diagonalVarianceOfMean"]))
            ap_pass += covered
            diag_pass += diag_covered
        old, = [r for r in reference["summaries"] if r["regime"]==regime["id"]]
        if (ap_pass,diag_pass)!=(old["apertureCoverageCount"],old["diagonalCoverageCount"]):
            raise ValueError("Coverage total differs")
        summaries.append({"regime":regime["id"],"datasets":count,"apertureCovered":ap_pass,"diagonalCovered":diag_pass})
    if next(items,None) is not None or worst>1e-8 or len(hashes)!=plan["plannedIndependentFields"]:
        raise ValueError(f"Replay scope or precision differs: {worst}")
    return {"fieldCount":len(hashes),"worstMetricAbsoluteDifference":worst,"coverage":summaries},hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--capsule",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    records = load(root,args.capsule)
    pins = {n:pin for n,_,pin in REPORTS}
    development,separate = records[277],records[284]
    accounting = records[288]
    if (development["baseSeed"]==separate["baseSeed"] or development["regimes"]!=separate["regimes"]
            or records[279]["protocolSha256"]!=pins[277] or records[285]["protocolSha256"]!=pins[284]
            or records[279]["numericalProtocolSha256"]!=pins[278] or records[285]["numericalProtocolSha256"]!=pins[278]
            or separate["parentDevelopmentReport"]["sha256"]!=pins[279]
            or accounting["previousAccounting"]["sha256"]!=pins[283]):
        raise ValueError("Campaign provenance differs")
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    Path(np.__file__).resolve().relative_to(args.site.resolve())
    dev, dev_hashes = replay(np,development,records[279])
    hold, hold_hashes = replay(np,separate,records[285])
    if dev_hashes & hold_hashes or len(dev_hashes|hold_hashes)!=accounting["uniqueFrameByteHashes"]:
        raise ValueError("Verification fields are not distinct from development")
    report = {"schema":"BKL046-historical-aperture-replay-v1","historicalOrdinalBase":0,
              "archiveSha256":CAPSULE,"reports":[{"ordinal":n,"file":leaf,"sha256":pin} for n,leaf,pin in REPORTS],
              "development":dev,"separateVerification":hold,"distinctRegeneratedFields":len(dev_hashes|hold_hashes),
              "newIndependentNoiseFields":0,"nativeCalls":0,"scientificClosures":0,
              "independentRealObservations":False,"numpy":np.__version__}
    out = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    keep(root/"riscontro-v586.json",out)
    print(json.dumps({"sha256":sha256(out).hexdigest(),"development":dev,"verification":hold}))


if __name__ == "__main__":
    main()
