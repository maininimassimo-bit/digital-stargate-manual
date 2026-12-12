from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET


PINS = {
    "acquisizione.json":"e16bb4cb67dc56a38228eb5e82baf5ef9a462ec1a09250e1799f097cb497513b",
    "J0378.xml":"4fd42b14dbdc87336651a506d40b2a111c6c8e9cff2bc6dfdade86b49dea7f94",
    "J0395.xml":"379c32a5e91c7fa6d0c030afdb5848383a4d5c51ea03e09fa7ba733794063804",
    "gSDSS.xml":"9413d9963a81d7bb787bcbd4b6f5837f2e1081569288328dd5e09040a3b9c2fb",
    "rSDSS.xml":"beb932baa3758fed4211fad4662d030810dfc1a149a0a2c77c9799e78d4dae24",
}
XP_PIN = "f9d4bfa59979286a7f77423a9a850ec0886d9148ab4acafd3c678b882d8c3023"
COLORS = (("J0378","gSDSS"),("J0395","gSDSS"),("J0378","J0395"),("gSDSS","rSDSS"))


def exact(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:raise ValueError(f"Frozen file differs: {path.name}")
    return raw


def band(np,root,name,wave,flux):
    tree=ET.fromstring(exact(root/f"{name}.xml",PINS[f"{name}.xml"]))
    params={e.get("name"):e.get("value") for e in tree.findall(".//{*}PARAM")}
    if params.get("filterID") != "OAJ/JPLUS."+name or params.get("DetectorType") != "1":
        raise ValueError("Unexpected filter identity or detector")
    curve=np.array([[float(e.text) for e in row] for row in tree.findall(".//{*}TR")])
    lam,t=curve[:,0]/10,curve[:,1]
    if np.any(np.diff(lam)<=0) or np.any(t<0):raise ValueError("Invalid passband")
    union=np.union1d(lam,wave)
    grid=union[(union>=max(wave[0],lam[0])) & (union<=min(wave[-1],lam[-1]))]

    def response(x):
        return np.interp(x,lam,t,left=0,right=0)

    def norm(x):
        y=response(x)
        dx=np.diff(x)
        slope=np.diff(y)/dx
        return np.sum(slope*dx+(y[:-1]-slope*x[:-1])*np.log1p(dx/x[:-1]))

    def integral(values):
        def product(x):
            return response(x)*x*np.interp(x,wave,values)
        mid=(grid[1:]+grid[:-1])/2
        y=product(grid)
        return np.sum(np.diff(grid)*(y[:-1]+4*product(mid)+y[1:])/6)

    a,b=integral(flux),integral(np.maximum(0,flux))
    if min(a,b)<=0:raise ValueError("Nonpositive flux in comparison band")
    return dict(abWeightCoverage=float(norm(grid)/norm(lam)),
                signed=float(a/norm(grid)), clipped=float(b/norm(grid)))


def main():
    root,xp,packages=map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    import numpy as np
    field=json.loads(exact(root/"acquisizione.json",PINS["acquisizione.json"]))
    xp_rows={r["nativeRow"]:r for r in json.loads(exact(xp/"riscontro.json",XP_PIN))["matches"]}
    band_indices={r["name"]:int(r["filter_id"])-1 for r in field["filterIds"]}
    thresholds={}
    for threshold in (.99,.85,.0):
        objects=[]
        for row in field["rows"]:
            if row["coneCandidates"]!=1:
                continue
            point=row["candidateRows"][0]
            if float(point["class_star"]) < threshold or point["offsetArcsec"] > .5:
                continue
            indexes={band:band_indices[band] for color in COLORS for band in color}
            if any(int(point[f].split()[i]) for f in ("flags","mask_flags") for i in indexes.values()):
                continue
            mags=point["mag_aper_cor_3_0"].split()
            errors=point["mag_err_aper_cor_3_0"].split()
            if any(not 0<float(errors[i])<=.075 for i in indexes.values()):
                continue
            i=row["nativeRow"]
            source=xp_rows[i]["gaiaDr3SourceId"]
            raw=exact(xp/f"xp-{i:03}.tsv",xp_rows[i]["responseSha256"])
            data=sorted((int(x[3]),float(x[4])) for line in raw.decode().splitlines() if len(x:=line.split())==6 and x[0]==source)
            wave,flux=np.array(data).T
            if not np.array_equal(wave,np.arange(336,1021,2)) or not np.isfinite(flux).all():
                raise ValueError("Gaia spectrum geometry differs")
            bands={name:band(np,root,name,wave,flux) for name in indexes}
            colors={}
            for left,right in COLORS:
                a,b=indexes[left],indexes[right]
                values={kind:float(-2.5*np.log10(bands[left][kind]/bands[right][kind])) for kind in ("signed","clipped")}
                values["observed"]=float(mags[a])-float(mags[b])
                values["quotedErrorsQuadrature"]=float(np.hypot(float(errors[a]),float(errors[b])))
                values["clippingShift"]=values["clipped"]-values["signed"]
                colors[f"{left}-{right}"]=values
            objects.append(dict(row=i, tile=point["tile_id"], colors=colors,
                                coverage={k:v["abWeightCoverage"] for k,v in bands.items()}))
        summaries={}
        for name in map("-".join,COLORS):
            values=[o["colors"][name] for o in objects]
            groups={}
            for obj in objects:
                groups.setdefault(obj["tile"],[]).append(obj)
            pairs=[]
            for group in groups.values():
                for x,y in combinations(group,2):
                    a,b=x["colors"][name],y["colors"][name]
                    delta={k:b[k]-a[k] for k in ("observed","signed","clipped","clippingShift")}
                    pairs.append({"tile":x["tile"],"rows":[x["row"],y["row"]],**delta})
            summaries[name]={"sameTilePairs":pairs,
                "medianAbsClippingShift":float(np.median([abs(v["clippingShift"]) for v in values])) if values else None,
                "medianAbsResidualSigned":float(np.median([abs(v["observed"]-v["signed"]) for v in values])) if values else None,
                "medianAbsResidualClipped":float(np.median([abs(v["observed"]-v["clipped"]) for v in values])) if values else None}
        thresholds[str(threshold)]={"objects":objects,"tiles":sorted({o["tile"] for o in objects}),"summary":summaries}
    print(json.dumps(dict(schema="BKL046_JPLUS_DR4_NEGATIVE_XP_COLOR_V1", pins=PINS,
                          targets=field["targetCount"], thresholds=thresholds,
                          scientificClosures=0),indent=2,allow_nan=False))

if __name__=="__main__":
    main()
