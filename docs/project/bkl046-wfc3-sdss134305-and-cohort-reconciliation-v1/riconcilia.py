import json,sys
from pathlib import Path
from hashlib import sha256

PINS=[
 ("12751/M15/ibv402","M15-anello","bc2221a816c621471bb1d3ab8df2731a0a45c38376c4df9db2693d1d6a93ad89","imageLocalMaxima"),
 ("13392/SN-2002HH-FIELD/ic8sa1","SN2002HH-Gaia","6b2001ec21eed536d01880d7175feedb66c20d554088aee41d9b026263494a59","GaiaDR3"),
 ("13392/SN-2004ET-FIELD/ic8s01","SN2004ET-Gaia","4457559a62791db91b40927fc9e2604c77b0660b7c55c0f033e9f5b449406411","GaiaDR3"),
 ("14253/SN-2009IB/icxd01","SN2009IB-Gaia","3fe1f1b153c78e6735dc3ff435221fb9349d72360ace03eb6eac4d6aefe21a3d","GaiaDR3"),
 ("15355/SDSSJ134305.302+270623.97/ido202","SDSS134305-Gaia","b94623fb12fbdc990f51d970f9128318662f6a50ae080191e537430fade2ec9c","GaiaDR3"),
]
HEADERS="722e7f4765033bb5a9c1fa437f405cdcda9c2f8e4af38123736c89a924ff66df"
LEDGER="6b9ac27117651bcd213eade59149143eb08802c995a9b2a263f5189da2a35aa3"

def read(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Unexpected fingerprint: {path}")
    return json.loads(raw)

def main():
    volume,out=map(Path,sys.argv[1:])
    vetted=read(volume/"BKL046-WFC3-terne-associazioni-v1"/"intestazioni.json",HEADERS)
    ledger=read(volume/"BKL046-requisiti-residui-v68"/"rendiconto-VM-v68.json",LEDGER)
    if set(vetted["qualifiedHeaderGroups"])!={r[0] for r in PINS}:
        raise ValueError("Candidate list changed")
    rows=[]
    for visit,label,pin,method in PINS:
        report=read(volume/f"BKL046-WFC3-{label}-v1"/"riscontro.json",pin)
        if len(report["byExposure"])!=9 or report["strictSources"]!=0 or report["scientificClosures"]!=0:
            raise ValueError(f"Unexpected qualification: {visit}")
        count=report["catalogInCommonFootprint"] if method=="GaiaDR3" else report["seedsInCommonFootprint"]
        if report["eligibility"]!={"passes_0_of_9":count}:
            raise ValueError(f"Eligibility counts differ: {visit}")
        rows.append(dict(visit=visit,seedMethod=method,candidatesInCommonFootprint=count,strictQualified=0,
                         reportSha256=pin,sampledGridPoints=report["footprintGridCount"],
                         commonGridPoints=report["commonFootprintGridCount"]))
    axis=ledger["axes"]["FILTER_COLOR/2"]
    if axis["state"]!="OPEN":
        raise ValueError("Residual ledger changed")
    result=dict(schema="BKL046_WFC3_ANNULUS_CANDIDATE_SET_RECONCILIATION_V1",inputs=dict(headers=HEADERS,residualLedger=LEDGER),
                groups=rows,initialHeaderGroups=len(rows),strictSamples=0,scientificClosures=0,nativeExecutions=0,
                ledgerEvidence=dict(axis="FILTER_COLOR/2",state=axis["state"],title=axis["title"],
                                    interpretation="Annulus photometry confounder check only. Filter/QE validation remains open."))
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    if out.exists():
        if out.read_bytes()!=raw:
            raise ValueError("Replayed reconciliation differs")
    else:
        with out.open("xb") as f:
            f.write(raw)
    print(sha256(raw).hexdigest(),len(rows),flush=True)
if __name__=="__main__":
    main()
