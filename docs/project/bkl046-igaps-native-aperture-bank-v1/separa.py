"""Separate bank inputs from the reference fluxes used for scoring."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def run(source, destination):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "c3decbd535288421da0776d837494d69fe10ce81964321dc4486c1aef97d5be0":
        raise ValueError("Unexpected bank manifest")
    manifest=json.loads(raw)
    assert manifest["caseCount"]==562 and manifest["pixelsInAnnulus"]==248
    oracle=[{"id":row["id"],"oracle":row.pop("oracle")} for row in manifest["cases"]]
    for name,payload in (("manifest-calcolo.json",manifest),("oracolo.json",oracle)):
        data=(json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
        path=destination/name
        with path.open("xb") as stream:
            stream.write(data)
        assert path.read_bytes()==data


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))