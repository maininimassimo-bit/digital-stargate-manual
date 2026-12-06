"""Count the fixed-width FITS column payload staged for MUSE scipost."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

from astropy.io.fits import open as fits_open

SRC="c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658"
COLUMNS={"xpos":-32,"ypos":-32,"lambda":-32,"data":-32,"dq":32,"stat":-32,"origin":32}


def verify_sources(folder):
    archive=folder/"cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz"
    assert sha256(archive.read_bytes()).hexdigest()==SRC
    refs=[]
    names=("muse/muse_pixtable.c","muse/muse_postproc.c","recipes/muse_scipost_z.c")
    source={}
    with tarfile.open(archive) as tar:
        for name in names:
            raw=tar.extractfile(f"muse-2.8.7/{name}").read()
            text=raw.decode()
            refs.append(dict(member=name,sha256=sha256(raw).hexdigest()))
            source[name]=text
    pixel=source[names[0]]
    assert all(f"CPL_TYPE_{kind}" in pixel for kind in ("INT","FLOAT"))
    assert "muse_pixtable_load_restricted_wavelength" in pixel
    assert "muse_pixtable_load_merge_channels(exposure" in source[names[1]]
    assert all(key in source[names[2]] for key in ('"lambdamin"','"lambdamax"',"(double)4000.","(double)10000."))
    return refs


def inspect_pose(folder):
    package=json.loads((folder/"consegna.json").read_bytes())
    transfer=folder/"ingressi.tar"
    assert transfer.stat().st_size==package["transfer"]["bytes"]
    members=[]
    with tarfile.open(transfer,"r:") as tar:
        for m in tar:
            name=Path(m.name).name
            if name not in package["inputOrder"] or not name.startswith("PIXTABLE_OBJECT_"):
                continue
            with fits_open(tar.extractfile(m),memmap=False,lazy_load_hdus=False) as hdus:
                declared={h.name.casefold():h.header for h in hdus if h.name.casefold() in COLUMNS}
                assert set(declared)==set(COLUMNS)
                sizes={h["NAXIS2"] for h in declared.values()}
                assert len(sizes)==1 and all(h["NAXIS1"]==1 and h["BITPIX"]==COLUMNS[name] for name,h in declared.items())
                rows,=sizes
                limits=[hdus[0].header[f"ESO DRS MUSE PIXTABLE LIMITS LAMBDA {side}"] for side in ("LOW","HIGH")]
                assert 4000 <= limits[0] < limits[1] <= 10000, limits
                members.append(dict(name=name,rows=rows,columnBytes=rows*28,declaredLambdaRangeAngstrom=limits))
    assert len(members)==len({r["name"] for r in members})==24
    return dict(stage=package["stage"],transferDeclaredSha256=package["transfer"]["sha256"],
                rows=sum(r["rows"] for r in members),fixedWidthColumnBytes=sum(r["columnBytes"] for r in members),
                members=members)


def main(root,output):
    folder=root/"BKL046-30Dor-A826-scipost-ingressi-20261205"
    refs=verify_sources(folder)
    images=[inspect_pose(folder/f"pacchetto-posa-{i:02}") for i in range(1,5)]
    assert len({r["stage"] for r in images})==4
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump({"schema":"BKL046_A826_SCIPOST_FIXED_WIDTH_PAYLOAD_V1",
                   "museSourceTarSha256":SRC,"sourceMembers":refs,"scipostDefaultLambdaAngstrom":[4000,10000],
                   "poses":images,"verifiedFitsHeadersOnly":True,"measuredPeakRam":False,
                   "scientificClosure":False},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
