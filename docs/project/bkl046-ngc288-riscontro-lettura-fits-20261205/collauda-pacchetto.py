import json
from pathlib import Path
import runpy
import sys
import tempfile
import warnings
from zipfile import ZipFile

root, out = map(Path,sys.argv[1:])
verifier=runpy.run_path(str(root/"pacchetto.py"))
check=verifier["verify"]
manifest=verifier["HEAD"]
base=root/"pacchetto-candidato.zip"
if check(base)!=json.loads((root/"pacchetto-candidato.json").read_bytes()):
    raise ValueError("Pinned package baseline failed")
with ZipFile(base) as archive:
    source={name:archive.read(name) for name in archive.namelist()}
cases={}
with tempfile.TemporaryDirectory(prefix="NGC288-probe-negative-") as scratch:
    for label in ("scriptAltered","unexpectedMember","duplicateMember","forgedAuthorization","extraBindingField"):
        data=dict(source)
        binding=json.loads(data[manifest])
        if label=="scriptAltered": data["osserva-lettura.js"]+=b"\n"
        if label=="unexpectedMember": data["unexpected.txt"]=b"fixture"
        if label=="forgedAuthorization": binding["scientificExecutionAuthorized"]=True
        if label=="extraBindingField": binding["unreviewed"]=True
        if label in ("forgedAuthorization","extraBindingField"): data[manifest]=json.dumps(binding).encode()
        tmp=Path(scratch)/f"{label}.zip"
        with ZipFile(tmp,"x") as archive:
            for name,raw in data.items(): archive.writestr(name,raw)
            if label=="duplicateMember":
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore",UserWarning)
                    archive.writestr("osserva-lettura.js",data["osserva-lettura.js"])
        try:
            check(tmp)
        except ValueError as exc:
            cases[label]=str(exc)
        else:
            raise RuntimeError(f"No rejection for {label}")
with out.open("x",encoding="utf-8",newline="\n") as result:
    json.dump({"baselineVerified":True,"cases":cases,"R4AdmissionRequested":False},result,sort_keys=True,indent=2)
    result.write("\n")
