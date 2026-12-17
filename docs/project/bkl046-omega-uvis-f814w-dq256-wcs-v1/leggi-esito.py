"""Read the offline guest result without extracting arbitrary paths."""
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import re
from shutil import copyfileobj
import tarfile

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
registered=Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1")
old=Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
mask=re.compile(r"(?:control|candidate)-idva07[a-z0-9]{2}q_sci[12]_crmask\.fits")
metadata={"exit.txt","replay-control.json","replay-candidate.json","run.log","runtime.json"}

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    path=base/"uvis-mask-result.raw"
    out=base/"export"
    out.mkdir()
    names=set()
    with tarfile.open(path,"r:") as t:
        for member in t:
            parts=PurePosixPath(member.name).parts
            assert member.name.casefold() not in names
            names.add(member.name.casefold())
            if member.isdir() and parts==("result",):
                continue
            assert member.isfile() and len(parts)==2 and parts[0]=="result",member.name
            leaf=parts[1]
            assert leaf in metadata or mask.fullmatch(leaf),leaf
            assert 0<member.size<24*1024*1024
            with t.extractfile(member) as src,(out/leaf).open("xb") as dst:
                copyfileobj(src,dst)
            assert (out/leaf).stat().st_size==member.size
    code=int((out/"exit.txt").read_text())
    assert code==0,code
    assert (out/"runtime.json").read_bytes()==(old/"export/result/runtime.json").read_bytes()
    selected=json.loads((base/"inputs.json").read_bytes())
    combined={}
    configs={}
    for group,bits in (("control",0),("candidate",256)):
        doc=json.loads((out/f"replay-{group}.json").read_bytes())
        assert doc["group"]==group and doc["inputFiles"]==selected
        assert doc["settings"]["combine_type"]=="minmed" and doc["settings"]["driz_sep_bits"]==bits
        assert len(doc["maskSha256"])==4
        combined.update({f"{group}-{name}":pin for name,pin in doc["maskSha256"].items()})
        configs[group]=doc["settings"]
        for r in selected["frames"].values():
            assert digest(source/"flc"/r["file"])==r["originalSha256"]
            assert digest(registered/"registered"/r["file"])==r["sha256"]
            assert all(x["name"]=="BKL046-FPR-AFFINE-01" for x in doc["linuxGuestActiveWcs"][r["file"]].values())
            assert all(x["otherBitsChanged"]==0 for x in doc["dq"][r["file"]].values())
    assert {k:v for k,v in configs["control"].items() if k!="driz_sep_bits"}=={k:v for k,v in configs["candidate"].items() if k!="driz_sep_bits"}
    parent=old/"drizzle-offline.qcow2"
    proc=json.loads((base/"avvio.json").read_bytes())
    assert digest(parent)==proc["parentQcowSha256"]
    assert digest(base/"uvis-mask-seed.iso")==proc["isoSha256"]
    assert len(combined)==8 and set(p.name for p in out.glob("*_crmask.fits"))==set(combined)
    for name,d in combined.items():
        assert digest(out/name)==d
    assert proc["seedMemberSha256"]["protocollo.json"]==digest(base/"protocollo.json")
    report=dict(guestExit=code,parentAndOriginalFlcUnchanged=True,seedSha256=proc["isoSha256"],
                maskFiles=len(combined),onlyParameterChanged="driz_sep_bits", linuxGuestVerifiedRegisteredWcs=True,manifest={p.name:digest(p) for p in out.iterdir()},
                photometryMeasured=False,scientificClosures=0)
    data=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    with (base/"esito-guest.json").open("xb") as f:
        f.write(data)
    print(data.decode())

if __name__=="__main__":
    main()
