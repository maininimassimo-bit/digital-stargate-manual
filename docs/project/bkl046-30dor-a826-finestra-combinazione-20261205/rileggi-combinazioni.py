"""Read back the five A826 combinations and apply the frozen ESO comparison."""
import argparse
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

CASES={"all":[1,2,3,4]} | {f"without{i}":[n for n in range(1,5) if n!=i] for i in range(1,5)}
PRODUCTS={"DATACUBE_FINAL.fits","IMAGE_FOV_0001.fits","PIXTABLE_COMBINED.fits"}
META={"execution.log","riscontro-ricetta.json"}
ROOT_FILES={"ricezione-combinazione.json","riscontro-combinazione.json"}
PLUGIN="a3ec0729ffacc9ff3221ce2c647484a55d0340920e25d24387704a5d964ceee3"
GRID="454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02"
COMPARISON="ef012a361f08ae62348910f66013ae2447c3af8383d347c95305027dd9e8176f"
BUF=4*1024**2


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def terminal(path):
    lines=path.read_text(encoding="utf-8").splitlines()
    markers=[f"DSG_A826_COMBINE_CASE_OK {case}" for case in CASES]
    marker_lines=[i for i,line in enumerate(lines) if line.startswith("DSG_A826_COMBINE_CASE_OK ")]
    if [lines[i] for i in marker_lines]!=markers or any(
        line.startswith("DSG_A826_COMBINE_ABORT") for line in lines):
        raise ValueError("Guest did not confirm five ordered completions")
    records=[(i,m) for i,line in enumerate(lines) if (
        m:=re.fullmatch(r"DSG_A826_COMBINE_RESULT (\d+) ([0-9a-f]{64})",line))]
    if len(records)!=1 or lines.count("DSG_A826_COMBINE_OK")!=1:
        raise ValueError("Guest did not publish one terminal result")
    index,match=records[0]
    if not marker_lines[-1]<index<lines.index("DSG_A826_COMBINE_OK"):
        raise ValueError("Guest terminal ordering differs")
    size=int(match[1])
    if not 0<size<=8*1024**3 or size%512:
        raise ValueError("Guest result lies outside its dedicated disk envelope")
    return size,match[2]


class ResultStream:
    def __init__(self,stream,size):
        self.stream,self.remaining=stream,size
        self.sha=sha256()

    def read(self,requested):
        values=self.stream.read(min(self.remaining,requested))
        self.remaining-=len(values)
        self.sha.update(values)
        return values


def extract(disk,size,checksum,dest):
    expected=ROOT_FILES|{f"{case}/{leaf}" for case in CASES for leaf in PRODUCTS|META}
    observed={}
    with disk.open("rb") as stream:
        readback=ResultStream(stream,size)
        with tarfile.open(fileobj=readback,mode="r|",bufsize=BUF) as archive:
            for entry in archive:
                if (entry.name not in expected or entry.name in observed or not entry.isfile()
                        or entry.issparse() or not 0<entry.size<=size
                        or (entry.name.endswith((".json",".log")) and entry.size>32*1024**2)):
                    raise ValueError(f"Unexpected result file {entry.name}")
                target=dest/entry.name
                target.parent.mkdir(exist_ok=True)
                payload=sha256()
                count=0
                with archive.extractfile(entry) as before,target.open("xb") as after:
                    for part in iter(lambda:before.read(BUF),b""):
                        after.write(part)
                        payload.update(part)
                        count+=len(part)
                if count!=entry.size:
                    raise ValueError(f"Truncated {entry.name}")
                observed[entry.name]={"bytes":count,"sha256":payload.hexdigest()}
        while readback.read(BUF):
            pass
    if readback.remaining or readback.sha.hexdigest()!=checksum or set(observed)!=expected:
        raise ValueError("Guest result digest or inventory differs")
    return observed


def validate(dest,files,shipment_sha,args):
    from astropy.io import fits
    guest=json.loads((dest/"ricezione-combinazione.json").read_bytes())
    summary=json.loads((dest/"riscontro-combinazione.json").read_bytes())
    if (guest["inputReceiptSha256"]!=shipment_sha or guest["verifiedMembers"]!=14
        or guest["cases"]!=CASES or guest["combineExecuted"] is not False
        or summary["guestReadbackReceiptSha256"]!=files["ricezione-combinazione.json"]["sha256"]
        or summary["runtime"]["pluginSha256"]!=PLUGIN or summary["combineExecuted"] is not True
        or set(summary["cases"])!=set(CASES)):
        raise ValueError("Guest receipts are not bound to shipment and runtime")
    compare=Path(__file__).with_name("confronta-combinazione.py")
    if digest(compare)!=COMPARISON or digest(args.grid/"ricevuta-griglia.json")!=GRID:
        raise ValueError("Comparator or fixed grid differs")
    reports={}
    for name,order in CASES.items():
        local=dest/name
        proof=json.loads((local/"riscontro-ricetta.json").read_bytes())
        products={leaf:files[f"{name}/{leaf}"] for leaf in PRODUCTS}
        if (proof!=summary["cases"][name] or proof["exitCode"]!=0 or proof["tableOrder"]!=order
            or proof["products"]!=products or proof["executionLogSha256"]!=files[f"{name}/execution.log"]["sha256"]):
            raise ValueError(f"{name}: result or table order differs from recipe receipt")
        for leaf in products:
            with fits.open(local/leaf,memmap=True) as hdus:
                hdus.verify("exception")
                if not any(hdu.header.get("NAXIS",0)>0 for hdu in hdus):
                    raise ValueError(f"{name}/{leaf}: FITS lacks data")
        comparison=local/"confronto-eso.json"
        cube=local/"DATACUBE_FINAL.fits"
        subprocess.run([sys.executable,"-I","-S","-B",str(compare),str(args.runtime),str(args.grid),
                        str(cube),products[cube.name]["sha256"],str(comparison)],check=True)
        reports[name]={"tableOrder":order,"products":products,"comparisonSha256":digest(comparison)}
    return reports


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("runtime",type=Path)
    parser.add_argument("serial",type=Path)
    parser.add_argument("disk",type=Path)
    parser.add_argument("shipment",type=Path)
    parser.add_argument("shipment_sha256")
    parser.add_argument("grid",type=Path)
    parser.add_argument("archive",type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    root=args.project.resolve(strict=True)
    target=args.archive.resolve()
    if target==root or not target.is_relative_to(root) or target.exists():
        raise ValueError("Use a new archive directory inside project storage")
    if digest(args.shipment)!=args.shipment_sha256:
        raise ValueError("Shipment evidence changed")
    size,checksum=terminal(args.serial)
    with tempfile.TemporaryDirectory(prefix="combine-retour-",dir=target.parent) as temp:
        dest=Path(temp)/"verified"
        dest.mkdir()
        files=extract(args.disk,size,checksum,dest)
        reports=validate(dest,files,args.shipment_sha256,args)
        result={"outputTarSha256":checksum,"outputTarBytes":size,"verifiedMembers":len(files),
                "shipmentSha256":args.shipment_sha256,"cases":reports,
                "scientificEquivalenceVerified":False}
        with (dest/"verifica-combinazioni.json").open("x",encoding="utf-8",newline="\n") as out:
            json.dump(result,out,sort_keys=True,indent=2)
            out.write("\n")
        dest.rename(target)
    print(json.dumps({"verifiedMembers":len(files),"cases":list(reports)}))


if __name__=="__main__":
    main()