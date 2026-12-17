from astropy.io import fits
import hashlib,io,json,sys,tarfile
from pathlib import Path
root=Path(sys.argv[1])
files=root/'BKL046-30Dor-A826-mappa-calibrazioni-20261204'
evidence=root/'BKL046-A826-geometria-ESO-riscontro-storico-20261205'/'riscontro.json'
raw=evidence.read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)=='bc900f9513477a118c337bfa5a8aa2d58c3fd126bae26794f00287339e5b3217'
j=json.loads(raw)
def load(blob,pin):
    assert sha(blob)==pin
    with fits.open(io.BytesIO(blob),memmap=False) as t:
        assert len(t)==2 and len(t[1].data)==1152
        return [h.header.copy() for h in t]
def compare(a,b):
    keys=set(a.keys())|set(b.keys())
    return sorted(k for k in keys if a.get(k)!=b.get(k))
current=load((files/'GEOMETRY_TABLE-calselector.fits').read_bytes(),j['calSelector']['fileSha256'])
refs=[('COMM2b',load((files/'GEOMETRY_TABLE-legacy.fits').read_bytes(),j['comm2bLegacy']['fileSha256']))]
kit=root/'BKL046-A826-LSF-kit-ESO-20261205'
for x in j['official2014Archives']:
    name=x['url'].rsplit('/',1)[-1]
    b=(kit/name).read_bytes()
    assert sha(b)==x['archiveSha256']
    with tarfile.open(fileobj=io.BytesIO(b)) as t:
        if x['nestedMember']:
            with tarfile.open(fileobj=io.BytesIO(t.extractfile(x['nestedMember']).read())) as tt:
                blob=tt.extractfile(x['fitsMember']).read()
        else:blob=t.extractfile(x['fitsMember']).read()
    refs.append((name,load(blob,x['fileSha256'])))
out=[]
for name,h in refs:
    diffs=compare(current[1],h[1])
    out.append(dict(reference=name,tableExtensionDifferentCards=diffs,nonChecksumTableCardsMatch=set(diffs)<= {'CHECKSUM','DATASUM'},
                    primaryDifferentCardCount=len(compare(current[0],h[0]))))
source=root/'BKL046-30Dor-A826-scipost-ingressi-20261205'/'cpl-plugin-muse_2.8.7+dfsg.orig.tar.xz'
with tarfile.open(source) as t:
    process=t.extractfile('muse-2.8.7/muse/muse_processing.c').read()
    recipe=t.extractfile('muse-2.8.7/recipes/muse_scibasic.c').read()
assert b'muse_processing_load_ctable(aProcessing, MUSE_TAG_GEOMETRY_TABLE, 0)' in recipe
assert b'cpl_table *ctable = table->table;' in process and b'muse_table_delete(table);' in process
assert len(out)==4 and all(x['nonChecksumTableCardsMatch'] for x in out)
r=dict(schema='BKL046_A826_GEOMETRY_TABLE_INTERPRETATION_V1',geometryReceiptSha256=sha(raw),
       tableRows=1152,tableFields=current[1]['TFIELDS'],candidateComparisons=out,
       inspectedRecipe='MUSE 2.8.7 muse_scibasic',recipeSourceSha256=sha(recipe),loaderSourceSha256=sha(process),
       inspectedRecipePassesParsedGeometryTable=True,
       historicalExecutionInputIndependentlyProved=False,nativePipelineEquivalenceProved=False,scientificClosuresAdded=0)
b=(json.dumps(r,indent=2)+'\n').encode()
p=Path(sys.argv[2])
with p.open('xb') as f:f.write(b)
assert p.read_bytes()==b
print(json.dumps(r))