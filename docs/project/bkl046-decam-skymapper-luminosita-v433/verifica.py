"""Brightness-stratified audit of the frozen held-CCD g correction."""
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).parent
PLAN = "461986045c29f832dcc5e299aa51e255234b257f613922b9305defd22f500354"
CCDS = ("N4", "N12", "S4", "S12")
BANDS = ("g", "r", "pairedColor")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def pinned_library(path, pin):
    lib = {"__file__": str(path), "__name__": "pinned_calibration"}
    exec(compile(checked(path, pin), str(path), "exec"), lib)
    return lib


def magnitudes(raw, ccd, stars):
    ns = {"v": "http://www.ivoa.net/xml/VOTable/v1.3"}
    root = ET.fromstring(raw)
    status = root.findall(".//v:INFO[@name='QUERY_STATUS']", ns)
    assert len(status) == 1 and status[0].get("value") == "OK"
    table, = root.findall(".//v:TABLE", ns)
    cols = {cell.get("name"): index for index, cell in enumerate(table.findall("v:FIELD", ns))}
    expected = {(sid, star["objectId"]): None for sid, star in stars.items() if star["ccd"] == ccd}
    for row in table.findall("v:DATA/v:TABLEDATA/v:TR", ns):
        keys = [cell.text for cell in row.findall("v:TD", ns)]
        pair = tuple(str(int(keys[cols[key]])) for key in ("gaia_dr3_id1", "object_id"))
        if pair not in expected:
            continue
        assert expected[pair] is None
        value = float(keys[cols["g_psf"]])
        assert isfinite(value) and 15.8 < value < 22
        expected[pair] = value
    assert all(value is not None for value in expected.values())
    return {sid: value for (sid, _), value in expected.items()}


def test_group(ids, values, brightness, offset, lib):
    raw = {sid: values[sid] for sid in ids}
    corrected = {sid: {"g": row["g"]-offset, "r": row["r"], "pairedColor": row["pairedColor"]-offset}
                 for sid, row in raw.items()}
    original, adjusted = lib["metrics"](raw), lib["metrics"](corrected)
    sm = {"stars": len(ids), "gPsfRange": [brightness[ids[0]], brightness[ids[-1]]],
          "rawRms": original, "adjustedRms": adjusted,
          "rawMedian": {band: median(row[band] for row in raw.values()) for band in BANDS},
          "adjustedMedian": {band: median(row[band] for row in corrected.values()) for band in BANDS},
          "absoluteErrorsReduced": {band: sum(abs(corrected[sid][band]) < abs(raw[sid][band]) for sid in ids)
                                    for band in BANDS}}
    assert original["r"] == adjusted["r"]
    sm["passes"] = all(adjusted[key] < original[key] for key in ("g", "pairedColor"))
    return sm


def main(destination):
    protocol = json.loads(checked(HERE / "protocollo.json", PLAN))
    base = HERE.parent
    lib = pinned_library(base / "BKL046-DECam-SkyMapper-CCD-escluso-v410/verifica.py", protocol["fitterSha256"])
    prospective = pinned_library(base / "BKL046-DECam-SkyMapper-decisione-r-v412/verifica.py",
                                 protocol["prospectiveReplaySha256"])
    visits = []
    for field, pointers in protocol["sources"].items():
        folder = base / pointers["folder"]
        source = json.loads(checked(folder / "riscontro.json", pointers["resultSha256"]))
        assert not source["nativeStarted"] and source["scientificClosures"] == 0
        stars = source["stars"]
        brightness = {ccd: magnitudes(checked(folder / f"{ccd}.vot", pointers["catalogSha256"][ccd]), ccd, stars)
                      for ccd in CCDS}
        data = (lib["read_visits"](field, source) if field in lib["INPUTS"]
                else (prospective["prepare_prospective"](source, lib),))
        for exposure, groups in data:
            folds = []
            for ccd in CCDS:
                sample = groups[ccd]
                calibration = lib["evaluate_fold"](groups, ccd)
                assert calibration["status"] == "DESCRIPTIVE" and calibration["models"]["gOnly"]["passes"]
                assert sample.keys() == brightness[ccd].keys()
                keys = sorted(sample, key=lambda sid: (brightness[ccd][sid], int(sid)))
                middle = len(keys)//2
                row = {"heldDetector": ccd, "offsetG": calibration["trainedOffsets"]["g"], "stars": len(keys)}
                if middle < 3:
                    folds.append(dict(row, status="INSUFFICIENT_SUPPORT"))
                    continue
                groups_by_brightness = {"brighter": keys[:middle], "fainter": keys[middle:]}
                output = {label: test_group(ids, sample, brightness[ccd], row["offsetG"], lib)
                          for label, ids in groups_by_brightness.items()}
                folds.append(dict(row, status="DESCRIPTIVE", halves=output))
            visits.append({"field": field, "exposures": exposure, "folds": folds})
    flat = [row for visit in visits for row in visit["folds"]]
    report = {
        "schema": "BKL046_DECAM_HELD_CCD_BRIGHTNESS_RESULT_V1", "protocolSha256": PLAN,
        "visits": visits, "foldStatus": dict(Counter(row["status"] for row in flat)),
        "passed": {half: sum(row.get("halves", {}).get(half, {}).get("passes", False) for row in flat)
                   for half in ("brighter", "fainter")},
        "starVisitsEvaluated": sum(row["stars"] for row in flat if row["status"] == "DESCRIPTIVE"),
        "nativeStarted": False, "scientificClosures": 0,
    }
    with Path(destination).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, indent=2, sort_keys=True, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

