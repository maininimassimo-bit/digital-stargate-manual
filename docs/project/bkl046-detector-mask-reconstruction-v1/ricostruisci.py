from base64 import b64decode, b64encode
from hashlib import sha256
import io
import json
from pathlib import Path
from subprocess import check_output
import sys
from zipfile import ZipFile, ZIP_DEFLATED

base=Path(__file__).resolve().parent
repo="maininimassimo-bit/digital-stargate-manual"
branch="docs/bkl046-spatial-stats-native-control-20261113"
capsule_commit="a74d83a7c9e70e0b04a94281a854071f766ce8c5"
source_folder="docs/project/bkl046-detector-mask-capsules-v1"
dest_folder="docs/project/bkl046-detector-mask-reconstruction-v1"
fields={
    "NGC2808":("3d9e41e66a0860c667df63a22c83bdfb914b0d16","bkl046-ngc2808-uvis-f814w-injection-mask-flux-v1"),
    "Omega":("3f3690f78928fb02b8fc6af0b719b05f8973c2fa","bkl046-omega-uvis-f814w-injection-mask-replay-v1"),
}

def digest(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()

def gh(*args, payload=None):
    return json.loads(check_output(["gh","api",*args],input=payload))

def remote(commit,path):
    response=gh(f"repos/{repo}/contents/{path}?ref={commit}")
    if response.get("encoding")!="base64":
        response=gh(f"repos/{repo}/git/blobs/{response['sha']}")
    return b64decode(response["content"])

def preserve(path,raw):
    if not path.exists():
        with path.open("xb") as handle:
            handle.write(raw)
    assert path.read_bytes()==raw,path

def zip_data(files):
    target=io.BytesIO()
    with ZipFile(target,"w",ZIP_DEFLATED) as zipped:
        for name,value in sorted(files.items()):
            from zipfile import ZipInfo
            member=ZipInfo(name)
            member.compress_type=ZIP_DEFLATED
            zipped.writestr(member,value)
    return target.getvalue()

def parse_fits(raw,shape):
    assert len(raw)>=2880 and len(raw)%2880==0
    values={}
    end=None
    for index in range(0,2880,80):
        card=raw[index:index+80].decode("ascii")
        name=card[:8].strip()
        if name=="END":
            end=index+80
            break
        assert name in ("SIMPLE","BITPIX","NAXIS","NAXIS1","NAXIS2","EXTEND") and name not in values
        assert card[8:10]=="= "
        values[name]=card[10:].split("/",1)[0].strip()
    assert end and not raw[end:2880].strip(b" ")
    assert values==dict(SIMPLE="T",BITPIX="8",NAXIS="2",NAXIS1=str(shape[1]),NAXIS2=str(shape[0]),EXTEND="T")
    final=2880+shape[0]*shape[1]
    assert len(raw)==((final+2879)//2880)*2880
    assert not raw[final:].strip(b"\x00")
    original=raw[2880:final]
    assert not original.strip(b"\x00\x01")
    return original,final

def reconstruct(original,delta,shape,expected_count):
    old,end=parse_fits(original,shape)
    length=len(old)
    padding=(-length)%8
    assert len(delta)*8==length+padding and (not padding or not delta[-1]&((1<<padding)-1))
    expanded=b"".join(EXPAND[byte] for byte in delta)[:length]
    assert expanded.count(1)==expected_count
    before=int.from_bytes(old,"big")
    addition=int.from_bytes(expanded,"big")
    assert not before&addition
    data=(before|addition).to_bytes(length,"big")
    assert data.count(1)==old.count(1)+expected_count
    result=original[:2880]+data+original[end:]
    assert len(result)==len(original)
    return result

EXPAND=tuple(bytes((value>>shift)&1 for shift in range(7,-1,-1)) for value in range(256))

def field_sources(field):
    metadata=json.loads(remote(capsule_commit,source_folder+"/manifest.json"))
    entry,=[item for item in metadata["capsules"] if item["field"]==field]
    payload=remote(capsule_commit,source_folder+"/"+entry["file"])
    assert len(payload)==entry["bytes"] and digest(payload)==entry["sha256"]
    commit,folder=fields[field]
    injection=json.loads(remote(commit,f"docs/project/{folder}/riscontro.json"))
    return payload,injection["injectedMaskSha256"]

def produce(payload,baselines,pins):
    outputs={}
    details={}
    with ZipFile(io.BytesIO(payload)) as changes:
        index=json.loads(changes.read("riscontro.json"))["maskChanges"]
        assert len(index)==4
        for detector,row in index.items():
            root,number=detector.split("/SCI")
            leaf=f"{root}_sci{number}_crmask.fits"
            original=baselines[leaf]
            assert digest(original)==pins[leaf]
            for mode in ("nearest","four"):
                delta=changes.read(f"{root}-sci{number}-{mode}.bin")
                assert digest(delta)==row[mode+"DeltaSha256"]
                output=reconstruct(original,delta,row["shape"],row[mode+"Opened"])
                target=f"{mode}-{leaf}"
                outputs[target]=output
                details[target]=dict(sha256=digest(output),bytes=len(output),openDelta=row[mode+"Opened"],
                                     baselineSha256=pins[leaf],deltaSha256=digest(delta))
    return outputs,details

def publish():
    assert gh(f"repos/{repo}/branches/{branch}")["commit"]["sha"]==capsule_commit
    entries={"README.md":(base/"README.md").read_bytes(),"ricostruisci.py":(base/"ricostruisci.py").read_bytes()}
    reports={}
    for field in fields:
        capsule,pins=field_sources(field)
        directory=Path("O:/")/f"BKL046-{field}-veto-iniezioni-drizzle-v1"/"export"
        baselines={name:(directory/("injected-"+name)).read_bytes() for name in pins}
        archive=zip_data(baselines)
        _,details=produce(capsule,baselines,pins)
        leaf=f"BKL046-{field}-DQ256-baseline.zip"
        entries[leaf]=archive
        reports[field]=dict(file=leaf,sha256=digest(archive),bytes=len(archive),members=pins,outputs=details)
    manifest=dict(schema="BKL046_REMOTE_MASK_RECONSTRUCTION_V1",sourceCommit=capsule_commit,fields=reports,
                  scientificClosures=0,completeCorpusTransferVerified=False)
    entries["manifest.json"]=encode(manifest)
    query="mutation($input:CreateCommitOnBranchInput!){createCommitOnBranch(input:$input){commit{oid url}}}"
    changes=[dict(path=f"{dest_folder}/{name}",contents=b64encode(value).decode()) for name,value in entries.items()]
    subject=dict(branch=dict(repositoryNameWithOwner=repo,branchName=branch),expectedHeadOid=capsule_commit,
        message=dict(headline="archive(BKL-046): include DQ256 inputs for remote mask reconstruction"),
        fileChanges=dict(additions=changes))
    reply=gh("graphql","--input","-",payload=encode(dict(query=query,variables={"input":subject})))
    commit=reply["data"]["createCommitOnBranch"]["commit"]
    preserve(base/"commit.json",encode(commit))
    print(commit["oid"])

def restore(commit,output):
    assert len(commit)==40 and all(c in "0123456789abcdef" for c in commit)
    pinned=remote(commit,dest_folder+"/manifest.json")
    manifest=json.loads(pinned)
    assert manifest["sourceCommit"]==capsule_commit and set(manifest["fields"])==set(fields)
    output.mkdir()
    restored={}
    for field,entry in manifest["fields"].items():
        capsule,pins=field_sources(field)
        packed=remote(commit,f"{dest_folder}/{entry['file']}")
        assert len(packed)==entry["bytes"] and digest(packed)==entry["sha256"] and pins==entry["members"]
        with ZipFile(io.BytesIO(packed)) as baseline:
            assert len(baseline.namelist())==len(pins) and set(baseline.namelist())==set(pins)
            masks={name:baseline.read(name) for name in pins}
        data,details=produce(capsule,masks,pins)
        assert entry["outputs"]==details
        (output/field).mkdir()
        for name,raw in data.items():
            preserve(output/field/name,raw)
        restored[field]=dict(masks=len(details),baselineSha256=entry["sha256"],outputs=details)
    receipt=dict(commit=commit,manifestSha256=digest(pinned),fields=restored,remoteSourcesOnly=True,
                 completeCorpusTransferVerified=False,scientificClosures=0)
    preserve(output/"riscontro.json",encode(receipt))
    print(json.dumps(dict(commit=commit,restored=sum(r["masks"] for r in restored.values()))))

if __name__=="__main__":
    if sys.argv[1:]==["--publish"]:
        publish()
    else:
        assert len(sys.argv)==3
        restore(sys.argv[1],Path(sys.argv[2]))
