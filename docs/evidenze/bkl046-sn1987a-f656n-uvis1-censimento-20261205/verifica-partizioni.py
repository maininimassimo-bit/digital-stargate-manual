import argparse
from hashlib import sha256
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
for name in ("root", "astropy", "scipy", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
source = args.root / "BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205/verifica-astrometria.py"
pin = "498b858deb5286fa3348d74838467338f34b82ac6f7a6f4b350bda94e1b83501"
raw = source.read_bytes()
assert sha256(raw).hexdigest() == pin
text = raw.decode("utf-8")
updates = (
    ('h.header["CCDCHIP"]==2', 'h.header["CCDCHIP"]==1'),
    ('    bright = tracks[:,4] <= 18', '    bright = tracks[:,4] <= 20'),
    ('    folds = np.asarray([hashlib.sha256(label.encode()).digest()[0] % 2 for label in labels])',
     '    folds = (tracks[:,4] > 19).astype(int)'),
    ('    labels = np.asarray(ids)[bright]\n', ''),
)
for before, after in updates:
    assert text.count(before) == 1, before
    text = text.replace(before, after, 1)
for before, after in (
    ('BKL046_SN1987A_UVIS2_GAIA_CENTROID_TRANSLATION_V1', 'BKL046_SN1987A_UVIS1_GAIA_DISJOINT_MAGNITUDE_TRANSLATION_V1'),
    ('astrometricBand="Gaia G <= 18",', 'trainingBand="14 <= Gaia G <= 19",heldBand="19 < Gaia G <= 20",'),
    ('fullShapeRefitPerformed=False', 'chip=1,predecessorUvis2CodeSha256=source_pin,fullShapeRefitPerformed=False'),
):
    assert text.count(before) == 1, before
    text = text.replace(before, after, 1)
sys.argv = [str(source), str(args.astropy), str(args.scipy), str(args.output)]
exec(compile(text, str(source), "exec"), {"__file__": str(source), "__name__": "__main__", "source_pin": pin})