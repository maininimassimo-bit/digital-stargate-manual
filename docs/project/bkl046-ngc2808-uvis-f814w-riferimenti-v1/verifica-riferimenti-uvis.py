"""Check retained samples at the sky positions of the eight excluded UVIS core pixels."""
from contextlib import ExitStack
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
mask_root = Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1")
flc_root = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1\flc")
veto_root = Path(r"O:\BKL046-NGC2808-F814W-UVIS-veto-v1")
roles = {"ib4605gnq":"affectedLong", "ib4605ghq":"otherLong",
         "ib4605ggq":"firstShort", "ib4605glq":"secondShort"}

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def pick(h, mask, ext, x, y):
    window = (slice(y,y+1),slice(x,x+1))
    dq = int(h["DQ",ext].section[window][0,0])
    veto = int(mask[0].section[window][0,0])
    flux = float(h["SCI",ext].section[window][0,0])
    err = float(h["ERR",ext].section[window][0,0])
    return dict(xy=[x,y], dq=dq, mask=veto, scienceElectrons=flux, errorElectrons=err,
                valid=dq & 0xEFFF in (0,64) and veto == 1 and err > 0)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify = bool(sys.argv[1:])
    m = run_path(str(mask_root/"verifica-flusso-uvis-maschere.py"))
    fits,WCS,np = (m[k] for k in ("fits","WCS","np"))
    pins = json.loads((mask_root/"inputs.json").read_bytes())["frames"]
    mask_pins = json.loads((mask_root/"esito-guest.json").read_bytes())["manifest"]
    flag_path = veto_root/"riscontro-origine-flag-uvis.json"
    flagged = json.loads(flag_path.read_bytes())
    assert len(flagged["rows"]) == 8
    origin = np.array([row["detectorXY"] for row in flagged["rows"]],dtype=float)
    with ExitStack() as stack:
        docs = {}
        for name,role in roles.items():
            p = flc_root/pins[name]["file"]
            assert digest(p) == pins[name]["sha256"]
            h = stack.enter_context(fits.open(p,memmap=False))
            ext, = [i for i in (1,2) if h["SCI",i].header["CCDCHIP"] == 1]
            w = WCS(h["SCI",ext].header,fobj=h)
            leaf = f"{name}_sci{ext}_crmask.fits"
            mask = mask_root/"export"/leaf
            assert digest(mask) == mask_pins[leaf]
            docs[name] = (h,ext,w,stack.enter_context(fits.open(mask,memmap=False)),leaf)
        world = docs[flagged["target"]][2].all_pix2world(origin,0)
        evidence = {}
        for name,(h,ext,w,mask,leaf) in docs.items():
            projected = w.all_world2pix(world,0,quiet=True)
            assert np.isfinite(projected).all()
            delta = np.linalg.norm(w.all_world2pix(w.all_pix2world(projected,0),0)-projected,axis=1)
            assert float(delta.max()) < 0.001
            records = []
            for src, xy in zip(origin,projected,strict=True):
                nx, ny = map(int,np.rint(xy))
                x0, y0 = map(int,np.floor(xy))
                height,width = h["SCI",ext].shape
                assert 0<=x0<width-1 and 0<=y0<height-1
                nearest = pick(h,mask,ext,nx,ny)
                at = [pick(h,mask,ext,x,y) for y,x in product(range(y0,y0+2),range(x0,x0+2))]
                records.append(dict(sourceXY=list(map(int,src)), projectedXY=xy.tolist(),
                      nearestDistancePx=float(np.linalg.norm(xy-[nx,ny])),
                      nearest=nearest, adjacent=at, allAdjacentValid=all(r["valid"] for r in at)))
            evidence[name]=dict(role=roles[name],fileSha256=pins[name]["sha256"],maskSha256=mask_pins[leaf],
                dqValidNearest=sum(r["nearest"]["valid"] for r in records),
                saturatedNearest=sum(bool(r["nearest"]["dq"] & 256) for r in records),
                validFourSampleNeighborhood=sum(r["allAdjacentValid"] for r in records),
                maxNearestDistancePx=max(r["nearestDistancePx"] for r in records),records=records)
    result = dict(sourceEvidenceSha256=digest(flag_path), mode="archived distorted WCS nearest and four-neighbor audit",
        independentCampaign=False, scope="DQ and geometry only; no interpolated or replacement flux",
        nativeExecutions=0, scientificClosures=0,evidence=evidence)
    output = base/"riscontro-riferimenti-uvis.json"
    payload = (json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if verify:
        assert output.read_bytes() == payload
    else:
        with output.open("xb") as stream:
            stream.write(payload)
    print(json.dumps({k:{a:b for a,b in v.items() if a!="records"} for k,v in evidence.items()}))

if __name__=="__main__":
    main()

