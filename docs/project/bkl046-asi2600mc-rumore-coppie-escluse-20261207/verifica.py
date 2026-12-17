"""Measure absolute dark-noise prediction with whole exposure pairs held out."""
from collections import defaultdict
import gzip
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PIN = "5c662d7a2a8f734c7df385d2eecec8f543cfad28cde72043c92512c9ad861d99"
SERIES = {"dark":("Darks_180s.zip","Dark",180), "shortDark":("Offsets_3s.zip","Bias",3)}

def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return json.loads(raw)

def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def main(runtime, archives, prior, protocol, output):
    sys.path.insert(0,str(runtime))
    import astropy
    from astropy.io import fits
    import numpy as np
    if (np.__version__,astropy.__version__) != ("2.3.5","7.2.0"):
        raise ValueError("Unexpected runtime")
    plan=checked(protocol,PIN)
    base=checked(prior/"protocollo.json",plan["baseProtocolSha256"])
    old=checked(prior/"riscontro.json",plan["priorCalibratorReportSha256"])
    receipt=checked(prior/"calibration-receipt.json",base["calibrationReceiptSha256"])["sourceMembers"]
    bands={"R":(0,0),"G1":(0,1),"G2":(1,0),"B":(1,1)}

    operators=[]
    for fx,fy in plan["phaseXY"]:
        kernel=np.outer([1-fy,fy],[1-fx,fx])
        weights=np.zeros((3,3))
        for y in range(2):
            for x in range(2):
                weights[y:y+2,x:x+2]+=kernel
        if abs(weights.sum()-4)>1e-12:
            raise ValueError("Sum operator does not preserve constant fields")
        operators.append((weights,float((weights**2).sum()),float(4*(kernel**2).sum())))

    results=[]
    for group,(filename,frame_type,seconds) in SERIES.items():
        path=archives/filename
        with path.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=base["archivePins"][group]:
                raise ValueError("Calibration archive changed")
        members=receipt[group]
        if len(members)!=15 or len({r["file"] for r in members})!=15:
            raise ValueError("Unexpected exposure roster")
        frames=[]
        with ZipFile(path) as source:
            for member in members[:14]:
                raw=source.read(member["file"])
                if sha256(raw).hexdigest()!=member["sha256"]:
                    raise ValueError("Calibration member changed")
                with fits.open(BytesIO(raw),memmap=False,uint=True) as hdus:
                    img,h=hdus[0].data,hdus[0].header
                    if (h["DATE-OBS"],h["IMAGETYP"],h["EXPTIME"],h["BAYERPAT"],img.shape)!=(
                        member["date"],frame_type,seconds,"RGGB",(4176,6248)):
                        raise ValueError("Calibration exposure identity changed")
                    frames.append([img[y-64:y+64,x-64:x+64].copy() for x,y in old["tiles"]])
        for tile in range(len(old["tiles"])):
            for band,(row,col) in bands.items():
                diffs=[]
                for first,second in zip(frames[::2],frames[1::2],strict=True):
                    a,b=first[tile],second[tile]
                    if max(a.max(),b.max())>=base["rejectAtOrAbove"]:
                        raise ValueError("Unexpected saturated calibration tile")
                    diffs.append((b[row::2,col::2].astype(float)-a[row::2,col::2])/np.sqrt(2))
                data=np.asarray(diffs)
                if data.shape!=(7,64,64):
                    raise ValueError("Unexpected Bayer lattice or pair count")
                native=data[:,:63,:63].reshape(7,21,3,21,3).transpose(0,1,3,2,4).reshape(7,441,3,3)
                scalar=np.var(data,axis=(1,2),ddof=1)
                for phase,(weight,full_factor,diag_factor) in enumerate(operators):
                    sums=np.einsum("ab,pnab->pn",weight,native)
                    empirical=np.var(sums,axis=1,ddof=1)
                    for pair,held in enumerate(sums):
                        keep=np.arange(len(sums))!=pair
                        training=float(np.mean(scalar[keep]))
                        models={"diagonal":training*diag_factor,"sharedWeights":training*full_factor,
                                "empiricalOtherPairs":float(np.mean(empirical[keep]))}
                        estimates={}
                        for name,var in models.items():
                            if var<=0:
                                raise ValueError("Nonpositive variance")
                            z=held/(var**0.5)
                            estimates[name]=dict(relativeVarianceError=float(var/empirical[pair]-1),
                                outsideNominal95=int(np.sum(abs(z)>plan["nominalAbsoluteZ"])),
                                meanZ=float(np.mean(z)))
                        results.append(dict(series=group,pair=pair,tile=tile,band=band,phase=phase,
                                            nativeDisjointSums=len(held),models=estimates))

    groups=defaultdict(list)
    for record in results:
        groups[record["series"],record["phase"]].append(record)
    summary=defaultdict(dict)
    for (group,phase),rows in sorted(groups.items()):
        total=sum(record["nativeDisjointSums"] for record in rows)
        models={}
        for name in rows[0]["models"]:
            absolute=np.abs([record["models"][name]["relativeVarianceError"] for record in rows])
            count=sum(record["models"][name]["outsideNominal95"] for record in rows)
            pair_rates=[]
            for pair in range(7):
                matched=[record for record in rows if record["pair"]==pair]
                pair_rates.append(sum(record["models"][name]["outsideNominal95"] for record in matched)/
                                  sum(record["nativeDisjointSums"] for record in matched))
            models[name]=dict(medianAbsoluteVarianceError=float(np.median(absolute)),
                p95AbsoluteVarianceError=float(np.quantile(absolute,.95)),fractionOutsideNominal95=count/total,
                pairOutsideNominal95Fractions=pair_rates)
        summary[group][phase]=dict(phaseXY=plan["phaseXY"][phase],pairedTiles=len(rows),sums=total,models=models)
    details=gzip.compress(encode(results),compresslevel=9,mtime=0)
    output.mkdir()
    with (output/"tutti-gli-esiti.json.gz").open("xb") as stream:
        stream.write(details)
    report=dict(schema="BKL046_ASI2600MC_ABSOLUTE_NOISE_HELD_PAIR_RESULT_V1",protocolSha256=PIN,
                pairsPerSeries=7, pairedTileBandPhaseCases=len(results), detailedArchiveSha256=sha256(details).hexdigest(),
                summary=dict(summary),scientificClosures=0,nativeExecutions=0)
    with (output/"riscontro.json").open("xb") as stream:
        stream.write(encode(report))

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
