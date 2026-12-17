from copy import deepcopy
from io import BytesIO
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DQ_TOOL = BASE / "BKL046-N11B-Drizzle-DQ-geometria-20261204" / "valuta.py"
DQ_SHA = "d24e2a178bae96b6b99f1f2104a79123f22be7da1553048fa13f65df6adbf294"
PHASE_DIR = BASE / "BKL046-N11B-Drizzle-testimone-frazionario-20261204"
ORION_DIR = BASE / "BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
SOURCE = "{http://www.pixinsight.com/xdrz}SourceImage"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def write_once(path, raw):
    with path.open("xb") as file:
        file.write(raw)
    need(path.read_bytes() == raw, "WITNESS_REREAD")


def stage_family(root, files, digest, et):
    root.mkdir()
    original = {}
    staged = {}
    loaded = {}
    for filename, raw in files.items():
        path = root / filename
        if filename.endswith(".xdrz"):
            parsed = et.fromstring(raw)
            leaf = parsed.find(SOURCE)
            need(leaf is not None and leaf.text in files and leaf.text.endswith(".xisf"), "WITNESS_XDRZ_SOURCE")
            source = leaf.text
            leaf.text = (root / source).as_posix()
            content = et.tostring(parsed, encoding="utf-8", xml_declaration=True)
            again = et.fromstring(content)
            pinned = again.find(SOURCE)
            need(pinned.text == (root / source).as_posix(), "WITNESS_XDRZ_STAGED_SOURCE")
            pinned.text = source
            need(et.tostring(again) == et.tostring(et.fromstring(raw)), "WITNESS_XDRZ_STAGED_METADATA")
        else:
            need(filename.endswith(".xisf"), "WITNESS_ASSET_KIND")
            content = raw
        write_once(path, content)
        original[filename] = digest(raw)
        staged[path.as_posix()] = digest(content)
        loaded[filename] = path.as_posix()
    return original, staged, loaded


def read_families(q):
    with zipfile.ZipFile(BytesIO(q["read"](PHASE_DIR / "testimone.zip", q["GEOMETRY_ARCHIVE"]))) as fixture:
        protocol = fixture.read("protocollo.json")
        need(q["digest"](protocol) == q["GEOMETRY_PROTOCOL"], "WITNESS_GEOMETRY_PROTOCOL")
        pins = q["decode"](protocol)["assets"]
        need(set(pins) == {"reference.xisf","shifted.xisf","reference.xdrz","shifted.xdrz"}, "WITNESS_GEOMETRY_ASSETS")
        phase = {name:fixture.read(name) for name in pins}
        for name, raw in phase.items():
            need(q["digest"](raw) == pins[name], "WITNESS_GEOMETRY_ASSET")
    with zipfile.ZipFile(BytesIO(q["read"](ORION_DIR / "xdrz-maschera.zip", q["DQ_ARCHIVE"]))) as fixture:
        pins = q["decode"](fixture.read("manifest.json"))
        names = ("reference.xisf","shifted.xisf","reference.xdrz",*(f"shifted-{kind}.xdrz" for kind in q["KINDS"]))
        dq = {name: fixture.read(f"witness/{name}") for name in names}
        for name, raw in dq.items():
            row = pins[f"witness/{name}"]
            need(q["digest"](raw) == row["sha256"] and len(raw)==row["bytes"], "WITNESS_DQ_ASSET")
    return phase, dq


def stage(scratch, q, context, np):
    import xml.etree.ElementTree as et
    et.register_namespace("", "http://www.pixinsight.com/xdrz")
    et.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    phase_assets, dq_assets = read_families(q)
    g_original, g_staged, g = stage_family(scratch/"geometry", phase_assets, q["digest"], et)
    d_original, d_staged, d = stage_family(scratch/"dq", dq_assets, q["digest"], et)
    operations = []
    for scale in (1, 2):
        x,y = context[0]["probes"](scale)
        operations.append(dict(family="geometry", scale=scale, variant="unmasked", x=x, y=y, rejection=False,
                               inputs=[g["reference.xdrz"],g["shifted.xdrz"]],
                               images=[g["reference.xisf"],g["shifted.xisf"]]))
    for scale in (1, 2):
        x,y = q["dq_probes"](scale)
        for kind in q["KINDS"]:
            operations.append(dict(family="dq", scale=scale, variant=kind, x=x, y=y, rejection=kind!="unmasked",
                                   inputs=[d["reference.xdrz"],d[f"shifted-{kind}.xdrz"]],
                                   images=[d["reference.xisf"],d["shifted.xisf"]]))
    canonical = [{key:value for key,value in row.items() if key not in ("inputs","images")} for row in operations]
    subject = dict(operations=canonical, geometryAssetPins=g_original, dqAssetPins=d_original)
    binding = dict(leaseMode="OFFLINE_FIXTURE", request="replica-request-n11b",
                   reservation="replica-reservation-n11b", witnessPlanSha256=q["digest"](q["encode"](subject)))
    plan = dict(build=1719,binding=binding,geometryFixture=q["GEOMETRY_PROTOCOL"],dqFixture=q["DQ_ARCHIVE"],
                operations=operations,assets=g_staged | d_staged,output=(scratch/"receipt.json").as_posix())
    plan_raw = q["encode"](plan)
    write_once(scratch/"plan.json", plan_raw)
    template = (HERE/"cattura.js").read_bytes()
    need(template.count(b"__BOUND_PLAN__") == 1, "WITNESS_PLAN_RENDER")
    write_once(scratch/"entry.js",template.replace(b"__BOUND_PLAN__",plan_raw))
    phase, dq = q["mock"](context,np,[(0.,0.),(-.25,-.25)],[(-2,1),(3,-1)],[1,1],["detector"]*2)
    frames = q["decode"](phase)["frames"] + dq["frames"]
    write_once(scratch/"frames.json",q["encode"](frames))
    return plan, binding


def verify_combined(raw, expected_sha, binding, q, context, np):
    need(q["digest"](raw)==expected_sha, "COMBINED_RECEIPT_PIN")
    packet = q["decode"](raw)
    need(type(packet) is dict and set(packet)=={
        "schema","mode","build","binding","geometryFixture","dqFixture","geometry","dq"
    } and packet["schema"]=="BKL046_N11B_COMBINED_WITNESS_CAPTURE_V1" and packet["mode"]=="REPLICA"
         and type(packet["build"]) is int and packet["build"]==1719
         and packet["geometryFixture"]==q["GEOMETRY_PROTOCOL"] and packet["dqFixture"]==q["DQ_ARCHIVE"],
         "COMBINED_RECEIPT_SCOPE")
    need(packet["binding"] == binding and binding["leaseMode"]=="OFFLINE_FIXTURE", "COMBINED_BINDING")
    phase = q["encode"](dict(schema="BKL046_DRIZZLE_PHASE_NUMERIC_V1",build=1719,
                             fixtureSha256=packet["geometryFixture"],frames=packet["geometry"]))
    phase_sha = q["digest"](phase)
    dq = q["encode"](dict(schema="BKL046_DQ_CONDITIONAL_NUMERIC_V1",build=1719,
                          fixtureSha256=packet["dqFixture"],geometryCaptureSha256=phase_sha,frames=packet["dq"]))
    return q["assess"](phase,dq,(phase_sha,q["digest"](dq)),context,np)


def simulate(node, scratch, name, failure=None):
    run = subprocess.run([node,str(HERE/"simula.cjs"),str(scratch),name],capture_output=True,timeout=18)
    if failure:
        need(run.returncode!=0 and failure in run.stderr, "WITNESS_TAMPER_ACCEPTED")
        need(not (scratch/"receipt.json").exists(), "WITNESS_PARTIAL_OUTPUT")
        return {"scenario":name,"refused":True}
    need(run.returncode==0, f"{name}: {run.stderr.decode(errors='replace')}")
    return json.loads(run.stdout)


def main():
    node,runtime,temporary,report = sys.argv[1:]
    from hashlib import sha256
    need(sha256(DQ_TOOL.read_bytes()).hexdigest()==DQ_SHA,"WITNESS_DQ_CODE_PIN")
    q = runpy.run_path(str(DQ_TOOL))
    sys.path.insert(0,runtime)
    import numpy as np

    context = q["load"](np)
    with tempfile.TemporaryDirectory(prefix="bkl046-n11b-testimoni-",dir=temporary) as tmp:
        scratch = Path(tmp)
        plan, binding = stage(scratch,q,context,np)
        receipt = scratch/"receipt.json"
        scenarios = [simulate(node,scratch,key) for key in ("noReplicaFlag","oldBuild","lastWindowMissing",
                                                            "lastIntegrationFailed","existingReceipt")]
        receipt.unlink()
        tampered = Path(plan["operations"][4]["inputs"][1])
        old = tampered.read_bytes()
        tampered.write_bytes(old+b" ")
        scenarios.append(simulate(node,scratch,"alteredDqSidecar",failure=b"AssertionError"))
        tampered.write_bytes(old)
        scenarios.append(simulate(node,scratch,"success"))
        raw = receipt.read_bytes()
        pin = q["digest"](raw)
        classification = verify_combined(raw,pin,binding,q,context,np)
        need(classification["supportsDetectorCoordinateModel"],"WITNESS_REPLICA_MODEL")
        need(all(q["digest"](Path(file).read_bytes())==expected for file,expected in plan["assets"].items()),
             "WITNESS_ASSET_READBACK")
        decoded = q["decode"](raw)
        refusals = {}
        for case in ("changedBinding","nativeLabel","missingVariant","swappedDqFrames","externalPin"):
            candidate = deepcopy(decoded)
            expected = None
            if case=="changedBinding":
                candidate["binding"]["request"]="other-request"
                expected = "COMBINED_BINDING"
            elif case=="nativeLabel":
                candidate["mode"]="NATIVE_CAPTURE"
                expected = "COMBINED_RECEIPT_SCOPE"
            elif case=="missingVariant":
                candidate["dq"].pop()
                expected = "DQ_CAPTURE_COUNT"
            elif case=="externalPin":
                expected = "COMBINED_RECEIPT_PIN"
            else:
                candidate["dq"][1],candidate["dq"][2]=candidate["dq"][2],candidate["dq"][1]
                expected = "DQ_CAPTURE_GEOMETRY"
            body = q["encode"](candidate)
            try:
                verify_combined(body,"a"*64 if case=="externalPin" else q["digest"](body),binding,q,context,np)
            except ValueError as error:
                need(str(error)==expected,str(error))
                refusals[case] = expected
            else:
                raise ValueError(f"WITNESS_ACCEPTED_CHANGED_PACKET:{case}")
    record = dict(schema="BKL046_N11B_COMBINED_WITNESS_REHEARSAL_V1",captureSha256=pin,simulatedIntegrations=8,
                  stagedAssetCount=len(plan["assets"]),classification=classification,scenarios=scenarios,
                  packetRefusals=refusals,nativeExecutions=0,admissionRequested=False)
    write_once(Path(report),q["encode"](record))
    print(json.dumps({"integrations":8,"refusals":len(refusals)+len(scenarios)-1,
                      "addressing":classification["addressing"]}))


if __name__ == "__main__":
    main()