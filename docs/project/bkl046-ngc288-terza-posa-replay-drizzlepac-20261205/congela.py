"""Freeze the five-member NGC 288 association against the final MAST replay settings."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

FILES = {
    "j9l929dwq": "81127d413d2d7a31a71eb85fe3857734f8b28a73cebd188304707b1b31c4bfa0",
    "j9l929dyq": "7c443b27d5529a8d3540ffbeed107a37e44a497f047933568e6b0bf8bd4cdb6b",
    "j9l929e0q": "8a0f7dd4fb6b2d6aecf5ec18e3ac8acde053bddd0b109247b6cb34fbbd6e41c8",
    "j9l929e2q": "72a3bd31838d144666a10e8cf5f2c23574c4e2cbb8b00815def14c395c48799a",
    "j9l929e4q": "a6d94071a462a9e61624820532b1e64ed1c3a3718ee8b33fe6a1dcc23578cef2",
}
CAL_REF = "37g1550cj_mdz.fits"
ASSOCIATION = "j9l929010"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(p, expected):
    with p.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==expected,f"Unexpected contents: {p.name}")
    return p


def write(folder, name, obj):
    with (folder/name).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(obj,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


def main():
    directory, provenance, historic, screening, output = map(Path,sys.argv[1:])
    old_parser = check(historic/"congela.py","9e1f75fd5c983d27b75e516355df59f52b4a8c49d86d82b476d8991b76abc3e1")
    helper = runpy.run_path(str(old_parser))
    ref_pin="f77cd17cc3101edb30755611df6604a99eee4dc55fed61112815e7c91606072b"
    reference = check(historic/CAL_REF,ref_pin)
    stage = helper["extract"](check(provenance/f"{ASSOCIATION}_log.txt",
                   "9280e200b41e54063d60637ba6b081f0c7b9af855a20c314f42cd1b199a9a2a6"),ASSOCIATION)
    asn = check(provenance/f"{ASSOCIATION}_asn.fits","e736fa517fd374668c26cdbfe8239b9d16a95f4785e433f2c1441dc5ba8720ba")
    fits = helper["fits"]
    with fits.open(asn,memmap=True) as hdus:
        members = [r["MEMNAME"].strip().lower() for r in hdus["ASN"].data
                   if r["MEMTYPE"].strip()=="EXP-DTH" and r["MEMPRSNT"]]
    need(set(members)==set(FILES),"Unexpected association members")
    rows = []
    for name in stage["inputFiles"]:
        root = name.removesuffix("_flc.fits")
        file = check(directory/"flc"/name,FILES[root])
        with fits.open(file,memmap=True) as dat:
            primary = dat[0].header
            need(primary["ROOTNAME"].lower()==root and primary["MDRIZTAB"]==f"jref${CAL_REF}"
                 and primary["PCTECORR"]=="COMPLETE" and "F606W" in (primary["FILTER1"],primary["FILTER2"]),
                 "MDRIZTAB, correction status or filter differs")
            layout = [x.shape for x in dat if x.name=="DQ"]
            need(layout==[(2048,4096)]*2,"Detector geometry differs")
            rows.append({"root":root,"name":name,"sha256":FILES[root],"bytes":file.stat().st_size,
                         "exposureSeconds":primary["EXPTIME"]})
    ref = helper["ref_table"]()
    checks = (("Separate Drizzle","bits","driz_sep_bits"),("Final Drizzle","bits","final_bits"),
              ("Create Median","combine_type","combine_type"),("Create Median","combine_nhigh","combine_nhigh"),
              ("Create Median","combine_nlow","combine_nlow"),("Blot","blot_interp","blot_interp"),
              ("Driz_CR","driz_cr_snr","driz_cr_snr"),("Driz_CR","driz_cr_scale","driz_cr_scale"))
    for phase,key,column in checks:
        need(stage["loggedStages"][phase][key]==ref["selected"][column],f"Mismatch {phase}/{key}")
    screened = json.loads(check(screening,"3ecc75fbbddfec154601dc33a44d39356db6862e7db569b99bf78eead329583c").read_bytes())
    positions = [{"gaiaDR3":row["sourceId"], "short":[{"root":"j9l929dwq","chip":chip["chip"],
                   "peakXY":row["peakXY"]}]} for chip in screened["chips"] for row in chip["targetsWithProjectionOnChip"]]
    need(len(positions)==9 and len({row["gaiaDR3"] for row in positions})==9,"Unexpected target screen scope")
    output.mkdir()
    with (output/CAL_REF).open("xb") as file:
        file.write(reference.read_bytes())
    write(output,"pins.json",{CAL_REF:ref_pin})
    write(output,"parametri.json",{"loggedPython":"3.12.13","loggedVersions":helper["versions"],
                "mdriztab":ref,"associations":{ASSOCIATION:stage}})
    write(output,"associazioni.json",rows)
    write(output,"posizioni.json",positions)
    write(output,"riscontro.json",{"schema":"BKL046_NGC288_THIRD_SHORT_DRIZZLE_REPLAY_INPUTS_V1",
         "exposures":rows,"targetPeaks":len(positions),"mdriztab":ref,"replayExecuted":False,
         "historicalIntermediateMaskAvailable":False,"scientificClosure":False})


if __name__=="__main__":
    main()
