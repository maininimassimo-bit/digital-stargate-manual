"""Check the frozen bright-sample translation on fainter disjoint Gaia sources."""
import hashlib
from pathlib import Path

HERE = Path(__file__).parent
SOURCE_PIN = "498b858deb5286fa3348d74838467338f34b82ac6f7a6f4b350bda94e1b83501"
BRIGHT_PIN = "89d79e85b265cfdbaff0e18dbf5ec31b5123644ab3f3dd124442fb5431ec2bde"


def once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Original astrometry layout differs: {before}")
    return source.replace(before, after, 1)


def main():
    original = HERE / "verifica-astrometria.py"
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_PIN:
        raise ValueError("Original astrometry script differs")
    text = raw.decode()
    text = once(text, "    bright = tracks[:,4] <= 18", "    bright = (tracks[:,4] > 18) & (tracks[:,4] <= 20)")
    first = text.index("    def estimate(training, held, detections):")
    last = text.index("    inputs = json.loads(", first)
    text = text[:first] + FOLLOWUP + text[last:]
    text = once(text, "            row=estimate(a,b,candidates)",
                '            row=check_frozen(item["root"],projected[inside],candidates)')
    text = once(text, '    rows = []',
                '    frozen_doc = json.loads(pinned(HERE/"riscontro.json",BRIGHT_PIN).read_bytes())\n'
                '    frozen = {row["root"]:row["displacementXY"] for row in frozen_doc["results"]}\n'
                '    if set(frozen) != {item["root"] for item in inputs["files"]}:\n'
                '        raise ValueError("Bright-sample exposure inventory differs")\n'
                '    rows = []')
    text = once(text, 'row["training"]["matches"],row["held"]["matches"]',
                'row["nominalHeld"]["matches"],row["held"]["matches"]')
    text = once(text, "BKL046_SN1987A_UVIS2_GAIA_CENTROID_TRANSLATION_V1",
                "BKL046_SN1987A_UVIS2_GAIA_FIXED_TRANSLATION_FAINT_CHECK_V1")
    text = once(text, 'astrometricBand="Gaia G <= 18",',
                'astrometricBand="18 < Gaia G <= 20",brightSampleSha256=BRIGHT_PIN,')
    scope = dict(__file__=str(original),__name__="__main__",BRIGHT_PIN=BRIGHT_PIN)
    exec(compile(text,str(original),"exec"),scope)


FOLLOWUP = """    def check_frozen(root, positions, detections):
        tree = cKDTree(detections)
        shift = np.asarray(frozen[root])
        _, nominal = unique_matches(tree,positions,detections,np.zeros(2))
        _, test = unique_matches(tree,positions,detections,shift)
        nominal_ok = nominal["matches"] >= 12 and nominal["p90Residual"] <= 1.2
        test_ok = test["matches"] >= 12 and test["p90Residual"] <= 1.2
        status = "indeterminate"
        if nominal_ok and (not test_ok or nominal["matches"] >= .9 * test["matches"]):
            status = "retain_wcs"
        elif test_ok and test["matches"] >= 1.5 * max(nominal["matches"],1):
            status = "frozen_translation_confirmed"
        return dict(displacementXY=shift.tolist(),held=test,nominalHeld=nominal,decision=status)

"""


if __name__ == "__main__":
    main()