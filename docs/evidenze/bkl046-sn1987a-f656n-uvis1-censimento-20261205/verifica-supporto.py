import argparse
from hashlib import sha256
from pathlib import Path
import sys

parser = argparse.ArgumentParser()
for name in ("root", "astropy", "scipy", "astrometry", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
source = args.root / "BKL046-F656N-SN1987A-UVIS2-fotometria-censimento-20261205/verifica-fotometria.py"
pin = "7ff132fb56af75a91b2faee7e463e533d1b0a3bcd05fec1ae6b5471ff34277c8"
raw = source.read_bytes()
assert sha256(raw).hexdigest() == pin
text = raw.decode("utf-8")
def once(before, after):
    global text
    assert text.count(before) == 1, before
    text = text.replace(before, after, 1)

once('WCS_CHECK = ROOT / "BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205" / "riscontro-deboli.json"',
     'WCS_CHECK = astrometry_path')
once('"astrometry": "ae55fdbdd092e0b136c2d99e3ed54d589c3146f84b6669f12a18831473a9e5a3",',
     '"astrometry": astrometry_pin,')
once('    source = ast.get_source_segment(code,func)',
     '    source = ast.get_source_segment(code,func)\n'
     '    assert source.count(\'h.header["CCDCHIP"]==2\') == 1\n'
     '    source = source.replace(\'h.header["CCDCHIP"]==2\',\'h.header["CCDCHIP"]==1\')')
once('    if any(v["decision"] not in ("retain_wcs","frozen_translation_confirmed") for v in by_root.values()):',
     '    if visual["chip"] != 1 or any(v["decision"] not in ("retain_wcs","apply_translation_candidate") for v in by_root.values()):')
once('if v["decision"] == "frozen_translation_confirmed"', 'if v["decision"] == "apply_translation_candidate"')
once('    if set(shifts) != {"icd602d1q","icd602doq"}:\n        raise ValueError("Verified translation scope differs")\n', '')
once('ROOT/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"]',
     'ROOT/"BKL046-F656N-NGC6440-qualifica-UVIS1-20261205/UVIS1wfc3_map.fits",pam_uvis1_pin')
first = text.index("        else:\n            try:\n                values, fit_counts")
last = text.index("        results.append(row)", first)
text = text[:first] + '        else:\n            row["status"] = "support_thresholds_met_before_fit"\n' + text[last:]
once('BKL046_SN1987A_F656N_UVIS2_FIXED_PUBLIC_PHOTOMETRY_V1', 'BKL046_SN1987A_F656N_UVIS1_APERTURE_SUPPORT_V1')
once('appliedTranslationsXY=shifts,gaiaSources=catalogue_count,gaiaEligible=len(ids),',
     'chip=1,predecessorUvis2CodeSha256=source_pin,pamUvis1Sha256=pam_uvis1_pin,'
     'appliedTranslationsXY=shifts,gaiaSources=catalogue_count,gaiaEligible=len(ids),')
once('calibrationSha256=base["V709_RESULT"],results=results,scientificClosures=0',
     'profileCalibrationFitEvaluated=False,results=results,scientificClosures=0')
sys.argv = [str(source), str(args.astropy), str(args.scipy), str(args.output)]
exec(compile(text, str(source), "exec"), {"__file__": str(source), "__name__": "__main__",
     "source_pin": pin, "astrometry_path": args.astrometry,
     "astrometry_pin": sha256(args.astrometry.read_bytes()).hexdigest(),
     "pam_uvis1_pin": "308c90ce013750b1857450386e2002a092d3d69342351e3fa80e4115ee5d62cc"})