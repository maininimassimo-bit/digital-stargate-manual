"""Compare N662, r and continuum-subtracted tiles in the frozen 30 Dor apertures."""
from hashlib import sha256
import json
from pathlib import Path
import sys

apertures, muse, hst, decam, gaia, archive, runtime, output = map(Path, sys.argv[1:])


def checked(path, expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected
    return raw


code=apertures/"verifica.py"
raw=checked(code,"21a50e6574b61bf4e45b4a8268f1191af8f22ad9b0331019222e9db80c067571").decode()
head,anchor,_=raw.partition('with output.open("x", encoding="utf-8", newline="\\n") as stream:')
assert anchor
namespace={"__file__":str(code)}
old_args=sys.argv
try:
    sys.argv=[str(x) for x in (code,runtime,apertures,muse,hst,decam,gaia,output)]
    exec(compile(head,str(code),"exec"),namespace)
finally:
    sys.argv=old_args
prior=json.loads(checked(apertures/"riscontro.json","e6e8b7b4adb354a36df73c595b61f77a7f0519d2aa0b9aa41f6ea2412c3c97e0"))
assert namespace["rows"]==prior["rows"]
np,fits,WCS,sample,file_pin=(namespace[k] for k in ("np","fits","WCS","sample","file_pin"))
inputs=json.loads(checked(archive/"ingressi.json","12c3dc64597fdc6fde23bea332d0d42268f0b60b2e8324bb3598587024c05ef4"))
tiles={}
for row in inputs["assets"]:
    with fits.open(file_pin(archive,row,"name"),memmap=True) as hdus:
        name, product = row["tile"], row["product"]
        header=hdus[0].header
        assert header["FILTER"].startswith(product)
        tiles[name,product]=sample(WCS(header).celestial,hdus[0].data,None,1)

radius=namespace["radius"]
p=namespace["p"]
start,end=p["skyAnnulusArcsec"]
annulus=(radius>=start)&(radius<=end)
hst_values=namespace["hst_values"]
decam_values=namespace["decam_values"]
star_clear=namespace["star_clear"]


def contrast(data,index,ap,ring):
    values=data[index]
    return float(np.mean(values[ap])-np.median(values[ring]))


rows=[]
for i,patch in enumerate(namespace["patches"]):
    common=star_clear[i].copy()
    for data in list(hst_values.values())+list(decam_values.values())+list(tiles.values()):
        common&=np.isfinite(data[i])
    for rad in p["radiiArcsec"]:
        whole=radius<=rad
        ap,ring=whole&common,annulus&common
        support=(float(ap.sum()/whole.sum()),float(ring.sum()/annulus.sum()))
        entry=dict(musePixel=patch["musePixel"],radiusArcsec=rad,support=support)
        rows.append(entry)
        if min(support)<p["minimumCommonFraction"]:
            entry["state"]="INSUFFICIENT_COMMON_SUPPORT"
            continue
        entry["state"]="EVALUATED"
        ref=float(np.median([contrast(data,i,ap,ring) for data in hst_values.values()]))
        entry["hstMedian"]=ref
        entry["tiles"]={}
        for tile in decam_values:
            n=contrast(tiles[tile,"N662"],i,ap,ring)
            line=contrast(decam_values[tile],i,ap,ring)
            r=contrast(tiles[tile,"r"],i,ap,ring)
            nmap=np.array(tiles[tile,"N662"][i])
            line_map=np.array(decam_values[tile][i])
            # This difference uses measured products, not a reconstruction of the continuum pipeline.
            product_difference=nmap-line_map
            difference_contrast=float(np.mean(product_difference[ap])-np.median(product_difference[ring]))
            entry["tiles"][tile]=dict(narrowContrast=n,rContrast=r,finalLineContrast=line,
                                      contrastOfNarrowMinusFinal=difference_contrast,
                                      sameSignBeforeAndAfter=(n>0)==(line>0))
with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_DEMCELS_CONTINUUM_APERTURE_DIAGNOSTIC_V1",
         baselineAperturesExactlyReplayed=12, rows=rows,
         evaluated=sum(row["state"]=="EVALUATED" for row in rows),
         rIsBroadbandAndIncludesLines=True, nativeExecutions=0,
         absolutePhotometryQualified=False, noPsfHomogenization=True),
         stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")

