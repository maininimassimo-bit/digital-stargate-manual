"""Reconstruct BKL-046 knowledge increments from immutable GitHub objects."""
import base64
from hashlib import sha1,sha256
import json
from pathlib import Path,PurePosixPath
import re
import subprocess
import sys


REPO="maininimassimo-bit/digital-stargate-manual"
REVISIONS={
    318:("c63843d5ec0f66cb165da4ddf2f4e2e99df39457",
         "a42b5a54685984e2939871dc1de7f8554e7d8806299cc636f8e41b13f32500a0",
         "923b4c622891d0a0095f0e893540439a25350366f840191e8f56d74bc34c1705"),
    319:("4f0f6ad077ac68fc030a74c1853b2e23590d4850",
         "c72057a239346768b5e65737dbded15b5db86c27ddef88db8e3a6ed5b4574588",
         "78b959df136947f34604da980af663632e37acca3baab011f9f98b55351e2efa"),
    320:("f8818415b8a1f3fe0f1d227549ac9ef2fc645853",
         "9e8376e4da6171c3dbde165de1b213c44c84fa6372d88abdb475e7405a1c443d",
         "e501da2828c95b57b5ec77a78b1f3ba686d921a5a1125970ebe8b9f225d111e0"),
    321:("ca622c55ee01343405d2c890644f1645113e729f",
         "54d17d4f21ea789cdbe24af0aaab46d7192252e22a14afddf2b0525d9ffaf3d8",
         "e3adf15d6930505563c5c5221ab186414f8c58b155dbbebbdf0711a23851c18a"),
}
REVISIONS[322]=("8cab133b5ebc57253892203ec02a78ed3ca62905",
                "798abe3ab32745676cb89b30addf090380d9feaecb1083a21894734e240cdb26",
                "d7dc3c9d0b3d189207fd8d8207f4fdd1d007c846198bda8a597d8c919bb9d0b8")
PATTERN=re.compile(r"^[A-Za-z0-9._/-]+$")


def need(condition,message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def unique(items):
    result={}
    for key,value in items:
        need(key not in result,"DUPLICATE_JSON:"+key)
        result[key]=value
    return result


def main(work):
    work.mkdir(parents=False,exist_ok=False)
    downloads={}
    fixtures={}

    def fetch(commit,relative,expected=None):
        path=PurePosixPath(relative)
        need(re.fullmatch(r"[a-f0-9]{40}",commit) is not None and PATTERN.fullmatch(relative)
             and not path.is_absolute() and ".." not in path.parts and relative.startswith("docs/project/"),
             "SOURCE_REFERENCE")
        key=commit,relative
        if key not in downloads:
            proc=subprocess.run(["gh","api",f"repos/{REPO}/contents/{relative}?ref={commit}"],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,check=False)
            need(proc.returncode==0,"REMOTE_SOURCE:"+relative)
            value=json.loads(proc.stdout,object_pairs_hook=unique)
            need(value["encoding"]=="base64" and value["path"]==relative and value["type"]=="file","REMOTE_TYPE")
            raw=base64.b64decode("".join(value["content"].split()),validate=True)
            blob=sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
            need(len(raw)==value["size"] and blob==value["sha"],"REMOTE_GIT_BLOB:"+relative)
            downloads[key]=raw
            fixtures[key]=dict(commit=commit,path=relative,gitBlobSha1=blob,bytes=len(raw),sha256=digest(raw))
        raw=downloads[key]
        if expected is not None:
            need(re.fullmatch(r"[a-f0-9]{64}",expected) and digest(raw)==expected,"PINNED_REMOTE_SOURCE:"+relative)
        return raw

    parent_ledger=None
    parent_knowledge=None
    versions=[]
    for number,(commit,know_pin,ledger_pin) in REVISIONS.items():
        name=f"bkl046-rendiconto-v{number}"
        prefix="docs/project/"+name
        base=work/name
        sources=base/"fonti"
        sources.mkdir(parents=True)
        fetch(commit,prefix+"/README.md")
        py=fetch(commit,prefix+"/consolida.py")
        manifest=fetch(commit,prefix+"/fonti.json")
        (base/"consolida.py").open("xb").write(py)
        (base/"fonti.json").open("xb").write(manifest)
        inputs=json.loads(manifest.decode("utf-8-sig"),object_pairs_hook=unique)
        for key,locator in inputs.items():
            if number >= 322:
                need(set(locator)=={"commit","path","sha256"},"LOCATOR_FIELDS")
                revision,relative,expected=(locator[field] for field in ("commit","path","sha256"))
            else:
                revision,relative,expected=locator
            need(re.fullmatch(r"[A-Za-z0-9_-]+",key) is not None,"SOURCE_KEY")
            if not relative.startswith("docs/project/"):
                relative="docs/project/"+relative
            raw=fetch(revision,relative,expected)
            (sources/(key+".json")).open("xb").write(raw)
            if key=="ledger" and parent_ledger is not None:
                need(raw==parent_ledger,"PARENT_LEDGER_BYTES")
            if key=="knowledge" and parent_knowledge is not None:
                need(raw==parent_knowledge,"PARENT_KNOWLEDGE_BYTES")
        output=base/"ricostruiti"
        proc=subprocess.run([sys.executable,"-I","-S","-B",str(base/"consolida.py"),str(base),str(output)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120,check=False)
        if proc.returncode:
            raise RuntimeError(f"RECONSTRUCTION:{number}\n{proc.stderr.decode(errors='replace')}")
        finals={}
        for filename,pin in ((f"conoscenza-v{number}.json",know_pin),(f"rendiconto-v{number}.json",ledger_pin)):
            expected=fetch(commit,prefix+"/finali/"+filename,pin)
            actual=(output/filename).read_bytes()
            need(actual==expected,"REMOTE_READBACK_MISMATCH:"+filename)
            finals[filename]=actual
        parent_knowledge,parent_ledger=finals.values()
        ledger=json.loads(parent_ledger)
        know=json.loads(parent_knowledge)
        need(ledger["knowledgeSha256"]==digest(parent_knowledge)
             and know["parentSha256"]==(inputs["knowledge"]["sha256"] if number >= 322 else inputs["knowledge"][2])
             and ledger["previousLedgerSha256"]==(inputs["ledger"]["sha256"] if number >= 322 else inputs["ledger"][2])
             and len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"])
             and len(ledger["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]),
             "DEPLOYMENT_SCOPE:"+str(number))
        versions.append(dict(version=number,commit=commit,sources=len(inputs),
                             knowledgeSha256=know_pin,ledgerSha256=ledger_pin,identicalReconstruction=True))
    return dict(schema="BKL046_REMOTE_KNOWLEDGE_CHAIN_READBACK_V318_V322",repository=REPO,
                reconstructed=versions,files=list(fixtures.values()),distinctRemoteObjects=len(fixtures),
                totalBytes=sum(item["bytes"] for item in fixtures.values()),priorAnchorVersion=317,
                completeLegacyCapsuleReadback=False,finalBaselineQualified=False,
                scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
