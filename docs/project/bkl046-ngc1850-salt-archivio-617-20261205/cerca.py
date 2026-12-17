import hashlib
import json
import math
from pathlib import Path
import sys
import urllib.request


URL = "https://ssda.saao.ac.za/api"
SOURCE = (77.168554053, -68.765457977)
PUBLIC_BEFORE = 1796428800000  # 2026-12-05 00:00 UTC
NAMES = ("NGC 1850", "NGC1850", "NGC-1850", "NGC_1850")
COLS = ["artifact.name","target.name","position.ra","position.dec","instrument.name",
        "instrument_mode.instrument_mode","energy.min_wavelength","energy.max_wavelength",
        "observation.data_release","observation_time.night","proposal.proposal_code",
        "rss_grating.grating","hrs_mode.hrs_mode","observation_group.name",
        "observation_time.exposure_time"]
QUERY = """query DATA_FILES_QUERY($columns: [String!]!, $where: String!, $startIndex: Int, $limit: Int) {
 dataFiles(columns: $columns, where: $where, startIndex: $startIndex, limit: $limit) {
  dataFiles { id metadata { name value } }
  pageInfo { itemsPerPage itemsTotal startIndex }
 }
}"""


def request(where, offset):
    payload=dict(query=QUERY,variables=dict(columns=COLS,where=json.dumps(where,separators=(",",":")),
                                            startIndex=offset,limit=120))
    req=urllib.request.Request(URL,data=json.dumps(payload).encode(),
                              headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        raw=response.read(12*1024*1024)
    parsed=json.loads(raw)
    if parsed.get("errors"):
        raise ValueError(parsed["errors"])
    return raw,parsed["data"]["dataFiles"]


def cone(radius):
    ra,dec=SOURCE
    return {"AND":[{"WITHIN_RADIUS":dict(declination=dec,declinationColumn="position.dec",
                      radius=radius,rightAscension=ra,rightAscensionColumn="position.ra")}]}


def metadata(row):
    items=row["metadata"]
    data={pair["name"]:pair["value"] for pair in items}
    if len(data)!=len(items) or data["artifact.artifact_id"]!=row["id"]:
        raise ValueError("Malformed metadata")
    return data


def distance(ra,dec):
    ra0,dec0=map(math.radians,SOURCE)
    ra,dec=map(math.radians,(ra,dec))
    term=math.sin((dec-dec0)/2)**2+math.cos(dec0)*math.cos(dec)*math.sin((ra-ra0)/2)**2
    return math.degrees(2*math.asin(math.sqrt(term)))*60


def scan(directory, name, where):
    offset=0
    known=set()
    pages, public = [],[]
    withheld=0
    total=None
    while total is None or offset<total:
        raw,result=request(where,offset)
        page=result["pageInfo"]
        rows=result["dataFiles"]
        if total is None:
            total=page["itemsTotal"]
        assert page["startIndex"]==offset and page["itemsTotal"]==total
        assert offset+len(rows)<=total and (rows or not total)
        pin=hashlib.sha256(raw).hexdigest()
        with (directory/f"{name}-{offset:04}.json").open("xb") as file:
            file.write(raw)
        pages.append(dict(offset=offset,records=len(rows),sha256=pin))
        for row in rows:
            assert row["id"] not in known, "Repeated archive ID"
            known.add(row["id"])
            item=metadata(row)
            released=item["observation.data_release"]
            if released is None or int(released)>PUBLIC_BEFORE:
                withheld+=1
                continue
            ra,dec=item["position.ra"],item["position.dec"]
            separation=None if ra is None or dec is None else round(distance(float(ra),float(dec)),6)
            public.append(dict(id=row["id"], target=item["target.name"],file=item["artifact.name"],
                instrument=item["instrument.name"],mode=item["instrument_mode.instrument_mode"],
                distanceArcmin=separation,proposal=item["proposal.proposal_code"],
                grating=item["rss_grating.grating"],hrsMode=item["hrs_mode.hrs_mode"],
                wavelengthMeters=[item["energy.min_wavelength"],item["energy.max_wavelength"]]))
        offset+=len(rows)
    assert len(known)==total
    public.sort(key=lambda r:(r["distanceArcmin"] is None,r["distanceArcmin"],r["id"]))
    return dict(where=where,rows=total,pages=pages,notReleasedOrUndated=withheld,public=public)


def main():
    directory=Path(sys.argv[1])
    directory.mkdir()
    tests={
        "cone-05arcmin":cone(5/60),
        "cone-15arcmin":cone(.25),
        "name":{"AND":[{"OR":[{"CONTAINS":{"column":"target.name","value":n}} for n in NAMES]}]},
    }
    scans={name:scan(directory,name,where) for name,where in tests.items()}
    for key, arcmin in (("cone-05arcmin",5),("cone-15arcmin",15)):
        assert all(r["distanceArcmin"] is not None and r["distanceArcmin"]<=arcmin+.000001
                   for r in scans[key]["public"])
    report=dict(schema="BKL046_NGC1850_SALT_PUBLIC_SEARCH_V1",positionICRSDeg=SOURCE,
                gaiaSourceId="4661271076597871488",archive=URL,publicCutoffUnixMs=PUBLIC_BEFORE,
                requestedColumns=COLS,queries=scans,publicSpectraExamined=False,
                independentSpectrumQualified=False)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
        f.write("\n")


if __name__=="__main__":
    main()
