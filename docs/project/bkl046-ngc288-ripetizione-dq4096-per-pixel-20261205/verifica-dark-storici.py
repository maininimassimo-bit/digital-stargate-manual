"""Measure detector-coordinate repeatability of NGC288 CR mask disagreements."""
import argparse
from contextlib import ExitStack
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
    parser.add_argument("references", type=Path)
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
    cal_sha = "030a9bd7323dd0905feb9ec19e5c8108d56d9da9110023922ac07da87e771ad3"
    cal = json.loads(lib["checked"](args.project / "BKL046-NGC288-CALACS-lunghe-v1" / "manifest.json", cal_sha))
    visits = ("j9l9ab","j9l9ad")
    types = ("DARKFILE","DRKCFILE")
    ref_by_visit = {visit:{} for visit in visits}
    geometry, audit = {}, []
    for row in manifest:
        root = row["root"]
        visit = root[:6]
        product = args.originals / row["name"]
        with product.open("rb") as f:
            if file_digest(f,"sha256").hexdigest() != row["sha256"] or product.stat().st_size != row["size"]:
                raise ValueError(f"{root}: exposure identity differs")
        with fits.open(product,memmap=True) as hdus:
            calibration = cal["exposures"][root]
            if calibration["calibratedSha256"] != row["sha256"]:
                raise ValueError(f"{root}: archive calibration subject differs")
            for kind in types:
                name = hdus[0].header[kind].removeprefix("jref$")
                if name != calibration["archiveReferences"][kind] or ref_by_visit[visit].setdefault(kind,name) != name:
                    raise ValueError(f"{root}: historical dark association differs")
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
                    archived = (direct.data & 4096) != 0
                relative = f"result/{visit}010/{root}_sci{hdu.ver}_crmask.fits"
                pin = guest["files"][relative]
                replay = lib["mask_data"](args.drizzle / "export" / relative,pin,fits,np)
                groups = archived & replay, archived & ~replay, replay & ~archived
                tally = {}
                for label, selection in zip(labels,groups,strict=True):
                    counts[chip,visit,label] += selection
                    tally[label] = int(selection.sum())
                audit.append({"root":root,"chip":chip,"fits":row["sha256"],"replay":pin["sha256"],"tally":tally})
    def register_darks(stack):
        pins, darks = {}, {}
        for visit in visits:
            for kind, name in ref_by_visit[visit].items():
                path = args.references/name
                pin = cal["files"][name]
                with path.open("rb") as stream:
                    digest = file_digest(stream,"sha256").hexdigest()
                if digest != pin["sha256"] or path.stat().st_size != pin["bytes"]:
                    raise ValueError(f"{name}: dark identity differs")
                h = stack.enter_context(fits.open(path,memmap=True,do_not_scale_image_data=True))
                if h[0].header["DETECTOR"] != "WFC":
                    raise ValueError(f"{name}: detector differs")
                pins[name] = {"sha256":digest,"pedigree":h[0].header["PEDIGREE"],
                              "useAfter":h[0].header["USEAFTER"]}
                for science in (ext for ext in h if ext.name == "SCI"):
                    chip=science.header["CCDCHIP"]
                    ref_geometry=tuple(science.header[key] for key in ("LTV1","LTV2","LTM1_1","LTM2_2"))
                    quality=h["DQ",science.ver]
                    if (ref_geometry != geometry[chip][:4] or science.shape != shape or science.header["BUNIT"] != "ELECTRONS/S"
                        or science.header.get("BZERO",0) or science.header.get("BSCALE",1)!=1
                        or quality.header.get("BITPIX")!=64 or quality.header.get("BZERO",0)!=0
                        or quality.header.get("BSCALE",1)!=1 or quality.shape!=shape):
                        raise ValueError(f"{name}: geometry or representation differs")
                    darks[visit,kind,chip]=(science.data,quality.data)
        if len(pins)!=4 or len(darks)!=8:
            raise ValueError("Incomplete dark reference coverage")
        return pins,darks

    def rates(values,quality,selected):
        sample=values[selected]
        usable=sample[np.isfinite(sample)]
        if not usable.size:
            raise ValueError("No finite dark rates")
        p10,p50,p90=np.quantile(usable,[.1,.5,.9])
        return {"n":int(sample.size),"finite":int(usable.size),
                "hotBit16":int(np.count_nonzero(quality[selected]&16)),
                "above0p14ElectronsPerSecond":int(np.count_nonzero(usable>.14)),
                "p10":float(p10),"median":float(p50),"p90":float(p90)}

    cubes = {}
    dark_comparison={}
    with ExitStack() as stack:
        references,darks=register_darks(stack)
        for chip in (1,2):
            dark_comparison[str(chip)]={}
            for label in labels:
                first,second=(counts[chip,visit,label]>0 for visit in visits)
                selections={"bothVisits":first&second,"oneVisit":first^second}
                by_type={}
                for kind in types:
                    a,b=(darks[visit,kind,chip] for visit in visits)
                    by_type[kind]={name:{
                        "visit1":rates(*a,selected),"visit2":rates(*b,selected),
                        "hotBit16Both":int(np.count_nonzero((a[1][selected]&b[1][selected])&16))
                    } for name,selected in selections.items()}
                dark_comparison[str(chip)][label]=by_type
    for chip in (1,2):
        cubes[str(chip)] = {}
        for label in labels:
            a = counts[chip,"j9l9ab",label]
            b = counts[chip,"j9l9ad",label]
            tiles = lambda arr: (arr>0).reshape(16,128,32,128).sum(axis=(1,3),dtype=np.int64)
            a_occ,b_occ = tiles(a),tiles(b)
            expected = int((a_occ*b_occ).sum()) / (128*128)
            observations = int(np.count_nonzero((a>0)&(b>0)))
            cubes[str(chip)][label] = {
                "crossVisitSharedCoordinates":observations,
                "tileConditionalIndependentExpectation":expected,
                "sharedToExpectation":observations/expected if expected else None,
                "withinVisitRepeatedCoordinates":[int((a>=2).sum()),int((b>=2).sum())],
                "distinctCoordinates":[int((a>0).sum()),int((b>0).sum())],
            }
    report = {"schema":"BKL046_NGC288_CROSS_VISIT_REFERENCE_DARK_V1","exposures":audit,"detectors":cubes,
              "historicalReferences":references,"referenceAssociationManifestSha256":cal_sha,"darkComparison":dark_comparison,"coordinateSystem":"CCD per chip","tileWidth":128,"physicalAttributionVerified":False}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__ == "__main__":
    main()
