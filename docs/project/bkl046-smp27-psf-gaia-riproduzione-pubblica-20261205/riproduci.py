"""Reproduce three Gaia-matched stellar PSF diagnostics from public sources."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen


REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "6b8b0730ffbfd20a839c2c859804145c935ea831"
PREFIX = "docs/project/bkl046-smp27-psf-stelle-gaia-20261205/"
GITHUB_FILES = (
    "piano.json", "verifica.py", "query-noirlab-queryclient.txt",
    "gaia-dr3-smp27-noirlab-queryclient.csv", "acquisizione-demcels.json",
    "riscontro.json", "verifica-provenienza-covarianza.py",
    "riscontro-provenienza-covarianza.json", "piano-durate.json",
    "verifica-durate.py", "riscontro-durate.json",
)
FITSES = {
    "SMP27-LMC_c35_T16.N662.t030.dr01.fits",
    "SMP27-LMC_c37_T05.N662.t030.dr01.fits",
    "SMP27-LMC_c35_T16.N662.t800.dr01.fits",
}

def github(job):
    gh, path, dest=job
    raw=subprocess.check_output([gh,"api",f"repos/{REPO}/contents/{path}?ref={HEAD}"],timeout=25)
    obj=json.loads(raw)
    contents=base64.b64decode(obj["content"])
    blob=sha1(f"blob {len(contents)}\0".encode()+contents).hexdigest()
    if (obj["path"],obj["size"],obj["sha"])!=(path,len(contents),blob):
        raise ValueError(f"{path}: public Git bytes differ")
    dest.write_bytes(contents)
    return dict(path=path,gitBlob=blob,sha256=sha256(contents).hexdigest(),bytes=len(contents))


def acquire(job):
    url,destination,meta,host=job
    u=urlsplit(url)
    if (u.scheme,u.netloc)!=("https",host) or not 0<meta["bytes"]<32<<20:
        raise ValueError("Unexpected public FITS source")
    with urlopen(url,timeout=45) as response:
        raw=response.read(meta["bytes"]+1)
    if (len(raw)!=meta["bytes"] or sha256(raw).hexdigest()!=meta["sha256"]
            or not raw.startswith(b"SIMPLE  =")):
        raise ValueError(f"{destination.name}: FITS bytes differ")
    destination.write_bytes(raw)
    return dict(file=destination.name,source=host,sha256=meta["sha256"],bytes=len(raw))


def main():
    report_path = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(prefix="smp27-gaia-replay-") as tmp:
        base = Path(tmp)
        inputs = base / "remote"
        images = base / "fits"
        inputs.mkdir()
        images.mkdir()
        with ThreadPoolExecutor(max_workers=4) as pool:
            remote_files = list(pool.map(github, [
                ("gh", PREFIX+name, inputs/name) for name in GITHUB_FILES]))
            acquisition = inputs / "acquisizione-demcels.json"
            target = json.loads(acquisition.read_bytes())["targets"][0]
            items = [row for tile in target["matchedTiles"].values()
                     for row in tile if row["file"] in FITSES]
            if len(items) != len(FITSES) or {item["file"] for item in items} != FITSES:
                raise ValueError("Pinned science image inventory changed")
            fits_files = list(pool.map(acquire, [
                (item["url"], images/item["file"], item, "datalab.noirlab.edu") for item in items]))

        catalog = inputs / "gaia-dr3-smp27-noirlab-queryclient.csv"
        fresh_psf = base / "fresh-psf.json"
        fresh_shape = base / "fresh-shape.json"
        fresh_time = base / "fresh-duration.json"
        tasks = (
            ("verifica.py", [inputs, images, catalog, acquisition, fresh_psf], fresh_psf, "riscontro.json"),
            ("verifica-provenienza-covarianza.py", [fresh_psf, catalog, images, fresh_shape], fresh_shape,
             "riscontro-provenienza-covarianza.json"),
            ("verifica-durate.py", [inputs, images, fresh_time], fresh_time, "riscontro-durate.json"),
        )
        verified = []
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
        for script, args, generated, name in tasks:
            subprocess.run([sys.executable, "-B", str(inputs/script), *map(str,args)],
                           check=True, timeout=60, env=env)
            contents = generated.read_bytes()
            if contents != (inputs/name).read_bytes():
                raise ValueError(f"{name}: rebuilt bytes differ")
            verified.append(dict(file=name,bytes=len(contents),sha256=sha256(contents).hexdigest(),
                                 byteIdentical=True))
    payload = dict(schema="BKL046_SMP27_STELLAR_PSF_PUBLIC_REPLAY_V1",
                   gitHead=HEAD, github=remote_files, downloadedFits=fits_files,
                   rebuilt=verified, usedLocalScienceArchive=False, scientificClosure=False)
    with report_path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
