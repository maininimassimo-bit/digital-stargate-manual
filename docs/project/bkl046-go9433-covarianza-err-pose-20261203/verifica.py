import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    original = root / "BKL046-N11B-ACS-covarianza-ERR-ingresso-20261203" / "verifica.py"
    source = original.read_bytes()
    if sha256(source).hexdigest() != spec["templateSha256"]:
        raise ValueError("Pinned detector diagnostic differs")
    source = source.decode("utf-8").replace("\r\n", "\n")

    def replace_once(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("Frozen experiment boundary changed")
        source = source.replace(old, new)

    start = source.index('    obs = root / ')
    end = source.index('    def fit_residual', start)
    source = source[:start] + """    inputs = []
    for folder, digest in spec["inputManifests"].items():
        archive = root / folder
        manifest = (archive / "fits-manifest.json").read_bytes()
        if sha256(manifest).hexdigest() != digest:
            raise ValueError("Pinned GO-9433 manifest differs")
        for p in json.loads(manifest):
            visit = p["root"][4:6]
            seconds = spec["seconds"][p["root"]]
            inputs.append(dict(name=p["file"], path=archive / p["file"], byteLength=p["bytes"],
                               sha256=p["sha256"], band="f606w", visit=visit, seconds=seconds))
    if len(inputs) != 8 or len({p["name"] for p in inputs}) != 8:
        raise ValueError("Unexpected FLT cohort")

""" + source[end:]
    replace_once('path = obs / "flc" / item["name"]', 'path = item["path"]')
    replace_once('        with fits.open(path, memmap=True, do_not_scale_image_data=True) as hd:',
                 '''        with fits.open(path, memmap=True, do_not_scale_image_data=True) as hd:
            header = hd[0].header
            if (header["PROPOSID"] != 9433 or header["EXPTIME"] != item["seconds"] or
                    header["FILTER1"].strip() != "F606W" or header["DETECTOR"].strip() != "WFC"):
                raise ValueError(f"FLT configuration differs: {path.name}")''')
    replace_once('rejectedTiles=dropped, outcomes=outcomes)',
                 'rejectedTiles=dropped, outcomes=outcomes, seconds=item["seconds"])')
    scope = {"__name__": "frozen_covariance", "__file__": str(original)}
    exec(compile(source, str(original), "exec"), scope)
    scope["main"](root, runtime, protocol, destination)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
