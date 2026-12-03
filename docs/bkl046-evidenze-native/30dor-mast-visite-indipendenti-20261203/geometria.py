from hashlib import sha256
import json
from math import cos, radians
from pathlib import Path
import sys


def inside(x, y, vertices):
    crossing = False
    for (x1, y1), (x2, y2) in zip(vertices, vertices[1:] + vertices[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y-y1)*(x2-x1)/(y2-y1):
            crossing = not crossing
    return crossing


def main():
    directory, reference = map(Path, sys.argv[1:])
    mast_raw = (directory / "programmi-response.json").read_bytes()
    muse_raw = reference.read_bytes()
    product = json.loads(mast_raw)
    if product["status"] != "COMPLETE" or product["paging"]["rowsFiltered"] != len(product["data"]):
        raise ValueError("Incomplete MAST candidate query")
    apertures = json.loads(muse_raw)["rows"]
    grid = [(x/4, y/4, x*x+y*y) for x in range(-32,33) for y in range(-32,33)]
    results = []
    for row in product["data"]:
        if row["proposal_id"] not in {"6122","8163"} or row["filters"] != "F656N" or row["instrument_name"] != "WFPC2/PC":
            raise ValueError("Unexpected MAST candidate")
        label,*vertices = row["s_region"].split()
        if label != "POLYGON" or len(vertices) < 6 or len(vertices)%2:
            raise ValueError("Unsupported MAST footprint")
        points = list(zip(*[iter(map(float,vertices))]*2, strict=True))
        patches = []
        for patch in apertures:
            ra, dec = patch["ra"],patch["dec"]
            local = [((a-ra)*3600*cos(radians(dec)),(d-dec)*3600) for a,d in points]
            support = [(r,inside(x,y,local)) for x,y,r in grid]
            def group(test):
                seen = [covered for radius,covered in support if test(radius)]
                return sum(seen)/len(seen)
            n3 = group(lambda r: r <= 12**2)
            n5 = group(lambda r: r <= 20**2)
            ann = group(lambda r: 24**2 <= r <= 32**2)
            patches.append(dict(musePixel=patch["musePixel"],radius3=n3,radius5=n5,annulus6to8=ann,
                                geometryPass3=n3>=.5 and ann>=.5,geometryPass5=n5>=.5 and ann>=.5))
        results.append(dict(program=row["proposal_id"],observation=row["obs_id"],mjd=row["t_min"],
                            exposureSeconds=row["t_exptime"],combinedProduct=row["obs_id"].startswith("hst_"),
                            patches=patches))
    response = dict(schema="BKL046_30DOR_WFPC2_ARCHIVE_FOOTPRINT_V1",
                    mastSha256=sha256(mast_raw).hexdigest(),museSha256=sha256(muse_raw).hexdigest(),
                    additionalQualityMasksApplied=False,coverageOnly=True,nativeExecutions=0,reports=results)
    (directory/"geometria.json").write_text(json.dumps(response,indent=2)+"\n",encoding="utf-8")
    for result in results:
        print(result["program"],result["observation"],result["combinedProduct"],
              [patch["musePixel"] for patch in result["patches"] if patch["geometryPass3"] or patch["geometryPass5"]])


if __name__ == "__main__":
    main()
