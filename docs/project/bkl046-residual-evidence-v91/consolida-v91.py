"""Reconcile BKL-046 v91 after both Omega comparisons have been verified."""
import base64
from copy import deepcopy
from hashlib import file_digest,sha256
import json
from pathlib import Path
from subprocess import check_output
from zipfile import ZipFile, ZIP_DEFLATED

base=Path(__file__).resolve().parent
h=Path(r"U:\coordinatore-r4-bkl046")
repo="maininimassimo-bit/digital-stargate-manual"
branch="docs/bkl046-spatial-stats-native-control-20261113"
previous=Path(r"O:\BKL046-rendiconto-v91-preparazione")
loss=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-perdite-v1")
fpr=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
factor=Path(r"O:\BKL046-UVIS-F814W-omega-fattoriale-v1")
stellar=Path(r"O:\BKL046-UVIS-F814W-omega-controlli-stellari-v1")
prefix="docs/project/"
remote_fpr=prefix+"bkl046-omega-uvis-f814w-dq256-wcs-v1/"
remote_loss=prefix+"bkl046-omega-uvis-f814w-dq256-perdite-v1/"
remote_stellar=prefix+"bkl046-omega-uvis-f814w-controlli-stellari-v1/"
remote_factor=prefix+"bkl046-omega-uvis-f814w-fattoriale-v1/"
remote_ledger=prefix+"bkl046-residual-evidence-v91/"
focus_axes=["SATURATION_BLEND/1","SATURATION_BLEND/4"]

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def data(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()

def gh(*args,payload=None):
    return json.loads(check_output(["gh","api",*args],input=payload))

def read(path):
    return json.loads(path.read_bytes())

def fetch(path,ref):
    obj=gh(f"repos/{repo}/contents/{path}?ref={ref}")
    if obj.get("encoding")!="base64":obj=gh(f"repos/{repo}/git/blobs/{obj['sha']}")
    return base64.b64decode(obj["content"])

def write(path,payload):
    with path.open("xb") as f:f.write(payload)

def audit_old():
    validated=read(previous/"fonti-verificate.json")
    old=read(previous/"previous/rendiconto.json")
    summary=read(previous/"previous/conoscenza.json")
    source_archive,=h.glob("*/BKL046-rendiconto-v90.zip")
    assert digest(source_archive)==validated["previousArchiveSha256"]
    with ZipFile(source_archive) as z:
        for leaf in ("rendiconto.json","conoscenza.json"):
            assert z.read(leaf)==(previous/"previous"/leaf).read_bytes()
    assert old["schema"]=="BKL046_RESIDUAL_EVIDENCE_APPENDIX_V90"
    assert old["coverage"]==validated["coverage"]
    assert len(old["axes"])==25 and all(row["open"] for row in old["axes"])
    assert len(old["ownerCriteria"])==19 and all(r["status"]=="NOT_YET_SATISFIED" for r in old["ownerCriteria"])
    for attr in ("finalKnowledgeAccepted","completeGithubTransferVerified","scientificClosuresAdded","nativeExecutionsAdded"):
        assert not old.get(attr)
    return validated,old,summary

def audit_report(folder, archive, signature, leaf):
    raw=(folder/leaf).read_bytes()
    assert digest(archive)==signature
    with ZipFile(archive) as z:assert z.read(leaf)==raw
    return raw

def main():
    manifest,old,known=audit_old()
    head=gh(f"repos/{repo}/commits/{branch}")["sha"]
    comparison="riscontro-confronto-omega.json"
    package=read(fpr/"custodia.json")
    assert fetch(remote_fpr+"custodia.json",head)==(fpr/"custodia.json").read_bytes()
    registered=audit_report(fpr,Path(package["physicalH"]),package["archiveSha256"],comparison)
    assert fetch(remote_fpr+comparison,head)==registered
    assert read(fpr/"esito-guest.json")["linuxGuestVerifiedRegisteredWcs"]
    cross=(factor/"riscontro-fattoriale-omega.json").read_bytes()
    cross_data=json.loads(cross)
    assert cross_data["caseCount"]==892 and not cross_data["scientificClosures"]
    assert cross_data["reportSha256"]["F0"]==digest(fpr/"riscontro-fotometria-control.json")
    assert cross_data["reportSha256"]["F256"]==digest(fpr/"riscontro-fotometria-candidate.json")
    lost_receipt=read(loss/"custodia.json")
    lost=audit_report(loss,Path(lost_receipt["physicalH"]),lost_receipt["archiveSha256"],"riscontro-perdita-supporto-omega.json")
    assert cross_data["lossSha256"]==sha256(lost).hexdigest()
    stars={}
    held=h/"DSG-Shared-BKL046-UVIS-F814W-omega-controlli-stellari-v1"
    for variant in ("archive","fpr"):
        record=read(stellar/f"custodia-{variant}.json")
        leaf=f"riscontro-controlli-stellari-{variant}.json"
        stars[variant]=audit_report(stellar,held/record["archive"],record["archiveSha256"],leaf)
    assert json.loads(stars["archive"])["selectionSha256"]==json.loads(stars["fpr"])["selectionSha256"]
    assert json.loads(stars["fpr"])["guestReceiptSha256"]==digest(fpr/"esito-guest.json")
    stellar_counts={variant:{role:sum(chip["anyFrameCoreClipped"][role] for chip in json.loads(body)["results"].values())
                    for role in ("control","candidate")} for variant,body in stars.items()}
    assert stellar_counts["archive"]==dict(control=863,candidate=863)
    frozen=manifest["completedPins"]
    prepared={key:(previous/"fonti"/(key+".json")).read_bytes() for key in frozen}
    for key,content in prepared.items():
        pin=frozen[key]
        assert sha256(content).hexdigest()==pin["reportSha256"]
        assert fetch(pin["path"],pin["commit"])==content
    raw_receipt=read(previous/"fonti/omega-wcs-archivio-custodia.json")
    archive_bytes=(previous/"fonti/omega-wcs-archivio.json").read_bytes()
    assert sha256(archive_bytes).hexdigest()==raw_receipt["reportSha256"]
    assert fetch(raw_receipt["path"],raw_receipt["commit"])==archive_bytes
    pins=dict(frozen,omegaArchivedWcs=raw_receipt,
        omegaRegisteredWcs=dict(commit=head,path=remote_fpr+comparison,
            archiveSha256=package["archiveSha256"],reportSha256=sha256(registered).hexdigest()),
        omegaMaskVeto=dict(path=remote_loss+"riscontro-perdita-supporto-omega.json",
            archiveSha256=lost_receipt["archiveSha256"],reportSha256=sha256(lost).hexdigest()),
        omegaPairedFactors=dict(path=remote_factor+"riscontro-fattoriale-omega.json",
            reportSha256=sha256(cross).hexdigest()))
    for variant,body in stars.items():
        item=read(stellar/f"custodia-{variant}.json")
        pins["omegaStellarCores_"+variant]=dict(path=remote_stellar+f"riscontro-controlli-stellari-{variant}.json",
            reportSha256=sha256(body).hexdigest(),archiveSha256=item["archiveSha256"])
    evidence=[]
    for id,p in pins.items():
        evidence.append(dict(id=id,level="scopedOfflineEvidence",axes=focus_axes,**p))
    ledger=deepcopy(old)
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_APPENDIX_V91",
        parentLedgerSha256=digest(previous/"previous/rendiconto.json"), evidence=ledger["evidence"]+evidence)
    for row in ledger["axes"]:
        if row["id"] in focus_axes:row["newEvidence"]=row["newEvidence"]+list(pins)
    for before,after in zip(old["axes"],ledger["axes"],strict=True):
        assert {k:v for k,v in before.items() if k!="newEvidence"}=={k:v for k,v in after.items() if k!="newEvidence"}
        assert after["newEvidence"][:len(before["newEvidence"])]==before["newEvidence"]
    assert ledger["coverage"]==old["coverage"] and ledger["ownerCriteria"]==old["ownerCriteria"]
    known.update(schema="BKL046_KNOWLEDGE_SUPPLEMENT_V91",parentLedger=dict(commit=manifest["previousCommit"],
            sha256=ledger["parentLedgerSha256"]), evidence=evidence,
        findings=dict(ngc2808MaskGatedMeasurements=10,omegaPairedCases=892,
             omegaWithinFivePct=cross_data["withinFivePct"],omegaTransientLikeControls=cross_data["controls"],
             omegaPairedScope=cross_data["domains"],omegaStellarCores=stellar_counts,scientificClosures=0))
    text=("# BKL-046 · Rendiconto v91 e supplemento alla conoscenza v1.171\n\n"
          "L'incremento riconcilia il ricalcolo delle maschere UVIS di NGC 2808 e le prove indipendenti in Omega Centauri. "
          "L'incrocio distingue le WCS d'archivio, le copie registrate su Gaia FPR e il bit DQ 256. "
          "Tutte le transizioni e le condizioni sono conservate.\n\n"
          "Restano aperti sette famiglie scientifiche, 25 assi e 19 criteri Owner. "
          "La messa in produzione, gli avvii nativi ammessi e la consegna finale restano da verificare.\n").encode()
    report={"README.md":text,"rendiconto.json":data(ledger),"conoscenza.json":data(known),"fonti.json":data(pins),
            "consolida-v91.py":Path(__file__).read_bytes()}
    full=dict(report)
    full.update({"parent/"+n:(previous/"previous"/n).read_bytes() for n in ("rendiconto.json","conoscenza.json")})
    full.update({"fonti/"+key+".json":value for key,value in prepared.items()})
    full.update({"fonti/omegaArchivedWcs.json":archive_bytes,"fonti/omegaRegisteredWcs.json":registered,
                 "fonti/omegaMaskVeto.json":lost,"fonti/omegaPairedFactors.json":cross})
    full.update({f"fonti/omegaStellarCores_{k}.json":v for k,v in stars.items()})
    folder=h/"DSG-Shared-BKL046-rendiconto-v91"
    folder.mkdir()
    target=base/"BKL046-rendiconto-v91.zip"
    with ZipFile(target,"x",ZIP_DEFLATED) as z:
        for name,raw in full.items():z.writestr(name,raw)
    with ZipFile(target) as z:
        assert z.namelist()==list(full) and all(z.read(n)==raw for n,raw in full.items())
    copy=folder/target.name
    write(copy,target.read_bytes())
    pin=digest(target)
    assert digest(copy)==pin
    receipt=data(dict(archive=copy.name,physicalH=str(copy),archiveKHostedO=str(target),
                      archiveSha256=pin,sourceCount=len(pins),reportSha256=sha256(report["rendiconto.json"]).hexdigest()))
    for directory in (base,folder):write(directory/"custodia-v91.json",receipt)
    report["custodia.json"]=receipt
    files={remote_ledger+name:raw for name,raw in report.items()}
    for name in ("README.md","verifica-perdita-supporto-omega.py","custodia.json","riscontro-perdita-supporto-omega.json"):
        files[remote_loss+name]=(loss/name).read_bytes()
    for name in ("verifica-fattoriale-omega.py","riscontro-fattoriale-omega.json"):
        files[remote_factor+name]=(factor/name).read_bytes()
    for name in ("README.md","verifica-controlli-stellari.py","centri-stellari-congelati.json",
                 "custodia-archive.json", "custodia-fpr.json",
                 "riscontro-controlli-stellari-archive.json","riscontro-controlli-stellari-fpr.json"):
        files[remote_stellar+name]=(stellar/name).read_bytes()
    query="mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid url}}}"
    request=dict(query=query,variables=dict(input=dict(branch=dict(repositoryNameWithOwner=repo,branchName=branch),
        expectedHeadOid=head,message=dict(headline="docs(BKL-046): reconcile UVIS saturation evidence in ledger v91"),
        fileChanges=dict(additions=[dict(path=p,contents=base64.b64encode(v).decode()) for p,v in files.items()]))))
    commit=gh("graphql","--input","-",payload=data(request))["data"]["createCommitOnBranch"]["commit"]
    assert gh(f"repos/{repo}/commits/{branch}")["sha"]==commit["oid"]
    assert all(fetch(path,commit["oid"])==raw for path,raw in files.items())
    print(json.dumps(dict(commit=commit, archiveSha256=pin, coverage=ledger["coverage"], sources=len(pins))))

if __name__=="__main__":
    main()

