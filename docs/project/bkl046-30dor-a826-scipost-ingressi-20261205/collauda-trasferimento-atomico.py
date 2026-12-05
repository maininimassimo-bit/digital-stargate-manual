"""Check that a failed scipost transfer can be retried at the same path."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

root,work=map(Path,sys.argv[1:])


def write(path,payload):
    path.write_text(json.dumps(payload),encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


with tempfile.TemporaryDirectory(prefix="collaudo-posa-atomica-",dir=work) as folder:
    tmp=Path(folder)
    science,sky=tmp/"science",tmp/"sky"
    science.mkdir()
    sky.mkdir()
    inventory=json.loads((work/"inventario.json").read_bytes())
    first=inventory["stages"][0]
    products,sky_proof,items={},{},{}
    for index,row in enumerate(first["inputs"],1):
        role=row["role"]
        if "asset" in row:
            name=row["asset"]
            location=tmp/name
            inventory["staticAssets"][name]["path"]=location.relative_to(root).as_posix()
            record=inventory["staticAssets"][name]
        elif role=="PIXTABLE_OBJECT":
            name=row["product"]
            leaf=science/"posa-01"/f"IFU-{name[-7:-5]}"
            leaf.mkdir(parents=True)
            location=leaf/name
            record=products.setdefault(name,{})
        else:
            name=row["product"]
            location=sky/name
            record=sky_proof.setdefault(name,{})
        payload=f"pose-input-{index}-{role}\n".encode()
        location.write_bytes(payload)
        record.update(bytes=len(payload),sha256=sha256(payload).hexdigest())
        items[name]=(location,payload)
    inv=tmp/"inventory.json"
    write(inv,inventory)
    proof=tmp/"proof.json"
    write(proof,{"inventorySha256":digest(inv),"sky":sky_proof,"stages":[
        {"stage":first["id"],"readyForControlledScipost":True,"products":products,"missingIfus":[]}]})
    dest=tmp/"handoff"
    argv=[sys.executable,"-I","-S","-B",str(work/"prepara-trasferimento.py"),str(root),
          str(inv),str(proof),str(science),str(sky),"1",str(dest)]
    leaf,data=next(reversed(items.values()))
    leaf.write_bytes(bytes([data[0]^1])+data[1:])
    broken=subprocess.run(argv,capture_output=True,text=True)
    if (broken.returncode==0 or dest.exists() or list(tmp.glob("handoff-staging-*"))
            or "Transfer source differs from verification" not in broken.stderr):
        raise ValueError(f"Transfer did not fail cleanly: {broken.stderr}")
    leaf.write_bytes(data)
    subprocess.run(argv,capture_output=True,text=True,check=True)
    tar=dest/"ingressi.tar"
    receipt=json.loads((dest/"consegna.json").read_bytes())
    if receipt["transfer"]["sha256"]!=digest(tar) or receipt["inputOrder"]!=list(items):
        raise ValueError("Retry receipt differs")
    with tarfile.open(tar) as bundle:
        if [item.name for item in bundle]!=list(items):
            raise ValueError("Retry archive order differs")
        for name,(_,expected) in items.items():
            if bundle.extractfile(name).read()!=expected:
                raise ValueError(f"Retry content differs for {name}")
result={"scope":"32 simulated inputs of the first-pose layout",
        "lateAlterationRejected":True,"destinationAbsentAfterFailure":True,
        "retrySameDestination":True,"membersReread":len(items)}
with (work/"collaudo-trasferimento-atomico.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(result))