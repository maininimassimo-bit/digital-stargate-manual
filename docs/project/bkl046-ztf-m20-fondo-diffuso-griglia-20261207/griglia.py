"""Replay the M20 diffuse recovery at finer cell spacing on the original FITS."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


PINS = {
    "morfologie.py":"7e6d286cf6124da4d8bb00443478c1619005104b65c740820215f371902fb687",
    "riscontro.json":"496c1d1bc8cb21485c9841575c169a9141c279b0b1bbb0c3c68b71651091f21a",
}
Q = (64,32,16)


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,pin):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==pin,"SOURCE_PIN:"+path.name)
    return raw


def summarize(field):
    results={}
    for mode in ("ellipse30","ellipse120","circle"):
        indexed={}
        for row in field["profiles"][mode]["rows"]:
            key=row["positionWidth"],row["amplitude"],row["night"]
            require(key not in indexed,"DUPLICATE_PROFILE_ROW")
            if row["state"]=="MEASURED":
                indexed[key]=row
        results[mode]=indexed
    pairs=set.intersection(*(set(group) for group in results.values()))
    counts={}
    for minimum in (0,.5,.8):
        kept=[key for key in sorted(pairs) if all(rows[key]["templateCoverage"]>=minimum
                                                  for rows in results.values())]
        counts[str(minimum)] = dict(cases=len(kept),nights=len({key[2] for key in kept}),
            rules={rule:sum(all(rows[key]["rules"][rule]["jointAndOffset"] for rows in results.values())
                           for key in kept) for rule in ("unmasked","twoOfThree","threeOfThree")})
    return dict(measured={mode:len(rows) for mode,rows in results.items()},common=len(pairs),coverage=counts)


def main(root,work):
    original=root/"BKL046-ZTF-Filamenti-Trasferimento-Morfologie-20261207"
    source=pinned(original/"morfologie.py",PINS["morfologie.py"]).decode("utf-8-sig")
    previous=json.loads(pinned(original/"riscontro.json",PINS["riscontro.json"]))
    operator={"__name__":"morphology_replay"}
    exec(compile(source,str(original/"morfologie.py"),"exec"),operator)
    paths=[
        "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
        "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
        "BKL046-ACS-WFC-runtime-7.2.0",
        "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
        "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
        "BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207",
        "BKL046-ZTF-Filamenti-Accordo-Tre-Notti-20261207",
    ]
    source_dir, prior_dir, runtime, injection, mask, cygnus, donor, consensus=(root/p for p in paths)
    with tempfile.TemporaryDirectory(dir=work,prefix="m20-replay-") as directory:
        env=operator["helpers"](source_dir,prior_dir,runtime,injection,mask,cygnus,donor,Path(directory))
        consensus_code=consensus/"accordo.py"
        pinned(consensus_code,operator["CONSENSUS_CODE"])
        unanimity=runpy.run_path(str(consensus_code))["new_rule"](env["np"],mask/"maschera.py")
        prior=json.loads(pinned(consensus/"riscontro.json",operator["CONSENSUS_REPORT"]))
        tools=env["tools"]
        visits=env["load_field"](source_dir,"M20",tools["acquisition"])
        baseline=env["env"]["baseline"]["fields"]["M20"]
        reference={(r["profile"],r["amplitude"],r["night"]):r for r in prior["fields"]["M20"]["rows"]}
        control=operator["evaluate"]("M20",visits,baseline,env,unanimity,reference)
        require(control==previous["fields"]["M20"],"M20_REPLAY_CHANGED")
        # Only the historical equality assertion is relaxed for the new grid.
        site='if profile == "ellipse30" and state == "MEASURED":'
        require(source.count(site)==1,"MORPHOLOGY_REPLAY_SITE")
        variant={"__name__":"fine_grid"}
        exec(compile(source.replace(site,'if reference_rows and profile == "ellipse30" and state == "MEASURED":'),
                     str(original/"morfologie.py"),"exec"),variant)
        out={}
        for size in Q:
            tools["protocol"]["cellPx"]=size
            _,_,common,per_night,closure=tools["maps"](visits)
            target={**baseline,"commonCells":len(common)}
            field=control if size==64 else variant["evaluate"]("M20",visits,target,env,unanimity,{})
            out[str(size)]=dict(commonCells=len(common),validByNight=[len(night) for night in per_night],
                                 wcsCrossTermMax=max(closure),summary=summarize(field),measurements=field)
    return dict(schema="BKL046_ZTF_M20_DIFFUSE_CELL_SIZE_V1",baseline64Exact=True,
                dataQualityMinimum=.8,fixedNightRoster=baseline["nightIds"],fixedTemplateCentres=True,
                cells=out,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    result=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    for size, data in result["cells"].items():
        print(size,data["commonCells"],json.dumps(data["summary"],sort_keys=True))
