"""Check the A826 five-case bundle with miniature native-coordinate inputs."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

root,work,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits


def h(data):
    return sha256(data).hexdigest()


history=work/"riscontro-pesatura.json"
poses=json.loads(history.read_bytes())["rawInputOrder"]
cases={"all":[1,2,3,4],"without1":[2,3,4],"without2":[1,3,4],"without3":[1,2,4],"without4":[1,2,3]}
samples=np.array([6558,6563.12,6563.25,6568.75,6573.,6574.3,6574.5,6580.],dtype=np.float32)
with tempfile.TemporaryDirectory(prefix="collaudo-combine-pack-",dir=work) as base:
    tmp=Path(base)
    rows=[]
    for i,pose in enumerate(poses,1):
        folder=tmp/str(i)
        folder.mkdir()
        file=folder/"PIXTABLE_REDUCED_0001.fits"
        header=fits.Header({"EXPTIME":600.,"CTYPE1":"RA---TAN","CTYPE2":"DEC--TAN",
                            "RA":pose["raDecDeg"][0],"DEC":pose["raDecDeg"][1]})
        hdus=[fits.PrimaryHDU(header=header)]
        data=np.arange(len(samples),dtype=np.float32)
        columns={"xpos":(data/10000.,"rad"),"ypos":(data/20000.,"rad"),
                 "lambda":(samples,"Angstrom"),"data":(data+i,"count"),
                 "stat":(data+1,"count**2"),"dq":(np.zeros(len(data),dtype=np.int32),None),
                 "origin":(np.full(len(data),i*64+1,dtype=np.int32),None)}
        for name,(values,unit) in columns.items():
            hdu=fits.ImageHDU(values.reshape(-1,1))
            hdu.header["EXTNAME"]=name
            if unit:
                hdu.header["BUNIT"]=unit
            hdus.append(hdu)
        fits.HDUList(hdus).writeto(file)
        rows.append({"index":i,"raw":pose["raw"],"stage":pose["raw"]+"_pst","exptimeSeconds":600.,
                     "path":file.relative_to(root).as_posix(),"bytes":file.stat().st_size,
                     "role":"PIXTABLE_REDUCED","sha256":h(file.read_bytes()),
                     "inputTransferSha256":h(str(i).encode())})
    binding={"historicalBindingSha256":h(history.read_bytes()),"orderedInputs":rows,
             "cases":cases,"skySha256ByRole":{"SKY_LINES":"1"*64,"SKY_CONTINUUM":"2"*64}}
    manifest=tmp/"binding.json"
    manifest.write_bytes(json.dumps(binding).encode())
    target=tmp/"pack"
    argv=[sys.executable,"-I","-S","-B",str(work/"prepara-ingressi-combinazione.py"),
          str(root),str(runtime),str(manifest),h(manifest.read_bytes()),str(target)]
    result=subprocess.run(argv,capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(result.stderr)
    receipt=json.loads((target/"consegna-combinazione.json").read_bytes())
    lower,upper=receipt["inputWindowAngstrom"]
    selected=samples[(samples>=lower)&(samples<=upper)]
    archive=target/receipt["archive"]["name"]
    if h(archive.read_bytes())!=receipt["archive"]["sha256"]:
        raise ValueError("Bundle SHA differs")
    with tarfile.open(archive) as stream:
        leaf={entry.name for entry in stream}
        required={"output-wcs.fits"}|{f"{name}.sof" for name in cases}
        required|={pattern.format(i) for i in range(1,5)
                   for pattern in ("pose-{:02}.fits","pose-{:02}-window.json")}
        if leaf!=required:
            raise ValueError("Different bundle inventory")
        for name in leaf:
            if stream.extractfile(name).read()!=(target/name).read_bytes():
                raise ValueError(f"{name}: bundle differs from original")
    for case,order in cases.items():
        lines=(target/(case+".sof")).read_text().splitlines()
        expected=[f"/mnt/dsg-a826-combine/inputs/pose-{i:02}.fits PIXTABLE_REDUCED" for i in order]
        expected.append("/mnt/dsg-a826-combine/inputs/output-wcs.fits OUTPUT_WCS")
        if lines!=expected:
            raise ValueError(f"{case}: different SOF")
    for row in receipt["windows"]:
        with fits.open(target/row["name"]) as cut:
            if not np.array_equal(cut["lambda"].data.ravel(),selected):
                raise ValueError(f"{row['name']}: unexpected retained wavelengths")
    bad=tmp/"bad-sha"
    wrong=argv[:-2]+["0"*64,str(bad)]
    negative=subprocess.run(wrong,capture_output=True,text=True)
    if negative.returncode==0 or bad.exists() or "binding.json: frozen digest differs" not in negative.stderr:
        raise ValueError("Wrong binding digest was not rejected")
    ingest=work/"ricevi-ingressi-combinazione.py"
    source_receipt=target/"consegna-combinazione.json"

    def receive(label, path, source, error=None):
        stage=tmp/label
        argv=[sys.executable,"-I","-S","-B",str(ingest),str(path),h(path.read_bytes()),
              str(source),str(stage)]
        action=subprocess.run(argv,capture_output=True,text=True)
        if error is not None:
            if action.returncode==0 or stage.exists() or error not in action.stderr:
                raise ValueError(f"{label} unexpectedly passed: {action.stderr}")
            return {"rejectedBeforePublication":True}
        if action.returncode:
            raise RuntimeError(action.stderr)
        proof=json.loads((stage/"ricezione-combinazione.json").read_bytes())
        if proof["verifiedMembers"]!=14 or proof["cases"]!=cases:
            raise ValueError("Guest receipt does not bind complete five-case delivery")
        return {"verified":proof["verifiedMembers"]}

    ingress_cases={"valid":receive("read-verified",source_receipt,archive)}
    payload=archive.read_bytes()
    broken=tmp/"archive-broken.tar"
    broken.write_bytes(payload[:1024]+bytes([payload[1024]^1])+payload[1025:])
    ingress_cases["archiveHash"]=receive("read-broken",source_receipt,broken,"Shipment archive digest differs")

    def rewrite(name, replace=False, duplicate=False):
        changed=tmp/f"{name}.tar"
        copied=json.loads(source_receipt.read_bytes())
        with tarfile.open(changed,"w") as out:
            for leaf in sorted(required):
                content=(target/leaf).read_bytes()
                if leaf=="without1.sof" and replace:
                    content=content.replace(b"pose-03.fits",b"pose-01.fits")
                    copied["cases"]["without1"]["sha256"]=h(content)
                member=tarfile.TarInfo(leaf)
                member.size=len(content)
                out.addfile(member,BytesIO(content))
                if leaf=="all.sof" and duplicate:
                    out.addfile(member,BytesIO(content))
        copied["archive"]["sha256"]=h(changed.read_bytes())
        copied["archive"]["bytes"]=changed.stat().st_size
        proof=tmp/f"{name}.json"
        proof.write_bytes(json.dumps(copied).encode())
        return proof,changed

    proof,extra=rewrite("duplicate",duplicate=True)
    ingress_cases["duplicate"]=receive("read-duplicate",proof,extra,"duplicate or non-regular")
    proof,exchanged=rewrite("switched",replace=True)
    ingress_cases["alteredSof"]=receive("read-switched",proof,exchanged,"SOF sequence differs")
    local=Path(os.environ["LOCALAPPDATA"])/"DSG-A826-linux-reference"
    wheel=local/"pycdlib-1.14.0-py2.py3-none-any.whl"
    seeded=tmp/"seed"
    receipt_digest=h(source_receipt.read_bytes())
    subprocess.run([sys.executable,"-I","-S","-B",str(work/"prepara-seed-combinazione.py"),
                    str(root),str(target),receipt_digest,str(wheel),str(seeded)],check=True,capture_output=True)
    unused=local/f"unset-combine-{tmp.name}"
    def inspect(name,binding_path,expected=None):
        cmd=["pwsh","-NoProfile","-NonInteractive","-File",str(work/"avvia-combinazioni.ps1"),
             "-Package",str(target),"-Binding",str(binding_path),"-Seed",str(seeded),"-Work",str(unused)]
        result=subprocess.run(cmd,capture_output=True,text=True)
        if unused.exists() or (target/"risultati-combine-8g.raw").exists() or (
                target/"scratch-combine-12g.qcow2").exists():
            raise ValueError(f"{name}: inspection created guest state")
        if expected is not None:
            if result.returncode==0 or expected not in result.stderr:
                raise ValueError(f"{name} unexpectedly passed: {result.stderr}")
            return {"rejected":True}
        if result.returncode:
            raise RuntimeError(result.stderr)
        proof=json.loads(result.stdout)
        if proof!={"packageVerified":True,"guestStarted":False,"stage":"muse_exp_combine"}:
            raise ValueError("Host inspection evidence differs")
        return proof

    host_cases={"valid":inspect("valid",manifest)}
    changed_manifest=tmp/"binding-changed.json"
    changed_manifest.write_bytes(manifest.read_bytes()+b"\n")
    host_cases["changedBinding"]=inspect("changedBinding",changed_manifest,"Impronta difforme")
    iso=seeded/"seed.iso"
    original_iso=iso.read_bytes()
    iso.write_bytes(bytes([original_iso[0]^1])+original_iso[1:])
    host_cases["changedIso"]=inspect("changedIso",manifest,"Impronta difforme")
    iso.write_bytes(original_iso)
    with archive.open("r+b") as stream:
        stream.truncate(512)
    host_cases["shortArchive"]=inspect("shortArchive",manifest,"Disco sorgente o ISO difformi")
report={"scope":"four small synthetic reduced tables on the frozen ESO output grid",
        "cases":cases,"bundleMembersChecked":len(required),"selectedWavelengthsAngstrom":selected.tolist(),
        "badBindingRejectedBeforeOutput":True,"receiveCases":ingress_cases,"hostInspectionCases":host_cases,"executedScience":False}
with (work/"collaudo-avvio-combinazione.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(report))