"""Stress the photodiode dark convention on the same recorded acquisition."""
from hashlib import sha256
from pathlib import Path
import json
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "BKL046-M51-EOS6D-Integrazione-Risposta-20261209/verifica.py"
PIN = "905ba342100bccdabd01314d4e4052c8fb010b0166ac3573e36f2af7bb783906"


def main(root):
    raw = BASE.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen integrator differs")
    text = raw.decode()
    anchor = '    return {"schema": "BKL046_EOS6D_EXACT_KNOT_INTEGRATION_SHIFT_STRESS_V1",'
    if text.count(anchor) != 1:
        raise ValueError("Frozen integration boundary differs")
    addition = """
    records = api["checked"](LAB, api["CAMERA_PINS"])
    camera = np.loadtxt(BytesIO(records["camera.dat"]))
    diode = np.loadtxt(BytesIO(records["diode.dat"]))
    diode_ref = np.loadtxt(BytesIO(records["TSL235_2020.dat"]), delimiter=",")
    preceding = diode[::2]
    following = np.r_[preceding[1:], preceding[-1]]
    recorded = diode[1::2]
    source_response = np.interp(curve[:, 0], diode_ref[:, 0], diode_ref[:, 1])
    camera_net = np.maximum(0, camera[1::2] - camera[::2])
    nominal_dark = (preceding + following)/2
    exact_nominal = camera_net * (source_response/(recorded-nominal_dark))[:, None]
    np.testing.assert_allclose(exact_nominal, curve[:, 1:], atol=5.01e-7, rtol=0)
    baseline_colour = integrate(wave, flux, np.column_stack((curve[:, 0], exact_nominal)), 0, 720)
    cases = {}
    keep = (curve[:, 0] >= 400) & (curve[:, 0] <= 720)
    for name, dark in (("preceding", preceding), ("following", following)):
        net = recorded-dark
        if np.any(net <= 0):
            raise ValueError("Invalid photodiode net signal")
        alternative = camera_net * (source_response/net)[:, None]
        response_scale = (recorded-nominal_dark)/net
        new_colour = integrate(wave, flux, np.column_stack((curve[:, 0], alternative)), 0, 720)
        difference = new_colour - baseline_colour
        centred = difference - np.median(difference[train])
        cases[name] = {"responseScaleRange": [float(response_scale[keep].min()), float(response_scale[keep].max())],
                       "holdoutColourP90Mag": float(np.quantile(abs(centred[~train]), .9)),
                       "maxHoldoutColourMag": float(abs(centred[~train]).max())}
    return {"schema": "BKL046_EOS6D_PHOTODIODE_DARK_CONVENTION_V1",
            "source": "same archived camera and photodiode sweep", "scenarios": cases,
            "fitStars": int(train.sum()), "heldOutStars": int((~train).sum()),
            "nominalReproduced": True, "independentResponseMeasurement": False,
            "lastWavelengthUsesSameTerminalDark": bool(preceding[-1] == following[-1]),
            "nativeExecutions": 0, "scientificClosure": False}
"""
    start = text.index(anchor)
    end = text.index('\n\n\nif __name__', start)
    scope = {"__file__": str(BASE), "__name__": "dark_sensitivity"}
    exec(compile(text[:start] + addition + text[end:], str(BASE), "exec"), scope)
    return scope["main"](root)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), sort_keys=True, allow_nan=False))