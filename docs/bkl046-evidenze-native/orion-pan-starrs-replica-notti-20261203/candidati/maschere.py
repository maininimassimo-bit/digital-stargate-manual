from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen


def download(item):
    source = "https://ps1images.stsci.edu"+item["listed"]["filename"]
    with urlopen(source,timeout=22) as reply:
        raw = reply.read(15*1024*1024+1)
    if len(raw)>15*1024*1024 or len(raw)%2880 or not raw.startswith(b"SIMPLE  ="):
        raise ValueError(f"Unexpected original FITS {source}")
    return dict(label=item["label"],epoch=item["epoch"],file=item["file"].replace("-mask.fits","-mask-original.fits"),
                source=source,bytes=len(raw),sha256=sha256(raw).hexdigest()),raw


def main():
    directory = Path(sys.argv[1])
    raw = (directory/"acquisizione.json").read_bytes()
    source_digest = sha256(raw).hexdigest()
    if source_digest!="c3b48b97c2049eea63fc44fa10b50bd0172c4783dd526f497b269e9103e150cb":
        raise ValueError("Unexpected acquisition manifest")
    items = [r for r in json.loads(raw)["assets"] if r["kind"]=="mask"]
    with ThreadPoolExecutor(max_workers=4) as t:
        masks=list(t.map(download,items))
    for entry,data in masks:
        with (directory/entry["file"]).open("xb") as file:
            file.write(data)
    report = dict(cutoutManifestSha256=source_digest,assets=[r for r,_ in masks])
    with (directory/"maschere-originali.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    print(len(masks),sum(r["bytes"] for r,_ in masks))


if __name__=="__main__":
    main()

