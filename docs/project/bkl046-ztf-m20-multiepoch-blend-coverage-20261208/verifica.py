"""Check which reserved ZTF visits support the frozen blend and donor samples."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return data


def support(np, coords, images, radius, allowed):
    reference, mask = images
    science, hdr, iw = reference
    bits, _, mw = mask
    position = np.array([iw.world_to_pixel_values(*sky) for sky in coords])
    mposition = np.array([mw.world_to_pixel_values(*sky) for sky in coords])
    if not (np.isfinite(position).all() and np.isfinite(mposition).all()):
        return "NONFINITE_WCS"
    center = np.rint(position).astype(int)
    mcenter = np.rint(mposition).astype(int)
    if np.max(abs((position-center)-(mposition-mcenter))) > .02:
        return "MASK_GRID_MISMATCH"
    for xy, mxy in zip(center,mcenter,strict=True):
        x,y = xy
        mx,my = mxy
        if not (radius <= x < science.shape[1]-radius and radius <= y < science.shape[0]-radius
                and radius <= mx < bits.shape[1]-radius and radius <= my < bits.shape[0]-radius):
            return "OUTSIDE"
        pixel_bits = bits[my-radius:my+radius+1,mx-radius:mx+radius+1].astype(np.uint32)
        if np.any(pixel_bits & (0xFFFFFFFF ^ allowed)):
            return "MASKED_PIXEL"
        pixels = science[y-radius:y+radius+1,x-radius:x+radius+1]
        if not np.isfinite(pixels).all() or pixels.max() >= .8*hdr["SATURATE"]:
            return "NONFINITE_OR_SATURATION"
    return "OK"


def main(replica, local, targets, donors, output):
    plan = json.loads(pinned(Path(__file__).with_name("protocollo.json"),"037a2305ebb04cbf92a86bb08054c4d0bad3a8e621a348090fc2e2a96ef864d0"))
    pins = plan["pins"]
    source_path = replica / "misura.py"
    source = pinned(source_path,pins["Driver"]).decode()
    expected = json.loads(pinned(replica/"riscontro.json",pins["Report"]))
    for name,key in (("acquisizione.json","Acquisition"),("recupero.json","Recovery1"),
                     ("recupero-2.json","Recovery2")):
        pinned(replica/name,pins[key])
    pair_data = json.loads(pinned(targets/"riscontro.json",pins["Targets"]))
    donor_data = json.loads(pinned(donors/"riscontro.json",pins["Donors"]))
    pair_rows = pair_data["candidates"]
    donor_rows = [row for row in donor_data["broad"]["isolatedStars"]
                  if row["dxArcsec"]**2+row["dyArcsec"]**2 <= plan["donorMaxOffsetArcsec"]**2]
    pair_ids = {row[role] for row in pair_rows for role in ("bright","faint")}
    assert len(pair_rows)==29 and len(donor_rows)==31
    assert not pair_ids.intersection(row["id"] for row in donor_rows)
    coverage = {}

    def record(np,ref,images):
        header = images[0][1]
        diagnostics = {}
        for star in donor_rows:
            diagnostics[star["id"]] = support(np,[(star["ra"],star["dec"])],images,
                                               plan["radius"],plan["allowedMask"])
        statuses = {}
        for row in pair_rows:
            positions = np.array(row["positions"])
            status = support(np,positions,images,plan["radius"],plan["allowedMask"])
            scale = np.array([3600*np.cos(np.deg2rad(positions[:,1].mean())),3600])
            selected = []
            if status == "OK":
                for star in donor_rows:
                    if diagnostics[star["id"]] != "OK":
                        continue
                    distance = float(np.linalg.norm((positions-[star["ra"],star["dec"]])*scale,axis=1).min())
                    if distance >= plan["minDistanceArcsec"]:
                        selected.append((distance,star["id"]))
            statuses[row["faint"]] = dict(status=status, donors=len(selected),
                localSupported=len(selected)>=plan["donorsForLocal"],
                globalSupported=len(selected)>=plan["donorsForGlobal"])
        coverage[ref] = dict(donorStatuses=diagnostics, targets=statuses,
                             detector=header["CCDID"], saturationDn=header["SATURATE"],
                             shape=images[0][0].shape)

    needle = "        measured[ref],checks[ref] = sample(*images,sky)"
    assert source.count(needle) == 1
    scope = dict(__name__="coverage_replay",capture=record)
    exec(compile(source.replace(needle,"        capture(np,ref,images)\n"+needle),
                 str(source_path),"exec"),scope)
    replay = output.with_suffix(".baseline.json")
    scope["main"](replica,local,replay)
    assert json.loads(replay.read_bytes())==expected
    assert coverage.keys()==expected["quality"].keys()
    rows = list(coverage.values())
    comparisons = []
    for row in expected["pairs"]:
        a,b = row["baseline"],row["comparison"]
        if a not in coverage or b not in coverage:
            comparisons.append(dict(visits=[a,b], complete=False))
            continue
        left,right = [coverage[ref]["targets"] for ref in (a,b)]
        pairs = {}
        for ident in left:
            if all(by_id[ident]["status"]=="OK" for by_id in (left,right)):
                pairs[ident] = dict(local=all(by_id[ident]["localSupported"] for by_id in (left,right)),
                                    globalWidth=all(by_id[ident]["globalSupported"] for by_id in (left,right)))
        comparisons.append(dict(visits=[a,b],complete=True,pairs=pairs,group=row["group"]))
    count = Counter(item["status"] for row in rows for item in row["targets"].values())
    result = dict(schema="BKL046_M20_MULTIEPOCH_BLEND_COVERAGE_V1", baselineExact=True,
        observations=len(rows),targetPairs=len(pair_rows),donorStars=len(donor_rows),
        statusCounts=dict(count),localSupported=sum(item["localSupported"] for row in rows for item in row["targets"].values()),
        globalSupported=sum(item["globalSupported"] for row in rows for item in row["targets"].values()),
        pairwiseSupported=sum(len(row.get("pairs",{})) for row in comparisons),
        pairwiseLocalSupported=sum(item["local"] for row in comparisons for item in row.get("pairs",{}).values()),
        pairwiseGlobalSupported=sum(item["globalWidth"] for row in comparisons for item in row.get("pairs",{}).values()),
        nativeExecutions=0,scientificClosures=0,coverage=coverage,comparisons=comparisons)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))