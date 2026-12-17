"""Exercise the seed builder and reject altered or oversized transfers."""
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

root,work,wheel=map(Path,sys.argv[1:])


def h(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


cases={}
with tempfile.TemporaryDirectory(prefix="combine-seed-tests-",dir=work) as base:
    tmp=Path(base)
    pkg=tmp/"pack"
    pkg.mkdir()
    bundle=pkg/"combinazione.tar"
    with tarfile.open(bundle,"x") as tar:
        item=tarfile.TarInfo("fixture")
        item.size=4
        tar.addfile(item,BytesIO(b"TEST"))
    receipt=pkg/"consegna-combinazione.json"
    payload={"stage":"muse_exp_combine","combineExecuted":False,
             "archive":{"name":bundle.name,"bytes":bundle.stat().st_size,"sha256":h(bundle)}}
    receipt.write_text(json.dumps(payload),encoding="utf-8")
    sha=h(receipt)

    def verify(case,receipt_sha,library,error=None):
        output=tmp/case
        code=subprocess.run([sys.executable,"-I","-S","-B",str(work/"prepara-seed-combinazione.py"),
                             str(root),str(pkg),receipt_sha,str(library),str(output)],
                            capture_output=True,text=True)
        if error is not None:
            if code.returncode==0 or output.exists() or error not in code.stderr:
                raise ValueError(f"{case} unexpectedly passed: {code.stderr}")
            cases[case]={"rejectedBeforePublication":True}
            return
        if code.returncode:
            raise RuntimeError(code.stderr)
        proof=json.loads((output/"seed-verificato.json").read_bytes())
        if (proof["receiptSha256"]!=sha or proof["seedSha256"]!=h(output/"seed.iso")
                or len(proof["members"])!=7 or not proof["allIsoMembersReread"]
                or proof["recipeExecuted"]):
            raise ValueError("Seed readback differs")
        cases[case]={"members":len(proof["members"]),"seedBytes":proof["seedBytes"]}

    verify("valid",sha,wheel)
    verify("wrongReceipt","0"*64,wheel,"frozen digest differs")
    extra=tmp/"wrong.whl"
    shutil.copyfile(wheel,extra)
    with extra.open("ab") as stream:
        stream.write(b"\0")
    verify("wrongLibrary",sha,extra,"ISO library differs")
    with bundle.open("r+b") as stream:
        stream.seek(512)
        stream.write(b"BAD!")
    verify("changedTar",sha,wheel,"Shipment differs")
with (work/"collaudo-seed-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"NoCloud ISO and simulated data device","cases":cases,"guestBooted":False},
               out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(cases))