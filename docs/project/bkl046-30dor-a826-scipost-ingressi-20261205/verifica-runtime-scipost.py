"""Check archived Debian scipost candidate against A826 historic settings."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile
import xml.etree.ElementTree as ET


def check_digest(data, expected):
    digest = sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f"Unexpected digest: {digest}")
    return digest


def member(raw, wanted):
    if not raw.startswith(b"!<arch>\n"):
        raise ValueError("Invalid Debian ar archive")
    position = 8
    while position < len(raw):
        header = raw[position:position + 60]
        if len(header) != 60 or header[-2:] != b"\x60\n":
            raise ValueError("Invalid Debian ar member")
        name, size = header[:16].decode("ascii").strip().rstrip("/"), int(header[48:58])
        start = position + 60
        if start + size > len(raw):
            raise ValueError("Truncated Debian ar member")
        if name == wanted:
            return raw[start:start + size]
        position = start + size + size % 2
    raise ValueError(f"Debian member absent: {wanted}")


sources, binary, historical, report, root, runtime = map(Path, sys.argv[1:])
orig = (sources / "cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz").read_bytes()
debian = (sources / "cpl-plugin-muse_2.8.7+dfsg-3.debian.tar.xz").read_bytes()
orig_hash = check_digest(orig, "c74a958eb3c02b3e209dcecff63700db557d2f3fd186a64d9b3df4aa5054c658")
debian_hash = check_digest(debian, "0d21c37beee4c100d8ad4fbe03e2bf96808ac41b70a59e10eaf1892ca133943c")
with tarfile.open(fileobj=io.BytesIO(debian), mode="r:xz") as tar:
    series = tar.extractfile("debian/patches/series").read().decode().splitlines()
    for entry in series:
        name = entry.strip()
        if not name or name.startswith("#"):
            continue
        patch = tar.extractfile("debian/patches/" + name).read().decode()
        if any(line.startswith(("+++ ", "--- ")) and ("recipes/muse_scipost." in line
               or "recipes/muse_scipost_z." in line) for line in patch.splitlines()):
            raise ValueError("Debian patches change the scipost source under comparison")
with tarfile.open(fileobj=io.BytesIO(orig), mode="r:xz") as tar:
    xml = ET.fromstring(tar.extractfile("muse-2.8.7/recipes/muse_scipost.xml").read())
    implementation = tar.extractfile("muse-2.8.7/recipes/muse_scipost.c").read().decode()
parameters = {node.get("name"): node for node in xml.iter("parameter")}
names = ("resample", "crtype", "crsigma", "pixfrac", "ld", "autocalib", "rvcorr")
defaults = {name: parameters[name].findtext("default") for name in names}
for name, value in (("skymethod", "subtract-model"), ("format", "sdpCube")):
    if value not in {node.text for node in parameters[name].findall("enumeration/value")}:
        raise ValueError(f"{name} does not accept {value}")

raw = binary.read_bytes()
binary_hash = check_digest(raw, "4133d6873d3613913382d65bda1389aac4234ad701a57d42f06884cf278cc77a")
with tarfile.open(fileobj=io.BytesIO(member(raw, "data.tar.xz")), mode="r:xz") as tar:
    plugin = tar.extractfile("./usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost.so").read()
if not plugin.startswith(b"\x7fELF\x02\x01"):
    raise ValueError("Unexpected library kind")
plugin_hash = check_digest(plugin, "a7ea7cbd63cb8e4b6c261f4ff870df7806f4eccc8696a1055844b8e021c7167a")
for symbol in ("subtract-model", "sdpCube", "muse_lsf_cube_load_all", "muse_processing_lsf_params_load"):
    if (symbol.encode() + b"\x00") not in plugin:
        raise ValueError(f"Compiled option or symbol absent: {symbol}")

past = json.loads(historical.read_bytes())
history = [row for row in past["orderedCommands"] if "muse_scipost" in row["argv"]]
if len(history) != 4:
    raise ValueError("Expected 4 original invocations")
for row in history:
    argv = row["argv"]
    if argv[argv.index("muse_scipost") + 1:-1] != [
        "--skymethod=subtract-model", "--save=individual,stacked,cube,skymodel", "--format=sdpCube"
    ]:
        raise ValueError("Original postprocess options differ")
    effective = row["effectiveFromLog"]
    if effective["cosmicRejection"]["statistic"] != defaults["crtype"] or (
        effective["cosmicRejection"]["sigma"] != float(defaults["crsigma"])
    ):
        raise ValueError("Default rejection differs")
    pixxy, pixl = map(float, defaults["pixfrac"].split(","))
    res = effective["resampling"]
    if (res["method"], res["fraction"], res["ld"]) != (defaults["resample"], [pixxy, pixxy, pixl], int(defaults["ld"])):
        raise ValueError("Default resampling differs")

sys.path.insert(0, str(runtime))
from astropy.io.fits import open as open_fits
lsf_path = root / "BKL046-30Dor-A826-tabelle-effettive-ESO-20261204/M.MUSE.2023-07-03T08-26-04.283.fits"
lsf_hash = check_digest(lsf_path.read_bytes(), "f1f6235369bce2331173a7a18a0e044627b92fb1cbfeed80715da371aaaca592")
with open_fits(lsf_path, memmap=True) as hdus:
    hdus.verify("exception")
    layout = [{"name": h.name, "kind": type(h).__name__, "shape": list(h.data.shape)}
              for h in hdus[1:]]
if len(layout) != 24:
    raise ValueError("Expected per-IFU LSF extensions")
expected = [{"name": f"CHAN{i:02}.SLICE_PARAM", "kind": "BinTableHDU", "shape": [48]}
            for i in range(1, 25)]
if layout != expected:
    raise ValueError("Expected 48 legacy LSF slice records for each of the 24 IFUs")
branch = implementation.split("if (aParams->skymethod == MUSE_SCIPOST_PARAM_SKYMETHOD_SUBTRACT_MODEL) {", 1)[1]
branch = branch.split("} else if (aParams->skymethod == MUSE_SCIPOST_PARAM_SKYMETHOD_MODEL)", 1)[0]
if not all(call in branch for call in (
    "muse_sky_lines_load(aProcessing)", "muse_sky_continuum_load(aProcessing)",
    "muse_processing_lsf_params_load(aProcessing, 0)"
)):
    raise ValueError("Model subtraction does not load the expected inputs")
result = {
    "sourceArchiveSha256": orig_hash, "debianPatchesSha256": debian_hash,
    "packageSha256": binary_hash, "pluginSha256": plugin_hash,
    "observedHistoricalStages": [row["id"] for row in history],
    "historicalDrizzleAndRejectionDefaultsMatch": True,
    "sourceDefaults": defaults,
    "subtractModelLoadsContinuumAndLines": all(x in implementation for x in
       ("muse_sky_lines_load(aProcessing)", "muse_sky_continuum_load(aProcessing)")),
    "legacyLsfFallbackSymbolPresent": True,
    "scienceLsfSha256": lsf_hash,
    "scienceLsfExtensions": layout,
    "guestPluginIdentityVerified": False,
    "recipeExecuted": False, "scientificEquivalenceVerified": False,
}
with report.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2)
    out.write("\n")