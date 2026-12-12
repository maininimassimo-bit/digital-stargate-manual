"""Summarize the pinned HST science catalogue and independent MAST controls."""
import hashlib
import json
from pathlib import Path
import sys

PIN = "f1052170fe1b68905dd13cb68b6270c1ab36672203784d5a4c492ef933bbc81a"


def read(path):
    raw=path.read_bytes()
    return json.loads(raw),hashlib.sha256(raw).hexdigest()


def main():
    directory, output = map(Path,sys.argv[1:])
    catalog,digest=read(directory/"risposta.json")
    if digest!=PIN or catalog["totalResults"]!=1119 or len(catalog["results"])!=1119:
        raise ValueError("Current HST catalogue differs from frozen copy")
    cutoff="2026-12-05T10:00:00"
    releases=[r["sci_data_set_name"] for r in catalog["results"]
              if r["sci_aec"]=="S" and r["sci_release_date"] and "2026-12-05"<=r["sci_release_date"]<=cutoff]
    names=("F656N-all-columns","F656N-count","F656N-known-UVIS1","F656N-sample",
           "F606W-positive","official-example","controllo-notebook-STScI")
    requests={}
    for name in names:
        trial, trial_sha = read(directory/(name+".json"))
        if trial["status"]!="ERROR" or trial.get("data"):
            raise ValueError(f"{name}: outcome changed")
        requests[name]={"outcome":"SERVICE_ERROR","responseSha256":trial_sha}
    control, control_sha=read(directory/"controllo-invoke-risoluzione-nome.json")
    if not any(" ".join(row["canonicalName"].split())=="NGC 6440" for row in control["resolvedCoordinate"]):
        raise ValueError("Name lookup control differs")
    report={"schema":"BKL046_F656N_PSF_SERVICE_AND_HST_FALLBACK_V2","psfRequests":requests,
            "nameLookupControl":{"resolved":"NGC 6440","responseSha256":control_sha},
            "hstCatalogueSha256":digest,"hstIdenticalToPreviousSnapshot":True,"hstDatasets":1119,
            "scientificDatasets":sum(r["sci_aec"]=="S" for r in catalog["results"]),
            "publicReleaseOnRecordedDayBeforeCutoff":sorted(releases),"cutoffUtc":cutoff,
            "newPairsQualified":0,"scientificClosures":0}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,sort_keys=True,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
