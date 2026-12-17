"""Fetch the whole public IGAPS frames fixed by the geometry-only selection."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
from urllib.request import urlopen


def main():
    root, source = map(Path, sys.argv[1:])
    previous = root.resolve().parent / "BKL046-IC1805-IGAPS-bordi-coppie-v1"
    parent_raw = (previous/"protocollo.json").read_bytes()
    p_local = json.loads((root/"protocollo.json").read_bytes())
    assert sha256(parent_raw).hexdigest() == p_local["v156Protocol"]
    p = json.loads(parent_raw)
    raw = (root/"selezione.json").read_bytes()
    plan = json.loads(raw)
    assert not plan["intensitiesRead"]
    assert plan["protocolSha256"] == sha256((root/"protocollo.json").read_bytes()).hexdigest()
    files = {}
    for name in ("candidati.json","acquisizione-header.json"):
        data = (source/name).read_bytes()
        assert sha256(data).hexdigest() == p["inputs"][name]
        files[name] = json.loads(data)
    runs = {run for pair in plan["selected"].values() for view in pair["views"] for run in view[1:]}
    rows = [row for row in files["candidati.json"]["rows"] if row["run"] in runs]
    assert len(runs) == 12 and {row["run"] for row in rows} == runs
    assert all(row["band"] in ("halpha", "r_i") for row in rows)
    dest = root/"fotogrammi"
    dest.mkdir(exist_ok=True)

    def fetch(row):
        key = f'{row["run"]}-{row["ccd"]}'
        bound = files["acquisizione-header.json"][key]
        parts = urlsplit(bound["url"])
        assert parts.hostname == "www.star.ucl.ac.uk" and parts.path.endswith(f"/r{key}.fits.fz")
        assert parts.scheme in ("https","http")
        url = bound["url"]
        path = dest / f"r{key}.fits.fz"
        if path.exists():
            data = path.read_bytes()
        else:
            with urlopen(url, timeout=40) as response:
                data = response.read(20_000_001)
        assert 28800 < len(data) <= 20_000_000 and len(data)%2880 == 0
        assert sha256(data[:bound["bytes"]]).hexdigest() == bound["sha256"], key
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        return dict(row, file=path.name, prefixSha256=bound["sha256"],
                    bytes=len(data), sha256=sha256(data).hexdigest(), url=url)

    with ThreadPoolExecutor(max_workers=6) as pool:
        downloads = list(pool.map(fetch, rows))
    with (root/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(selectionSha256=sha256(raw).hexdigest(), frames=downloads),
                  out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(dict(files=len(downloads), bytes=sum(row["bytes"] for row in downloads))))


if __name__=="__main__":
    main()
