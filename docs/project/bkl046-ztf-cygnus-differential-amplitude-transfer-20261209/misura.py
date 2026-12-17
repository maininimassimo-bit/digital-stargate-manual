"""Run the pinned Orion differential measurement over the archived Cygnus detector."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def adapt_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected Orion adapter contract: {old}")
    return source.replace(old, new)


def main(archive, orion, robust, runtime, output):
    root = Path(__file__).parent
    authority = "1b4cecf071147ee9ef99ed7902d4191a365757c0f934b8a6a095c6369a6ebe9c"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    acquisition = json.loads(pinned(archive / "piano.json", plan["acquisitionPlanSha256"]))
    manifest = json.loads(pinned(archive / "acquisizione.json", plan["manifestSha256"]))
    ids = [row["filefracday"] for row in acquisition["nights"]]
    if ids != plan["visits"] or acquisition["instrumentGroup"] != plan["instrumentGroup"] or acquisition["field"] != "Cygnus":
        raise ValueError("Cygnus acquisition plan differs")
    if manifest["planSha256"] != plan["acquisitionPlanSha256"]:
        raise ValueError("Acquisition and data manifest differ")
    for row in manifest["inputs"]:
        suffix = "sciimg" if row["role"] == "science" else "mskimg"
        leaf = f"ztf_{row['referenceId']}_000768_zr_c02_o_q4_{suffix}.fits"
        if row["path"] != leaf or row["field"] != "Cygnus":
            raise ValueError("Unexpected Cygnus input identity")

    path = orion / "misura.py"
    source = pinned(path, plan["orionSource"]).decode("utf-8")
    source = adapt_once(source, "3da2439c5156d53e24b9e7f0528e1be34f9f2b81e23106337801c66c0f1b22d3", authority)
    source = adapt_once(source, '"acquisizione-v3.json"', '"acquisizione.json"')
    source = adapt_once(source, 'row["field"] == "Orion"', 'row["field"] == "Cygnus"')
    source = adapt_once(source, "protocolSha256=authority, visits=visits, scales=scales.tolist(),",
                        "protocolSha256=authority, visits=visits, scales=scales.tolist(), instrumentGroup=plan['instrumentGroup'],")
    engine = {"__file__": __file__, "__name__": "cygnus_differential"}
    exec(compile(source, str(path), "exec"), engine)
    engine["main"](archive, robust, runtime, output)
    data = json.loads(output.read_bytes())
    if data["schema"] != plan["schema"] or data["instrumentGroup"] != plan["instrumentGroup"]:
        raise ValueError("Unexpected Cygnus report")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
