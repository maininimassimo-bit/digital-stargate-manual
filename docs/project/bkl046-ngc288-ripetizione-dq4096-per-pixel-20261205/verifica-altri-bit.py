"""Measure detector-coordinate repeatability of NGC288 CR mask disagreements."""
import argparse
from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("originals", type=Path)
    parser.add_argument("drizzle", type=Path)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0,str(args.runtime))
    from astropy.io import fits
    import numpy as np
    lib = runpy.run_path(str(args.project / "BKL046-NGC288-rigioco-maschere-fotometria-20261204" / "verifica.py"))
    manifest = json.loads(lib["checked"](args.originals / "manifest.json", lib["BASE_PINS"]["manifest.json"]))
    guest = json.loads(lib["checked"](args.drizzle / "esito-guest.json", lib["GUEST_SHA"]))
    shape = (2048,4096)
    labels = "both", "fltOnly", "replayOnly"
    counts = {(chip, visit, label): np.zeros(shape,dtype=np.uint8)
              for chip in (1,2) for visit in ("j9l9ab","j9l9ad") for label in labels}
    bits = tuple(1<<n for n in range(16) if n != 12)
    flag_union = {(chip, visit):np.zeros(shape,dtype=np.uint16)
                  for chip in (1,2) for visit in ("j9l9ab","j9l9ad")}
    geometry, audit = {}, []
    for row in manifest:
        root = row["root"]
        visit = root[:6]
        product = args.originals / row["name"]
        with product.open("rb") as f:
            if file_digest(f,"sha256").hexdigest() != row["sha256"] or product.stat().st_size != row["size"]:
                raise ValueError(f"{root}: exposure identity differs")
        with fits.open(product,memmap=True) as hdus:
            chips = [hdu for hdu in hdus if hdu.name == "SCI"]
            if {hdu.header["CCDCHIP"] for hdu in chips} != {1,2}:
                raise ValueError(f"{root}: chip coverage differs")
            for hdu in chips:
                chip = hdu.header["CCDCHIP"]
                keys = "LTV1","LTV2","LTM1_1","LTM2_2","CCDAMP","BINAXIS1","BINAXIS2"
                placement = tuple(hdu.header.get(key,hdus[0].header.get(key)) for key in keys)
                if hdu.shape != shape or geometry.setdefault(chip,placement) != placement:
                    raise ValueError(f"{root}: detector placement differs")
                # Read standard unsigned DQ from the FITS signed storage without scaling the full SCI image.
                with fits.open(product,memmap=True,do_not_scale_image_data=True) as raw:
                    direct = raw["DQ",hdu.ver]
                    if direct.header.get("BITPIX") != 16 or direct.header.get("BZERO",0) not in (0,32768) or direct.header.get("BSCALE",1) != 1:
                        raise ValueError(f"{root}: unsupported archived DQ representation")
                    raw_values = np.asarray(direct.data, dtype=np.uint16)
                    # Add the FITS zero point using unsigned modular arithmetic.
                    dq_values = raw_values + np.uint16(direct.header.get("BZERO",0))
                    archived = (dq_values & 4096) != 0
                    flag_union[chip,visit] |= dq_values & np.uint16(65535 ^ 4096)
                relative = f"result/{visit}010/{root}_sci{hdu.ver}_crmask.fits"
                pin = guest["files"][relative]
                replay = lib["mask_data"](args.drizzle / "export" / relative,pin,fits,np)
                groups = archived & replay, archived & ~replay, replay & ~archived
                tally = {}
                for label, selection in zip(labels,groups,strict=True):
                    counts[chip,visit,label] += selection
                    tally[label] = int(selection.sum())
                audit.append({"root":root,"chip":chip,"fits":row["sha256"],"replay":pin["sha256"],"tally":tally})
    cubes = {}
    for chip in (1,2):
        cubes[str(chip)] = {}
        for label in labels:
            a = counts[chip,"j9l9ab",label]
            b = counts[chip,"j9l9ad",label]
            tiles = lambda arr: (arr>0).reshape(16,128,32,128).sum(axis=(1,3),dtype=np.int64)
            a_occ,b_occ = tiles(a),tiles(b)
            expected = int((a_occ*b_occ).sum()) / (128*128)
            observations = int(np.count_nonzero((a>0)&(b>0)))
            other_a,other_b = flag_union[chip,"j9l9ab"],flag_union[chip,"j9l9ad"]
            shared = (a>0)&(b>0)
            a_only,b_only = (a>0)&(b==0),(a==0)&(b>0)
            memberships = {"crossVisit":shared,"firstVisitOnly":a_only,"secondVisitOnly":b_only}
            flags = {}
            for name, selected in memberships.items():
                aa,bb=other_a[selected],other_b[selected]
                overlap=aa&bb
                detail={str(bit):int(np.count_nonzero(overlap&bit)) for bit in bits}
                flags[name]={
                    "coordinates":int(aa.size),
                    "anyOtherBitEitherVisit":int(np.count_nonzero(aa|bb)),
                    "sameOtherBitBothVisits":int(np.count_nonzero(overlap)),
                    "sameOtherBitCounts":detail,
                }
            cubes[str(chip)][label] = {
                "otherFlagCooccurrence":flags,
                "crossVisitSharedCoordinates":observations,
                "tileConditionalIndependentExpectation":expected,
                "sharedToExpectation":observations/expected if expected else None,
                "withinVisitRepeatedCoordinates":[int((a>=2).sum()),int((b>=2).sum())],
                "distinctCoordinates":[int((a>0).sum()),int((b>0).sum())],
            }
    report = {"schema":"BKL046_NGC288_DQ_OTHER_FLAG_COOCCURRENCE_V1","exposures":audit,"detectors":cubes,
              "coordinateSystem":"CCD per chip","tileWidth":128,"physicalAttributionVerified":False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__ == "__main__":
    main()
