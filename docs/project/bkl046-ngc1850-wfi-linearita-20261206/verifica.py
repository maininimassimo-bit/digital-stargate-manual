"""Check whether the archived WFI flat exposures identify detector linearity."""
import csv
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
from statistics import median
import sys


def pinned(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def table(path,digest):
    return list(csv.DictReader(io.StringIO(pinned(path,digest).decode("utf-8-sig"))))


def main(root, output):
    directory=output.parent
    tpl=table(directory/"template.csv","76d0f445d4c4c5fcc79a2dcd6992f22d348e2e14533d2b4778392be085e4ed76")
    calib=table(directory/"cal.csv","b87d2597f9d88981f0471cb3d2c0ea66b71041dd91623e120b704be21d3c3fcb")
    assert len({r["dp_id"] for r in tpl})==len(tpl)==2239
    assert {r["dp_id"] for r in tpl if r["dp_cat"]=="CALIB"}=={r["dp_id"] for r in calib}
    keywords=("beta","linear","health","flatlamp")
    fields=("object","filter_path","origfile","ob_name","tpl_id","tpl_name")
    matches=[r for r in tpl if any(k in r.get(f,"").casefold() for k in keywords for f in fields)]
    health=Counter(r["tpl_start"] for r in matches)
    assert len(matches)==16 and len(health)==8 and set(health.values())=={2}
    assert {r["dp_type"] for r in matches}=={"BIAS"}
    rows=json.loads(pinned(root/"BKL046-NGC1850-WFI-guadagno-calibrazioni-20261206/riscontro-conferma.json",
                           "d4e76e5c2d0b145f4e1b0f703311c48ff8d74420fbfbd837bd3337cfa1446113"))["results"]
    groups=[]
    for night,chip in sorted({(r["night"],r["chip"]) for r in rows}):
        matched=[r for r in rows if (r["night"],r["chip"])==(night,chip) and r["usableTiles"]]
        assert len(matched)==2
        measurements=[]
        for r in matched:
            tiles=[t for t in r["tiles"] if "gainElectronPerADU" in t]
            rates=[(a/r["exposureSeconds"][0])/(b/r["exposureSeconds"][1])-1
                   for a,b in (t["rawSignalMeansADU"] for t in tiles)]
            levels=[v for t in tiles for v in t["rawSignalMeansADU"]]
            measurements.append(dict(pair=r["pair"],exposureSeconds=r["exposureSeconds"],tiles=len(tiles),
                                     meanSignalRangeADU=[min(levels),max(levels)],
                                     pairRateFractionalDifferenceMedian=median(rates),
                                     pairRateFractionalDifferenceRange=[min(rates),max(rates)],
                                     medianTransferGainElectronPerADU=r["gainQuartilesElectronPerADU"][1]))
        mean_gain=median(m["medianTransferGainElectronPerADU"] for m in measurements)
        delta_gain=(measurements[1]["medianTransferGainElectronPerADU"]-
                    measurements[0]["medianTransferGainElectronPerADU"])/mean_gain
        groups.append(dict(night=night,chip=chip,measurements=measurements,
                           fractionalDifferenceOfGainMedians=delta_gain))
    result=dict(schema="BKL046_WFI_ARCHIVE_LINEARITY_IDENTIFIABILITY_V1",
                archivePeriodUtc=["2002-09-10","2002-10-10"],allRawRows=len(tpl),
                calibrationRows=len(calib),rawCalibrationClasses=dict(sorted(Counter(r["dp_type"] for r in calib).items())),
                queryLimit=10000,healthMetadataMatches=len(matches),healthTemplates=len(health),
                healthMatchedTypes=["BIAS"],healthStartCounts=dict(sorted(health.items())),
                matchedFlatGroupDiagnostics=groups,independentIncidentLampFluxRecordedInTheseInputs=False,
                detectorResponseLinearityIdentified=False,absoluteHalphaFluxQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
