"""Test whether positive stellar cores survive DeMCELS continuum subtraction."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

runtime, hst_dir, raw_dir, gaia_file, previous, final_dir, output = map(Path, sys.argv[1:])

def pinned(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest
    return raw

src = previous / "verifica.py"
raw = pinned(src, "c1b4613f59326d85d09e8e26d272cb4eea7814573b17a0db4cecd6605ef2593d")
prior = json.loads(pinned(previous / "riscontro.json",
                          "245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055"))
final = json.loads(pinned(final_dir / "ingressi.json",
                          "fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b"))
head, anchor, _ = raw.decode().partition("\nfor folder,row,hst_image in ")
assert anchor
scope = {"__file__": str(src)}
old = sys.argv
try:
    sys.argv = [str(x) for x in (src, runtime, hst_dir, raw_dir, gaia_file, output)]
    exec(compile(head, str(src), "exec"), scope)
finally:
    sys.argv = old
np, fits, WCS, scales, fit_core = (scope[k] for k in (
    "np", "fits", "WCS", "proj_plane_pixel_scales", "fit_core"))
indices = scope["indices"]
assert [str(scope["stars"][i]["source_id"]) for i in indices] == [
    row["gaiaId"] for row in prior["candidates"]]
raw_assets = {row["tile"]:row for row in scope["assets"] if row["product"] == "N662"}
targets = []
for item in final["assets"]:
    tile = item["tile"]
    selected = [(i, row) for i, row in zip(indices, prior["candidates"], strict=True)
                if row["images"][tile]["state"] == "MEASURED"]
    coords = scope["coords"][[i for i, _ in selected]]
    records = None
    for folder, asset, kind in ((raw_dir,raw_assets[tile],"raw"),(final_dir,item,"final")):
        path = folder / asset["name"]
        assert path.stat().st_size == asset["bytes"]
        with path.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == asset["sha256"]
        with fits.open(path,memmap=True) as hdus:
            wcs = WCS(hdus[0].header).celestial
            px, py = wcs.world_to_pixel(coords)
            scale = scales(wcs)*3600
            assert max(scale)/min(scale)<1.12
            scale = float(np.sqrt(np.prod(scale)))
            position = np.column_stack((px,py))
            assert np.isfinite(position).all()
            values = [fit_core(hdus[0].data,None,float(x),float(y),scale,False) for x,y in position]
            if kind == "raw":
                assert values == [row["images"][tile] for _,row in selected]
                records = [dict(gaiaId=row["gaiaId"], raw=value, tile=tile)
                           for (_,row),value in zip(selected,values,strict=True)]
                raw_position = position
            else:
                assert records is not None
                displacement = np.linalg.norm(position-raw_position,axis=1)
                for record,value,delta in zip(records,values,displacement,strict=True):
                    record.update(final=value,pixelGridDisplacement=float(delta))
    targets.extend(records)

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_DEMCELS_CONTINUUM_SUBTRACTED_STAR_CORE_V1",
                   rows=targets, rawFitExactlyReplayed=True, selection="Positive accepted N662 cores",
                   noKernelQualified=True, nativeExecutions=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
