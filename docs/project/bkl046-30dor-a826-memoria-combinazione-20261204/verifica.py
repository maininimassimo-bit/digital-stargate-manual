"""Measure fixed A826 array sizes and verify the loading model in the public kit."""
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from math import prod
import json
from pathlib import Path
import re
import sys
import tarfile

root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
from astropy.io.fits import open as open_fits

def pin(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Different input: {path.name}")
    return data

def tar_members(blob, names):
    with tarfile.open(fileobj=BytesIO(blob)) as archive:
        return {name: archive.extractfile(name).read() for name in names}

def fragment(text, first, last):
    return text[text.index(first):text.index(last, text.index(first))]

kit_dir = root / "BKL046-30Dor-A826-mappa-calibrazioni-20261204"
kit_pin = "a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a"
kit = pin(kit_dir / "muse-kit-1.6.2.tar.gz", kit_pin)
tar_name = "muse-kit-1.6.2/muse-1.6.2.tar.gz"
files = ("recipes/muse_exp_combine.c", "muse/muse_pixtable.c", "muse/muse_xcombine.c")
src = tar_members(tar_members(kit, [tar_name])[tar_name], [f"muse-1.6.2/{f}" for f in files])
exp, table, xcombine = (src[f"muse-1.6.2/{f}"].decode() for f in files)
load_loop = fragment(exp, "for (i = 0; i < nexposures; i++)", "muse_xcombine_weights")
if "pixtables[i] = muse_pixtable_load_merge_channels(" not in load_loop:
    raise ValueError("Unexpected exposure loading sequence")
load_window = fragment(table, "muse_pixtable_load_window_image(const", "/* muse_pixtable_load_window_image() */")
if not all(s in load_window for s in ("cpl_image_load_window", "cpl_table_wrap_float", "cpl_table_wrap_int")):
    raise ValueError("Unexpected image-format layout")
restricted = fragment(table, "muse_pixtable_load_restricted_wavelength(const", "/* muse_pixtable_load_restricted_wavelength() */")
if restricted.index("muse_pixtable_load(aFilename)") > restricted.index("muse_pixtable_restrict_wavelength(pt,"):
    raise ValueError("Unexpected wavelength restriction order")
me = re.search(r"cpl_table_insert\(pt->table, aPixtables\[i\]->table, nrow\);.*?muse_pixtable_delete\(aPixtables\[i\]\);", xcombine, re.S)
if not me or "MUSE_PIXTABLE_WEIGHT,\n                           CPL_TYPE_FLOAT" not in xcombine:
    raise ValueError("Unexpected insertion or weights")
esorex_pin = "ac7bc9cec70a5bfa55f4ca29bac5bf30c853596503ab3238444c610e32b9233b"
esorex = pin(root / "BKL046-30Dor-A826-grafo-riduzione-20261204/esorex-3.12.3.tar.gz", esorex_pin)
stats_src = tar_members(esorex, ["esorex-3.12.3/src/er_plugin.c"])["esorex-3.12.3/src/er_plugin.c"]
if b"fsz *= 0.000001;" not in stats_src or b"add_size (input_name,&fsz)" not in stats_src:
    raise ValueError("Unexpected unit or data source for logged sizes")

log_pin = "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log = pin(root / "BKL046-30Dor-A826-origine-e-archivio-20261204/pipeline-A826.log", log_pin).decode()
combine = log[log.index("start processing MUSE.2014-08-19T09:10:05.503_tpl.ab"):]
filesize = Decimal(re.search(r"Total size of 4 raw input frames\s*=\s*(\d+\.\d+) MB", combine)[1])
loads = re.findall(r'Loading pixel table "([^"]+)" \(image format\)', combine)
shape = tuple(int(i) for i in re.search(r"Output cube size (\d+) x (\d+) x (\d+)", combine).groups())
if len(loads) != 4 or shape != (319, 321, 3801):
    raise ValueError("Unexpected file roster or nominal grid")
pub = root / "BKL046-30Dor-MUSE-cubo-ESO-20261203/ADP.2016-07-14T14-17-17.826.fits"
with open_fits(pub, memmap=True) as hdus:
    extension_sizes = {}
    for key in ("DATA", "STAT"):
        h = hdus[key].header
        if h["BITPIX"] != -32 or tuple(h[f"NAXIS{i}"] for i in (1, 2, 3)) != shape:
            raise ValueError("Different published cube geometry or type")
        extension_sizes[key] = prod(shape) * 4

result = dict(
    historicalLogSha256=log_pin, measuredRecipePeakRSSBytes=None,
    publicMuseKitSha256=kit_pin, esorexSourcesSha256=esorex_pin,
    loggedInputFiles=[f.rsplit("/", 1)[-1] for f in loads],
    loggedInputFileSizeDecimalMB=str(filesize),
    loggedInputFileSizeApproxGiB=round(float(filesize * 1_000_000 / (1 << 30)), 3),
    publicSourceLoadsAllExposuresBeforeCombining=True,
    publicSourceCutsWavelengthAfterFullSingleTableLoad=True,
    publicSourceAppendsBeforeDeletingIncomingTable=True,
    publishedCubeShape=shape, publishedExtensionPayloadBytes=extension_sizes,
    publishedCubeFileBytes=pub.stat().st_size,
    recipeExecutions=0,
)
with output.open("xb") as file:
    file.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())