import hashlib
import io
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile


def main():
    runtime, package, result = map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    raw = package.read_bytes()
    if hashlib.sha256(raw).hexdigest() != "47f566e4b227e8b1ef1fca6d98840567a5688aefa31de215a431bbc13b9c34d6":
        raise ValueError("Frozen geometry archive changed")
    frames=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        spec=json.loads(z.read("geometry.json"))
        for i in range(16):
            stem=f"frame-{i:02d}"
            with fits.open(io.BytesIO(z.read(stem+"-cfa.fits")),memmap=False) as image:
                mosaic=image[0].data.copy()
                pattern=image[0].header["BAYERPAT"]
            tree=ET.fromstring(z.read(stem+".xdrz"))
            ns={"x":"http://www.pixinsight.com/xdrz"}
            mat=tuple(map(float,tree.findtext("x:AlignmentMatrix",namespaces=ns).split(",")))
            frames.append((mosaic,pattern,-int(4*mat[2]),-int(4*mat[5])))

    raster = {}
    for sx,sy in {(h["sx"],h["sy"]) for h in spec["hypotheses"]}:
        signal=np.zeros((3,32,32))
        coverage=np.zeros_like(signal)
        for mosaic,pattern,dx,dy in frames:
            for (y,x),sample in np.ndenumerate(mosaic):
                u=(4*x+1+sx*dx)//2
                v=(4*y+1+sy*dy)//2
                if 0<=u<32 and 0<=v<32:
                    c="RGB".index(pattern[(y%2)*2+x%2])
                    signal[c,v,u]+=sample
                    coverage[c,v,u]+=1
        raster[sx,sy]=(signal,coverage)

    count=0
    for h in spec["hypotheses"]:
        signal,coverage=raster[h["sx"],h["sy"]]
        values=[]
        for x,y in spec["points"]:
            if h["transpose"]:
                x,y=y,x
            if h["flip_x"]:
                x=31-x
            if h["flip_y"]:
                y=31-y
            assert np.array_equal(coverage[:,y,x],[1,2,1])
            values.extend(signal[:,y,x]/coverage[:,y,x])
        if values != h["values"]:
            raise ValueError("Forward raster and frozen hypothesis disagree")
        count+=len(values)
    with result.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(forwardSamplesVerified=count,hypotheses=len(spec["hypotheses"]),nativeExecutions=0),out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
