"""Reconcile overlapping historical audits and independently verify the v293/v294 bridge."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import json
from pathlib import Path
import subprocess
import sys


REPO="maininimassimo-bit/digital-stargate-manual"
HEAD="c7ea066d03fa2ec6856f0bc822c1b20f86d22e4c"
AUDITS={
 "storico":("bkl046-historical-ledger-v93-v270-audit-20261208",
            "123a729f1f7b6e322759083464a0090ee798ffa33d443a79742df788fc1b077a",
            "6ec511ed37f5fc01198cadd39e3c49ea647c432dac783316224ac84e8280d66b"),
 "ponte":("bkl046-knowledge-chain-v270-v293-bridge-20261208",
          "28d94845a0474525c988735e17437bd199e3f897f32b1d6ca2343533f2ef1991",
          "fcbbf22e9a0cd99173b4c64d324b503ada533ddc603aee170d7f45075cc6ded2"),
 "moderno":("bkl046-knowledge-chain-v294-v363-audit-20261208",
            "ad64af2a4742dbc14a26e8e0b41a0458df3263b0134ab2974d490d4dc6835e7b",
            "3e3fa9917a3b3cf44beb4dd3db7d58865fc511d60c075f654cc6ebaa2448d898"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def get(commit,path,expected):
    value=subprocess.run(["gh","api",f"repos/{REPO}/contents/{path}?ref={commit}"],capture_output=True,check=True,timeout=35)
    obj=json.loads(value.stdout)
    require(obj["type"]=="file" and obj["path"]==path and obj["size"]<=1024*1024,path)
    raw=base64.b64decode("".join(obj["content"].split()),validate=True)
    require((len(raw),sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest(),sha256(raw).hexdigest())
            ==(obj["size"],obj["sha"],expected),path)
    return raw


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def identity(row):
    return row["sha256"],row["gitBlob"],row["bytes"]


def pair(entry):
    return (entry["version"],entry["kind"])


def main(root,new):
    new_data=new.read_bytes()
    require(sha256(new_data).hexdigest()=="cd3eacebed53688519fc0083070566c0520a7117bc61ff2a375c990c316f7b5f","Latest raw audit pin")
    last=json.loads(new_data)
    require((last["topVersion"],last["oldestVerifiedVersion"],last["verifiedParentLinks"])==(389,294,95),
            "Latest verified interval")
    manifests={}
    reports={}
    remote=root/"remoto"
    remote.mkdir()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for label,(slug,manifest_pin,report_pin) in AUDITS.items():
            f=pool.submit(get,HEAD,"docs/project/"+slug+"/fonti.json",manifest_pin)
            r=pool.submit(get,HEAD,"docs/project/"+slug+"/riscontro.json",report_pin)
            manifest=f.result()
            report=r.result()
            for name,raw in ((label+"-fonti.json",manifest),(label+"-riscontro.json",report)):
                (remote/name).write_bytes(raw)
            manifests[label],reports[label]=json.loads(manifest),json.loads(report)
    old,mid,modern=(manifests[k] for k in ("storico","ponte","moderno"))
    ro,ri,rm=(reports[k] for k in ("storico","ponte","moderno"))
    require((ri["verifiedRemoteBlobs"],ri["knowledgePredecessors"],ri["ledgerPredecessors"])==(52,25,25),
            "Bridge audit scope")
    require((rm["remoteBlobCount"],rm["verifiedKnowledgePredecessors"],rm["verifiedLedgerPredecessors"])==(140,70,70),
            "Modern audit scope")
    require(ro["linkSummary"]=={"conoscenza":{"MATCHED":178},"rendiconto":{"MATCHED":178}},
            "Historical audit scope")
    raw_sets=[{pair(r):r for r in m["entries"]} for m in (old,mid,modern)]
    latest={(r["version"],key):r[field] for r in last["docPairs"]
            for key,field in (("conoscenza","knowledge"),("rendiconto","ledger"))}
    def overlaps(a,b,expected):
        shared=set(a)&set(b)
        require(len(shared)==expected and all(identity(a[k])==identity(b[k]) for k in shared),"Audit overlap")
        return [dict(version=v,kind=k,sha256=a[v,k]["sha256"]) for v,k in sorted(shared)]
    old_bridge=overlaps(raw_sets[0],raw_sets[1],2)
    recent_modern=overlaps(raw_sets[2],latest,140)
    anchors={pair(r):r for r in mid["anchors"]}
    require(all(identity(anchors[269,k])==identity(raw_sets[0][269,k])
                and identity(anchors[294,k])==identity(raw_sets[2][294,k]) for k in ("conoscenza","rendiconto")),
            "Bridge cross-archive anchors")
    current=tuple(latest[294,k] for k in ("conoscenza","rendiconto"))
    previous=tuple(raw_sets[1][293,k] for k in ("conoscenza","rendiconto"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        k,r,old_k,old_r=pool.map(lambda row:get(row.get("commit",mid["ref"]),row["path"],row["sha256"]),
                                (*current,*previous))
    require((json.loads(k)["parentSha256"],json.loads(r)["previousLedgerSha256"])
            ==(sha256(old_k).hexdigest(),sha256(old_r).hexdigest()) and
            json.loads(r)["knowledgeSha256"]==sha256(k).hexdigest() and
            json.loads(old_r)["knowledgeSha256"]==sha256(old_k).hexdigest(),"Direct 293 to 294 link")
    for name,value in (("conoscenza-v293.json",old_k),("rendiconto-v293.json",old_r),
                       ("conoscenza-v294.json",k),("rendiconto-v294.json",r)):
        (remote/name).write_bytes(value)
    all_pairs={}
    for items in (*raw_sets,latest):
        all_pairs.update(items)
    for row in old["historicalVariants"]:
        require(row["version"]==105 and row["commit"]=="3bec6c6628b34f7c98a8abc099d5d316b1b32084",
                "Historical v105 variant")
        all_pairs[pair(row)]=row
    planned={(n,k) for n in range(93,390) for k in ("conoscenza","rendiconto")}
    require(planned<=all_pairs.keys(),"Historical coverage gap")
    report=dict(schema="BKL046_KNOWLEDGE_CHAIN_COMPOSITE_V1",auditedRepo=REPO,sourceAuditHead=HEAD,
                oldestPairedVersion=93,latestPairedVersion=389,pairedVersions=len(planned)//2,
                previousAuditOverlaps=dict(oldToBridge=old_bridge,modernToLatest=len(recent_modern)),
                crossArchiveAnchorVersions=[269,294],directBridgeVerified=[293,294],
                historicalV105Preserved=old["historicalVariants"],
                latestAuditSha256=sha256(new_data).hexdigest(),publishedAuditPins=AUDITS,
                completeProjectTransferVerified=False,finalKnowledgeAccepted=False)
    (root/"riscontro-raccordo.json").write_bytes(encode(report))
    return report


if __name__=="__main__":
    print(main(*(Path(a) for a in sys.argv[1:]))["pairedVersions"])

