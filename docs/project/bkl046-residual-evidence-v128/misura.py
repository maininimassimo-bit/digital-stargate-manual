"""Test fixed Gaia-centered windows on the frozen paired F606W held-out stars."""
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import warnings


def checked(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path
    return json.loads(raw)


def center(np, image, err, dq, position, radius, plan):
    x,y = np.rint(position).astype(int)
    height,width = image.shape
    if not (6 <= x < width-6 and 6 <= y < height-6):
        return "EDGE",None
    patch = np.s_[y-6:y+7,x-6:x+7]
    data,noise = image[patch].astype(float),err[patch].astype(float)
    good = (dq[patch]==0) & np.isfinite(data) & np.isfinite(noise) & (noise>0)
    offsets = np.arange(-6,7)
    dist = np.maximum(abs(offsets[:,None]),abs(offsets[None,:]))
    aperture = dist<=radius
    if not good[aperture].all():
        return "CORE_DQ_OR_ERR",None
    sky = good&(dist>=5)
    if sky.sum() < plan["minSkyPixels"]:
        return "SKY_SUPPORT",None
    values = data[aperture]
    if values.max() >= plan["maxPeak"]:
        return "HIGH_PEAK",None
    net = values - np.median(data[sky])
    if net.sum()/np.linalg.norm(noise[aperture]) < plan["minSNR"]:
        return "LOW_SNR",None
    positive = np.maximum(net,0)
    yy,xx = np.meshgrid(offsets,offsets,indexing="ij")
    dx,dy = (float(np.dot(weights[aperture],positive)/positive.sum()) for weights in (xx,yy))
    return "MEASURED",[float(x+dx),float(y+dy)]


def main(root, source, paired, volume, deps, pin):
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    p = checked(root/"protocollo.json",pin)
    base = checked(source/"riepilogo.json",p["centers"])
    prior = checked(paired/"riepilogo.json",p["paired"])
    prior_cells = {cell["chip"]:cell for cell in prior["byChip"]}
    basis = checked(source/"protocollo.json",base["protocolSha256"])
    short,long = basis["observations"]
    positions = {(f["observation"],f["chip"]):{r["sourceId"]:r["projection"] for r in f["rows"] if "heldout" in r}
                 for f in base["fields"]}
    wcs, estimates = {},{}
    for folder,digest in basis["acquisitions"].items():
        for line in checked(volume/folder/"acquisizione.json",digest)["records"]:
            exposure = line["observation"]
            if exposure not in (short,long):
                continue
            entry, = line["entries"]
            path = volume/folder/"source"/entry["file"]
            with path.open("rb") as stream:
                assert file_digest(stream,"sha256").hexdigest()==entry["sha256"]
            with fits.open(path,memmap=False) as hdul:
                h = hdul[0].header
                assert (h["ROOTNAME"].lower(),h["TARGNAME"],h["FILTER"],h["PROPOSID"]) == (exposure,"47TUC","F606W",11452)
                for sci in (x for x in hdul if x.name=="SCI"):
                    chip = sci.header["CCDCHIP"]
                    key = (exposure,chip)
                    assert key not in wcs and sci.header["BUNIT"]=="ELECTRONS"
                    wcs[key]=WCS(sci.header,hdul).celestial
                    err,dq = (hdul[name,sci.ver].data for name in ("ERR","DQ"))
                    for before in prior_cells[chip]["rows"]:
                        sid = before["sourceId"]
                        for size in p["sizes"]:
                            estimates[key,sid,size] = center(np,sci.data,err,dq,positions[key][sid],size//2,p)
    assert len(wcs)==4

    def stats(values):
        return dict(median=float(np.median(values)),p90=float(np.quantile(values,.9)),
                    aboveQuarter=int(np.count_nonzero(np.array(values)>.25)))

    tables = []
    for chip, prior_cell in sorted(prior_cells.items()):
        sw,lw = wcs[short,chip],wcs[long,chip]
        for size in p["sizes"]:
            rows=[]
            for item in prior_cell["rows"]:
                sid=item["sourceId"]
                (a_state,a),(b_state,b) = (estimates[(exposure,chip),sid,size] for exposure in (short,long))
                row=dict(sourceId=sid,shortState=a_state,longState=b_state)
                rows.append(row)
                if a is None or b is None:
                    continue
                long_center=np.array(sw.world_to_pixel_values(*lw.pixel_to_world_values(*b)))
                new=np.array(a)
                reference=np.asarray(positions[(short,chip)][sid])
                diff=long_center-new
                delta_gaia=new-reference
                row.update(pairedVector=diff.tolist(),gaiaVector=delta_gaia.tolist(),
                           oldPairedVector=item["differentialXY"],oldGaiaVector=item["shortGaiaXY"])
            valid=[row for row in rows if "pairedVector" in row]
            norms=lambda key:[float(np.linalg.norm(row[key])) for row in valid]
            assert len(valid)>0
            table=dict(chip=chip,size=size,requested=len(rows),admitted=len(valid),
                       shortCounts=dict(Counter(row["shortState"] for row in rows)),
                       longCounts=dict(Counter(row["longState"] for row in rows)),
                       oldPaired=stats(norms("oldPairedVector")),fixedPaired=stats(norms("pairedVector")),
                       oldGaia=stats(norms("oldGaiaVector")),fixedGaia=stats(norms("gaiaVector")), rows=rows)
            tables.append(table)
    assert len(tables)==4 and sum(t["requested"] for t in tables)==848
    report=dict(schema=p["schema"],protocolSha256=pin,tables=tables,absoluteAstrometricTruth=False,
                samePointingOnly=True,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (root/"riepilogo.json").open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:6]),sys.argv[6])
