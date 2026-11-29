from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile

def digest(raw):
    return sha256(raw).hexdigest()

def data(path):
    return json.loads(path.read_bytes())

def main():
    root,mirror=map(Path,sys.argv[1:])
    members={n:(root/n).read_bytes() for n in (
       "README.md","protocollo.json","preflight.json","intestazioni.py","intestazioni.json",
       "ngc1850-controlla.py","ngc1850-prodotti-query.json","ngc1850-prodotti.json","ngc1850-riscontro.json","archivia.py")}
    headers=data(root/"intestazioni.json")
    screen=data(root/"preflight.json")
    assert screen["headersSha256"]==digest(members["intestazioni.json"])
    assert screen["protocolSha256"]==digest(members["protocollo.json"])
    assert len(headers)==70 and screen["valid"]==0
    for obs,record in headers.items():
        member=f"headers/{obs}.bin" if record["status"]==206 else f"headers/{obs}.missing.json"
        raw=(root/member).read_bytes()
        assert digest(raw)==record["sha256"]
        members[member]=raw
    for row in data(root/"ngc1850-riscontro.json"):
        name=f"headers/{row['obs']}-flt.bin"
        raw=(root/name).read_bytes()
        assert digest(raw)==row["headerSha256"]
        members[name]=raw
    local=root/"BKL046-WFC3-campi-brevi-v1.zip"
    mirror.mkdir(exist_ok=True)
    remote=mirror/local.name
    with ZipFile(local,"x",ZIP_DEFLATED) as archive:
        for name,content in members.items():
            archive.writestr(name,content)
    payload=local.read_bytes()
    with remote.open("xb") as f:
        f.write(payload)
    for path in (local,remote):
        assert path.read_bytes()==payload
        with ZipFile(path) as archive:
            assert archive.namelist()==list(members)
            assert all(archive.read(name)==value for name,value in members.items())
    with (root/"custodia.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(archive=local.name,archiveSha256=digest(payload),members={n:digest(b) for n,b in members.items()},
                       verifiedCopies=2),f,indent=2,sort_keys=True)
        f.write("\n")
    print(len(members),digest(payload))
if __name__=="__main__":
    main()

