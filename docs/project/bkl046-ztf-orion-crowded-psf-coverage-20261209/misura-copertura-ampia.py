"""Repeat the archived Orion pair test using all verified FITS pixels."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def main(orion, pair_engine, isolated, calibration, output):
    root = Path(__file__).parent
    authority = "816fbb9e2cf18e5b61cbbc38e6b6a5b3147a4ef57bba4f20c5f2b66704979ef3"
    plan = json.loads(pinned(root / "protocollo-ampio.json", authority))
    prior = json.loads(pinned(root / "riscontro.json", plan["baselineResult"]))
    base = json.loads(pinned(root / "protocollo.json", plan["baselinePlan"]))
    if prior["completePairs"] != 0 or prior["candidatePairs"] != 2 or prior["fullTransferSupport"]:
        raise ValueError("Unexpected narrow-crop baseline")
    wide = dict(base, schema=plan["schema"], candidateRadiusArcsec=plan["candidateRadiusArcsec"])
    if plan["metadataConeRadiusArcsec"] - wide["candidateRadiusArcsec"] < 10:
        raise ValueError("Catalog guard band too narrow")

    def load_wide(driver):
        driver = Path(driver)
        source = pinned(driver, wide["orionSource"]).decode()
        source = once(source, '        cut=Cutout2D(f[0].data,position,(600,600),wcs=WCS(hdr).celestial,mode="strict",copy=True)\n    return cut.data,hdr,cut.wcs',
                      '        pixels=f[0].data.copy()\n        celestial=WCS(hdr).celestial\n    return pixels,hdr,celestial')
        modules = {"__file__": str(driver), "__name__": "orion_wide_images"}
        exec(compile(source, str(driver), "exec"), modules)
        return modules

    driver = root / "misura.py"
    source = pinned(driver, plan["baselineEngine"]).decode()
    source = once(source, plan["baselinePlan"], authority)
    source = once(source, '    plan = json.loads(pinned(root / "protocollo.json", authority))', "    plan = wide_plan")
    source = once(source, "        q = runpy.run_path(str(driver))", "        q = load_wide(driver)")
    modules = dict(__file__=str(driver), __name__="orion_pair_wide", wide_plan=wide, load_wide=load_wide)
    exec(compile(source, str(driver), "exec"), modules)
    modules["main"](orion, pair_engine, isolated, calibration, output)
    data = json.loads(output.read_bytes())
    if data["schema"] != plan["schema"] or data["protocolSha256"] != authority:
        raise ValueError("Wrong result schema")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
