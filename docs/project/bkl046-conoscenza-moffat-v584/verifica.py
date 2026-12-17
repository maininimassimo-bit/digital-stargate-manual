"""Verify the historical Moffat reports and replay their frozen pixel tests."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

CAPSULE = "8f70099108fc3a0ca90341f681eb5d9d763096af7528d4ec6043779a34f1ec60"
REPORTS = (
    (243,"Protocollo-integrazione-pixel-Moffat-v1.json","c68ae1bf0727e888e507710c2e10ecb194ffdbbfa8349223e011c3839e3e5a92"),
    (244,"Studio-integrazione-pixel-Moffat-v1.json","a7d2913094b47cfdda4132b8d006ecdefd3419c4bd432f9bcf449037cb197a86"),
    (245,"Verifica-integrazione-pixel-Moffat-v1.json","a8857cb34e58505e338f364c6c8bb790eda14febed8db49d42c06e2bd3b9b478"),
    (246,"Protocollo-raffinamento-Simpson-Moffat-v1.json","5cbbdc7b258e6264fbdbc2bb6e9abc71641b11d5911914de8705fe9f073b8d3c"),
    (247,"Studio-raffinamento-Simpson-Moffat-v1.json","e2d8fc941ccc9cf13994e09063f171a8cd525504df94ccf5254e28923bc22ee8"),
    (248,"Verifica-raffinamento-Simpson-Moffat-v1.json","9d548de943e17811d30b803e5d08ae1a556375e7a1ffbb851c86fdc7209595aa"),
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
                raise ValueError("Archive pin differs")
        with ZipFile(capsule) as z:
            index = {x["ordinal"]:x for x in json.loads(z.read("manifest.json"))["reports"]}
            for n,leaf,pin in REPORTS:
                if index[n]["filename"]!=leaf or index[n]["sha256"]!=pin:
                    raise ValueError("Ordinal mapping differs")
                data = z.read(f"objects/{pin}.json")
                if sha256(data).hexdigest()!=pin:
                    raise ValueError("Archive member differs")
                keep(root/leaf,data)
    result = []
    for _,leaf,pin in REPORTS:
        raw = (root/leaf).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"Original bytes differ: {leaf}")
        result.append(json.loads(raw))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--capsule",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    original, failed, old_review, refinement, refined, review = load(root,args.capsule)
    if (refinement["parentProtocolSha256"]!=REPORTS[0][2]
            or refinement["parentFailedReportSha256"]!=REPORTS[1][2]
            or refined["protocolSha256"]!=REPORTS[3][2]
            or original["cases"]!=refinement["cases"]
            or original["selectedIndependentSimpsonPixels"]!=refinement["selectedIndependentSimpsonPixels"]
            or original["absolutePixelToleranceElectrons"]!=refinement["absolutePixelToleranceElectrons"]):
        raise ValueError("Frozen dependency differs")
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    Path(np.__file__).resolve().relative_to(args.site.resolve())

    q,w = np.polynomial.legendre.leggauss(original["referenceOrder"])
    rules = {"gauss128":(q/2,w/2)}
    for n in sorted(set(original["simpsonSubintervals"]+refinement["simpsonSubintervals"])):
        x = np.linspace(-0.5,0.5,n+1)
        w = np.ones(n+1)
        w[1:-1:2] = 4
        w[2:-1:2] = 2
        rules[f"simpson{n}"] = x,w/(3*n)
    tolerance = original["absolutePixelToleranceElectrons"]
    previous_bad = []
    worst_archive_delta = max_old_step = max_new_step = max_new_method = 0.0
    count = 0
    for case, old_row, new_row in zip(original["cases"],failed["cases"],refined["cases"],strict=True):
        if case!=old_row["case"] or case["id"]!=new_row["caseID"]:
            raise ValueError("Case drift")
        alpha,beta,axis = (case[k] for k in ("alpha","beta","axisRatio"))
        theta = np.deg2rad(case["angleDegrees"])
        cos,sin = np.cos(theta),np.sin(theta)
        x0,y0 = np.asarray(original["geometry"])//2+case["phase"]
        old_max = 0.0
        for pixel,left,right in zip(original["selectedIndependentSimpsonPixels"],old_row["selectedPixels"],
                                    new_row["selectedPixels"],strict=True):
            if pixel!=left["pixel"] or pixel!=right["pixel"]:
                raise ValueError("Pixel drift")
            y,x = pixel
            results = {}
            for name,(offset,weight) in rules.items():
                dx = x+offset[None,:]-x0
                dy = y+offset[:,None]-y0
                major = dx*cos+dy*sin
                minor = -dx*sin+dy*cos
                density = (1+(major/alpha)**2+(minor/(alpha*axis))**2)**(-beta)
                scale = original["totalElectronsInfinitePlane"]*(beta-1)/(np.pi*alpha**2*axis)
                results[name] = float(weight @ density @ weight * scale)
            for record,names in ((left,("gauss128","simpson256","simpson512")),
                                 (right,("gauss128","simpson512","simpson1024"))):
                for name in names:
                    worst_archive_delta = max(worst_archive_delta,abs(results[name]-record[name]))
            old_max = max(old_max,abs(results["simpson256"]-results["simpson512"]))
            max_new_step = max(max_new_step,abs(results["simpson512"]-results["simpson1024"]))
            max_new_method = max(max_new_method,abs(results["gauss128"]-results["simpson1024"]))
            count += 1
        max_old_step = max(max_old_step,old_max)
        if old_max>tolerance:
            previous_bad.append({"caseID":case["id"],"check":"selectedSimpsonRefinementTolerance"})
    if (count!=review["selectedPixelsExactlyRecomputed"] or count!=108
            or previous_bad!=failed["failures"] or previous_bad!=old_review["failedChecks"]
            or len(previous_bad)!=review["originalFailuresPreserved"]
            or worst_archive_delta>1e-8 or max(max_new_step,max_new_method)>tolerance):
        raise ValueError("Historical selected-pixel conclusion differs")
    report = {"schema":"BKL046-historical-Moffat-replay-v1","historicalOrdinalBase":0,
              "archiveSha256":CAPSULE,"reports":[{"ordinal":n,"file":leaf,"sha256":pin} for n,leaf,pin in REPORTS],
              "selectedPixels":count,"cases":len(original["cases"]),"preservedFailures":previous_bad,
              "maxArchiveDifferenceElectrons":worst_archive_delta,
              "maxPreviousRefinementDifferenceElectrons":max_old_step,
              "maxNewRefinementDifferenceElectrons":max_new_step,"maxNewMethodDifferenceElectrons":max_new_method,
              "absoluteErrorCertified":False,"allFieldPixelsReplayed":False,"nativeCalls":0,"scientificClosures":0}
    out = (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    keep(root/"riscontro-v584.json",out)
    print(json.dumps({"sha256":sha256(out).hexdigest(),"pixels":count,"failures":len(previous_bad),
                      "maxArchiveDifferenceElectrons":worst_archive_delta,"newRefinementMax":max_new_step}))


if __name__ == "__main__":
    main()
