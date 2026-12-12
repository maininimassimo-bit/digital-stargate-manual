"""Verify the four historical master-covariance reports and replay the counterexample."""
import argparse
from fractions import Fraction
from hashlib import file_digest, sha256
import json
from pathlib import Path
from statistics import mean, variance
from zipfile import ZipFile

CAPSULE_SHA256 = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
REPORTS = (
    (273,"Protocollo-identificabilita-master-covarianza-v1.json","29f63c13a743b748b3b47d433b8cf2e04b9d72590821207e228fbc5cb7b5d107"),
    (274,"Studio-identificabilita-master-covarianza-v1.json","5a9c1d87d0def42badaeeec1c5294aa34f6443b7b2c84d7bdd9c0a4e927949e5"),
    (275,"Verifica-identificabilita-master-covarianza-v1.json","b767594b9218eacbe316ed8293805806c4a5e03bbab938a9e674a3e53c961f67"),
    (276,"Verifica-riproduzione-master-covarianza-v1.json","9ad5969912e48484c397048ec89fcec2618ab5989af275a50005b3cbab2b47df"),
)


def keep(file, data):
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(data)
    if file.read_bytes()!=data:
        raise ValueError(f"Readback differs: {file.name}")


def read_reports(root, capsule):
    if capsule is not None:
        with capsule.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=CAPSULE_SHA256:
                raise ValueError("Historical archive changed")
        with ZipFile(capsule) as archive:
            rows = {r["ordinal"]:r for r in json.loads(archive.read("manifest.json"))["reports"]}
            for n, leaf, pin in REPORTS:
                if rows[n]["filename"]!=leaf or rows[n]["sha256"]!=pin:
                    raise ValueError("Historical report index changed")
                data = archive.read(f"objects/{pin}.json")
                if sha256(data).hexdigest()!=pin:
                    raise ValueError(f"Historical bytes differ: {leaf}")
                keep(root/leaf,data)
    result = []
    for _, leaf, pin in REPORTS:
        data = (root/leaf).read_bytes()
        if sha256(data).hexdigest()!=pin:
            raise ValueError(f"Report changed: {leaf}")
        result.append(json.loads(data))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capsule",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    plan, old, review, replay = read_reports(root,args.capsule)
    sx, sy = plan["geometry"]
    n = plan["framesPerEnsemble"]
    level = Fraction(plan["masterLevel"])
    amplitude = Fraction(plan["deltaAmplitude"])
    signs = plan["frameSigns"]
    if n!=len(signs) or set(signs)!={-1,1}:
        raise ValueError("Unexpected frame signs")
    ap = plan["aperture"]
    pixels = [(x,y) for y in range(sy) for x in range(sx)]
    mask = [i for i,(x,y) in enumerate(pixels)
            if ap["x0"]<=x<ap["x0"]+ap["width"] and ap["y0"]<=y<ap["y0"]+ap["height"]]
    patterns = ([1 for _ in pixels], [(-1)**(x+y) for x,y in pixels])
    if plan["spatialPatterns"]!=["constant","checkerboard"]:
        raise ValueError("Unexpected spatial patterns")
    masters, diagonals, aperture_vars = [],[],[]
    for pattern in patterns:
        frames = [[level+sign*amplitude*value for value in pattern] for sign in signs]
        master, diagonal = [], []
        for vals in zip(*frames,strict=True):
            master.append(mean(vals))
            diagonal.append(variance(vals)/n)
        diag = sum(diagonal[i] for i in mask)
        trace = [sum(frame[i] for i in mask) for frame in frames]
        masters.append(master)
        diagonals.append(diagonal)
        aperture_vars.append(variance(trace)/n)
    expected = [Fraction(x) for x in replay["exactApertureVariances"]]
    if (masters[0]!=masters[1] or diagonals[0]!=diagonals[1] or aperture_vars!=expected
            or diag!=Fraction(replay["exactDiagonalVariance"])
            or aperture_vars[0]/diag!=replay["exactConstantToDiagonalRatio"]
            or aperture_vars[0]!=Fraction(old["exactRationalApertureVariance"])
            or not review["floatingExactAssertionV1FailedPreserved"]):
        raise ValueError("Historical scientific result differs")
    output = {"schema":"BKL046-historical-master-covariance-replay-v1","historicalOrdinalBase":0,
              "archiveSha256":CAPSULE_SHA256,"reports":[{"ordinal":n,"file":leaf,"sha256":pin} for n,leaf,pin in REPORTS],
              "identicalMasterAndDiagonal":True,"apertureVariances":[str(v) for v in aperture_vars],
              "diagonalApertureVariance":str(diag),"ratio":int(aperture_vars[0]/diag),
              "populationUncertaintyValidated":False,"nativeCalls":0,"scientificClosures":0}
    data = (json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    keep(root/"riscontro-v583.json",data)
    print(json.dumps({"sha256":sha256(data).hexdigest(),"verifiedReports":len(REPORTS),"ratio":output["ratio"]}))


if __name__ == "__main__":
    main()
