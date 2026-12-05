"""Stage explicit FITS reader observations using two frozen NGC288 cases."""
import argparse
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PACK = "39e9e90ce5569d5a791d2f6d6eb81d309d9d5e019296b3eaf75c406ef29090a7"
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","runtime","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    with args.archive.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=PACK:
            raise ValueError("Frozen NGC288 input differs")
    sys.path.insert(0,str(args.runtime))
    from astropy.io import fits
    import numpy as np
    probes={}
    args.output.mkdir()
    with ZipFile(args.archive) as z:
        manifest=json.loads(z.read("manifest.json"))
        cases=sorted(manifest["cases"],key=lambda case:(case["exposure"],case["sourceId"]))
        key="previousOfflineOutcomes"
        chosen={
            "measured":next(c for c in cases if c[key]["original"]["status"]=="MEASURED"),
            "maskSensitive":next(c for c in cases if c[key]["original"]["status"]=="INSUFFICIENT_SUPPORT"
                                 and c[key]["without4096"]["status"]=="MEASURED"),
        }
        for scenario,case in chosen.items():
            for plane,member in case["planes"].items():
                leaf=f"{scenario}-{plane}.fits"
                raw=z.read(member)
                digest=sha256(raw).hexdigest()
                if digest!=manifest["sha256"][member]:
                    raise ValueError(f"{member}: checksum differs")
                with fits.open(BytesIO(raw),memmap=False) as h:
                    pixels=h[0].data
                    if pixels.shape!=(61,61) or not np.isfinite(pixels).all():
                        raise ValueError(f"{member}: probe contains unsupported samples")
                    probes[leaf]={"source":member,"sha256":digest,"bitpix":h[0].header["BITPIX"],
                                  "width":61,"height":61,"unit":h[0].header["BUNIT"],
                                  "data":pixels.reshape(-1).tolist()}
                with (args.output/leaf).open("xb") as out:
                    out.write(raw)
    fixture={"schema":"BKL046_NGC288_PIXINSIGHT_FITS_READ_PROBE_V1","sourceArchiveSha256":PACK,
             "expectedLinearOrder":"detector row major, zero origin","planes":probes,
             "expectedRuntime":"PixInsight build 1719","pixInsightExecuted":False}
    with (args.output/"plan.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(fixture,out,sort_keys=True,allow_nan=False,separators=(",",":"))
        out.write("\n")

if __name__=="__main__":
    main()
