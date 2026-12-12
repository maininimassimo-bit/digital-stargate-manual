from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen


PRODUCTS = {"J0378":62586, "J0395":62594, "gSDSS":62601, "rSDSS":62598}
BASE = "https://archive.cefca.es/catalogues/vo/siap/jplus-dr2/get_fits"


def main():
    root = Path(sys.argv[1])
    kind = sys.argv[2]
    if kind not in {"science","weight"}:raise ValueError("Select science or weight")
    requested = sys.argv[3:]
    if not requested or len(set(requested))!=len(requested):raise ValueError("Select distinct bands")

    def download(pair):
        band, ident=pair
        endpoint = BASE if kind=="science" else BASE.removesuffix("get_fits")+"get_weight"
        url=f"{endpoint}?id={ident}"
        name=f"JPLUS-00579-{band}.fz" if kind=="science" else f"JPLUS-00579-{band}-weight.fz"
        path=root/name
        partial=root/f"{name}.partial"
        if path.exists() or partial.exists():
            raise ValueError(f"Destination is not empty: {name}")
        acc=sha256()
        total=0
        with urlopen(url,timeout=25) as source, partial.open("xb") as target:
            if source.headers.get_content_type()!="image/fits":
                raise ValueError("Unexpected content type")
            while chunk:=source.read(1_048_576):
                total+=len(chunk)
                if total>450_000_000:raise ValueError("Exceeded size cap")
                acc.update(chunk)
                target.write(chunk)
        if total<2_000 or total%2880!=0:
            raise ValueError("Incomplete FITS payload")
        partial.rename(path)
        print(f"{band}: {total} bytes",file=sys.stderr,flush=True)
        return dict(kind=kind,band=band,imageId=ident,url=url,filename=name,bytes=total,sha256=acc.hexdigest())
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(download,((band,PRODUCTS[band]) for band in requested)))
    print(json.dumps(dict(schema="BKL046_JPLUS_DR2_FULL_COADDS_V1",files=rows),indent=2))


if __name__=="__main__":
    main()
