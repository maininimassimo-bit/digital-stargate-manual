"""Verify actual detector support and compact profiles for two archive-planned MUSE pairs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="cb46a1c7f422683429e00c0cb2de26a7ec08fa1063335f18fe0054eb9ecd7ce8"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,earlier,geometry_path,inputs,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    coverage=json.loads(read(geometry_path,policy["geometryReportSha256"]))
    assert not coverage["scienceImagesRead"] and coverage["productCount"]==9
    inherited=json.loads(read(earlier/"protocollo-misura.json",policy["independentTestProtocolSha256"]))
    geometry=[]
    for i,margin in ((0,2.7),(2,3.8)):
        (sid,left,_),(same,right,_)=policy["inputs"][i:i+2]
        assert sid==same
        (pair,)=[p for p in coverage["pairs"] if (p["left"],p["right"])==(left,right)]
        (selected,)=[row for row in pair["geometry"] if row["sourceId"]==sid]
        assert min(selected["left"]["edgeArcsec"],selected["right"]["edgeArcsec"])>=margin
        assert selected["priorSource"] == (i==2)
        geometry.append(selected)
    inherited["independentPairs"]=policy["inputs"]
    code=read(earlier/"misura.py",policy["independentTestCodeSha256"]).decode()
    for old,new in [
        ('policy=json.loads(read(Path(__file__).with_name("protocollo-misura.json"),PIN))','policy=frozen_input'),
        ('    prev=json.loads(read(reference,policy["heldSourceReportSha256"]))\n'
         '    accepted={row["sourceId"]:row["priorPooled"] for row in prev["rows"] if row["agreesWithPrior"]}\n',''),
        ('        assert sid in accepted and product!=prev["product"]\n',''),
        ('            rows=profiles(anchor)','            rows=profiles(anchor)\n'
         '            x,y=map(float,projection.world_to_pixel(anchor))\n'
         '            edge=scale*min(x,y,data.shape[2]-1-x,data.shape[1]-1-y)'),
        ('            earlier=accepted[sid]["gaussianFwhmArcsec"]\n'
         '            consistent=stable and abs(rows["held"]["gaussianFwhmArcsec"]-earlier)<=config["sidebandWidthAgreementArcsec"]\n',''),
        ('earlierFwhmArcsec=earlier,planeCounts=sizes,profiles=rows,controls=controls,\n'
         '                                newStableCore=stable,consistentStarCore=consistent))',
         'detectorEdgeArcsec=edge,planeCounts=sizes,profiles=rows,controls=controls,\n'
         '                                newStableCore=stable))'),
        ('referenceProduct=prev["product"],relativePsfVerified=False','relativePsfVerified=False'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    scope=dict(__file__=str(earlier/"misura.py"),__name__="muse_pair",frozen_input=inherited)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".raw.json")
    scope["main"](runtime,parent,None,inputs,draft)
    rows=json.loads(draft.read_bytes())["comparisons"]
    assert len(rows)==len(policy["inputs"])==4
    pairs=[]
    for source_coverage,(a,b) in zip(geometry,(rows[:2],rows[2:]),strict=True):
        assert a["sourceId"]==b["sourceId"]==source_coverage["sourceId"] and a["mjd"]!=b["mjd"]
        comparable=all(item["newStableCore"] and not any(c.get("passes",False) for c in item["controls"]) for item in (a,b))
        delta=(abs(a["profiles"]["held"]["gaussianFwhmArcsec"]-b["profiles"]["held"]["gaussianFwhmArcsec"]) if comparable else None)
        pairs.append(dict(sourceId=a["sourceId"],archiveFootprint=source_coverage,exposures=[a,b],
                          comparable=comparable,heldBandAbsoluteFwhmDifferenceArcsec=delta,
                          consistent=bool(comparable and delta<=policy["crossVisitFwhmToleranceArcsec"])))
    result=dict(schema="BKL046_M8_MUSE_GAIA_ARCHIVE_PAIR_TEST_V1",protocolSha256=PIN,pairs=pairs,
                relativePsfVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    runtime,parent,earlier,geometry,a,b,c,d,output=map(Path,sys.argv[1:])
    main(runtime,parent,earlier,geometry,(a,b,c,d),output)