import json
from hashlib import file_digest,sha256
from pathlib import Path
import sys


def main():
    directory,runtime=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    def manifest(name,expected):
        raw=(directory/name).read_bytes()
        if sha256(raw).hexdigest()!=expected:
            raise ValueError(f"Different {name}")
        return json.loads(raw)

    full=manifest("acquisizione.json","1c6f22073eb77e8f171debc524366f69d71c330a2b1d657e61966c72505b2405")
    cut=manifest("ritagli.json","11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031dae583a88ec1494b2")
    cuts={(entry["dataset"],entry["extension"]):entry for entry in cut}

    def checked(row):
        p=directory/row["name"]
        if p.stat().st_size!=row["bytes"]:
            raise ValueError(f"Size mismatch {p.name}")
        with p.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=row["sha256"]:
                raise ValueError(f"Digest mismatch {p.name}")
        return p

    records=[]
    yy,xx=np.indices((416,416))
    for item in full:
        with fits.open(checked(item),memmap=True) as images:
            results={}
            cropped={}
            for ext in ("SCI","WHT"):
                with fits.open(checked(cuts[item["dataset"],ext]),memmap=True) as small:
                    part=small[0]
                    large=images[ext]
                    cx,cy=WCS(large.header).celestial.world_to_pixel(WCS(part.header).celestial.pixel_to_world(xx,yy))
                    dx,dy=np.rint(cx).astype(int),np.rint(cy).astype(int)
                    error=float(max(np.max(np.abs(cx-dx)),np.max(np.abs(cy-dy))))
                    if error>1e-5 or (dx<0).any() or (dy<0).any() or (dx>=large.shape[1]).any() or (dy>=large.shape[0]).any():
                        raise ValueError(f"Unexpected cutout alignment {item['dataset']} {ext}")
                    cropped[ext]=(part.data.copy(),large.data[dy,dx])
                    results[ext]=dict(maximumProjectionResidualPixel=error)
            good=np.isfinite(cropped["WHT"][1])&(cropped["WHT"][1]>0.)
            if not np.array_equal(*cropped["WHT"],equal_nan=True):
                raise ValueError(f"Different weight pixels {item['dataset']}")
            if not np.array_equal(cropped["SCI"][0][good],cropped["SCI"][1][good],equal_nan=True):
                raise ValueError(f"Different qualified science pixels {item['dataset']}")
            records.append(dict(dataset=item["dataset"],positiveWeightPixels=int(good.sum()),verified=results))
    if len(records)!=8:
        raise ValueError("Unexpected product census")
    with (directory/"ritagli-verificati.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump({"schema":"BKL046_N11B_ACS_CUTOUT_READBACK_V1","datasets":records},out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(records))


if __name__=="__main__":
    main()

