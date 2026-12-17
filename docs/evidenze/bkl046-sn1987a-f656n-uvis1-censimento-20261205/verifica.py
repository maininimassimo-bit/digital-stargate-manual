import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import sys

parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=("bright", "faint"))
for name in ("root", "astropy", "scipy", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
prior = args.root / "BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205"
source = prior / "verifica-astrometria.py"
source_pin = "498b858deb5286fa3348d74838467338f34b82ac6f7a6f4b350bda94e1b83501"
raw = source.read_bytes()
assert sha256(raw).hexdigest() == source_pin
text = raw.decode("utf-8")
def once(before, after):
    global text
    assert text.count(before) == 1, before
    text = text.replace(before, after, 1)

once('h.header["CCDCHIP"]==2', 'h.header["CCDCHIP"]==1')
once('fullShapeRefitPerformed=False', 'chip=1,predecessorUvis2CodeSha256=source_pin,fullShapeRefitPerformed=False')
once('BKL046_SN1987A_UVIS2_GAIA_CENTROID_TRANSLATION_V1', 'BKL046_SN1987A_UVIS1_GAIA_CENTROID_TRANSLATION_V1')
scope = {"__file__": str(source), "__name__": "__main__", "source_pin": source_pin}
if args.mode == "faint":
    faint_path = prior / "verifica-gaia-deboli.py"
    assert sha256(faint_path.read_bytes()).hexdigest() == "b5994f47492fc7d35657b16f90e929addb0f0eddfa33083694f48e0d04aeff3f"
    faint = runpy.run_path(str(faint_path))
    once("    bright = tracks[:,4] <= 18", "    bright = (tracks[:,4] > 18) & (tracks[:,4] <= 20)")
    first = text.index("    def estimate(training, held, detections):")
    last = text.index("    inputs = json.loads(", first)
    text = text[:first] + faint["FOLLOWUP"] + text[last:]
    once('            row=estimate(a,b,candidates)', '            row=check_frozen(item["root"],projected[inside],candidates)')
    once('    rows = []',
         '    frozen_doc = json.loads(pinned(bright_path,bright_pin).read_bytes())\n'
         '    assert frozen_doc["chip"] == 1 and frozen_doc["pins"] == PINS\n'
         '    frozen = {row["root"]:row["displacementXY"] for row in frozen_doc["results"]\n'
         '              if row["decision"] in ("apply_translation_candidate","retain_wcs")}\n'
         '    assert set(frozen) == {item["root"] for item in inputs["files"]}\n'
         '    rows = []')
    once('row["training"]["matches"],row["held"]["matches"]', 'row["nominalHeld"]["matches"],row["held"]["matches"]')
    once('BKL046_SN1987A_UVIS1_GAIA_CENTROID_TRANSLATION_V1', 'BKL046_SN1987A_UVIS1_GAIA_FIXED_TRANSLATION_FAINT_CHECK_V1')
    once('astrometricBand="Gaia G <= 18",', 'astrometricBand="18 < Gaia G <= 20",brightSampleSha256=bright_pin,')
    path = args.output.with_name("astrometria-a.json")
    scope.update(bright_path=path, bright_pin=sha256(path.read_bytes()).hexdigest())
sys.argv = [str(source), str(args.astropy), str(args.scipy), str(args.output)]
exec(compile(text, str(source), "exec"), scope)