from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(__file__).resolve().parent
inventory = Path(r"O:\BKL046-ACS10775-campi-multivisita-v1\replay-H")
cache = Path(r"O:\BKL046-NGC288-RAW-riferimenti-v1")
targets = {"NGC4833": 10, "NGC6496": 30, "NGC5139": 4}
mast = json.loads((inventory / "products.json").read_bytes())["data"]
pairs = json.loads((inventory / "riscontro.json").read_bytes())["pairs"]
cached = json.loads((cache / "manifest.json").read_bytes())["files"]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def refs(header):
    return {key: value[5:] for key, value in header.items() if isinstance(value, str)
            and re.fullmatch(r"jref\$[a-z0-9_]+\.fits", value)}


def validate(path, kind, config):
    with fits.open(path) as hdus:
        hdus.verify("exception")
        if kind == "reference":
            return
        header = hdus[0].header
        require(header["ROOTNAME"].lower() == config["root"] and
                header["INSTRUME"] == "ACS" and header["DETECTOR"] == "WFC" and
                header["EXPTIME"] == config["seconds"], f"Exposure identity mismatch: {path}")
        if kind == "flt":
            require(refs(header) == config["refs"] and
                    header["CAL_VER"] == config["calacs"] and
                    header["CRDS_CTX"] == config["crds"], f"Archived FLT drift: {path}")


def fetch(entry):
    name, (url, expected, kind, config) = entry
    folder = base / ("references" if kind == "reference" else kind)
    target = folder / name
    partial = folder / (name + ".partial")
    receipt = dict(url=url)
    own_partial = False
    try:
        reused = kind == "reference" and cached.get(name, {}).get("url") == url
        digest = sha256()
        size = 0
        if reused:
            prior = cached[name]
            require((cache / name).stat().st_size == prior["bytes"], name)
            read = (cache / name).open("rb")
            declared = prior["bytes"]
        else:
            read = urlopen(url, timeout=30)
            declared = read.headers.get("Content-Length")
        with read as response:
            require(reused or response.geturl() == url, f"Unexpected redirect: {url}")
            with partial.open("xb") as stream:
                own_partial = True
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    require(size <= 512 * 1024 * 1024, f"FITS exceeds maximum size: {name}")
                    digest.update(chunk)
                    stream.write(chunk)
        require(size and size % 2880 == 0 and (expected is None or size == expected) and
                (declared is None or size == int(declared)), f"Unexpected FITS size: {name}")
        if reused:
            require(digest.hexdigest() == prior["sha256"], f"Cached digest mismatch: {name}")
        validate(partial, kind, config)
        partial.rename(target)
        return name, dict(receipt, sha256=digest.hexdigest(), bytes=size, reused=bool(reused))
    except Exception as exc:
        return name, dict(receipt, error=f"{type(exc).__name__}: {exc}")
    finally:
        if own_partial:
            partial.unlink(missing_ok=True)


def main():
    exposures, files = {}, {}
    for pair in pairs:
        target = pair["target"]
        if target not in targets:
            continue
        require(pair["passesMetadataScreen"] and len(pair["shortRoots"]) == 2 and
                len(pair["associations"]) == 2, target)
        for root, association in zip(pair["shortRoots"], pair["associations"], strict=True):
            h = fits.Header.fromfile(inventory / "headers" / f"{root}.bin")
            require(len(refs(h)) == 15 and h["EXPTIME"] == targets[target], root)
            config = dict(target=target, root=root, association=association, refs=refs(h),
                          seconds=targets[target], calacs=h["CAL_VER"], crds=h["CRDS_CTX"])
            exposures[root] = config
            for kind in ("raw", "flt"):
                name = f"{root}_{kind}.fits"
                row, = [r for r in mast if r["productFilename"] == name and
                        r["dataRights"] == "PUBLIC" and str(r["proposal_id"]) == "10775"]
                files[name] = (f"https://stpubdata.s3.amazonaws.com/hst/public/j9l9/{root}/{name}",
                               row["size"], kind, config)
            for name in config["refs"].values():
                files[name] = (f"https://hst-crds.stsci.edu/unchecked_get/references/hst/{name}",
                               None, "reference", None)
    require(len(exposures) == 6, "Six short exposures required")
    for out in ("references", "raw", "flt"):
        (base / out).mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        acquired = dict(pool.map(fetch, sorted(files.items())))
    report = dict(exposures=exposures, files=acquired, calibrationExecuted=False)
    with (base / "manifest-acquisizione.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    errors = {key: row["error"] for key, row in acquired.items() if "error" in row}
    print(json.dumps(dict(verified=len(acquired)-len(errors), bytes=sum(r.get("bytes", 0)
                          for r in acquired.values()), errors=errors)))
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
