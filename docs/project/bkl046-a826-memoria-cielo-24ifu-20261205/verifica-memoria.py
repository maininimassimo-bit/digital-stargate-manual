"""Read all 24 sealed sky-table headers and calculate the known array subtotal."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile

HERE = Path(__file__).parent
ROOT = HERE.parent
SKY = ROOT / "BKL046-30Dor-A826-sof-cielo-20261205"
PINS = {
    "manifest": "22d05101b513806f4e6cb0654519ff482bc85b5498a279b221dfd4ab030b1e87",
    "delivery": "708a629e61f6f733ce4588833739aad4de9dc84b1b0d3dc66fef65ae519dbb8c",
    "historicalShapeReceipt": "2c1ad74d2849d03f8a826a17476e61c24520127021d5dcbcb5495d5f7f74ff44",
}
COLUMNS = dict(xpos=-32,ypos=-32,**{"lambda":-32},data=-32,dq=32,stat=-32,origin=32)


def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def main():
    sys.path.insert(0,sys.argv[1])
    from astropy.io import fits

    def inspect(handle, label):
        with fits.open(handle,memmap=False) as image:
            nrows = set()
            canonical = []
            for name,bits in COLUMNS.items():
                header = image[name].header
                if header["BITPIX"] != bits or header["NAXIS"] != 2 or header["NAXIS1"] != 1:
                    raise ValueError(f"Array dimensions differ: {label}/{name}")
                nrows.add(header["NAXIS2"])
                canonical.append(header.tostring())
            if len(nrows) != 1 or min(nrows) <= 0 or image[0].header["NAXIS"] != 0:
                raise ValueError(f"Row inventory differs: {label}")
            return nrows.pop(),hashlib.sha256("".join(canonical).encode("ascii")).hexdigest()

    manifest = pinned(SKY/"completo.json",PINS["manifest"])
    delivery = pinned(SKY/"pacchetto-completo/consegna.json",PINS["delivery"])
    previous = pinned(SKY/"memoria.json",PINS["historicalShapeReceipt"])
    archive = SKY/"pacchetto-completo/ingressi.tar"
    if archive.stat().st_size != delivery["inputTarBytes"] or delivery["manifestSha256"] != PINS["manifest"]:
        raise ValueError("Bound tar metadata differs")
    inputs = [r for r in manifest["inputOrder"] if r["role"]=="PIXTABLE_SKY"]
    if len(inputs)!=24 or delivery["inputCount"]!=29:
        raise ValueError("Incorrect IFU count")
    rows = []
    with tarfile.open(archive,mode="r:") as sealed:
        members = sealed.getmembers()
        if len(members)!=29 or len({m.name for m in members}) != 29:
            raise ValueError("Tar inventory differs")
        for r in inputs:
            path = ROOT/r["archivePath"]
            member, = (m for m in members if PurePosixPath(m.name).name==r["name"])
            if not member.isfile() or path.stat().st_size != member.size or member.size != r["bytes"]:
                raise ValueError("FITS size differs")
            a=inspect(path,r["name"])
            with sealed.extractfile(member) as unpacked:
                b=inspect(unpacked,r["name"])
            if a!=b:
                raise ValueError("Seven column headers differ across archived copies")
            rows.append(dict(input=r["name"],rows=a[0],columnHeadersSha256=a[1]))
    total = sum(row["rows"] for row in rows)
    voxels = previous["gridVoxels"]
    report = dict(schema="BKL046_A826_SKY_EXACT_IFU_ROWS_ARRAY_MODEL_V1",pins=PINS,
                  totalPixelRows=total,details=rows,
                  columnPayloadBytes=total*28,gridVoxels=voxels,historicalSkyGridXYZ=previous["skyGridXYZ"],
                  modeledSubtotalInt32Bytes=total*28+16*voxels,
                  modeledSubtotalInt64Bytes=total*28+20*voxels,
                  previousExtrapolatedRows=previous["extrapolatedPixelRows"],
                  headerComparisonOnly=True,peakMemoryMeasured=False,scientificClosures=0)
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2)
        out.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k != "details"}),flush=True)


if __name__=="__main__":
    main()