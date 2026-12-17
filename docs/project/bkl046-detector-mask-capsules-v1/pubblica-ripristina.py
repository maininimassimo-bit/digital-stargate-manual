from base64 import b64decode, b64encode
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
from subprocess import check_output
import sys
from zipfile import ZipFile

base = Path(__file__).resolve().parent
storage = Path(r"U:\coordinatore-r4-bkl046")
repo = "maininimassimo-bit/digital-stargate-manual"
branch = "docs/bkl046-spatial-stats-native-control-20261113"
head = "a3ddaf808774b0e7d0dced38fd6ca84baa0a4316"
folder = "docs/project/bkl046-detector-mask-capsules-v1"
capsules = {
    "NGC2808": ("d3004d87c672fdbfd237fb3a89b34be0fb9f913e", "bkl046-ngc2808-uvis-f814w-blind-readmission-v1"),
    "Omega": (head, "bkl046-omega-uvis-f814w-blind-readmission-v1"),
}

def gh(*args, payload=None):
    return json.loads(check_output(["gh","api",*args],input=payload))

def sha(data):
    return sha256(data).hexdigest()

def remote(commit, path):
    item=gh(f"repos/{repo}/contents/{path}?ref={commit}")
    if item.get("encoding")!="base64":
        item=gh(f"repos/{repo}/git/blobs/{item['sha']}")
    return b64decode(item["content"])

def encoded(value):
    return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()

def preserve(path, raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes()==raw,path

def prove_zip(raw, receipt, docs):
    assert sha(raw)==receipt["sha256"] and receipt["copies"]==2
    with ZipFile(io.BytesIO(raw)) as archive:
        assert len(archive.namelist())==len(set(archive.namelist()))
        assert set(archive.namelist())==set(receipt["members"])
        for member in archive.namelist():
            name=PurePosixPath(member)
            assert name.name==member and not name.is_absolute()
            data=archive.read(member)
            assert sha(data)==receipt["members"][member],member
            if member in docs:
                assert data==docs[member],member
        result=json.loads(archive.read("riscontro.json"))
        deltas=0
        for ident,row in result["maskChanges"].items():
            for mode in ("nearest","four"):
                leaf=ident.lower().replace("/","-")+f"-{mode}.bin"
                data=archive.read(leaf)
                pixels=row["shape"][0]*row["shape"][1]
                assert len(data)==(pixels+7)//8
                assert sha(data)==row[mode+"DeltaSha256"]
                assert sum(value.bit_count() for value in data)==row[mode+"Opened"]
                deltas+=1
    assert deltas==8
    return dict(members=len(receipt["members"]),verifiedBinaryDeltas=deltas)

def evidence():
    files={"README.md":(base/"README.md").read_bytes(),
           "pubblica-ripristina.py":(base/"pubblica-ripristina.py").read_bytes()}
    verified=[]
    for field,(commit,subfolder) in capsules.items():
        prefix=f"docs/project/{subfolder}/"
        docs={name:remote(commit,prefix+name) for name in ("custodia.json","riscontro.json","protocollo.json","sintesi.json")}
        receipt=json.loads(docs.pop("custodia.json"))
        dirname=f"BKL046-{field}-riammissione-cieca-v1"
        filename=receipt["archive"]
        assert filename==f"BKL046-{field}-riammissione-cieca.zip"
        data=(Path("O:/")/dirname/filename).read_bytes()
        assert data==(storage/("DSG-Shared-"+dirname)/filename).read_bytes()
        metadata=prove_zip(data,receipt,docs)
        files[filename]=data
        verified.append(dict(field=field,file=filename,bytes=len(data),sha256=sha(data),
                             sourceCommit=commit,sourceReceiptPath=prefix+"custodia.json",**metadata))
    manifest=dict(schema="BKL046_DETECTOR_MASK_CAPSULES_V1",capsules=verified,
                  dependenciesIncluded=False,finalCorpusTransferVerified=False,scientificClosures=0)
    files["manifest.json"]=encoded(manifest)
    return files,manifest

def main():
    assert len(sys.argv)==2
    option=sys.argv[1]
    files,manifest=evidence()
    if option=="--publish":
        assert gh(f"repos/{repo}/branches/{branch}")["commit"]["sha"]==head
        query="mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid url}}}"
        additions=[dict(path=f"{folder}/{name}",contents=b64encode(data).decode()) for name,data in files.items()]
        request=dict(branch=dict(repositoryNameWithOwner=repo,branchName=branch),expectedHeadOid=head,
                     message=dict(headline="archive(BKL-046): make experimental mask capsules reconstructible"),
                     fileChanges=dict(additions=additions))
        result=gh("graphql","--input","-",payload=encoded(dict(query=query,variables={"input":request})))
        commit=result["data"]["createCommitOnBranch"]["commit"]
        preserve(base/"commit.json",encoded(commit))
        print(commit["oid"])
    else:
        commit=option
        assert len(commit)==40 and set(commit)<=set("0123456789abcdef")
        info=gh(f"repos/{repo}/commits/{commit}")
        assert {item["filename"] for item in info["files"]}=={f"{folder}/{name}" for name in files}
        restored=base/"ripristino-da-GitHub"
        restored.mkdir(exist_ok=True)
        target=storage/"DSG-Shared-BKL046-ripristino-remoto-maschere-v1"
        target.mkdir(exist_ok=True)
        for name,value in files.items():
            data=remote(commit,f"{folder}/{name}")
            assert data==value,name
            preserve(restored/name,data)
            preserve(target/name,data)
        receipt=dict(commit=commit,checkedGitHubFiles=len(files),remoteRestoredCapsules=manifest["capsules"],
            finalCorpusTransferVerified=False,scientificClosures=0)
        for directory in (base,target):
            preserve(directory/"riscontro-ripristino.json",encoded(receipt))
        print(json.dumps(receipt,sort_keys=True))

if __name__=="__main__":
    main()
