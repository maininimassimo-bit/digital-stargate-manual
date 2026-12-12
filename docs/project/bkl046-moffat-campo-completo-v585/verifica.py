"""Verify every pixel of the frozen Moffat field with area and boundary quadrature."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

PLAN_SHA = "4bebac9665da49858537fd498e8c06ce3e79d13cb92fdbe3da5a5e660ee6dea1"
HISTORICAL_CODE = "5f3126388a40f9d2c8bc7cf0113ec513cbdcf7ad2dd14b14257cc2f3d4edfdec"


def pinned(path,pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def area(np,centers,transform,beta,total,rule):
    nodes,weights = rule
    dx,dy = np.meshgrid(nodes,nodes)
    sample = np.stack((dx,dy),axis=-1).reshape(-1,2)
    weights2 = np.outer(weights,weights).ravel()
    out = []
    norm = total*(beta-1)*np.linalg.det(transform)/np.pi
    for start in range(0,len(centers),32):
        points = (centers[start:start+32,None,:]+sample) @ transform.T
        r2 = np.sum(points**2,axis=-1)
        out.extend(((1+r2)**(-beta) @ weights2)*norm)
    return np.array(out)


def boundary(np,centers,half_size,transform,beta,total,rule):
    nodes,weights = rule
    offset = np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*half_size
    verts = (centers[:,None,:]+offset) @ transform.T
    next_verts = np.roll(verts,-1,axis=1)
    cross = verts[:,:,0]*next_verts[:,:,1]-verts[:,:,1]*next_verts[:,:,0]
    points = verts[:,:,None,:]+(next_verts-verts)[:,:,None,:]*(nodes[None,None,:,None]+0.5)
    r2 = np.sum(points**2,axis=-1)
    # Radial vector field F=(x,y)*factor has divergence equal to the normalized Moffat density.
    factor = np.full_like(r2,beta-1)
    np.divide(-np.expm1((1-beta)*np.log1p(r2)),r2,out=factor,where=r2>0)
    return total*np.sum(cross*(factor @ weights),axis=1)/(2*np.pi)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,required=True)
    parser.add_argument("--previous",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    prev = args.previous or root.parent/"BKL046-conoscenza-moffat-v584"
    plan = json.loads(pinned(root/"protocollo.json",PLAN_SHA))
    historical = json.loads(pinned(prev/"riscontro-v584.json",plan["historicalReplaySha256"]))
    replay = prev/"verifica.py"
    pinned(replay,HISTORICAL_CODE)
    original, failed, *_ = runpy.run_path(str(replay))["load"](prev,None)
    if (len(original["cases"])!=plan["caseCount"]
            or historical["preservedFailures"]!=failed["failures"]
            or len(failed["failures"])!=plan["retainHistoricalSimpsonFailures"]):
        raise ValueError("Frozen cohort or failures differ")
    sys.path.insert(0,str(args.site.resolve()))
    import numpy as np
    Path(np.__file__).resolve().relative_to(args.site.resolve())
    rules = {}
    for n in set(plan["areaOrders"]+plan["boundaryOrders"]):
        q,w = np.polynomial.legendre.leggauss(n)
        rules[n] = (q/2,w/2)

    sx,sy = original["geometry"]
    coords = np.array([[x,y] for y in range(sy) for x in range(sx)])
    if len(coords)!=plan["pixelsPerCase"]:
        raise ValueError("Field size differs")
    total = original["totalElectronsInfinitePlane"]
    results = []
    for case,prev_case in zip(original["cases"],failed["cases"],strict=True):
        if case!=prev_case["case"]:
            raise ValueError("Case identity drift")
        alpha,beta,axis = (case[k] for k in ("alpha","beta","axisRatio"))
        theta = np.deg2rad(case["angleDegrees"])
        c,s = np.cos(theta),np.sin(theta)
        transform = np.array([[c,s],[-s/axis,c/axis]])/alpha
        central = np.array([sx//2,sy//2])+case["phase"]
        centers = coords-central
        area_low,area_high = [area(np,centers,transform,beta,total,rules[n]) for n in plan["areaOrders"]]
        edge_low,edge_high = [boundary(np,centers,0.5,transform,beta,total,rules[n]) for n in plan["boundaryOrders"]]
        # The field boundary is evaluated separately from the sum of pixel boundary integrals.
        center = (np.array([(sx-1)/2,(sy-1)/2])-central).reshape(1,2)
        field, = boundary(np,center,np.array([sx,sy])/2,transform,beta,total,rules[128])
        if not (np.all(area_low>=0) and np.all(area_high>=0) and np.all(edge_low>=0)
                and np.all(edge_high>=0) and np.all(np.isfinite([area_low,area_high,edge_low,edge_high]))):
            raise ValueError("Invalid integrated pixels")
        report = {"caseId":case["id"],"maxArea64Vs128":float(np.max(np.abs(area_low-area_high))),
                  "maxBoundary64Vs128":float(np.max(np.abs(edge_low-edge_high))),
                  "maxAreaVsBoundary128":float(np.max(np.abs(area_high-edge_high))),
                  "historicalFieldSumDifference":abs(float(area_high.sum())-prev_case["finiteFieldFraction"]*total),
                  "boundaryVsSummedArea":abs(float(area_high.sum())-float(field)),
                  "boundaryVsSummedPixelBoundaries":abs(float(edge_high.sum())-float(field)),
                  "finiteFieldFraction":float(field)/total}
        archived, = [r for r in prev_case["comparisons"] if r["order"]==64]
        lo,hi = prev_case["radialEnclosure"]
        if (report["historicalFieldSumDifference"]>plan["historicalMetricReplayToleranceElectrons"]
                or abs(report["maxArea64Vs128"]-archived["maxPixelDifferenceElectrons"])>plan["historicalMetricReplayToleranceElectrons"]
                or not lo<=report["finiteFieldFraction"]<=hi):
            raise ValueError("Archived field behavior differs")
        report["withinFrozenTolerance"] = (
            max(report[k] for k in ("maxArea64Vs128","maxBoundary64Vs128","maxAreaVsBoundary128"))<=plan["pixelToleranceElectrons"]
            and max(report[k] for k in ("boundaryVsSummedArea","boundaryVsSummedPixelBoundaries"))<=plan["fieldSumToleranceElectrons"])
        results.append(report)

    output = {"schema":plan["schema"],"protocolSha256":PLAN_SHA,"caseCount":len(results),
              "pixelCount":len(results)*len(coords),"results":results,
              "passingCases":sum(r["withinFrozenTolerance"] for r in results),
              "historicalSimpsonFailuresPreserved":failed["failures"],"numpy":np.__version__,
              "absolutePixelErrorCertified":False,"nativeCalls":0,"scientificClosures":0}
    out = (json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    file = root/"riscontro.json"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(out)
    if file.read_bytes()!=out:
        raise ValueError("Nonreproducible result")
    print(json.dumps({"sha256":sha256(out).hexdigest(),"pixels":output["pixelCount"],"passes":output["passingCases"],
                      "maximumPixelDelta":max(r["maxAreaVsBoundary128"] for r in results),
                      "maximumFieldDelta":max(r["boundaryVsSummedArea"] for r in results)}))


if __name__ == "__main__":
    main()
