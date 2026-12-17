from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path("O:/")
PAIRED=ROOT/"BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1"
FIELDS=ROOT/"BKL046-IGAPS-varianza-trasferimento-campi-v1"
HELD=ROOT/"BKL046-IC1805-IGAPS-campi-riservati-v1"
PINS={
    "paired": "144fd2e87075904dd07cbaa2fbd4c301d2b0c2b575d995204343c26cc7503172",
    "detail": "5d2ab10382bcb767137824f4cca33c0f5c0e454ccb9ea9d9aae7571827e6df7f",
    "fieldProtocol": "777dd7bc7c64e4fbe380d39d6dfbbcc38b429be45f69275ebc85537f03cbc8ba",
}
PHASES=((0,0),(8,0),(0,8),(8,8),(4,12))


def hash_raw(raw):
    return sha256(raw).hexdigest()


def read(path,expected):
    raw=path.read_bytes()
    if hash_raw(raw)!=expected:
        raise ValueError(f"Input pin differs: {path}")
    return raw


def freeze(out):
    scope={"__name__":"pinned_igaps"}
    helper=PAIRED/"misura.py"
    exec(compile(read(helper,PINS["paired"]),str(helper),"exec"), scope)
    np=scope["np"]
    earlier=json.loads(read(FIELDS/"riscontro.json",PINS["detail"]))
    previous=json.loads(read(FIELDS/"protocollo-finale.json",PINS["fieldProtocol"]))
    bases=scope["BASES"]+[HELD]
    inventories=[json.loads(read(b/"acquisizione.json",p))
                 for b,p in zip(bases,previous["frameInventoryDigests"],strict=True)]
    maps=scope["MAP"]/"acquisizione-confmap.json"
    maps=json.loads(read(maps,previous["confidenceInventoryDigest"]))
    keep={}
    for row in earlier["validation"]:
        if row["side"]==7:
            keep[row["field"]]={(r["ccd"],*r["center"]) for r in row["rows"]}
    inputs=out/"ingressi"
    inputs.mkdir(exist_ok=True)
    cases=[]
    maximum=0.0
    for field,ref_run,offset_run,left,right in previous["fields"]:
        if field not in keep:
            continue
        wanted=keep[field]
        source={(t["ccd"],*t["center"]):t for t in earlier["fieldMeasurements"][field]["tiles"]}
        def frames(index,run):
            return {r["ccd"]:scope["load"](bases[index],r,maps)
                    for r in inventories[index] if r["band"]=="r_i" and r["run"]==run}
        left_ccds,right_ccds=frames(left,ref_run),frames(right,offset_run)
        for ccd,x,y in sorted(wanted):
            record=source[ccd,x,y]
            a_frame=left_ccds[ccd]
            b_frame=right_ccds[record["partnerCCD"]]
            sx,sy=scope["SX"]+x,scope["SY"]+y
            world=a_frame["wcs"].pixel_to_world(sx,sy)
            u,v=b_frame["wcs"].world_to_pixel(world)
            if not a_frame["good"][sy,sx].all() or not scope["inside"](u,v,b_frame["data"].shape):
                raise ValueError("Held-out tile is no longer eligible")
            a=scope["detrend"](a_frame["data"][sy,sx])
            b=scope["detrend"](scope["interpolate"](b_frame,u,v))
            if a is None or b is None:
                raise ValueError("Held-out tile no longer detrends")
            for side in scope["SIZES"]:
                measured=scope["measure"](a,b,side)
                for value in ("varA","varB","sum","difference","cross"):
                    np.testing.assert_allclose(measured[value],record["apertures"][str(side)][value],
                                               rtol=1e-11,atol=1e-10)
            scale=3*float(max(np.max(np.abs(a)),np.max(np.abs(b))))
            case=f"{field}-ccd{ccd}-x{x}-y{y}"
            artifacts={}
            encoded=[]
            for suffix, patch in zip(("pointed","offset"),(a,b),strict=True):
                pixels=(.5+patch/scale).astype("<f4")
                raw=pixels.tobytes()
                name=f"{case}-{suffix}.f32"
                path=inputs/name
                if path.exists():
                    if path.read_bytes()!=raw:
                        raise ValueError(f"Input replay differs: {name}")
                else:
                    with path.open("xb") as file:
                        file.write(raw)
                artifacts[suffix]=dict(name=name,sha256=hash_raw(raw),bytes=len(raw))
                encoded.append(pixels.astype(float))
            forecasts=[]
            for dx,dy in PHASES:
                fx,fy=dx/16,dy/16
                def reference(patch):
                    return sum(wx*wy*patch[1+j:63+j,1+i:63+i]
                               for i,wx in enumerate((1-fx,fx))
                               for j,wy in enumerate((1-fy,fy)))
                ar,br=map(reference,encoded)
                aq,bq=[z.astype("<f4").astype(float) for z in (ar,br)]
                metrics={}
                for side in scope["SIZES"]:
                    def variance(l,r):
                        p=(l-r)*scale/np.sqrt(2)
                        windows=np.lib.stride_tricks.sliding_window_view(p,(side,side))[::side+2,::side+2]
                        return float(np.var(windows.sum(axis=(-2,-1)),ddof=1))
                    reference_variance=variance(ar,br)
                    quantized=variance(aq,bq)
                    maximum=max(maximum,abs(quantized/reference_variance-1))
                    metrics[side]=reference_variance
                forecasts.append(dict(phase16=[dx,dy],differenceVariance=metrics))
            cases.append(dict(id=case,field=field,sourceCCD=ccd,offsetCCD=record["partnerCCD"],
                              center=[x,y],decodeScale=scale,inputs=artifacts,reference=forecasts))
    if len(cases)!=266 or len({c["id"] for c in cases})!=266 or maximum>=1e-5:
        raise ValueError("Coverage or Float32 round-trip differs")
    scope["seal"](out/"manifest-scienza.json",dict(
        schema="BKL046_IGAPS_PJSR_NUMERICAL_INPUTS_V1", axis="NOISE_FLUX/3",
        geometry=[64,64], interior=[1,63], format="Float32 little endian, row-major",
        decode="subtract 0.5 then multiply by common pair scale",
        apertureStride="side+2", scienceInputs=PINS, cases=cases, nativeExecuted=False))
    scope["seal"](out/"riepilogo.json",dict(cases=len(cases),phases=len(PHASES),images=len(cases)*2,
        plannedNativeImageOutputs=len(cases)*len(PHASES)*2,
        varianceComparisons=len(cases)*len(PHASES)*3, maxRelativeVarianceAfterReferenceFloat32=maximum,
        referenceReproducedArchivedUnshiftedMetrics=True, nativeExecuted=False, scientificClosure=False))


if __name__=="__main__":
    freeze(Path(sys.argv[2]))
