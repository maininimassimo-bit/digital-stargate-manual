from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

ROOT, OUT = map(Path, sys.argv[1:])
SUBJECT = ROOT/"BKL046-MARS-ZTF-soggetto-scientifico-20261204/soggetto.json"
SPFC = "BKL046-MARS-DECam-SPFC-cattura-v1.zip"
MGC = "BKL046-MARS-DECam-MGC-riscontro-v1.zip"
PINS = {
    SPFC: "129e9e24b5cf98d12dff34d1bdbe8c529f5daaf4da979ef69e011f5fdda341bc",
    MGC: "11287da196695e8e1fa334b4d6b09345f4ae0ae87d5b352aad1ec13ef607bb71",
    "subject": "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994",
}
WIDTH, HEIGHT = 3072, 3080
ATLAS = "MARS-DR2-1.0.3-s08.xmars"
ATLAS_SHA = "ac1e1ef999c63e82aa8c2b1630f229e61deb3d704fcd48cff06ad3f828620f19"
FILTER = "BKL046 ZTF r SVO Relative v1"


def exact(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Archived source shape differs")
    return text.replace(old, new)


def compile_spfc(z):
    original = z.read("calibra.js").decode("utf-8")
    output = original.replace("captureDecamSpfc", "captureZtfSpfc").replace("2046", str(WIDTH)).replace("4094", str(HEIGHT))
    output = once(output, "   var source = plan.inputFits, target = plan.outputXisf;",
                  f'   if (plan.grayFilterName !== "{FILTER}" || plan.deviceQECurveName !== "Ideal QE curve")\n'
                  '      throw Error("ZTF_SPFC_PROFILE_DIFFERS");\n'
                  "   var source = plan.inputFits, target = plan.outputXisf;")
    guard = ('      if (hooks.assertEffectiveSpectra(plan, process) !== true)\n'
             '         throw Error("ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED");\n')
    output = once(output, '      var startOrdinal = hooks.mark("SPFC_CALIBRATION_START");',
                  guard+'      var startOrdinal = hooks.mark("SPFC_CALIBRATION_START");')
    output = once(output, '      var processSettings = readbackSettings(process,view.id);',
                  '      var processSettings = readbackSettings(process,view.id);\n'+guard.rstrip("\n"))
    test = z.read("collauda.cjs").decode("utf-8").replace("captureDecamSpfc", "captureZtfSpfc").replace(
        "./calibra.js", "./calibra-ztf.js").replace("2046", str(WIDTH)).replace("4094", str(HEIGHT))
    test = once(test, ".fields.Orion.samples;", ".fields[process.argv[3]].samples;")
    test = once(test, 'grayFilterName:"DECam response"', f'grayFilterName:"{FILTER}"')
    test = once(test, '   const hooks={',
                '   const hooks={\n      assertEffectiveSpectra(){return !changes.noEffectiveSpectra && !(changes.lateSpectrumDrift && state.execs > 0);},')
    test = once(test, '   ["collision",',
                '   ["noEffectiveSpectra","ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED",0,1,0],\n   ["lateSpectrumDrift","ZTF_SPFC_EFFECTIVE_SPECTRA_UNVERIFIED",1,1,0],\n   ["collision",')
    return output, test


def compile_mgc(z):
    original = z.read("invoca.js").decode("utf-8")
    output = original.replace("invokeDecamModel", "invokeZtfModel").replace("2046", str(WIDTH)).replace("4094", str(HEIGHT))
    guard = (f'   if (plan.atlasSha256 !== "{ATLAS_SHA}" ||\n'
             f'       typeof plan.atlasPath !== "string" || !plan.atlasPath.endsWith("/{ATLAS}") ||\n'
             '       JSON.stringify(plan.databaseTable) !== JSON.stringify([[plan.atlasPath]]) ||\n'
             '       hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)\n'
             '      throw Error("ZTF_MGC_ATLAS_UNVERIFIED");\n')
    output = once(output, "   hooks.assertConsoleExclusive(plan);", guard+"   hooks.assertConsoleExclusive(plan);")
    after = "   var consoleEvidence = hooks.retainConsole(plan, raw);"
    output = once(output, after, after+"\n"
                  '   if (hooks.assertAtlasIdentity(plan, plan.atlasPath) !== true)\n'
                  '      throw Error("ZTF_MGC_ATLAS_CHANGED");')
    test = z.read("test.cjs").decode("utf-8").replace("invokeDecamModel", "invokeZtfModel").replace(
        "./invoca.js", "./invoca-ztf.js").replace("2046", str(WIDTH)).replace("4094", str(HEIGHT))
    test = once(test, 'databaseTable:[["fixture.xmars"]]',
                f'databaseTable:[["U:/fixture/{ATLAS}"]],\n   atlasPath:"U:/fixture/{ATLAS}",atlasSha256:"{ATLAS_SHA}"')
    test = once(test, "   const hooks={",
                '   const hooks={\n      assertAtlasIdentity(){return !changes.changedAtlas && !(changes.lateAtlasDrift && state.dispatched > 0);},')
    test = once(test, '   ["collision",',
                '   ["changedAtlas","ZTF_MGC_ATLAS_UNVERIFIED",0,0,0],\n   ["lateAtlasDrift","ZTF_MGC_ATLAS_CHANGED",1,1,0],\n   ["collision",')
    test = once(test, "captureCases:9", "captureCases:11")
    return output, test


def fits_sentinels(raw):
    cards = {}
    for offset in range(0, 144000, 80):
        card = raw[offset:offset+80].decode("ascii")
        key = card[:8].strip()
        if key == "END":
            payload = (offset//2880 + 1)*2880
            break
        if key and card[8] == "=":
            cards[key] = card[10:].split("/", 1)[0].strip()
    else:
        raise ValueError("FITS header termination missing")
    if (cards["SIMPLE"], cards["BITPIX"], cards["NAXIS"], cards["NAXIS1"], cards["NAXIS2"]) != (
            "T", "-32", "2", str(WIDTH), str(HEIGHT)) or any(key in cards for key in ("BZERO", "BSCALE")):
        raise ValueError("FITS encoding differs")
    coordinates = [(512, 512), (768, 2240), (1536, 1540), (2250, 800), (2450, 2470)]
    samples = [[x, y, struct.unpack_from(">f", raw, payload+4*(y*WIDTH+x))[0]] for x, y in coordinates]
    if not all(math.isfinite(sample[2]) and sample[2] != 0 for sample in samples):
        raise ValueError("FITS sentinels unavailable")
    return samples


def write_json(name, data):
    (OUT/name).write_bytes(json.dumps(data, sort_keys=True, indent=2, allow_nan=False).encode("ascii")+b"\n")


def main():
    subject = json.loads(exact(SUBJECT, PINS["subject"]))
    for archive_name, builder, generated, dependencies in (
        (SPFC, compile_spfc, ("calibra-ztf.js", "prova-spfc.cjs"), ("spfc.js", "rileggi-spfc.js")),
        (MGC, compile_mgc, ("invoca-ztf.js", "prova-mgc.cjs"), ("configura-mgc.js", "rileggi-modello.js")),
    ):
        exact(ROOT/archive_name, PINS[archive_name])
        with ZipFile(ROOT/archive_name) as z:
            for name in dependencies:
                (OUT/name).write_bytes(z.read(name))
            for name, result in zip(generated, builder(z), strict=True):
                (OUT/name).write_bytes(result.encode("utf-8"))
    fields = {}
    for field in ("Orion", "M20"):
        pin, = (entry for entry in subject["ztfFrames"] if entry["path"].endswith(field+"-sci.fits"))
        raw = exact(ROOT/pin["path"], pin["sha256"])
        if len(raw) != pin["byteLength"]:
            raise ValueError("FITS length differs")
        fields[field] = {"fitsSha256": pin["sha256"], "samples": fits_sentinels(raw)}
    write_json("sentinelle.json", {"fields": fields, "width": WIDTH, "height": HEIGHT, "sampleFrame": "FITS_STORAGE_ROW_ORDER",
                                  "nativePixelOrientationVerified": False, "nativeDnMappingVerified": False})
    write_json("origine.json", PINS)


if __name__ == "__main__":
    main()