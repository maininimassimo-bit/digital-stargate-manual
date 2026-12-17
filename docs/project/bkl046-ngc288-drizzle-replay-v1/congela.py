from hashlib import sha256
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(__file__).resolve().parent
pins = json.loads((base/"pins.json").read_bytes())
versions = dict(drizzlepac="3.11.0", tweakwcs="0.8.12", numpy="2.4.2",
                astropy="7.2.0", stwcs="1.7.7", photutils="2.3.0")
visits = ("j9l9ab010", "j9l9ad010")
phases = ("Static Mask","Subtract Sky","Separate Drizzle","Create Median","Blot","Driz_CR","Final Drizzle")
params = re.compile(r"^\[INFO\s*]\s*\t([a-z0-9_]+)\s*:\s*(.*?)\s*$")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def settings(rows):
    pairs = [(m[1],m[2]) for line in rows if (m:=params.fullmatch(line))]
    result = dict(pairs)
    require(len(pairs)==len(result),"duplicate logged parameter")
    return result


def extract(path, name):
    rows = path.read_text(encoding="utf-8").splitlines()
    prefix = f"Processing {name}_pipeline_flc_asn.fits with astrodrizzle Version 3.11.0"
    start = max(i for i,line in enumerate(rows) if prefix in line)
    rows = rows[start:]
    begin = [next(i for i,line in enumerate(rows) if f"Processing Step '{p}' started" in line) for p in phases]
    require(begin==sorted(begin), name)
    end = next(i for i,line in enumerate(rows) if "Processing Step 'Final Drizzle' finished" in line)
    require(all(any(f"{k} Version -> {v}" in s for s in rows[:begin[0]]) for k,v in versions.items()), name)
    require(any("Python Version 3.12.13 " in s for s in rows[:begin[0]]), name)
    result = {p:settings(rows[i:j]) for p,i,j in zip(phases,begin,begin[1:]+[end])}
    generic = settings(rows[:begin[0]])
    require(any("AstroDrizzle parameters read from row 3." in s for s in rows[:begin[0]]),name)
    require(generic["resetbits"]==generic["crbit"]=="4096" and
            generic["mdriztab"]=="True" and generic["updatewcs"]=="False", name)
    members = sorted({m[1] for s in rows[begin[-1]:end] if (m:=re.search(r"Drizzle input: (\w+_flc\.fits)\[sci,[12]\]",s))})
    require(len(members)==5, (name,members))
    require(result["Driz_CR"]["driz_cr"]=="True" and result["Driz_CR"]["inmemory"]=="False", name)
    return dict(inputFiles=members, loggedHeader=generic, loggedStages=result)


def ref_table():
    filename = next(name for name in pins if name.endswith("_mdz.fits"))
    with fits.open(base/filename) as hdus:
        hdus.verify("exception")
        require(hdus[0].header["DETECTOR"]=="WFC",filename)
        candidates = [(i,row) for i,row in enumerate(hdus[1].data,1) if row["filter"] in ("F606W","ANY")]
        f606w = [(i,row) for i,row in candidates if row["filter"]=="F606W"]
        rows = f606w or candidates
        row_index,row = [(i,row) for i,row in rows if row["numimages"]<=5][-1]
        require(row_index==3 and row["filter"]=="ANY" and row["numimages"]==4,filename)
        keys=("driz_sep_bits","final_bits","combine_type","combine_nhigh","combine_nlow","blot_interp",
              "driz_cr_snr","driz_cr_scale","crbitval")
        return dict(file=filename,row=row_index,minImages=int(row["numimages"]),filter=row["filter"],
                    selected={key:str(row[key]) for key in keys})


def main():
    for file,digest in pins.items():
        require(sha256((base/file).read_bytes()).hexdigest()==digest, file)
    data = {name:extract(base/f"{name}_log.txt",name) for name in visits}
    left,right = (data[name]["loggedStages"] for name in visits)
    stage_diffs = [
        (phase,key,left[phase].get(key),right[phase].get(key))
        for phase in phases
        for key in sorted(left[phase].keys() | right[phase].keys())
        if left[phase].get(key)!=right[phase].get(key)
    ]
    require(all(key=="logfile" for _,key,_,_ in stage_diffs), stage_diffs)
    ref=ref_table()
    for d in data.values():
        validate = (("Separate Drizzle","bits","driz_sep_bits"),("Final Drizzle","bits","final_bits"),
                    ("Create Median","combine_type","combine_type"),("Create Median","combine_nhigh","combine_nhigh"),
                    ("Create Median","combine_nlow","combine_nlow"),("Blot","blot_interp","blot_interp"),
                    ("Driz_CR","driz_cr_snr","driz_cr_snr"),("Driz_CR","driz_cr_scale","driz_cr_scale"))
        for phase,key,col in validate:
            require(d["loggedStages"][phase][key]==ref["selected"][col],(phase,key,col))
    print(json.dumps(dict(loggedPython="3.12.13",loggedVersions=versions,mdriztab=ref,
                          associations=data, historicalMaskBytesAvailable=False,replayExecuted=False),
                     sort_keys=True,indent=2))

if __name__=="__main__":
    main()
