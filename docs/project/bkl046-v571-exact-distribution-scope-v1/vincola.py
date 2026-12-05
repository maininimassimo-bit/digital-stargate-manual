from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath
from shutil import copyfileobj
import sys
from tempfile import TemporaryFile
from zipfile import ZipFile

CAPSULE="16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
KNOWLEDGE="7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e"
REGISTRY="a93cc095ea867adb5be3c0d94abc8c1d10dfce21067c50825d7cfb8a872677d2"
AUDIENCE="5bc9d83a997f45459af623538ba9cb9f3f9fd41530d798976fb8c77a36796384"
KNOWLEDGE_NAME="objects/Conoscenza-PixInsight-v1.146.json"
ESA_PRODUCTS={
 "a8851494610614b3fbb5606b2f6795186331466834a2cdc1f0b12fb51b961a03",
 "5ce3f1bba76a21f8ea598118506254165c24688551974e7c969e8eaf0c36435a",
 "e189c2332c157891702c40c213dc7bc60ed73cb5e9f8fc6e37f6a4bac25a35b3",
 "16730c30c7a9d4bba6ec75792ac440abf1b02b55d707da18058cd6f44fc79675"}


def sha(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def freeze(path, value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as target:
            target.write(data)


def members(archive):
    entries=sorted(archive.infolist(),key=lambda r:r.filename)
    if len({entry.filename for entry in entries})!=len(entries):
        raise ValueError("Repeated archive member")
    for entry in entries:
        name=PurePosixPath(entry.filename)
        if name.is_absolute() or any(part in ("..",".") for part in name.parts) or "\\" in entry.filename:
            raise ValueError("Unexpected archive path")
        if not entry.is_dir():
            yield entry


def hash_interval(handle,low,high):
    handle.seek(low)
    remaining=high-low
    digest=sha256()
    while remaining:
        block=handle.read(min(remaining,1024*1024))
        if not block:
            raise ValueError("Premature end of knowledge range")
        digest.update(block)
        remaining-=len(block)
    return digest.hexdigest()


def register_nested(buffer,parent,nested,depth=1):
    if depth>8:
        raise ValueError("Unexpected nested archive depth")
    with ZipFile(buffer) as archive:
        for entry in members(archive):
            with archive.open(entry) as stream:
                if entry.filename.lower().endswith((".zip",".npz")):
                    data=stream.read()
                    checksum=sha256(data).hexdigest()
                    child=BytesIO(data)
                else:
                    child=None
                    checksum=file_digest(stream,"sha256").hexdigest()
            unit=dict(id=f"nested/{len(nested)+1:04}",parent=parent,member=entry.filename,
                      bytes=entry.file_size,sha256=checksum,
                      sourceHint="ESA_GAIA_DR3_PINNED_OBJECT" if checksum in ESA_PRODUCTS else None)
            nested.append(unit)
            if child is not None:
                register_nested(child,unit["id"],nested,depth+1)


def main():
    base,capsule,registry,audience=map(Path,sys.argv[1:])
    for p,expected in ((capsule,CAPSULE),(registry,REGISTRY),(audience,AUDIENCE)):
        if sha(p)!=expected:
            raise ValueError(f"Input differs: {p}")
    source=json.loads(registry.read_bytes())
    observed=json.loads(audience.read_bytes())
    if source["knowledgeSha256"]!=KNOWLEDGE or source["clearanceEstablished"] or observed["authorizesUpload"]:
        raise ValueError("Inputs assert an unexpected release state")
    top,nested,sections,reports=[],[],[],[]
    with ZipFile(capsule) as archive,TemporaryFile(dir=base) as knowledge:
        for entry in members(archive):
            unit=f"capsule/{len(top)+1:03}"
            with archive.open(entry) as stream:
                if entry.filename==KNOWLEDGE_NAME:
                    copyfileobj(stream,knowledge,1024*1024)
                    checksum=hash_interval(knowledge,0,entry.file_size)
                    if checksum!=KNOWLEDGE or entry.file_size!=1153824341:
                        raise ValueError("Knowledge payload differs")
                    knowledge_id=unit
                elif entry.filename.lower().endswith((".zip",".npz")):
                    buffer=stream.read()
                    checksum=sha256(buffer).hexdigest()
                    register_nested(BytesIO(buffer),unit,nested)
                else:
                    checksum=file_digest(stream,"sha256").hexdigest()
            top.append(dict(id=unit,member=entry.filename,sha256=checksum,bytes=entry.file_size))
        if len(top)!=32 or {u["sha256"] for u in nested}&ESA_PRODUCTS!=ESA_PRODUCTS:
            raise ValueError("Unexpected top-level or ESA leaf inventory")
        cursor=0
        for row in [source["prefix"],*source["sections"]]:
            lo,hi=row["start"],row["endExclusive"]
            if lo!=cursor or not lo<hi<=1153824341 or hash_interval(knowledge,lo,hi)!=row["sha256"]:
                raise ValueError("Contiguous section coverage changed")
            sections.append(dict(id=f"knowledge-range/{len(sections):03}",parent=knowledge_id,
                label=row.get("section","prefix"),start=lo,endExclusive=hi,sha256=row["sha256"]))
            cursor=hi
        if cursor!=1153824341 or len(sections)!=142:
            raise ValueError("Incomplete coverage of knowledge bytes")
        last=0
        for row in source["embedded"]:
            lo,hi=row["start"],row["endExclusive"]
            parents=[p for p in sections if p["start"]<=lo and hi<=p["endExclusive"]]
            if not (last<=lo<hi<=cursor and len(parents)==1 and hash_interval(knowledge,lo,hi)==row["sha256"]):
                raise ValueError("Embedded report alignment differs")
            reports.append(dict(id=f'embedded/{row["ordinal"]:03}',parent=parents[0]["id"],
                start=lo,endExclusive=hi,sha256=row["sha256"],reviewQueue=row["queue"]))
            last=hi
        if len(reports)!=708 or len({r["id"] for r in reports})!=708:
            raise ValueError("Embedded report roster differs")
    scope=dict(schema="BKL046_V571_EXACT_DISTRIBUTION_SCOPE_V1",
        capsuleSha256=CAPSULE,capsuleBytes=capsule.stat().st_size,
        knowledgeSha256=KNOWLEDGE,knowledgeBytes=cursor,registrySha256=REGISTRY,
        observedAudienceSha256=observed["audienceSha256"],
        audienceIsCandidateOnly=True,topLevel=top,nestedArchiveMembers=nested,
        serializedKnowledgeRanges=sections,embeddedReports=reports,
        decisionPresent=False,uploadPerformed=False)
    private=base/"perimetro-locale.json"
    freeze(private,scope)
    out=dict(schema="BKL046_V571_EXACT_DISTRIBUTION_SCOPE_PUBLIC_V1",
        capsuleSha256=CAPSULE,capsuleBytes=capsule.stat().st_size,
        knowledgeSha256=KNOWLEDGE,knowledgeBytes=cursor,verifiedTopLevelMembers=len(top),
        verifiedNestedMembers=len(nested),verifiedNestedEsaPins=len(ESA_PRODUCTS),
        serializedSections=len(sections)-1,verifiedPrelude=True,embeddedReports=len(reports),
        privateScopeSha256=sha(private),reviewDecisionPresent=False,
        rightsForWholeCapsuleVerified=False,uploadPerformed=False,scientificClosures=0)
    freeze(base/"riscontro.json",out)
    print(json.dumps(out))


if __name__=="__main__":
    main()
