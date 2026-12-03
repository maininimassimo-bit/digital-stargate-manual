from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile


INVENTORY_PIN="d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"
FAMILY_STATUS="INCOMPLETE_AS_RECORDED_IN_CURRENT_KNOWLEDGE"
VERSION=re.compile(r"Registro-requisiti-chiusura-v([0-9]+)\.json")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_original(package,row):
    name=f"objects/{row['sha256']}.json"
    raw=package.read(name)
    prefix=f"blob {len(raw)}\0".encode("ascii")
    git=hashlib.sha1(prefix)
    git.update(raw)
    require(len(raw)==row["bytes"] and digest(raw)==row["sha256"] and git.hexdigest()==row["gitBlob"],
            f"Historical original differs: {row['ordinal']}")
    return json.loads(raw)


def stable(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def summarize_ledger(record):
    rows=record["requirements"]
    keys={}
    metrics=("recordedStates","recordedRemaining","disposition","closureEvidence","authoritativeMatrixRowSha256")
    for row in rows:
        key=row["requirementId"]
        require(key not in keys,"Duplicate exact requirement identifier")
        keys[key]=tuple(digest(stable(row[value])) for value in metrics)
    require(len(keys)==4920 and all(row["status"]==FAMILY_STATUS for row in record["scientificFamilies"])
            and len(record["scientificFamilies"])==7 and record["completeStudy"] is False
            and record["activatedInPortal"] is False,"Unexpected historical scientific claim")
    return keys,metrics


def main():
    directory,capsule=map(Path,sys.argv[1:])
    with zipfile.ZipFile(capsule) as package:
        inventory=package.read("inventory.json")
        require(digest(inventory)==INVENTORY_PIN,"Historical inventory differs")
        rows=json.loads(inventory)["reports"]
        indexed={row["sha256"]:row for row in rows}
        residual=[row for row in rows if not row["exactPaths"]]
        require(len(indexed)==708 and len(residual)==36,"Unexpected historical set")
        ledgers={}
        studies=[]
        for row in residual:
            match=VERSION.fullmatch(row["name"])
            if match:
                version=int(match[1])
                require(version not in ledgers,"Duplicate ledger version")
                ledgers[version]=row
            else:
                record=read_original(package,row)
                require(type(record) is dict,"Unexpected historical study format")
                studies.append(dict(ordinal=row["ordinal"],bytes=row["bytes"],sha256=row["sha256"],
                  reviewHints=row["reviewHints"],topLevelFieldCount=len(record)))
        require(sorted(ledgers)==list(range(8,23)) and len(studies)==21,"Missing residual ledger or study")

        previous=None
        previous_pin=None
        history=[]
        study_groups=Counter(hint for row in studies for hint in row["reviewHints"])
        for version,row in sorted(ledgers.items()):
            document=read_original(package,row)
            parent_pin=document["parentLedger"]["sha256"]
            comparable=previous is not None
            if comparable:
                require(parent_pin==previous_pin and parent_pin in indexed,"Historical parent digest differs")
            current,metrics=summarize_ledger(document)
            changed={}
            if comparable:
                require(current.keys()==previous.keys(),"Exact requirement key set changed")
                changed={field:[key for key,current_row in current.items() if current_row[index]!=previous[key][index]]
                         for index,field in enumerate(metrics)}
            recorded=set(changed.get("recordedStates",[])+changed.get("recordedRemaining",[]))
            declared=set(document["changedRecordedStateOrRemainingRequirementIds"])
            evidence=document["requirementsWithDirectAttachedEvidence"]
            require(len(set(evidence))==len(evidence) and set(evidence)<=current.keys(),"Invalid direct evidence references")
            history.append(dict(version=version,bytes=row["bytes"],sha256=row["sha256"],parentLedgerSha256=parent_pin,
                exactRequirements=len(current),incompleteScientificFamilies=7,
                compareCounts={field:len(keys) for field,keys in changed.items()},
                declaredChangedStateOrRemaining=len(declared),reportedChangeSetMatchesObserved=(recorded==declared if comparable else None),
                parentFoundInInventory=parent_pin in indexed,
                directEvidenceRequirementCount=len(evidence),
                observedRecordedStateOrRemaining=sorted(recorded),
                declaredRecordedStateOrRemaining=sorted(declared)))
            previous=current
            previous_pin=row["sha256"]
            del document

    local=dict(schema="BKL046_V1146_LOCAL_RESIDUAL_PROVENANCE_V1",inventorySha256=INVENTORY_PIN,
               ledgerHistory=history,studies=studies,redistributionDecisionIssued=False)
    public=dict(schema=local["schema"],inventorySha256=INVENTORY_PIN,residualOriginals=len(residual),
                residualBytes=sum(row["bytes"] for row in residual),ledgerVersions=list(range(8,23)),
                registryBytes=sum(row["bytes"] for row in ledgers.values()),studyOrProtocolCount=len(studies),
                studyOrProtocolBytes=sum(row["bytes"] for row in studies),studyIndicators=dict(study_groups),
                studiesWithNoExistingIndicator=sum(not row["reviewHints"] for row in studies),
                verifiedExactParentLinks=sum(row["parentFoundInInventory"] for row in history[1:]),history=[{k:v for k,v in row.items()
                   if k not in ("observedRecordedStateOrRemaining","declaredRecordedStateOrRemaining")} for row in history],
                currentScientificClosureClaims=0,rawOriginalsPublished=False)
    for name,payload in (("riscontro-locale.json",local),("riscontro.json",public)):
        with (directory/name).open("x",encoding="utf-8",newline="\n") as out:
            json.dump(payload,out,indent=2,allow_nan=False)
            out.write("\n")


if __name__=="__main__":
    main()


