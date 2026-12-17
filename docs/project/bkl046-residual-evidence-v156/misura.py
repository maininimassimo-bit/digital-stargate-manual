"""Measure only archived, preselected IGAPS frames and verify edge support."""
import csv
from hashlib import file_digest, sha256
from itertools import groupby
import json
from pathlib import Path
import sys


def verified(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == expected, path


def main():
    root, volume, deps, output = map(Path, sys.argv[1:])
    program = volume / "BKL046-IC1805-IGAPS-campi-riservati-v1" / "verifica.py"
    verified(program, "609bb81d205c28432ca666de08ab69ceB4037e8b412b5c8dc0aec42ad92a8906".lower())
    code, marker, _ = program.read_text(encoding="utf-8").partition("    epochs =")
    assert marker
    gaia = volume/"BKL046-IC1805-Gaia-v1"
    upstream = volume/"BKL046-IC1805-IGAPS-v1"
    capture = volume/"BKL046-IC1805-fondo-posizione-v1/ingressi/capture/HeartNebula.zip"
    geometry = volume/"BKL046-IC1805-fondo-riferimento-v1/protocollo.json"
    old = volume/"BKL046-IC1805-maschera-IGAPS-v1/riepilogo.json"
    args = sys.argv
    try:
        sys.argv = [str(program),str(deps),str(root),str(root),str(root), str(upstream),
                    str(geometry),str(gaia/"riscontro.json"),str(capture),
                    str(gaia/"gaia-esa.csv"),str(root)]
        scope = {"__name__":"verified_geometry"}
        exec(compile(code + "    return locals()\n", str(program), "exec"), scope)
        ctx = scope["main"]()
    finally:
        sys.argv = args
    np, fits, WCS, SkyCoord = (scope[name] for name in ("np","fits","WCS","SkyCoord"))
    sample_sky, grid = ctx["sample_sky"], ctx["grid"]
    assert len(grid) == 192
    p = json.loads((root/"protocollo.json").read_bytes())
    selection_raw = (root/"selezione.json").read_bytes()
    selection = json.loads(selection_raw)
    assert selection["protocolSha256"] == sha256((root/"protocollo.json").read_bytes()).hexdigest()
    receipt_raw = (root/"acquisizione.json").read_bytes()
    receipt = json.loads(receipt_raw)
    assert receipt["selectionSha256"] == sha256(selection_raw).hexdigest()
    verified(gaia/"gaia-esa.csv",ctx["gaia"]["inputs"]["catalog"])
    verified(old,p["previousReport"])
    historic = json.loads(old.read_bytes())
    with (gaia/"gaia-esa.csv").open(newline="",encoding="utf-8-sig") as stream:
        stars = list(csv.DictReader(stream))
    xyz = SkyCoord([float(r["ra"]) for r in stars], [float(r["dec"]) for r in stars],
                   unit="deg",frame="icrs").cartesian.xyz.value.T
    clear = np.concatenate([~(chunk @ xyz.T > np.cos(np.deg2rad(10/3600))).any(axis=1)
                            for chunk in np.array_split(sample_sky.icrs.cartesian.xyz.value.T,64)])
    maps_file = upstream/"acquisizione-confmap.json"
    verified(maps_file,p["inputs"]["acquisizione-confmap.json"])
    maps = json.loads(maps_file.read_bytes())
    yy,xx = np.meshgrid(np.arange(-5,6),np.arange(-5,6),indexing="ij")
    frames = {}
    for map_id, group in groupby(sorted(receipt["frames"],key=lambda row:row["confmap"]),
                                  key=lambda row:row["confmap"]):
        conf_meta = maps[map_id]
        file = upstream/"confmap"/conf_meta["file"]
        verified(file,conf_meta["sha256"])
        with fits.open(file,memmap=False) as conf:
            assert conf[0].header["MASKTYPE"] == 2
            for row in group:
                path = root/"fotogrammi"/row["file"]
                assert path.stat().st_size == row["bytes"]
                verified(path,row["sha256"])
                with fits.open(path,memmap=False) as hdus:
                    image = scope["image_hdu"](hdus)
                    h = image.header
                    quality = conf[row["ccd"]]
                    expected_band = {"halpha":"halpha","r_i":"r"}[row["band"]]
                    assert (h["RUN"],h["IMAGEID"],h["FLUXCAL"],h["WFFBAND"].strip().lower()) == (
                        row["run"],row["ccd"],"IGAPS-UNIFORM",expected_band)
                    assert h["CCDNAME"] == quality.header["CCDNAME"]
                    image_data = image.data
                    assert image_data.shape == quality.data.shape
                    sites = np.column_stack(WCS(h,naxis=2).world_to_pixel(sample_sky))
                    ok = clear & (sites >= 6).all(axis=1) & (sites < np.array(image_data.shape[::-1])-6).all(axis=1)
                    candidates = np.flatnonzero(ok)
                    x,y = np.rint(sites[candidates]).astype(int).T
                    indices = (y[:,None,None]+yy,x[:,None,None]+xx)
                    box,q = image_data[indices],quality.data[indices]
                    keep = ((q>=80).all(axis=(1,2)) & np.isfinite(box).all(axis=(1,2))
                              & (box<.8*h["SATURATE"]).all(axis=(1,2)))
                    arr = frames.setdefault(row["run"],np.full(len(clear),np.nan))
                    accepted = candidates[keep]
                    assert not np.isfinite(arr[accepted]).any()
                    arr[accepted] = np.median(box[keep],axis=(1,2))*10**(-.4*(h["PHOTZP"]-25))
    x,y = grid.T
    combined = np.zeros(len(grid),dtype=bool)
    for pair in historic["exposures"].values():
        for item in pair["modes"]["halpha"]["samplesByCell"]:
            combined[item["x"]+16*item["y"]] = True
    base = combined.copy()
    assert int(base.sum()) == 55
    reports = {}
    for rank, pair in selection["selected"].items():
        winds = [run for view in pair["views"] for run in view[1:]]
        h0,r0,h1,r1 = [frames[run].reshape(len(grid),-1) for run in winds]
        support = np.isfinite(h0)&np.isfinite(r0)&np.isfinite(h1)&np.isfinite(r1)
        counts = support.sum(axis=1)
        mask = counts >= p["settings"]["minimumSites"]
        cells = np.flatnonzero(mask)
        assert {tuple(xy) for xy in grid[cells]} <= set(map(tuple,pair["cellsByCoordinate"]))
        combined |= mask
        reports[rank] = dict(views=pair["views"], provisional=pair["cells"], measured=len(cells),
            left=int((mask&(x<2)).sum()), cellsByCoordinate=[
                dict(x=int(x[c]),y=int(y[c]), pairedSites=int(counts[c]),
                     observedHalpha=[float(np.median(field[c,support[c]])) for field in (h0,h1)])
                for c in cells])
    report = dict(schema="BKL046_IC1805_IGAPS_EDGE_PAIR_INTENSITY_SUPPORT_V1",
                  selectionSha256=sha256(selection_raw).hexdigest(),
                  receiptSha256=sha256(receipt_raw).hexdigest(), frames=len(receipt["frames"]),
                  traces=reports, totalMeasured=int(combined.sum()), newlyMeasured=int((combined&~base).sum()),
                  left=int((combined&(x<2)).sum()), right=int((combined&(x>=14)).sum()),
                  top=int((combined&(y<2)).sum()), bottom=int((combined&(y>=10)).sum()),
                  adequateAllFourEdges=all(int((combined & edge).sum())>=12
                                         for edge in (x<2,x>=14,y<2,y>=10)),
                  nativeExecutions=0, scientificClosures=0)
    data=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with output.open("xb") as stream:
        stream.write(data)
    print(json.dumps({k:v for k,v in report.items() if k!="traces"}))


if __name__=="__main__":
    main()
