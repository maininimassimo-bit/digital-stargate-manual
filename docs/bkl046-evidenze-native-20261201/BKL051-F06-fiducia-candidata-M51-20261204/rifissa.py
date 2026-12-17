from ast import Assign, literal_eval, parse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ENTRY="tools/scientific_transients/_calibration_pair_operator_entry.py"
EXPECTED_ARCHIVE="a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a"
EXPECTED_BASELINE="3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3"
EXPECTED_PYTHON="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
EXPECTED_NODE="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"

def sha(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def pin(file,expected):
    raw=file.read_bytes()
    if sha(raw)!=expected:
        raise ValueError(f"Pin differs: {file.name}")
    return raw

def node_call(node,code,*args):
    process=subprocess.run([str(node),str(code),*map(str,args)],capture_output=True,check=True,timeout=30)
    return json.loads(process.stdout)

def declarations(raw):
    return {ast.targets[0].id:ast for ast in parse(raw).body if isinstance(ast,Assign)
            and hasattr(ast.targets[0],"id")}

def main():
    scratch,candidate,material,node,output=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or not scratch.is_dir():
        raise ValueError("Isolated O volume fixture required")
    pin(Path(sys.executable),EXPECTED_PYTHON)
    # Node is pinned before both invocations.
    pin(node,EXPECTED_NODE)
    publication=candidate/"F06-M51-ingresso-operativo-candidata.zip"
    pin(publication,EXPECTED_ARCHIVE)
    roles_path=Path(__file__).with_name("rifissa.cjs")
    with ZipFile(publication) as bundle,tempfile.TemporaryDirectory(prefix="M51-fiducia-fixture-",dir=scratch) as name:
        work=Path(name)
        package=work/"package"
        ledger=work/"ledger"
        ledger.mkdir()
        stat=ledger.lstat()
        ident=f"{stat.st_dev & 0xFFFFFFFF}:{stat.st_ino}:{stat.st_birthtime_ns}"
        read=bundle.read
        baseline_raw=read("review-subject.json")
        if sha(baseline_raw)!=EXPECTED_BASELINE:
            raise ValueError("Pinned review baseline differs")
        baseline=json.loads(baseline_raw)
        members=baseline["launcherMembersSha256"]
        launcher=work/"launcher"
        launcher.mkdir()
        for member,h in members.items():
            raw=read("launcher/"+member)
            if sha(raw)!=h or "/" in member or "\\" in member:
                raise ValueError("Launcher member differs")
            (launcher/member).write_bytes(raw)
        manifest_raw=read("launcher/launcher-manifest.json")
        (launcher/"launcher-manifest.json").write_bytes(manifest_raw)
        if json.loads(manifest_raw)!=members:
            raise ValueError("Manifest differs")
        index_raw=read("package/sources.json")
        boot_raw=read("package/bootstrap-manifest.json")
        if sha(boot_raw)!=baseline["bootstrapBinding"]["bootstrapManifestSha256"] or \
           sha(index_raw)!=baseline["bootstrapBinding"]["sourcesManifestSha256"]:
            raise ValueError("Bootstrap bindings differ")
        index=json.loads(index_raw)
        boot=json.loads(boot_raw)
        if len(index["modules"])!=125:
            raise ValueError("Unexpected module inventory")
        for record in index["modules"]:
            file=record["path"]
            if Path(file).is_absolute() or ".." in Path(file).parts:
                raise ValueError("Invalid source destination")
            raw=read("package/"+file)
            if sha(raw)!=record["sha256"] or len(raw)!=record["byteLength"]:
                raise ValueError("Python source differs")
            target=package/file
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
        for file,key in (("bootstrap.py","bootstrapSha256"),("loader.py","loaderSha256")):
            raw=read("package/"+file)
            if sha(raw)!=boot[key]:
                raise ValueError("Bootstrap script differs")
            (package/file).write_bytes(raw)
        source=(package/ENTRY).read_bytes()
        fields=declarations(source)
        deployment=json.loads(literal_eval(fields["DEPLOYMENT"].value.args[0]))
        if deployment["verifierSha256"]!=members["authority.cjs"]:
            raise ValueError("Authority is not pinned")
        index["root"]=str(package)
        boot.update(loaderPath=str(package/"loader.py"),sourcesManifestPath=str(package/"sources.json"))
        baseline_file=work/"baseline.json"
        baseline_file.write_bytes(baseline_raw)
        node_call(node,roles_path,"fixtures",candidate,material,work)
        records=[]
        previous=None
        for label in ("a","b"):
            trust=work/f"trust-{label}.json"
            trust_sha=sha(trust.read_bytes())
            deployed={**deployment,"trustSha256":trust_sha}
            policy=dict(ledger=dict(path=ledger.as_posix(),identity=ident),trustSha256=trust_sha,
                        verifierSha256=members["authority.cjs"])
            replacements={"DEPLOYMENT":f"decode({encode(deployed)!r})",
                          "LAUNCHER_POLICY_HEX":json.dumps(encode(policy).hex())}
            lines=source.decode("ascii").splitlines(keepends=True)
            for v in sorted(replacements,key=lambda key:fields[key].lineno,reverse=True):
                field=fields[v]
                lines[field.lineno-1:field.end_lineno]=[f"{v} = {replacements[v]}\n"]
            raw="".join(lines).encode("ascii")
            parse(raw)
            (package/ENTRY).write_bytes(raw)
            row=next(row for row in index["modules"] if row["path"]==ENTRY)
            row.update(sha256=sha(raw),byteLength=len(raw))
            new_index=encode(index)
            (package/"sources.json").write_bytes(new_index)
            boot["sourcesManifestSha256"]=sha(new_index)
            new_boot=encode(boot)
            (package/"bootstrap-manifest.json").write_bytes(new_boot)
            subject={**baseline,"bootstrapBinding":{**baseline["bootstrapBinding"],
                     "bootstrapManifestSha256":sha(new_boot),"sourcesManifestSha256":sha(new_index)}}
            new_subject=encode(subject)
            (work/"review-subject.json").write_bytes(new_subject)
            if sha(new_subject) in (EXPECTED_BASELINE,previous):
                raise ValueError("Changed trust did not change subject")
            result=node_call(node,roles_path,"verify",work,trust,previous or EXPECTED_BASELINE,label)
            if result["subjectSha256"]!=sha(new_subject) or result["verifiedModules"]!=24:
                raise ValueError("Node and Python disagree")
            records.append({k:v for k,v in result.items() if k!="subjectSha256"})
            previous=sha(new_subject)
    report=dict(schema="BKL051_F06_TRUST_REFREEZE_FIXTURE_V1",baselineSha256=EXPECTED_BASELINE,
                packageSourceModules=125,sameFixtureDirectoryAndLedger=True,mutationOnlyTrustWithinFixture=True,
                distinctSubjects=True,runs=records,productionFreeze=False,admissionRequested=False)
    with output.open("xb") as stream:
        stream.write(encode(report)+b"\n")

if __name__=="__main__":
    main()

