from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


TILES = ("LMC_c01_T11", "LMC_c01_T12", "LMC_c01_T16")
KINDS = ("N662.t030", "r.t008", "r.t060", "N673.t060", "N673.t800", "ha_sub_r")
KRED = "c3165e39948c77dfaaf4bdd00d273bd1286d3265"
SOURCE_FILES = ("SetupTile.py", "SwarpSetup.py", "Swarp.py")


def frozen(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different source {path.name}")
    return value


def fetch_or_read(directory, key, url, fetch):
    path = directory / key
    if fetch:
        with urlopen(url, timeout=22) as reply:
            raw = reply.read(1024 * 1024 + 1)
        if not raw or len(raw) > 1024 * 1024:
            raise ValueError(f"Unexpected size {key}")
        with path.open("xb") as stream:
            stream.write(raw)
    return path.read_bytes()


def main():
    directory, runtime, archive = map(Path, sys.argv[1:4])
    fetch = sys.argv[4:] == ["--fetch"]
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    raw = archive / "BKL046-N11-DeMCELS-trasferimento-20261203"
    ids = {f"{tile}.{kind}.dr01.fits" for tile in TILES for kind in KINDS}
    archive_pins = {
        "N11B":"f2c4688db189891e7f4009018d9a2fa7806054ebe97ec99e454a491b86dd8507",
        "N11E":"3af9890f20e544d1f55be11874a0744b5e34910a477e16486b5fb56ed1057b13",
    }
    catalog = {}
    for field,digest in archive_pins.items():
        doc = ET.fromstring(frozen(raw / (field+"-listing.xml"),digest))
        columns = [column.attrib["name"] for column in doc.findall(".//{*}FIELD")]
        for line in doc.findall(".//{*}TR"):
            record = dict(zip(columns,[entry.text or "" for entry in line.findall("{*}TD")],strict=True))
            names = parse_qs(urlsplit(record["access_url"]).query).get("siaRef",[])
            if len(names)!=1 or names[0] not in ids:
                continue
            useful = {key:record[key] for key in ("calib_level","exptime","date_obs","mjd_obs","proctype","prodtype",
                                                  "project_code","seeing","fwhm","magzero","obs_bandpass")}
            if names[0] in catalog and catalog[names[0]]!=useful:
                raise ValueError("Archive metadata disagree between SIA responses")
            catalog[names[0]]=useful
    if set(catalog)!=ids:
        raise ValueError("Unexpected N11 archive inventory")

    code={}
    source_pins={}
    for name in SOURCE_FILES:
        code_url = f"https://raw.githubusercontent.com/kslong/kred/{KRED}/py_progs/{name}"
        content = fetch_or_read(directory,"kred-"+name,code_url,fetch)
        code[name] = content.decode("utf8")
        source_pins[name] = dict(url=code_url,sha256=sha256(content).hexdigest())
    if not all(token in code["Swarp.py"] for token in ("lines=f.readlines()", "shdr['N_EXP']=len(lines)")):
        raise ValueError("N_EXP provenance semantics changed")
    if "Summary/%s_%s.txt" not in code["SetupTile.py"] or "Summary/%s_%s.txt" not in code["SwarpSetup.py"]:
        raise ValueError("Tile summary semantics changed")
    if "swarp @%s" not in code["SwarpSetup.py"]:
        raise ValueError("SWarp input list not found")

    narrow = archive / "BKL046-N11-DeMCELS-formula-continuo-20261203"
    inputs = json.loads(frozen(raw / "acquisizione.json","3961adb4f36fed41bcee6328b2e2eaafa1c44d5ba02f460bad2393cef19c0531"))
    sii = json.loads(frozen(narrow / "sii-acquisizione.json","dad3ede5a795e791a72a43d9a79f65f9c61410d834f332249353a38a5502263c"))
    entries = [(raw / item["filename"],item,item["kind"]) for item in inputs]
    entries += [(narrow / item["file"],item,item["exposure"]) for item in sii]
    records=[]
    headers={}
    for path,item,kind in entries:
        frozen(path,item["sha256"])
        name = f"{item['tile']}.{kind}.dr01.fits"
        row = catalog[name]
        with fits.open(path,memmap=True) as hdus:
            header = hdus[0].header
            vals={key:header.get(key) for key in ("DATE","DATE-OBS","PDATE","DTCALDAT","EXPTIME","N_EXP",
                                                  "PROCTYPE","COMBINET","RESAMPT1","COMMIT","FILTER","PIPELINE")}
            parent_cards=sorted({key for key in header.keys()
                                 if re.fullmatch(r"(?:PROV.*|EXPNUM|FRAMEID|IMCMB.*|INFILE.*|INPUT.*)",key)})
            comments = " ".join(str(card.value) for card in header.cards if card.keyword in ("COMMENT","HISTORY"))
            parent_mentions=sorted(set(re.findall(r"c4d_[0-9]{6}_[0-9]{6}[_\w.\-]*", comments,re.I)))
            if row["date_obs"] != vals["DATE-OBS"] or float(row["exptime"]) != float(vals["EXPTIME"]):
                raise ValueError(f"Archive metadata disagree for {name}")
            records.append(dict(field=item["field"],asset=name,sha256=item["sha256"],hdus=len(hdus),
                                fits=vals,sia=row,parentKeywords=parent_cards,parentMentions=parent_mentions))
            headers.setdefault(name,[]).append(vals)
    for name,group in headers.items():
        if any(value!=group[0] for value in group[1:]):
            raise ValueError(f"Repeated cutout metadata differ for {name}")
    if len(records)!=36 or len(headers)!=18:
        raise ValueError("Coverage incomplete")

    pairings=[]
    for field,tile in (("N11B","LMC_c01_T12"),("N11E","LMC_c01_T16")):
        for kind in KINDS:
            a = headers[f"LMC_c01_T11.{kind}.dr01.fits"][0]
            b = headers[f"{tile}.{kind}.dr01.fits"][0]
            pairings.append(dict(field=field,sideTile=tile,kind=kind,inputsInHeader=[a["N_EXP"],b["N_EXP"]],
                                 dateObsEqualsFileDate=[a["DATE-OBS"]==a["DATE"],b["DATE-OBS"]==b["DATE"]],
                                 samePipelineCommit=a["COMMIT"]==b["COMMIT"]))
    report=dict(schema="BKL046_N11_DEMCELS_STACK_PROVENANCE_V1",
                archiveResponseSha256=archive_pins,kredCommit=KRED,sourceRefs=source_pins,
                records=records,comparisons=pairings,
                overlapQualified=False,independentExposuresAttested=False,physicalUncertaintyQualified=False)
    with (directory/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    print("fits",len(records),"archiveRows",len(catalog),"parents",sum(bool(r["parentKeywords"] or r["parentMentions"]) for r in records))
    for row in pairings:
        print(row)


if __name__=="__main__":
    main()

