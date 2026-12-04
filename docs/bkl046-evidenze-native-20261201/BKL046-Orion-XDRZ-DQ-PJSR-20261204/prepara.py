from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import xml.etree.ElementTree as ET
import zipfile

PIN="262afd3ea4c13defd92e7a32eebc31960a2a466606a9077fa3282b39c6625d80"
SCRIPT="bee0f6aa0f2224057a3d51d353991c8166f88b643fab6a2839565db62837c1f6"
ASSESSOR="3cad1b57b8a54512c027fd96b344f22c6aaa5829f87c3cce9629b023aa929c10"
NAMESPACE="http://www.pixinsight.com/xdrz"
XSI="http://www.w3.org/2001/XMLSchema-instance"
VARIANTS=("unmasked","reservedBit","activeBit")
SCRIPT_FILE=Path(__file__).with_name("testimone.js")
ET.register_namespace("",NAMESPACE)
ET.register_namespace("xsi",XSI)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")


def checked(path,pin):
    raw=path.read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(path,raw):
    with path.open("xb") as f:
        f.write(raw)
    if path.read_bytes()!=raw:
        raise ValueError("Written bytes differ")


def stage(archive,root):
    if root.drive!="O:" or root.exists() or root.name in ("","O:"):
        raise ValueError("Expected new O volume scratch folder")
    template=checked(SCRIPT_FILE,SCRIPT)
    with zipfile.ZipFile(BytesIO(checked(archive,PIN))) as z:
        inventory=json.loads(z.read("manifest.json"))
        raw_controls=z.read("riscontro.json")
        if digest(raw_controls)!=inventory["riscontro.json"]["sha256"]:
            raise ValueError("Witness control payload differs")
        controls=json.loads(raw_controls)["syntheticWitness"]
        files={}
        for name in ("reference.xisf","shifted.xisf","reference.xdrz",
                     *(f"shifted-{v}.xdrz" for v in VARIANTS)):
            member=f"witness/{name}"
            raw=z.read(member)
            if digest(raw)!=inventory[member]["sha256"] or len(raw)!=inventory[member]["bytes"]:
                raise ValueError("Witness member differs")
            if name.endswith(".xdrz"):
                doc=ET.fromstring(raw)
                element=doc.find("{"+NAMESPACE+"}SourceImage")
                expected="reference.xisf" if name=="reference.xdrz" else "shifted.xisf"
                if element is None or element.text!=expected:
                    raise ValueError("Unexpected witness input path")
                element.text=(root/expected).as_posix()
                raw=ET.tostring(doc,encoding="utf-8",xml_declaration=True)+b"\n"
            files[name]=raw
    bodies={c["scale"]:c["probes"] for c in controls}
    cases=[]
    # Both scales must reproduce the unmasked predictions before any masked variant is evaluated.
    for variant in VARIANTS:
        for scale in (1,2):
            probes=bodies[scale]
            cases.append(dict(variant=variant,scale=scale,
                              sidecars=[(root/"reference.xdrz").as_posix(),(root/f"shifted-{variant}.xdrz").as_posix()],
                              points=[p["outputPixel"] for p in probes],
                              control=[p["models"]["ignored"] for p in probes] if variant!="activeBit" else None))
    plan=dict(mode="SIMULATION_ONLY",fixtureSha256=PIN,build=1719,receiptPath=(root/"receipt.json").as_posix(),
              cases=cases,files={n:digest(raw) for n,raw in sorted(files.items())})
    plan["planSha256"]=digest(encode(plan))
    if template.count(b"__BOUND_PLAN__")!=1:
        raise ValueError("Ambiguous plan boundary")
    root.mkdir()
    for name,raw in files.items():
        once(root/name,raw)
    once(root/"plan.json",encode(plan))
    once(root/"entry.js",template.replace(b"__BOUND_PLAN__",encode(plan)))
    return plan


def validate(archive,root,assessor,receipt,expected_plan):
    template=checked(SCRIPT_FILE,SCRIPT)
    checked(assessor,ASSESSOR)
    evaluator=runpy.run_path(str(assessor))
    controls=evaluator["reference"](archive)
    plan=evaluator["decode"]((root/"plan.json").read_bytes())
    claimed=plan.pop("planSha256")
    if claimed!=expected_plan or claimed!=digest(encode(plan)) or plan["mode"]!="SIMULATION_ONLY" or plan["fixtureSha256"]!=PIN:
        raise ValueError("Staged plan differs")
    plan["planSha256"]=claimed
    if (root/"entry.js").read_bytes()!=template.replace(b"__BOUND_PLAN__",encode(plan)):
        raise ValueError("Staged script differs")
    for name,pin in plan["files"].items():
        checked(root/name,pin)
    packet=evaluator["decode"](receipt.read_bytes())
    if set(packet)!={"schema","fixtureSha256","planSha256","build","terminal","observations"} or \
       packet["schema"]!="BKL046_XDRZ_DQ_PJSR_RECEIPT_V1" or packet["terminal"]!="COMPLETE" or \
       packet["fixtureSha256"]!=PIN or packet["planSha256"]!=claimed:
        raise ValueError("Receipt envelope differs")
    projected=dict(schema="BKL046_XDRZ_DQ_NUMERIC_OBSERVATIONS_V1",fixtureSha256=PIN,
                   build=packet["build"],observations=packet["observations"])
    return evaluator["assess"](projected,controls)


if __name__=="__main__":
    mode,archive,root,*args=sys.argv[1:]
    archive,root=map(Path,(archive,root))
    if mode=="stage" and not args:
        print(json.dumps(stage(archive,root),separators=(",",":")))
    elif mode=="validate" and len(args)==3:
        print(json.dumps(validate(archive,root,Path(args[0]),Path(args[1]),args[2]),separators=(",",":")))
    else:
        raise ValueError("Unsupported run mode")

