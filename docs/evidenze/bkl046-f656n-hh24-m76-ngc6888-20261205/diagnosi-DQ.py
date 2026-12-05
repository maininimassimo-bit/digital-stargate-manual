import argparse
from hashlib import sha256
from pathlib import Path
import sys

parser=argparse.ArgumentParser()
for name in ("root","output"):
    parser.add_argument(name,type=Path)
args=parser.parse_args()
wrapper=args.output.parent/"verifica-DQ.py"
pin="7fcb159e58baefdbcd6fbb714926780a7139ef4cc3d606150f77232eafe96be2"
raw=wrapper.read_bytes()
assert sha256(raw).hexdigest()==pin
text=raw.decode()
def adapt(text):
    old='data[root][chip]=(xy,inside,mask_support(values,xy,inside))'
    new='data[root][chip]=(xy,inside,bit_windows(values,xy,inside))'
    assert text.count(old)==1
    text=text.replace(old,new,1)
    first=text.index("    data={}")
    setup="""
    def bit_windows(dq, xy, inside):
        observed=np.zeros(len(inside), dtype=np.int32)
        for i in np.flatnonzero(inside):
            x,y=xy[i]
            cx,cy=round(x),round(y)
            patch=dq[cy-7:cy+8,cx-7:cx+8]
            assert patch.shape==(15,15)
            r2=(xx+cx-x)**2+(yy+cy-y)**2
            observed[i]=np.bitwise_or.reduce(patch[r2<=3.0**2])
        return observed
"""
    text=text[:first]+setup+text[first:]
    start=text.index('    result={}',text.index('    a,b=signed_plan["sourceRoots"]'))
    end=text.index('\n\nif __name__',start)
    report="""
    counts={}
    for chip in (1,2):
        _,first_inside,first_bits=data[a][chip]
        xb,second_inside,second_bits=data[b][chip]
        idx=np.flatnonzero(first_inside & second_inside)
        flags=first_bits[idx] | second_bits[idx]
        groups=np.asarray([split(xb[i]) for i in idx])
        bits=[1<<i for i in range(16) if np.any(flags & (1<<i))]
        counts[str(chip)]={"common":len(idx),"firstBits":dict(Counter(map(int,first_bits[idx]))),
                          "secondBits":dict(Counter(map(int,second_bits[idx]))),
                          "combinedBits":dict(Counter(map(int,flags))),
                          "firstContainsBit":{bit:int(np.count_nonzero(first_bits[idx]&bit)) for bit in bits},
                          "secondContainsBit":{bit:int(np.count_nonzero(second_bits[idx]&bit)) for bit in bits},
                          "supportIfOnlyOneBitIgnored": {
                                bit:[int(np.count_nonzero(((flags & ~bit)==0)&(groups==group))) for group in range(3)]
                                for bit in bits}}
    outcome={"schema":"BKL046_F656N_NGC6888_DQ_BIT_DIAGNOSTIC_V1","inputsSha256":INGRESS,
             "planSha256":PLAN,"radiusPx":3.0,"countsByChip":counts,"maskPolicyChanged":False,"scientificClosures":0}
    with report.open("x",encoding="utf-8",newline="\\n") as out:
        print(json.dumps(outcome,indent=2,sort_keys=True,allow_nan=False),file=out)
"""
    return text[:start]+report+text[end:]

old='exec(compile(text,str(source),"exec"),'
assert text.count(old)==1
text=text.replace(old,'exec(compile(adapt(text),str(source),"exec"),',1)
sys.argv=[str(wrapper),str(args.root),str(args.output)]
exec(compile(text,str(wrapper),"exec"),{"adapt":adapt})