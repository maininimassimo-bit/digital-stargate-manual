"""Reproduce the three DeMCELS comparisons from pinned public carriers."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
COMMIT = "55ca616f44accd040980d7601475e36ccca036d9"
P = "docs/project/"
E = "docs/bkl046-evidenze-native/"
DOR = "BKL046-30Dor-residui-stellari-firmati-20261204"
CAT = "BKL046-30Dor-PSF-stelle-comuni-20261203"
BASELINE = "BKL046-30Dor-PSF-continuo-sottratto-20261203"
RAW = "BKL046-30Dor-DeMCELS-continuuum-20261203"
LINE = "BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
N11 = "BKL046-N11-DeMCELS-trasferimento-20261203"
NCAT = "BKL046-N11-DeMCELS-PSF-stelle-comuni-20261203"
R1 = "BKL046-30Dor-DeMCELS-residui-gaia-flusso-20261205"
R2 = "BKL046-N11-DeMCELS-residui-gaia-flusso-20261205"
R3 = "BKL046-DeMCELS-residui-normalizzati-N662-20261205"

SEEDS = {
    DOR: (P+"30dor-residui-stellari-firmati-20261204", ("riscontro.json", "verifica.py")),
    CAT: (E+"30dor-psf-stelle-comuni-20261203", ("riscontro.json",)),
    BASELINE: (E+"30dor-psf-continuo-sottratto-20261203", ("riscontro.json",)),
    RAW: (E+"30dor-demcels-continuo-20261203", ("ingressi.json",)),
    LINE: (E+"30dor-demcels-candidato-fondo-20261203", ("ingressi.json",)),
    N11: (E+"n11-demcels-trasferimento-20261203", ("acquisizione.json", "gaia.json",
          "N11B-gaia-response.json", "N11C-gaia-response.json", "N11E-gaia-response.json", "N11F-gaia-response.json")),
    NCAT: (E+"n11-demcels-psf-stelle-comuni-20261203", ("riscontro.json",)),
    R1: (P+"bkl046-30dor-demcels-residui-gaia-flusso-20261205", ("verifica.py", "riscontro.json")),
    R2: (P+"bkl046-n11-demcels-residui-gaia-flusso-20261205", ("verifica.py", "riscontro.json")),
    R3: (P+"bkl046-demcels-residui-normalizzati-n662-20261205", ("verifica.py", "riscontro.json")),
}


def github(job):
    github_cli, path, dest = job
    item = json.loads(subprocess.check_output(
        [github_cli, "api", f"repos/{REPO}/contents/{path}?ref={COMMIT}"], timeout=25))
    raw = base64.b64decode(item["content"])
    blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if (item["path"], item["size"], item["sha"]) != (path, len(raw), blob):
        raise ValueError(f"{path}: Git blob mismatch")
    dest.write_bytes(raw)
    return dict(path=path, gitBlob=blob, sha256=sha256(raw).hexdigest(), bytes=len(raw))


def fetch(job):
    asset, directory = job
    name = asset.get("filename") or asset["name"]
    dest = directory / name
    url = asset["url"]
    if dest.name != name or urlsplit(url).netloc != "datalab.noirlab.edu":
        raise ValueError("Unexpected public FITS location")
    with urlopen(url, timeout=40) as response:
        if urlsplit(response.geturl()).netloc != "datalab.noirlab.edu":
            raise ValueError("Unexpected FITS redirect")
        raw = response.read(asset["bytes"] + 1)
    if len(raw) != asset["bytes"] or sha256(raw).hexdigest() != asset["sha256"]:
        raise ValueError(f"{name}: today public cutout differs from archived bytes")
    dest.write_bytes(raw)
    return dict(name=name, sha256=asset["sha256"], bytes=len(raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("github_cli")
    parser.add_argument("runtime", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="demcels-replay-", dir=args.output.parent) as temp:
        base = Path(temp)
        jobs = []
        for directory, (remote, names) in SEEDS.items():
            dest = base / directory
            dest.mkdir()
            jobs.extend((args.github_cli, f"{remote}/{name}", dest / name) for name in names)
        with ThreadPoolExecutor(max_workers=3) as pool:
            pinned_github = list(pool.map(github, jobs))
        raw_n11 = base / N11
        n11_rows = json.loads((raw_n11 / "acquisizione.json").read_bytes())
        pairs = json.loads((base / NCAT / "riscontro.json").read_bytes())["bandPairs"]
        targets = {(row["field"], row["tile"]) for row in pairs}
        fits_jobs = [(r, raw_n11) for r in n11_rows if (r["field"],r["tile"]) in targets
                     and r["kind"] in ("ha_sub_r", "N662.t030")]
        for directory in (RAW, LINE):
            container = base / directory
            rows = json.loads((container / "ingressi.json").read_bytes())["assets"]
            fits_jobs.extend((r, container) for r in rows if directory == LINE or r["product"] == "N662")
        with ThreadPoolExecutor(max_workers=3) as pool:
            fits_receipts = list(pool.map(fetch, fits_jobs))

        dor_replay = base / DOR / "replica.json"
        dor_ref = base / DOR / "riscontro.json"
        subprocess.run(
            [sys.executable, "-B", str(base/DOR/"verifica.py"), str(dor_replay),
             str(args.runtime), str(base)], check=True, timeout=120
        )
        raw_dor = dor_replay.read_bytes()
        if raw_dor != dor_ref.read_bytes():
            raise ValueError("The replay of the original signed DeMCELS measurements differs")
        dor_ref.write_bytes(raw_dor)
        generated = {DOR: dict(sha256=sha256(raw_dor).hexdigest(), bytes=len(raw_dor))}
        for folder, inputs in (
            (R1, [base / DOR / "riscontro.json", base / CAT / "riscontro.json"]),
            (R2, [base]),
            (R3, [base]),
        ):
            ref = base / folder / "riscontro.json"
            out = base / folder / "replica.json"
            subprocess.run([sys.executable, "-B", str(base/folder/"verifica.py"),
                            *map(str, inputs), str(out)], check=True, timeout=120)
            raw = out.read_bytes()
            if raw != ref.read_bytes():
                raise ValueError(f"{folder}: replay differs")
            generated[folder] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw))
    result = dict(schema="BKL046_DEMCELS_PUBLIC_REPLAY_V2", githubCommit=COMMIT,
                  githubFiles=pinned_github, publicFits=fits_receipts,
                  exactReplayedReports=generated, existingLocalArchiveUsed=False,
                  scientificClosuresAdded=0)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps({"githubFiles":len(pinned_github),"publicFits":len(fits_receipts),
                      "exactReplayedReports":generated}))


if __name__ == "__main__":
    main()
