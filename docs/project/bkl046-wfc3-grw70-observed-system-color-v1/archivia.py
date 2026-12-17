import json,sys
from hashlib import sha256,file_digest
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

PINS={
 "BKL046-WFC3-GRW70-visite-11907-v1":"81c01dd64515fc5b4b12aa3f73577b8d19f27ae7d903a24bf61bba4df1094345",
 "BKL046-WFC3-GRW70-replica-epoche-v1":"b87a0af5d4333201d3c02e69b8b0f3482159cddc26cb0b1d938cf14e3dbd4d1a",
 "BKL046-WFC3-GRW70-11907-censimento-v1":"fd33baa1618fa4875427a83f96e2eca5d6539293d70d077edf5afeb24b3b1c7f",
 "BKL046-WFC3-QE-peso-sistema-v1":"7cfaa61b839966541484864c9ad83dca9eb9f66530d01e84a23a1937459182af",
}
SPECTRUM="grw_70d5824_stiswfcnic_003.fits"

def sha(raw):
    return sha256(raw).hexdigest()

def write(path,raw):
    with path.open("xb") as f:
        f.write(raw)

def main():
    root,volume,mirror=map(Path,sys.argv[1:])
    for name,digest in PINS.items():
        with (volume/name/(name+".zip")).open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=digest:
                raise ValueError(f"Parent archive differs: {name}")
    members={n:(root/n).read_bytes() for n in ("README.md","analizza.py","archivia.py","protocollo.json","riscontro.json","replay.json")}
    spec=json.loads(members["protocollo.json"])
    raw=(volume/"BKL046-ACS-GRW-CALSPEC-bandpass-v1"/SPECTRUM).read_bytes()
    if sha(raw)!=spec["spectralPin"]:
        raise ValueError("CALSPEC spectrum differs")
    members["source/"+SPECTRUM]=raw
    for chip,digest in spec["apertureEE"].items():
        leaf=f"wfc3uvis{chip}_aper_007_syn.csv"
        raw=(volume/"BKL046-WFC3-EE-ammassi-v1"/leaf).read_bytes()
        if sha(raw)!=digest:
            raise ValueError(f"Aperture correction differs: {chip}")
        members["source/"+leaf]=raw
    if members["riscontro.json"]!=members["replay.json"] or (
            json.loads(members["riscontro.json"])["protocolSha256"]!=sha(members["protocollo.json"])):
        raise ValueError("Replay or protocol binding differs")
    leaf="BKL046-WFC3-GRW70-riscontro-throughput-v1.zip"
    local=root/leaf
    mirror.mkdir(exist_ok=True)
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for n,data in members.items():
            archive.writestr(n,data)
    raw=local.read_bytes()
    remote=mirror/leaf
    write(remote,raw)
    for p in (local,remote):
        if p.read_bytes()!=raw:
            raise ValueError("Archive copy differs")
        with ZipFile(p) as archive:
            if archive.namelist()!=list(members) or any(archive.read(n)!=data for n,data in members.items()):
                raise ValueError(f"Archive members differ: {p}")
    receipt=dict(archive=leaf,sha256=sha(raw),copies=2,parents=PINS,members={n:sha(v) for n,v in members.items()})
    write(root/"custodia.json",(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode())
    print(sha(raw),len(members),flush=True)
if __name__=="__main__":
    main()
