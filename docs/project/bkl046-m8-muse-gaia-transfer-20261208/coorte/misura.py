"""Run the unchanged Gaia core-profile estimator on the new frozen source cohort."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from seleziona import PIN,read


def main(runtime,cubes,gaia,reference,producer,parent,selection,selection_pin,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    prior=json.loads(read(reference,policy["previousAttemptSha256"]))
    parent_report=json.loads(read(parent/"riscontro.json",policy["parentResultSha256"]))
    ready=json.loads(read(selection,selection_pin))
    assert ready["schema"]=="BKL046_M8_MUSE_NEW_GAIA_COHORT_GEOMETRY_V1" and ready["protocolSha256"]==PIN
    assert not (ready["imageFluxReadForSelection"] or ready["reusedPreviousSourceIds"])
    previous={row["sourceId"] for field in parent_report["pointings"].values() for row in field["rows"]}
    assert previous=={row["sourceId"] for field in prior["byCube"].values() for row in field["rows"]}
    assert ready["pointings"].keys()==parent_report["pointings"].keys()
    bins={name:[row for row in field["rows"] if row["selected"]] for name,field in ready["pointings"].items()}
    assert not (previous&{row["sourceId"] for rows in bins.values() for row in rows})
    code=read(parent/"misura.py",policy["parentCodeSha256"]).decode()
    old='            for sample in prior["byCube"][name]["rows"]:'
    new='            for sample in cohort[name]:'
    assert code.count(old)==1
    code=code.replace(old,new)
    old='previousCrossInstrumentRejections=sample["reasons"],'
    assert code.count(old)==1
    code=code.replace(old,'freshGaiaCohort=True,')
    context=dict(__file__=str(parent/"misura.py"),__name__="m8_pinned_parent",cohort=bins)
    exec(compile(code,context["__file__"],"exec"),context)
    draft=output.with_suffix(".raw.json")
    context["main"](runtime,cubes,gaia,reference,producer,draft)
    report=json.loads(draft.read_bytes())
    for name in bins:
        result=report["pointings"][name]
        assert [row["sourceId"] for row in result["rows"]]==[sample["sourceId"] for sample in bins[name]]
        assert len(bins[name])==ready["pointings"][name]["selected"]==result["sourceAttempts"]
        assert result["mjd"]==ready["pointings"][name]["mjd"]
    report.update(schema="BKL046_M8_MUSE_NEW_GAIA_COHORT_PROFILE_V1",cohortProtocolSha256=PIN,
                  cohortGeometrySha256=selection_pin,oldIdsReused=False,imageFluxReadForSelection=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    runtime,cubes,gaia,reference,producer,parent,selection,pin,output=sys.argv[1:]
    main(*(Path(x) for x in (runtime,cubes,gaia,reference,producer,parent,selection)),pin,Path(output))