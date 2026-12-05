import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, engine, scratch, protocol, out):
    study = root / "BKL046-N11B-F660N-nucleo-fondo-20261203"
    settings = json.loads(protocol.read_bytes())
    original = study / "verifica.py"
    source = original.read_bytes()
    if sha256(source).hexdigest() != settings["sourceSha256"]:
        raise ValueError("Pinned sky experiment differs")
    scope = {"__name__": "frozen_sky_curve", "__file__": str(original)}
    exec(compile(source, str(original), "exec"), scope)
    once = scope["once"]
    radii = tuple(settings["radiiArcsec"])
    source = source.decode("utf-8").replace("\r\n", "\n")
    source = once(source, "for rr in (.10,.25)", f"for rr in {radii!r}")
    source = once(source, "num,den=apertures@(data-sky).ravel()",
                  "rates=apertures@(data-sky).ravel()\n        num,den=rates[0],rates[6]")
    source = once(source, '"fraction":float(num/den),',
                  '"curve":rates.tolist(),"fraction":float(num/den),')
    exec(compile(source, str(original), "exec"), scope)
    original_compare = scope["compare"]

    def compare(first, second, np):
        result = original_compare(first, second, np)
        if result["state"] != "MEASURED":
            return result
        a, b = np.array(first["curve"]), np.array(second["curve"])
        result["deltaCurveNormalizedToFirst025"] = ((b - a) / a[6]).tolist()
        result["deltaAnnuliNormalizedToFirst025"] = (np.diff(b - a) / a[6]).tolist()
        result["coreOverRadiusDifferencePp"] = [
            float(100 * (b[0] / q - a[0] / p)) if min(p, q) > 0 else None
            for p, q in zip(a, b, strict=True)
        ]
        return result

    scope["compare"] = compare
    scope["main"](root, runtime, engine, scratch, protocol, out)


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
