from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

CANDIDATE="3a1af8d3264df79f9964ca39df24aa505513fffc0fbd5846858c45b64a9839e3"
SUBJECT="1055b934c0137f535fafb88d8beb5c1206ed74b315057066b9793d8fb9eecdb0"
WITNESS_TEST="9b07612da8bb45a76fb48ddb494e3e31bd2577ef87bde13d11451b3dee8151f0"

def digest(data):
    return sha256(data).hexdigest()

def replay(package,component,session):
    assert digest(package)==CANDIDATE and digest(component)==WITNESS_TEST
    with TemporaryDirectory() as folder, ZipFile(BytesIO(package)) as z, ZipFile(BytesIO(component)) as tests:
        root=Path(folder)
        manifest=z.read("subject.json")
        assert digest(manifest)==SUBJECT
        signed=json.loads(manifest)
        files={leaf:z.read(leaf) for leaf in z.namelist()}
        assert len(files)==len(signed["memberSha256"])+1==77
        for leaf,pin in signed["memberSha256"].items():
            assert digest(files[leaf])==pin
        for leaf,raw in files.items():
            path=(root/leaf).resolve()
            assert path.is_relative_to(root.resolve())
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
        runtime=root/"runtime"
        spec=tests.read("test.cjs").decode("ascii")
        external="const runtime={executable,sha256:crypto.createHash(\"sha256\").update(fs.readFileSync(executable)).digest(\"hex\"),"
        start=spec.index(external)
        end=spec.index("const publicDer",start)
        code=f"""
const validate=require("./witness_package.cjs").packageWitness;
const manifest=fs.readFileSync(path.join(__dirname,"..","subject.json"));
const subjectSha256=crypto.createHash("sha256").update(manifest).digest("hex");
assert.equal(subjectSha256,"{SUBJECT}");
const subject=JSON.parse(manifest);
const deployment={{operation:subject.operation,subjectSha256,providerSha256:subject.providerSha256,
    witnessAppId:app,witnessSession:Number(session)}};
assert.throws(()=>validate({{...deployment, subjectSha256:"0".repeat(64)}}),/differs/);
assert.throws(()=>validate({{...deployment, operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001"}}),/operation differs/);
const runtime=validate(deployment);
"""
        (runtime/"test-from-candidate.cjs").write_text(spec[:start]+code+spec[end:],encoding="utf-8")
        (runtime/"TestObservation.exe").write_bytes(tests.read("TestObservation.exe"))
        log=root/"result.json"
        subprocess.run([signed["node"],str(runtime/"test-from-candidate.cjs"),str(session),str(log)],
                       check=True,capture_output=True,timeout=28)
        raw=log.read_bytes()
        assert raw==tests.read("riscontro.json")
        report=json.loads(raw)
        assert report["windowsUiaRead"] and report["signedTextAndFrame"] and not report["computerUseUsed"]
        assert report["pixInsightStarts"]==0
    return dict(report,manifestSha256=SUBJECT,archiveSha256=CANDIDATE,
                deployedCandidateMembers=len(signed["memberSha256"]),wrongEnrollmentRejected=True)

if __name__=="__main__":
    source,component,output=map(Path,sys.argv[1:4])
    result=replay(source.read_bytes(),component.read_bytes(),int(sys.argv[4]))
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(result))
