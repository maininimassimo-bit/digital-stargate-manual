from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import zipfile

PUBLIC_REVISION="6ac63548fdfc4860858c844e9142c6e9b53843ae"
FORMER_REVISION="d9547032ff735a0407a0aa2f16652d1b56682d36"
REPOSITORY="https://github.com/maininimassimo-bit/digital-stargate-manual.git"
FROZEN_READBACK="c7950192bd55e7097c4819032344a26dc8afa174621183f6742ec67cdc7702c3"
KNOWLEDGE_SHA="7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e"
KNOWLEDGE_BYTES=1153824341
MEMBERS={
    "publisher/v571.zip":("DSG-Shared-BKL046-v571-capsula-b35286574ee8/BKL046-v571-v1146-capsula-locale.zip",
                          "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"),
    "publisher/verifica.py":("DSG-Shared-BKL046-v571-capsula-b35286574ee8/capsule.py",
                            "996be9a9c2eb340e47a7b02642990054b608cdfb2aaed5d041ce2e4d734f492b"),
    "historical/BKL046-consegna-residui-33-20261203/BKL046-originali-residui-33.zip":
        ("BKL046-consegna-residui-33-20261203/BKL046-originali-residui-33.zip",
         "0af2b1c862113f854e314f7e909880e34eb36b43ddbc0bd73c6a4d562828606b"),
    "historical/BKL046-consegna-residui-33-20261203/inventario-residui-33.json":
        ("BKL046-consegna-residui-33-20261203/inventario-residui-33.json",
         "1302b484e16309447a0c08aa11573de037069ee4d576f6ba15f5de5eab73db19"),
    "historical/BKL046-conoscenza-copertura-20261203-47dfca85/copertura.json":
        ("BKL046-conoscenza-copertura-20261203-47dfca85/copertura.json",
         "d92763dd5da346d67c0bda1f4a4bba0a855d7632b0ec92eab400998cdb3f8bb5"),
    "historical/BKL046-conoscenza-ricostruzione-ibrida-20261203/verifica.py":
        ("BKL046-conoscenza-ricostruzione-ibrida-20261203/verifica.py",
         "b204b70c1c235b82c5fbfeea98f961937ce1b6e9e17198abeda26bbcde3ee63e"),
    "historical/verifica.py":
        ("BKL046-consegna-675-ricostruzione-20261203/verifica.py",
         "d36316ba93be1a5a71c4f3285fc7f11f3cf695f0db2785866418b99b824ddd63"),
}
MAX_PAYLOAD=64*1024*1024
MAX_CONTROL=4*1024*1024


def need(ok,label):
    if not ok:
        raise ValueError(label)


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def digest_path(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def exact_copy(reader,writer,expected_size,pin):
    left=expected_size
    digest=sha256()
    while left:
        block=reader.read(min(left,1<<20))
        need(bool(block),"TRUNCATED_MEMBER")
        digest.update(block)
        writer.write(block)
        left-=len(block)
    need(reader.read(1)==b"" and digest.hexdigest()==pin,"MEMBER_IDENTITY")


def create(archive,path):
    members={}
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_STORED) as pack:
        for name,(relative,pin) in sorted(MEMBERS.items()):
            src=archive/relative
            size=src.stat().st_size
            need(0<size<=MAX_PAYLOAD,"SOURCE_SIZE")
            members[name]=dict(bytes=size,sha256=pin)
            entry=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
            entry.file_size=size
            with src.open("rb") as f,pack.open(entry,"w") as out:
                exact_copy(f,out,size,pin)
        manifest=dict(schema="BKL046_PRIVATE_TRANSFER_PAYLOAD_V1",archiveMembers=members,
                      publicRepository=REPOSITORY,publicRevision=PUBLIC_REVISION,
                      privateDestinationApproved=False,producerRerun=False)
        pack.writestr(zipfile.ZipInfo("manifest.json",date_time=(2026,1,1,0,0,0)),encode(manifest))
    need(path.stat().st_size<=MAX_PAYLOAD,"PAYLOAD_SIZE")


def git(*args,input_=None,cwd=None,output=sp.PIPE):
    argv=["git"]
    if cwd:
        argv+=["-C",str(cwd)]
    result=sp.run([*argv,*args],input=input_,stdout=output,stderr=sp.PIPE,timeout=140)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace")[-1400:])
    return result.stdout.strip() if output==sp.PIPE else None


def recover_from_local_git(source,work):
    sender=work/"fixture-origin.git"
    receiver=work/"fixture-recipient.git"
    git("init","--quiet","--bare",str(sender))
    git("init","--quiet","--bare",str(receiver))
    oid=git("hash-object","-w",str(source),cwd=sender)
    need(len(oid)==40,"UNEXPECTED_GIT_OBJECT_FORMAT")
    tree=git("mktree",cwd=sender,input_=b"100644 blob "+oid+b"\tpayload.zip\n")
    commit=git("-c","user.name=BKL046 Fixture","-c","user.email=fixture@example.invalid",
               "commit-tree",tree.decode(),"-m","Temporary local readback fixture",cwd=sender)
    git("update-ref","refs/heads/fixture-readback",commit.decode(),cwd=sender)
    git("fetch","--quiet","--no-tags",str(sender),"refs/heads/fixture-readback",cwd=receiver)
    recovered=work/"received.zip"
    with recovered.open("xb") as f:
        git("cat-file","blob",oid.decode(),cwd=receiver,output=f)
    source_sha=digest_path(source)
    need(recovered.stat().st_size==source.stat().st_size and digest_path(recovered)==source_sha,
         "GIT_FIXTURE_READBACK_DIFFERS")
    return recovered,oid.decode()


def unzip(package_path,folder):
    with zipfile.ZipFile(package_path) as package:
        need(sorted(package.namelist())==sorted(["manifest.json",*MEMBERS]),"MEMBER_SET")
        info=package.getinfo("manifest.json")
        need(0<info.file_size<=MAX_CONTROL,"MANIFEST_SIZE")
        manifest=json.loads(package.read(info))
        need(manifest["schema"]=="BKL046_PRIVATE_TRANSFER_PAYLOAD_V1" and
             manifest["publicRepository"]==REPOSITORY and manifest["publicRevision"]==PUBLIC_REVISION and
             manifest["privateDestinationApproved"] is False and manifest["producerRerun"] is False and
             set(manifest["archiveMembers"])==set(MEMBERS),"MANIFEST_BINDING")
        for name,(_,pin) in MEMBERS.items():
            row=manifest["archiveMembers"][name]
            member=package.getinfo(name)
            need(row==dict(bytes=member.file_size,sha256=pin) and
                 0<member.file_size<=MAX_PAYLOAD,"MEMBER_DECLARATION")
            target=folder/name
            target.parent.mkdir(parents=True,exist_ok=True)
            with package.open(member) as f,target.open("xb") as out:
                exact_copy(f,out,member.file_size,pin)
            need(digest_path(target)==pin,"RESTORED_MEMBER_PIN")
        return manifest


def restore_knowledge(folder):
    script=folder/"publisher/verifica.py"
    source=script.read_bytes()
    need(sha256(source).hexdigest()==MEMBERS["publisher/verifica.py"][1],"PUBLISHER_VERIFIER")
    scope={"__name__":"archived_readback","__file__":str(script)}
    exec(compile(source,str(script),"exec"),scope)
    out=folder/"publisher-result.json"
    scope["verify"](folder/"publisher/v571.zip",out)
    publisher=json.loads(out.read_bytes())
    original=publisher["verifiedMembers"]["objects/Conoscenza-PixInsight-v1.146.json"]
    need(original==dict(bytes=KNOWLEDGE_BYTES,sha256=KNOWLEDGE_SHA),"KNOWLEDGE_MEMBER")
    return dict(original=original,objects=publisher["verifiedPublisherObjects"],
                reusedDependencies=publisher["verifiedReusedDependencies"])


def restore_reports(folder):
    public=folder/"public.git"
    git("init","--quiet","--bare",str(public))
    git("-c","gc.auto=0","fetch","--quiet","--depth=1","--filter=blob:none","--no-tags",REPOSITORY,
        PUBLIC_REVISION,cwd=public)
    script=folder/"historical/verifica.py"
    raw=script.read_bytes()
    need(sha256(raw).hexdigest()==MEMBERS["historical/verifica.py"][1],"HISTORICAL_VERIFIER")
    old='"'+FORMER_REVISION+'"'
    source=raw.decode()
    need(source.count(old)==1,"PUBLIC_TREE_BOUNDARY")
    source=source.replace(old,'"'+PUBLIC_REVISION+'"',1)
    original_argv=sys.argv
    try:
        sys.argv=[str(script),str(folder/"historical"),str(public),str(folder)]
        exec(compile(source,str(script),"exec"),{"__name__":"historical_hybrid_readback","__file__":str(script)})
    finally:
        sys.argv=original_argv
    history=json.loads((folder/"riscontro.json").read_bytes())
    need(history["orderedReadbackLedgerSha256"]==FROZEN_READBACK and
         history["verifiedOriginalObjects"]=={"github":675,"local":33},"HISTORICAL_OBJECT_LEDGER")
    return dict(publicOriginals=675,payloadOriginals=33,completeReportBytes=925181579,
                ledgerSha256=FROZEN_READBACK,publicCommit=PUBLIC_REVISION)


def verify(package_path,expected_sha,scratch,output):
    package_sha=digest_path(package_path)
    need(package_sha==expected_sha and 0<package_path.stat().st_size<=MAX_PAYLOAD,
         "UNAUTHENTICATED_PAYLOAD_IDENTITY")
    with tempfile.TemporaryDirectory(prefix="BKL046-transfer-fixture-",dir=scratch) as root:
        work=Path(root)
        recovered,oid=recover_from_local_git(package_path,work)
        target=work/"restore"
        target.mkdir()
        manifest=unzip(recovered,target)
        publisher=restore_knowledge(target)
        history=restore_reports(target)
    result=dict(schema="BKL046_TRANSFER_PREPARATION_VERIFIED_V1",transferPayloadSha256=package_sha,
                transferPayloadGitBlob=oid,transferPayloadBytes=package_path.stat().st_size,
                payloadMembers=len(manifest["archiveMembers"]),verifiedPublisher=publisher,verifiedHistory=history,
                publicRemoteFreshReadback=True,privateFixtureLocalGitReadback=True,
                privateRemoteTransferPerformed=False,productionPublisherRerun=False,
                completeFromGitHubAlone=False,scientificClosures=0)
    with output.open("xb") as f:
        f.write(encode(result))


if __name__=="__main__":
    mode,*args=sys.argv[1:]
    if mode=="create" and len(args)==2:
        create(*map(Path,args))
    elif mode=="verify" and len(args)==4:
        package,expected,scratch,out=args
        verify(Path(package),expected,Path(scratch),Path(out))
    else:
        raise ValueError("Invalid mode")

