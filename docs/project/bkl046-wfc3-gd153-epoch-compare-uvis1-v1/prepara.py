import csv,io,json,math,sys
from hashlib import sha256
from itertools import combinations
from pathlib import Path

C="84c97ba7275bc103b09abd64042c0d7a9efaa3a6ef74287150a7592ceb6cd456"
A="ee3a363e54dea51fd29a71ce9961b86fe6b83a58c1c75d7149b807754ac75e45"
EE={1:"222dc1fc05a55d58221cf76b4d9edbe36fc41ff09f82d79fcbe59d9078cf6948",
    2:"57dfa01d79a27d4dd16bb69ee03ecc7bd104c7b2df1ab8ca0b7f8ef450f311e2"}
BANDS=("F438W","F606W","F814W")

def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Input changed: {path}")
    return raw

def freeze(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha256(raw).hexdigest()

def main():
    root,volume,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    from astropy.io import fits
    ctl="BKL046-WFC3-GD153-controllo-centro-bande-v1"
    acq=volume/"BKL046-WFC3-GD153-visite-stare-v1"
    cent=json.loads(read(volume/ctl/"riscontro.json",C))
    inventory=json.loads(read(acq/"acquisizione.json",A))
    by_name={r["file"]:r for g in inventory["associations"] for r in g["rows"]}
    radii={"5":"APER#0.20","10":"APER#0.40"}
    ee={}
    for chip,fp in EE.items():
        raw=read(volume/"BKL046-WFC3-EE-ammassi-v1"/f"wfc3uvis{chip}_aper_007_syn.csv",fp)
        ee[chip]={r["FILTER"]:{k:float(r[c]) for k,c in radii.items()}
                  for r in csv.DictReader(io.StringIO(raw.decode())) if r["FILTER"] in BANDS}
    plan=dict(schema="BKL046_WFC3_GD153_FROZEN_OBSERVED_COLOR_INPUT_V1",control=C,acquisition=A,
              method="All four dual-radius triplets in the frozen GD153 WCS-midpoint controls",
              apertureEE=EE,apertures=radii,referenceThroughputMjd=55008,
              rangeAngstrom=[2000,10900],
              historicalComponentProtocol="189c81558830fef860ed69339a1ee5abdc01811d2a0f5851a16c94abc351ea17",
              systemArchive="573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e",
              spectralPin="c6ad7748bd59eabfd888ae06df789a09a0e35e555aa59d9b41f5866d0110c449",
              variants={"official":[False,False],"filter002":[True,False],"qe002":[False,True],"both002":[True,True]})
    plan_pin=freeze(root/"osservazioni-protocollo.json",plan)
    cases,transforms,visits=[],[],[]
    used=set()
    for i,item in enumerate(cent["colorControls"],1):
        name=item["visit"]
        triplet=f"{name}-{i}"
        dither=item["dither"]
        rows=[r for r in cent["rows"] if r["visit"]==name and r["dither"]==dither]
        if len(rows)!=3 or {r["band"] for r in rows}!=set(BANDS):
            raise ValueError("Band roster differs")
        values={}
        all_chips=set()
        for r in rows:
            leaf=r["file"]
            if leaf in used:
                raise ValueError("Repeated exposure")
            used.add(leaf)
            method=r["methods"]["wcsMidpoint"]
            if method["state"]!="MEASURED_BOTH_RADII" or set(method["fluxCalibratedRadii"])!=set(radii):
                raise ValueError("Missing frozen aperture measurement")
            with fits.open(io.BytesIO(read(acq/"source"/leaf,by_name[leaf]["sha256"]))) as f:
                h=f[0].header
                sci,=[x for x in f if x.name=="SCI"]
                if (h["ROOTNAME"].lower()+"_flc.fits",h["PROPOSID"],h["FILTER"],h["TARGNAME"],h["EXPTIME"],h["FLUXCORR"])!=(
                    leaf,11450,r["band"],"GD153",method["exptimeSeconds"],"COMPLETE"):
                    raise ValueError(f"Exposure identity differs: {leaf}")
                chip=int(sci.header["CCDCHIP"])
                ratio=float(sci.header["PHTRATIO"])
                phot=float(sci.header["PHOTFLAM"])
                if phot<=0 or abs(phot/sci.header["PHTFLAM1"]-1)>=1e-6 or (chip==2 and (
                        ratio<=0 or abs(ratio/(sci.header["PHTFLAM2"]/sci.header["PHTFLAM1"])-1)>=1e-6)):
                    raise ValueError(f"Photometry header mismatch: {leaf}")
                all_chips.add(chip)
                undo=phot*(ratio if chip==2 else 1)
                values[r["band"]] = {k:v/(undo*ee[chip][r["band"]][k]) for k,v in method["fluxCalibratedRadii"].items()}
                transforms.append(dict(visit=triplet,file=leaf,band=r["band"],mjd=float(h["EXPSTART"]),
                                       chip=chip,photflam=phot,phtRatio=ratio,apertureCorrectedCountRate=values[r["band"]]))
        chip,=all_chips
        visits.append(dict(visit=triplet,physicalVisit=name,dither=dither,chip=chip))
        for radius in radii:
            for a,b in combinations(BANDS,2):
                observed=-2500*math.log10(values[a][radius]/values[b][radius])
                cases.append(dict(visit=triplet,physicalVisit=name,chip=chip,radiusPx=int(radius),
                                  color=f"{a}-{b}",observedMmag=observed))
    if len(used)!=12 or len(cent["colorControls"])!=4 or len({r["physicalVisit"] for r in visits})!=2:
        raise ValueError("Frozen selection changed")
    record=dict(protocolSha256=plan_pin,visits=visits,transforms=transforms,cases=cases)
    print(freeze(out,record),len(used),flush=True)
if __name__=="__main__":
    main()
