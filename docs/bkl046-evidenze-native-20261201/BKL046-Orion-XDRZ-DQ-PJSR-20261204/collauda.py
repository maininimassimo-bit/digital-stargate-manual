from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

NODE="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
PYTHON="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
LOCAL=Path(__file__).parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def execute(argv,success=True,expected=None):
    child=subprocess.run([str(x) for x in argv],capture_output=True,timeout=30)
    if success:
        if child.returncode:
            raise RuntimeError(child.stderr.decode(errors="replace")[-2000:])
        return json.loads(child.stdout)
    if not child.returncode or expected.encode() not in child.stderr:
        raise RuntimeError("Incorrect negative outcome: "+child.stderr.decode(errors="replace")[-2000:])


def encode(value):
    return (json.dumps(value,indent=2,allow_nan=False)+"\n").encode()


def run(scratch,archive,oracle,assessor,node):
    with tempfile.TemporaryDirectory(prefix="BKL046-DQ-PJSR-",dir=scratch) as name:
        work=Path(name)
        stage=work/"stage"
        py=[sys.executable,"-I","-S","-B",LOCAL/"prepara.py"]
        plan=execute([*py,"stage",archive,stage])
        runner=execute([node,LOCAL/"simula.cjs",stage,oracle,work])
        assert runner["fixtureSha256"]==plan["fixtureSha256"]
        evaluate=[*py,"validate",archive,stage,assessor]
        plan_pin=plan["planSha256"]
        execute([*evaluate,work/"detector.json","a"*64],False,"Staged plan differs")
        checks=[dict(case="wrong_external_plan_pin",rejected=True)]
        for case in ("detector","reference"):
            result=execute([*evaluate,work/(case+".json"),plan_pin])
            assert result["result"]==case and not result["productionAuthorized"]
            checks.append(dict(case=case,recognized=True))
        execute([*evaluate,work/"ignored.json",plan_pin],False,"No distinguishable active rejection")
        checks.append(dict(case="ignored",rejected=True))
        baseline=json.loads((work/"detector.json").read_bytes())
        negatives=[
            ("different_plan",{**baseline,"planSha256":"a"*64},"Receipt envelope differs"),
            ("incomplete_terminal",{**baseline,"terminal":"INCOMPLETE"},"Receipt envelope differs"),
        ]
        for label,record,message in negatives:
            receipt=work/(label+".json")
            receipt.write_bytes(encode(record))
            execute([*evaluate,receipt,plan_pin],False,message)
            checks.append(dict(case=label,rejected=True))
        image=stage/"shifted.xisf"
        raw=image.read_bytes()
        image.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        execute([*evaluate,work/"detector.json",plan_pin],False,"Pin differs: shifted.xisf")
        checks.append(dict(case="staged_image_altered",rejected=True))
        image.write_bytes(raw)
        script=stage/"entry.js"
        script.write_bytes(script.read_bytes()+b"\n")
        execute([*evaluate,work/"detector.json",plan_pin],False,"Staged script differs")
        checks.append(dict(case="staged_script_altered",rejected=True))
    return dict(schema="BKL046_ORION_DQ_PJSR_REHEARSAL_V1",fixtureSha256=plan["fixtureSha256"],
                runner=runner["runs"],reviewer=checks,stageMembers=len(plan["files"]),
                simulationOnly=True,nativeExecutions=0,admissionRequested=False)


def main():
    scratch,fixtures,node,out=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or digest(node)!=NODE or digest(Path(sys.executable))!=PYTHON:
        raise ValueError("Pinned Windows runtime and volume required")
    archive,oracle,assessor=(fixtures/n for n in ("xdrz-maschera.zip","riscontro.json","valuta.py"))
    first=run(scratch,archive,oracle,assessor,node)
    second=run(scratch,archive,oracle,assessor,node)
    if encode(first)!=encode(second):
        raise ValueError("Rehearsal results differ")
    with out.open("xb") as f:
        f.write(encode(first))


if __name__=="__main__":
    main()

