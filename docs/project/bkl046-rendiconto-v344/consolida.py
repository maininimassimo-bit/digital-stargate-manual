"""Reconcile immutable evidence into the v344 ledger and knowledge continuation."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+"\n").encode()


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={}
    for source in pins:
        name=source["name"]
        assert name not in raw and source["file"]==name+".json"
        data=(root/"fonti"/source["file"]).read_bytes()
        header=f"blob {len(data)}\0".encode()
        assert (len(data),digest(data),sha1(header+data).hexdigest())==(
            source["bytes"],source["sha256"],source["gitBlob"]),name
        raw[name]=data
    rows={name:json.loads(data) for name,data in raw.items()}
    assert set(rows)=={"knowledge","ledger","provenance","r11","scm","gui","interattivo","psf","combined"}
    prior=rows["ledger"]
    assert rows["knowledge"]["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V343"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V343" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                  scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    provenance,r11,scm,gui,app,psf,combined=(rows[name] for name in
        ("provenance","r11","scm","gui","interattivo","psf","combined"))
    assert provenance["executableMembersMatchInstalled"] and not provenance["requiresReattestationForCurrentBytes"]
    assert not provenance["pixInsightStarted"] and not provenance["canonicalFilesChanged"]
    assert len(r11["results"])==2 and all(row["start"]["permitVerifiedByWitness"] and
                row["start"]["reservationRetained"] and not row["start"]["releaseSent"] for row in r11["results"])
    assert r11["canonicalRegistryAccesses"]==0 and not r11["pixInsightStarted"]
    assert scm["qualified"] and scm["deleted"] and scm["canonicalStillDisabled"]
    service=scm["serviceResult"]
    assert service["session"]==0 and service["restricted"] and service["actualStopDuringAccept"]
    assert not service["actualIssuerPermits"] and scm["pixInsightClosed"]
    assert gui["realQtWindow"] and not gui["nativeAdmission"] and not gui["pixInsightStarted"]
    assert app["results"]["controllerRefusedBeforeObserverOrClaim"] and app["results"]["nodeClaimOptionsIgnored"]
    assert app["results"]["nodeParentOptionsIgnored"] and not app["serviceStarted"] and not app["pixInsightStarted"]
    assert len(psf["breakpoints"])==26 and psf["scientificClosures"]==0 and psf["nativeExecutions"]==0
    assert combined["realQtWindow"] and combined["packageSha256"]==app["package"]
    assert combined["observerKeyDpapiFixture"] and combined["signed"]["releaseVerified"]
    assert combined["signed"]["operatorVaultReads"]==3 and combined["forgedWindow"]["closeVaultReads"]==0
    assert not any(combined[key] for key in ("issuerServiceTokenTested","canonicalRegistryAccessed","pixInsightStarted"))
    evidence=dict(
        installedR4=dict(archiveSha256=provenance["archiveSha256"],membersMatch=True,
                         witnessCoverageR11=2,canonicalAdmission=False),
        marsZtf=dict(packageSha256=app["package"],realQtWitness=True,replicaPermits=3,
                     forgedWindowRejectedBeforeSigning=True,session0ComponentsPassed=True,
                     fullServiceIssuerAndGuiCombined=False,operationalTrustAndSignatures=False,
                     productionAdmission=False,pixInsightStarted=False),
        scientificDiagnostics=dict(m20PairingBreakpoints=len(psf["breakpoints"]),caliper=psf["milestones"],
                                   scientificClosures=0,nativeExecutions=0),
        outstanding=["Full pairing of Session 0 issuer with the R3 graphical witness",
                     "Operative trust, signed reviews and deployment mandate for the exact subject",
                     "Admission and native orientation observations for Orion and M20",
                     "Seven scientific families, Owner criteria, final knowledge and full GitHub transfer"])
    knowledge=dict(rows["knowledge"],schema="BKL046_KNOWLEDGE_INCREMENT_V344",baseVersion=343,
                   parentSha256=digest(raw["knowledge"]),scientificClosures=0,finalKnowledgeAccepted=False,
                   incrementV344=evidence,sourcePinsV344=pins)
    data=encode(knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V344",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV344=dict(
                allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v344.json").write_bytes(data)
    (output/"rendiconto-v344.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
