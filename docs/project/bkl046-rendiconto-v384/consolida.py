"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "43d465abf01c85c793dbe41f9ac97e2d826c3d983803aae2309e4f128799b922"
PARENT = ("fe43a04c8b8a7bd77930fb08d3f05b66df1ee86776111a212ae07446dc8cc9e7",
          "3f6fafa997937e16c723012ad2915d10a3eaa3b1661c145a3e343a43b06be570")
COVERAGE = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()


def load(root):
    raw = (root/"fonti.json").read_bytes()
    require(sha(raw)==PIN, "Source manifest changed")
    manifest = json.loads(raw)
    pins = {}
    content = {}
    for entry in manifest["files"]:
        file = entry["file"]
        raw = (root/"fonti"/file).read_bytes()
        blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        require(file not in pins and (len(raw),sha(raw),blob)==(entry["bytes"],entry["sha256"],entry["gitBlob"]), file)
        pins[file] = entry
        content[file] = raw
    lineage = manifest["lineage"]
    require(len(pins)==37 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v383/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v383/")), "Parent archive verification")
    return manifest, pins, content



SUFFIX = "-20261209/"
def record(files, folder, name="riscontro.json"):
    return json.loads(files[folder+SUFFIX+name])

def main(root, output):
    manifest, pins, files = load(root)
    k_raw, r_raw = (files["v383/"+name] for name in ("conoscenza-v383.json","rendiconto-v383.json"))
    require((sha(k_raw),sha(r_raw))==PARENT,"Parent file pins")
    k,r=json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V383" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V383"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"]
            and not r["completeGithubTransferVerified"],"Parent state")
    require(len(r["axes"])==25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open rows")

    gaussian=record(files,"gaiaxp-acs-calspec-spectral-resolution-sensitivity")
    model=record(files,"gaia-dr4-acs-calspec-forward-model")
    observed=record(files,"gaia-dr4-acs-observed")
    covariance=record(files,"gaia-dr4-acs-covariance")
    station=record(files,"r18-r2-private-station-live-v5","riscontro-live.json")
    require(all(report["nativeExecutions"]==report["scientificClosures"]==0
                for report in (gaussian,model,observed,covariance)),"Science disposition")
    require(not gaussian["instrumentSpecificGaiaLsfReproduced"] and not model["observedGaiaDR4Used"]
            and observed["observedGaiaDR4Used"] and not observed["calibrationIndependentlyEstablished"]
            and not covariance["simulationModelAndCalspecUncertaintyIncluded"] and not covariance["acsSystematicsIncluded"],
            "Gaia scopes")
    require(covariance["modelReportSha256"]==sha(files["gaia-dr4-acs-calspec-forward-model"+SUFFIX+"riscontro.json"]),
            "Covariance model provenance")
    narrow={}
    name="F658N/F660N"
    for star in ("GD71","GD153"):
        m=model["summary"][star]["ratios"][name]
        o=observed["summary"][star]["ratios"][name]
        c=covariance["summary"][star]["ratios"][name]
        require(abs(o["observedGaiaDR4"]-c["observed"])<1e-14 and m["officialSimulationDR4"]==c["prediction"]
                and abs(c["sigmaMc"]/c["sigmaFull"]-1)<0.015,"Gaia replay consistency")
        narrow[star]=dict(dr3Observed=o["observedGaiaDR3"],dr4Observed=o["observedGaiaDR4"],
                          dr4Model=c["prediction"],formalPctSigma=c["pctSigmaFull"],
                          modelMinusObservedInFormalSigma=c["modelResidualOverObservedFormalSigma"])
    require(station["retainedRuntimeReadbackMatched"] and station["restrictedSameChildStationAndLibrariesPassed"]
            and station["brokerTerminal"]["exitCode"]==0 and station["fixtureStationsRetired"]==2
            and station["signatures"]==station["nativeExecutions"]==0 and not station["productionQualified"],
            "Private station scope")
    bound=[row["proof"] for row in station["childAttestation"] if row["profile"]=="restricted" and row["station"]=="roleGranted"]
    require(len(bound)==1 and bound[0]["userObjectsVerified"] and not bound[0]["activeInputDesktop"]
            and bound[0]["nativeLibraries"]=={"gdi32.dll":0,"ole32.dll":0},"Same restricted child")
    notes={
        "FILTER_COLOR/1":"Twelve fixed ACS exposures for two spectral standards quantify the response of broad-to-narrow and narrow-to-narrow ratios to Gaia release and response model. Absolute aperture calibration and real controls beyond the two standards remain open.",
        "FILTER_COLOR/4":"DR4 observed and official simulation constrain the comparison on GD71 and GD153. The two standards do not cover general source spectral or background variation.",
    }
    axes=[dict(row,additionalEvidenceV384=dict(note=notes[row["id"]],statusChanged=False))
          if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV384" in row}==notes.keys(),"Science-axis binding")
    evidence=dict(sourceManifestSha256=PIN,parentArchive=manifest["parentArchive"],
                  sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                  publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,
                  gaiaNarrowRatios=narrow,totalUncertaintyEstablished=False,
                  privateStation=dict(restrictedSameChild=True,brokerExit=0,retired=2,productionQualified=False),
                  nativeExecutions=0)
    knowledge=dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V384",baseVersion=383,
                   parentSha256=sha(k_raw),incrementV384=evidence)
    data=encode(knowledge)
    ledger=dict(r,schema="BKL046_RESIDUAL_LEDGER_V384",knowledgeSha256=sha(data),
                previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV384=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV384"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v384.json").write_bytes(data)
    (output/"rendiconto-v384.json").write_bytes(encode(ledger))

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))