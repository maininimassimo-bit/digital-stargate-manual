import json
from hashlib import sha256
from pathlib import Path
import sys


def main(root, runtime, protocol, destination):
    spec = json.loads(protocol.read_bytes())
    original = root / "BKL046-GO9433-covarianza-differenza-pose-20261203" / "verifica.py"
    source = original.read_bytes()
    if sha256(source).hexdigest() != spec["pairedProgramSha256"]:
        raise ValueError("Pinned difference program differs")
    source = source.decode("utf-8").replace("\r\n", "\n")

    def change(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("Frozen experiment boundary changed")
        source = source.replace(old, new)

    change('root / "BKL046-GO9433-covarianza-ERR-pose-20261203"',
           'root / "BKL046-N11B-ACS-covarianza-ERR-ingresso-20261203"')
    change('short_reference = {(row["visit"], row["chip"]): row for row in baseline if row["seconds"] == 10}',
           'short_reference = {(row["file"], row["chip"]): row for row in baseline}')
    change('archive = root / "bkl046-ngc104-go9433-repeat-v763"',
           'archive = root / "BKL046-N11B-ACS-PSF-DQ-20261203"')
    change('manifest = json.loads(pinned(archive / "fits-manifest.json", spec["manifestSha256"]))',
           'manifest = json.loads(pinned(archive / "acquisizione.json", spec["manifestSha256"]))["products"]')
    change('known = {row["root"]: row for row in manifest}', 'known = {row["name"]: row for row in manifest}')
    change('for visit, pair in spec["pairs"].items():', 'for cohort, pair in spec["pairs"].items():\n        band, visit = cohort.split("/")')
    change('path = archive / info["file"]', 'path = archive / "flc" / info["name"]')
    change('path.stat().st_size != info["bytes"]', 'path.stat().st_size != info["byteLength"]')
    change('''            for hd in (a, b):
                if hd[0].header["EXPTIME"] != 340 or hd[0].header["FILTER1"].strip() != "F606W":
                    raise ValueError("FLT exposure or filter differs")''',
           '''            times = tuple(hd[0].header["EXPTIME"] for hd in (a, b))
            if times != (348.0, 465.0):
                raise ValueError("FLC exposure time differs")
            for hd in (a, b):
                if band.upper() not in (hd[0].header["FILTER1"].strip(), hd[0].header["FILTER2"].strip()):
                    raise ValueError("FLC filter differs")''')
    change('short_reference[(visit, chip)]', 'short_reference[(pair[0], chip)]')
    change('                        delta = values[1] - values[0]\n                        combined = np.hypot(*errors)',
           '''                        if displacement > spec["maximumWcsOffsetPixels"]:
                            continue
                        rates = [value / exposure for value, exposure in zip(values, times, strict=True)]
                        rate_errors = [err / exposure for err, exposure in zip(errors, times, strict=True)]
                        delta = rates[1] - rates[0]
                        combined = np.hypot(*rate_errors)''')
    change('list(zip(values, errors, strict=True)) + [(delta, combined), (control, combined)]',
           'list(zip(rates, rate_errors, strict=True)) + [(delta, combined), (control, combined)]')
    change('reports.append(dict(visit=visit, pair=pair, chip=chip, clip=clip, cases=cases,',
           'reports.append(dict(band=band, visit=visit, pair=pair, chip=chip, clip=clip, cases=cases,')
    scope = {"__name__": "pinned_repeat_difference", "__file__": str(original)}
    exec(compile(source, str(original), "exec"), scope)
    scope["main"](root, runtime, protocol, destination)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
