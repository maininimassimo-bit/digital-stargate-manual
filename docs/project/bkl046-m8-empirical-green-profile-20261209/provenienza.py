"""Read the archived instrument identities from original evidence."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PACKED="daa8ba4ee748f7616f3db0371b60d95752ff98d00ceaef280fe8f6e8ab937c76"
CATALOG="582a3adcdeb5509b4c4e9434b252726cf0473c86fdd6da272a69aa4358bc705f"


def main(m8,ic,packages,output):
    sys.path.insert(0,str(packages))
    from astropy.io.fits import Header

    with m8.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==PACKED
    models=[]
    with ZipFile(m8) as archive:
        for name in archive.namelist():
            if name.lower().endswith((".fit",".fits")):
                with archive.open(name) as stream:
                    meta=Header.fromfile(stream)
                models.append((meta["INSTRUME"],meta["BAYERPAT"]))
    assert len(models)==15 and set(models)=={("ZWO ASI2600MC Pro","RGGB")}
    raw=ic.read_bytes()
    assert sha256(raw).hexdigest()==CATALOG
    lights=json.loads(raw)["inputs"]["lights"]
    assert len(lights)==39 and {row["model"] for row in lights}=={"Canon EOS 40D"}
    result=dict(schema="BKL046_CFA_SOURCE_CAMERA_PROVENANCE_V1",
                m8m20=dict(camera=models[0][0],bayer=models[0][1],headerCount=len(models),archiveSha256=PACKED),
                ic1805=dict(cameraExif=lights[0]["model"],lightCount=len(lights),catalogSha256=CATALOG))
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
