"""Exercise scipost receiver with one authentic FITS table and 31 fixture members."""
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

root, work, real, deb = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
def load(name):
    spec = importlib.util.spec_from_file_location(name, work / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

sender = load("prepara-trasferimento")
receiver = load("ricevi-ingressi-scipost")
raw = deb.read_bytes()
offset = 8
while offset < len(raw):
    header = raw[offset:offset+60]
    end = offset+60+int(header[48:58])
    if header[:16].decode("ascii").strip().rstrip("/") == "data.tar.xz":
        with tarfile.open(fileobj=io.BytesIO(raw[offset+60:end]), mode="r:xz") as archive:
            plugin_data = archive.extractfile("./usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost.so").read()
        break
    offset = end + end % 2
else:
    raise ValueError("Archived package lacks plugin")

with tempfile.TemporaryDirectory(prefix="scipost-seed-fixture-",dir=work) as temporary:
    staging = Path(temporary)
    seed = staging / "seed"
    seed.mkdir()
    plugin = staging / "muse_scipost.so"
    plugin.write_bytes(plugin_data)
    fixtures = staging / "fixtures"
    fixtures.mkdir()
    actual = json.loads((real.parent/"riscontro.json").read_bytes())["products"][real.name]
    rows = [{"name":real.name,"role":"PIXTABLE_OBJECT","path":real.relative_to(root).as_posix(),
             "bytes":real.stat().st_size,"sha256":actual}]
    others = [(f"PIXTABLE_OBJECT_0001-{i:02}.fits","PIXTABLE_OBJECT") for i in range(2,25)]
    others.extend((role+".fits",role) for role in receiver.ROLE_COUNTS if role!="PIXTABLE_OBJECT")
    for name, role in others:
        source = fixtures / name
        payload = f"transfer fixture {name}\n".encode()
        source.write_bytes(payload)
        rows.append({"name":name,"role":role,"path":source.relative_to(root).as_posix(),
                     "bytes":len(payload),"sha256":sha256(payload).hexdigest()})
    sidecars = {
        "stage.sof": "".join(f"{receiver.GUEST_INPUT}{r['name']} {r['role']}\n" for r in rows),
        "SHA256SUMS": "".join(f"{r['sha256']}  {r['name']}\n" for r in rows),
    }
    for name, text in sidecars.items():
        (seed/name).write_bytes(text.encode())
    tar_path = staging / "ingressi.tar"
    info = sender.archive_payload(root,rows,tar_path)
    delivery = {"stage":"fixture-MUSE.2014-08-19T09:10:05.503_pst", "recipeArguments":receiver.RECIPE_ARGUMENTS,
                "transfer":info,"inputOrder":[r["name"] for r in rows],
                "sidecarDigests":{a:sha256(b.encode()).hexdigest() for a,b in sidecars.items()}}
    (seed/"consegna.json").write_text(json.dumps(delivery), encoding="utf-8")
    target = staging/"received"
    receipt = staging/"receipt.json"
    cli=[sys.executable,"-I","-S","-B",str(work/"ricevi-ingressi-scipost.py"),str(seed),str(tar_path)]
    subprocess.run([*cli,str(plugin),str(target),str(receipt)],check=True,timeout=160)
    result = json.loads(receipt.read_bytes())
    if result["verifiedMembers"]!=32 or receiver.sha(target/real.name)!=actual:
        raise ValueError("Actual FITS changed after receive")
    failures={}
    wrong_plugin=staging/"wrong.so"
    wrong_plugin.write_bytes(b"fixture")
    attempts=[("wrongPlugin",wrong_plugin,"plugin differs before execution")]
    for label, candidate, error in attempts:
        dest=staging/label
        rec=staging/(label+".json")
        out=subprocess.run([*cli,str(candidate),str(dest),str(rec)],
                           capture_output=True,text=True,timeout=30)
        if out.returncode!=1 or rec.exists() or dest.exists() or error not in out.stderr:
            raise ValueError(f"{label} fixture not refused: {out}")
        failures[label]=True
    (seed/"stage.sof").write_bytes(b"replacement")
    dest=staging/"changedSof"
    rec=staging/"changedSof.json"
    out=subprocess.run([*cli,str(plugin),str(dest),str(rec)],capture_output=True,text=True,timeout=30)
    if out.returncode!=1 or rec.exists() or dest.exists() or "seed sidecar differs" not in out.stderr:
        raise ValueError(f"Changed SOF fixture not refused: {out}")
    failures["changedSof"]=True
    (seed/"stage.sof").write_bytes(sidecars["stage.sof"].encode())
    with tar_path.open("r+b") as raw_tar:
        raw_tar.seek(512)
        current=raw_tar.read(1)
        raw_tar.seek(512)
        raw_tar.write(bytes([current[0]^0xff]))
    dest=staging/"changedPayload"
    rec=staging/"changedPayload.json"
    out=subprocess.run([*cli,str(plugin),str(dest),str(rec)],capture_output=True,text=True,timeout=160)
    if out.returncode!=1 or rec.exists() or "guest input differs from host SHA-256" not in out.stderr:
        raise ValueError(f"Changed payload fixture not refused: {out}")
    failures["changedPayload"]=True
proof={"scope":"host execution of guest receiver on 1 authentic FITS and 31 fixtures",
       "realIfuSha256":actual,"verifiedMembers":result["verifiedMembers"],
       "transferSha256":result["transferSha256"],"pluginSha256":result["pluginSha256"],
       "refusals":failures,"guestLaunched":False,"recipeExecuted":False}
with (work/"ricezione-scipost-collaudo.json").open("x", encoding="utf-8",newline="\n") as out:
    json.dump(proof,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(proof))