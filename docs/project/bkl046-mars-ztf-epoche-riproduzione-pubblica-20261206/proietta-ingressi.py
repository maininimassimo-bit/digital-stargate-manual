from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def check(path,pin):
    assert sha256(path.read_bytes()).hexdigest()==pin
    return path


def main(root,out):
    cat="178364c379e5344899dc420db3477287e31645e0c5598a38aefeb2e22c0f7009"
    original="c3cc5bb7e3c76861f02f5400321e52f8c02f48e3d810bf945cceaf9dc1da3c9c"
    apertures="e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9"
    with ZipFile(check(root/"BKL046-MARS-ZTF-SPFC-psfcat-v1.zip",cat)) as z:
        catalogue=json.loads(z.read("riscontro.json"))["results"]
    roster={}
    for field in ("Orion","M20"):
        rows=[{k:v[k] for k in ("gaiaSource","peak","sector")} for v in catalogue[field]["records"]]
        assert len(rows)==len({r["gaiaSource"] for r in rows})
        assert all(r["gaiaSource"].isdigit() and len(r["peak"])==len(r["sector"])==2 and
                   all(type(v) is int for v in (*r["peak"],*r["sector"])) for r in rows)
        roster[field]=rows
    assert {k:len(v) for k,v in roster.items()}=={"Orion":256,"M20":311}
    write(out/"stelle.json",dict(sourceOriginalZipSha256=cat,sourceIsMinimalProjection=True,fields=roster))
    original_read=json.loads(check(Path("O:/BKL046-MARS-ZTF-coppia-continua-v1/acquisizione.json"),original).read_bytes())
    summary={k:{role:original_read[k][role] for role in ("science","mask")} for k in roster}
    write(out/"riferimenti.json",dict(sourceOriginalManifestSha256=original,fields=summary))
    code=check(root/"BKL046-MARS-ZTF-XP-fotometria-appaiata-20261204"/"misura.py",apertures)
    with (out/"aperture.py").open("xb") as file:
        file.write(code.read_bytes())


def write(path,document):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(document,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
