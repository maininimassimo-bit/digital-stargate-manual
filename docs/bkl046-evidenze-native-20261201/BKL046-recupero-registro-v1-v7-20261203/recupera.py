from collections import defaultdict
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


METADATA={
    "piano-completo.json":"cb30745073d1a69003e41b78da1948ef3093508b9a7ed5f97d3cf01b2827e90a",
    "indice.json":"337de0761a1e104da130c1bdef0300b5855789e32e3e745a240fe9cb0091d090",
    "inventario-trasporto.json":"48262824c9472647d47218c77e0fccc579ce04a9436e8219be42623bbf8b31e6",
}
AUDIT_MODULE="7412248dbf4caf94d09fee1ba753587d0283c1ee5d5ddcea05203a8bd9c36692"
NAME="BKL046-registro-v1-v7-originali.zip"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read_pin(path,pin):
    raw=Path(path).read_bytes()
    need(digest(raw)==pin,f"Frozen input differs: {Path(path).name}")
    return raw


def hash_file(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def member_info(name):
    info=ZipInfo(name,date_time=(2026,12,3,0,0,0))
    info.compress_type=ZIP_DEFLATED
    return info


def main():
    directory,corpus,archive,physical,mode=sys.argv[1:]
    directory,corpus,archive,physical=map(Path,(directory,corpus,archive,physical))
    need(mode in ("generate","verify"),"Expected generate or verify")
    audit_path=physical/"BKL046-provenienza-residui-storici-20261203"/"verifica.py"
    audit={"__name__":"audit_ledger"}
    exec(compile(read_pin(audit_path,AUDIT_MODULE),str(audit_path),"exec"),audit)
    source=corpus/"metadati-custodia"
    plan,index,inventory=(json.loads(read_pin(source/name,pin)) for name,pin in METADATA.items())
    plan_pin,index_pin,_=METADATA.values()
    need(index["fullPlanSha256"]==inventory["planSha256"]==plan_pin and inventory["indexSha256"]==index_pin,
         "Corpus metadata binding")
    aliases={row["name"]:row for row in plan["aliases"] if row["role"]=="v600-artifact"
             and re.fullmatch(r"Registro-requisiti-chiusura-v[1-7]\.json",row["name"])}
    names=[f"Registro-requisiti-chiusura-v{v}.json" for v in range(1,8)]
    need(set(names)==set(aliases),"Earlier ledger aliases incomplete")
    carriers={row["job"]:row for row in index["carriers"]}
    jobs={row["job"]:row for row in inventory["jobs"]}
    assets={row["name"]:row for row in inventory["assets"]}
    target_jobs=defaultdict(list)
    for name in names:
        alias=aliases[name]
        obj=alias["sha256"]
        need(plan["contents"][obj]["bytes"]==alias["bytes"],"Alias size differs")
        assigned=[row for row in plan["jobs"] if obj in row["items"]]
        need(len(assigned)==1 and assigned[0]["kind"]=="zip","Unexpected carrier assignment")
        target_jobs[assigned[0]["id"]].append(name)
    recovered={}
    for job,names_in_job in sorted(target_jobs.items()):
        asset_name,=jobs[job]["assetOrder"]
        filemeta,=carriers[job]["files"]
        asset=assets[asset_name]
        need(asset["sha256"]==filemeta["sha256"] and asset["bytes"]==filemeta["bytes"]
             and Path(asset_name).name==asset_name,"Carrier transport binding")
        path=corpus/"release-assets"/asset_name
        before=path.stat()
        need(before.st_size==asset["bytes"] and hash_file(path)==asset["sha256"],"Carrier file differs")
        with ZipFile(path) as package:
            for name in names_in_job:
                row=aliases[name]
                member=f"objects/{row['sha256']}"
                need(sum(info.filename==member for info in package.infolist())==1,"Duplicate carrier member")
                raw=package.read(member)
                need(len(raw)==row["bytes"] and digest(raw)==row["sha256"],"Restored original differs")
                recovered[name]=raw
        after=path.stat()
        need((after.st_size,after.st_mtime_ns)==(before.st_size,before.st_mtime_ns),"Carrier changed")

    report=[]
    previous=None
    previous_map=None
    for version,name in enumerate(names,1):
        raw=recovered[name]
        original=json.loads(raw)
        fields,_=audit["summarize_ledger"](original)
        if previous_map is not None:
            need(fields.keys()==previous_map.keys(),"Historical requirement identifiers differ")
        parent=original.get("parentLedger",{}).get("sha256")
        if version>=3:
            need(parent==previous,"Declared parent SHA-256 differs")
        else:
            need(parent is None,"Unexpected SHA-256 in earliest relationship")
        report.append(dict(version=version,bytes=len(raw),sha256=digest(raw),parentSha256=parent,
                           exactRequirements=len(fields),incompleteScientificFamilies=7))
        previous=digest(raw)
        previous_map=fields

    capsule=archive/"BKL046-conoscenza-capsula-autonoma-20261203"/"BKL046-v1146-708-originali.zip"
    with ZipFile(capsule) as package:
        raw_inventory=package.read("inventory.json")
        need(digest(raw_inventory)==audit["INVENTORY_PIN"],"Residual inventory differs")
        v8_rows=[row for row in json.loads(raw_inventory)["reports"] if row["name"]=="Registro-requisiti-chiusura-v8.json"]
        need(len(v8_rows)==1,"No unique v8 inventory row")
        v8=audit["read_original"](package,v8_rows[0])
    mapping,_=audit["summarize_ledger"](v8)
    need(mapping.keys()==previous_map.keys() and v8["parentLedger"]["sha256"]==previous,"v8 parent binding mismatch")
    state_changes={key for key,fields in mapping.items() if fields[:2]!=previous_map[key][:2]}
    declared=set(v8["changedRecordedStateOrRemainingRequirementIds"])
    need(state_changes==declared,"v8 documented change set differs")

    target=directory/NAME
    if mode=="generate":
        with ZipFile(target,"x") as box:
            for name in names:
                box.writestr(member_info(name),recovered[name])
    with ZipFile(target) as box:
        need(box.namelist()==names,"Recovery archive member set differs")
        for name in names:
            need(box.read(name)==recovered[name],"Recovery archive readback differs")
    output=dict(schema="BKL046_PRE_V8_LEDGER_LINEAGE_READBACK_V1",metadataSha256=METADATA,
                carrierFilesVerified=len(target_jobs),restoredVersions=report,predecessorFoundForV8=True,
                v8Sha256=v8_rows[0]["sha256"],v8ParentSha256=previous,v8ObservedStateOrRemainingChanges=len(state_changes),
                sha256LinksVerifiedV2ThroughV8=6,earliestWithoutDeclaredParentSha256=[1,2],
                recoveredBundle=dict(name=NAME,bytes=target.stat().st_size,sha256=hash_file(target)),
                scientificClosures=0,source="localVerifiedCorpus")
    raw=(json.dumps(output,indent=2,allow_nan=False)+"\n").encode()
    report_path=directory/"riscontro.json"
    if mode=="generate":
        with report_path.open("xb") as stream:
            stream.write(raw)
    need(report_path.read_bytes()==raw,"Recovery report differs")


if __name__=="__main__":
    main()

